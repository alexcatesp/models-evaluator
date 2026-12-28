"""Local models served by Ollama on localhost. Nothing leaves the machine."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path
from typing import Any

import httpx

from subbench.backends.base import Generation
from subbench.metrics.gpu import GpuSampler


class GpuPaused(Exception):  # noqa: N818
    """The GPU has been handed over to another workload (see `gpu_paused`): abort, unload, wait, retry."""


def gpu_paused() -> bool:
    """SUBBENCH_GPU_PAUSE_FILE names a file; while it exists, no local model may be loaded or used. It is how a
    run shares the GPU with other workloads on the same machine (create it to pause, delete it to resume)."""
    f = os.environ.get("SUBBENCH_GPU_PAUSE_FILE")
    return bool(f) and Path(f).exists()


def gpu_snapshot() -> dict[str, float] | None:
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used,utilization.gpu", "--format=csv,noheader,nounits", "-i", "0"],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip()  # fmt: skip
        mem, util = (float(x) for x in out.split(","))
        return {"vram_mb": mem, "util_pct": util}
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


UNLOAD_WAIT_S = 30
UNLOAD_SETTLE_S = 2

# When the VRAM falls short by little, Windows leaves part of the model in shared memory and it crawls (Inkling: from
# ~40 to 0.7 tok/s) until it is loaded again. A generation this slow, or a timeout, makes the next one reload the model.
SLOW_TOK_S = 10
SLOW_MIN_TOKENS = 30
MAX_RELOADS = 3  # in a row without a normal generation: beyond that, the model is just slow on this machine

SAMPLING_KEYS = {"temperature", "top_k", "top_p", "min_p", "repeat_penalty", "presence_penalty"}


# Ollama answers 500 with this text when the model writes a tool call whose arguments are not valid JSON.
TOOL_PARSE_ERROR = "error parsing tool call"


def _error_detail(e: Exception) -> str:
    """The `error` field of an Ollama error response ("" if there is none)."""
    if not isinstance(e, httpx.HTTPStatusError):
        return ""
    try:
        data = e.response.json()
    except ValueError:
        return ""
    return str(data.get("error") or "") if isinstance(data, dict) else ""


class OllamaBackend:
    supports_native_tools = True  # Ollama's own tool calling (`tools` in /api/chat), for tool_loop_native

    def __init__(
        self,
        model: str,
        *,
        host: str = "http://localhost:11434",
        think: bool | str | None = None,  # Ollama also accepts a level: "low" | "medium" | "high"
        num_ctx: int = 8192,
        seed: int = 42,
        options: dict[str, Any] | None = None,
        timeout_s: float = 900,
    ) -> None:
        self.model_id = model
        self.host = host.rstrip("/")
        self.think = think
        self.num_ctx = num_ctx
        self.base_seed = seed
        self.seed = seed
        # Sampling: by default the vendor-recommended values from the model's Modelfile (Ollama applies them
        # when the request does not override them). `options` in models.yaml overrides them explicitly.
        self.options = dict(options or {})
        self.timeout_s = timeout_s
        self._vendor: dict[str, Any] | None = None
        # GPU use by others (other processes) just before this model was loaded: speed, VRAM and energy measured
        # while another workload shares the GPU are flagged (`gpu_shared`) and not compared with exclusive ones.
        self.gpu_context: dict[str, Any] = {}

    _warm_ctx: int | None = None
    _reload = False
    _reloads = 0

    def _note_speed(self, slow: bool) -> None:
        if not slow:
            self._reloads = 0
        self._reload = slow and self._reloads < MAX_RELOADS

    def reseed(self, rep: int) -> None:
        """Each repetition samples with its own seed, so repetitions are independent but reproducible."""
        self.seed = self.base_seed + rep

    def sampling(self) -> dict[str, Any]:
        """Effective sampling parameters: Modelfile defaults merged with the overrides."""
        if self._vendor is None:
            try:
                r = httpx.post(f"{self.host}/api/show", json={"model": self.model_id}, timeout=30)
                params = r.json().get("parameters", "")
            except (httpx.HTTPError, ValueError):
                params = ""
            self._vendor = {}
            for line in params.splitlines():
                key, _, val = line.strip().partition(" ")
                if key in SAMPLING_KEYS:
                    self._vendor[key] = float(val.strip())
        return {**self._vendor, **{k: v for k, v in self.options.items() if k in SAMPLING_KEYS}}

    def _loaded(self) -> list[str]:
        try:
            return [m["name"] for m in httpx.get(f"{self.host}/api/ps", timeout=30).json().get("models", [])]
        except (httpx.HTTPError, ValueError):
            return []

    def unload_all(self) -> None:
        """Unload every model Ollama keeps in memory (keep_alive=-1 leaves them resident), this one included:
        with its own copy still loaded from before, its VRAM was taken for another workload's (`gpu_shared`)."""
        loaded = self._loaded()
        for name in loaded:
            httpx.post(f"{self.host}/api/generate", json={"model": name, "keep_alive": 0}, timeout=120)
        if loaded:
            deadline = time.monotonic() + UNLOAD_WAIT_S
            while self._loaded() and time.monotonic() < deadline:
                time.sleep(0.5)
            time.sleep(UNLOAD_SETTLE_S)  # the driver frees the VRAM shortly after Ollama drops the model

    def unload(self) -> None:
        httpx.post(f"{self.host}/api/generate", json={"model": self.model_id, "keep_alive": 0}, timeout=120)
        self._warm_ctx = None

    def warmup(self, num_ctx: int | None = None) -> None:
        """Load the model with the given context size so load time is not measured. Ollama reloads the model
        when num_ctx changes, so we re-warm only on a change."""
        ctx = num_ctx or self.num_ctx
        if gpu_paused():
            raise GpuPaused
        if self._warm_ctx == ctx:
            return
        self.unload_all()
        snap = gpu_snapshot() or {}
        self.gpu_context = {"others_vram_mb": snap.get("vram_mb"), "others_util_pct": snap.get("util_pct")}
        body = {
            "model": self.model_id,
            "messages": [{"role": "user", "content": "ok"}],
            "stream": False,
            "options": {"num_ctx": ctx, "num_predict": 1},
        }
        if self.think is not None:
            body["think"] = self.think
        httpx.post(f"{self.host}/api/chat", json=body, timeout=self.timeout_s)
        self._warm_ctx = ctx

    def describe(self) -> dict[str, Any]:
        return {
            "backend": "ollama",
            "model": self.model_id,
            "think": self.think,
            "seed": self.seed,
            "sampling": self.sampling(),
            "options": self.options,
        }

    def generate(
        self,
        messages: list[dict[str, str]],
        system: str,
        *,
        json_schema: dict | None = None,
        max_tokens: int = 4096,
        num_ctx: int | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> Generation:
        if gpu_paused():
            raise GpuPaused
        if self._reload:
            self._reload = False
            self._reloads += 1
            self._warm_ctx = None
            self.warmup(num_ctx)
        body: dict[str, Any] = {
            "model": self.model_id,
            "messages": [{"role": "system", "content": system}, *messages],
            "stream": False,
            "options": {
                **self.options,
                "seed": self.seed,
                "num_ctx": num_ctx or self.num_ctx,
                "num_predict": max_tokens,
            },
        }
        if self.think is not None:
            body["think"] = self.think
        if json_schema is not None:
            body["format"] = json_schema
        if tools:
            body["tools"] = tools

        t0 = time.perf_counter()
        with GpuSampler() as gpu:
            try:
                r = httpx.post(f"{self.host}/api/chat", json=body, timeout=self.timeout_s)
                r.raise_for_status()
                data = r.json()
            except (httpx.HTTPError, ValueError) as e:
                if gpu_paused():  # e.g. the model was unloaded or ran out of memory because the GPU was handed over
                    raise GpuPaused from e
                latency = time.perf_counter() - t0
                if isinstance(e, httpx.TimeoutException):
                    self._note_speed(slow=True)
                detail = _error_detail(e)
                if tools and TOOL_PARSE_ERROR in detail:  # the model's mistake, not Ollama's: the harness handles it
                    return Generation(text="", latency_s=latency, meta={"tool_call_error": detail, **self.gpu_context})
                return Generation(text="", latency_s=latency, error=f"ollama: {e} {detail}".strip())
        latency = time.perf_counter() - t0

        msg = data.get("message", {})
        ns = 1e9
        eval_s = (data.get("eval_duration") or 0) / ns
        tokens = data.get("eval_count") or 0
        slow = False
        if tokens >= SLOW_MIN_TOKENS and eval_s:
            slow = tokens / eval_s < SLOW_TOK_S
            self._note_speed(slow)
        prompt_s = (data.get("prompt_eval_duration") or 0) / ns
        return Generation(
            text=msg.get("content", ""),
            tokens_in=data.get("prompt_eval_count"),
            tokens_out=data.get("eval_count"),
            latency_s=latency,
            model_time_s=eval_s + prompt_s,
            cost_usd=0.0,
            energy_wh=gpu.energy_wh,
            vram_peak_mb=gpu.vram_peak_mb,
            meta={
                "thinking_chars": len(msg.get("thinking") or ""),
                "tok_per_s": (data.get("eval_count") or 0) / eval_s if eval_s else None,
                "ttft_s": prompt_s + (data.get("load_duration") or 0) / ns,
                "load_s": (data.get("load_duration") or 0) / ns,
                "vram_baseline_mb": gpu.vram_baseline_mb,
                "done_reason": data.get("done_reason"),
                "tool_calls": msg.get("tool_calls") or [],
                "slow": slow,
                **self.gpu_context,
            },
        )

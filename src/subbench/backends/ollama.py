"""Local models served by Ollama on localhost. Nothing leaves the machine."""

from __future__ import annotations

import time
from typing import Any

import httpx

from subbench.backends.base import Generation
from subbench.metrics.gpu import GpuSampler


class OllamaBackend:
    def __init__(
        self,
        model: str,
        *,
        host: str = "http://localhost:11434",
        think: bool | None = None,
        num_ctx: int = 8192,
        seed: int = 42,
        temperature: float = 0.0,
        timeout_s: float = 900,
    ) -> None:
        self.model_id = model
        self.host = host.rstrip("/")
        self.think = think
        self.num_ctx = num_ctx
        self.seed = seed
        self.temperature = temperature
        self.timeout_s = timeout_s

    _warm_ctx: int | None = None

    def warmup(self, num_ctx: int | None = None) -> None:
        """Load the model with the given context size so load time is not measured. Ollama reloads the model
        when num_ctx changes, so we re-warm only on a change."""
        ctx = num_ctx or self.num_ctx
        if self._warm_ctx == ctx:
            return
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
            "temperature": self.temperature,
        }

    def generate(
        self,
        messages: list[dict[str, str]],
        system: str,
        *,
        json_schema: dict | None = None,
        max_tokens: int = 4096,
        num_ctx: int | None = None,
    ) -> Generation:
        body: dict[str, Any] = {
            "model": self.model_id,
            "messages": [{"role": "system", "content": system}, *messages],
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "seed": self.seed,
                "num_ctx": num_ctx or self.num_ctx,
                "num_predict": max_tokens,
            },
        }
        if self.think is not None:
            body["think"] = self.think
        if json_schema is not None:
            body["format"] = json_schema

        t0 = time.perf_counter()
        with GpuSampler() as gpu:
            try:
                r = httpx.post(f"{self.host}/api/chat", json=body, timeout=self.timeout_s)
                r.raise_for_status()
                data = r.json()
            except (httpx.HTTPError, ValueError) as e:
                return Generation(text="", latency_s=time.perf_counter() - t0, error=f"ollama: {e}")
        latency = time.perf_counter() - t0

        msg = data.get("message", {})
        ns = 1e9
        eval_s = (data.get("eval_duration") or 0) / ns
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
            },
        )

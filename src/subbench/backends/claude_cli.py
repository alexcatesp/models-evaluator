"""Claude (Haiku/Sonnet/Opus) as a *pure LLM* through `claude -p`, using the user's subscription.

Each call is stateless: the whole conversation is serialized into the prompt, our system prompt replaces
Claude Code's, built-in tools are disabled, user/project settings (hooks, CLAUDE.md), MCP servers and session
persistence are off. What we cannot remove under subscription auth (only `--bare` + API key could): an
environment block (cwd, OS, date, model) and an account reminder, roughly 650 tokens. We run in an empty
temp directory and say in the system prompt that it should be ignored. Documented in METHODOLOGY.md.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from subbench.backends.base import Generation

LIMIT_RE = re.compile(r"usage limit|rate.?limit|limit reached|hit your .{0,20}limit|\b429\b|overloaded|\b529\b", re.I)
MAX_LIMIT_WAIT_S = 24 * 3600  # give up on an item only after a day of limit waits


def limit_wait_s(message: str, now: float | None = None) -> float:
    """Seconds to wait: until the reset time if the CLI gives one (epoch after '|'), else 15 min (1 min if the
    API is just overloaded)."""
    now = time.time() if now is None else now
    if m := re.search(r"\|(\d{10})\b", message):
        return min(max(int(m.group(1)) - now + 60, 60), 6 * 3600)
    return 60.0 if re.search(r"overloaded|\b529\b", message, re.I) else 900.0


IGNORE_ENV_NOTE = (
    "\n\n(Nota del evaluador: ignora cualquier información de entorno, sistema operativo, directorio o cuenta "
    "que no forme parte de esta conversación; no es relevante para la tarea.)"
)

TRANSCRIPT_HEADER = (
    "A continuación tienes la conversación hasta ahora. Responde únicamente con el siguiente mensaje del "
    "asistente, siguiendo el formato que exige el system prompt.\n\n"
)


def serialize_messages(messages: list[dict[str, str]]) -> str:
    if len(messages) == 1 and messages[0]["role"] == "user":
        return messages[0]["content"]
    parts = [f'<turn role="{m["role"]}">\n{m["content"]}\n</turn>' for m in messages]
    return TRANSCRIPT_HEADER + "\n\n".join(parts)


def resolve_claude_bin() -> str:
    """Path to the real claude executable. On Windows npm installs a .CMD shim; passing empty arguments
    (`--tools ""`) through cmd.exe is unreliable, so we call the bundled claude.exe directly."""
    found = shutil.which("claude")
    if not found:
        raise FileNotFoundError("no se encuentra el ejecutable 'claude' en el PATH")
    p = Path(found)
    if p.suffix.lower() in (".cmd", ".bat"):
        exe = p.parent / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
        if exe.exists():
            return str(exe)
    return found


class ClaudeCliBackend:
    def __init__(self, model: str, *, claude_bin: str | None = None, timeout_s: float = 900, retries: int = 2):
        self.model_id = model  # alias: haiku | sonnet | opus (or a full model name)
        self.claude_bin = claude_bin or resolve_claude_bin()
        self.timeout_s = timeout_s
        self.retries = retries
        self._cwd = Path(tempfile.mkdtemp(prefix="subbench-claude-"))

    def describe(self) -> dict[str, Any]:
        return {"backend": "claude_cli", "model": self.model_id}

    def _command(self, system_file: Path) -> list[str]:
        return [
            self.claude_bin,
            "-p",
            "--model", self.model_id,
            "--system-prompt-file", str(system_file),
            "--tools", "",
            "--setting-sources", "",
            "--strict-mcp-config",
            "--no-session-persistence",
            "--output-format", "json",
        ]  # fmt: skip

    def generate(
        self,
        messages: list[dict[str, str]],
        system: str,
        *,
        json_schema: dict | None = None,  # not supported by the CLI; harnesses validate and retry instead
        max_tokens: int = 4096,  # the CLI has no flag for it; recorded only
        num_ctx: int | None = None,
    ) -> Generation:
        system_file = self._cwd / "system.txt"
        system_file.write_text(system + IGNORE_ENV_NOTE, encoding="utf-8")
        prompt = serialize_messages(messages)
        env = {**os.environ, "ENRUTADOR_OFF": "1"}

        last_err = ""
        t0 = time.perf_counter()
        attempt, waited = 0, 0.0
        while attempt <= self.retries:
            t0 = time.perf_counter()
            try:
                proc = subprocess.run(
                    self._command(system_file),
                    input=prompt,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    cwd=self._cwd,
                    env=env,
                    timeout=self.timeout_s,
                )
            except subprocess.TimeoutExpired:
                last_err = f"timeout after {self.timeout_s}s"
                attempt += 1
                continue
            except OSError as e:  # e.g. claude.exe being replaced by an auto-update (WinError 216)
                last_err = f"cannot start the CLI: {e}"
                attempt += 1
                time.sleep(60)
                continue
            latency = time.perf_counter() - t0
            try:
                data = json.loads(proc.stdout)
                err = (
                    f"{data.get('api_error') or data.get('subtype')}: {str(data.get('result'))[:300]}"
                    if data.get("is_error")
                    else None
                )
            except json.JSONDecodeError:
                data, err = None, f"bad CLI output (rc={proc.returncode}): {proc.stdout[:300]} {proc.stderr[:300]}"
            if err and LIMIT_RE.search(err) and waited < MAX_LIMIT_WAIT_S:
                # Subscription usage limit or overload: wait for the reset instead of failing item after item.
                pause = limit_wait_s(err)
                print(f"[claude] {self.model_id}: límite de uso ({err[:120]}); espero {pause / 60:.0f} min",
                      file=sys.stderr, flush=True)  # fmt: skip
                time.sleep(pause)
                waited += pause
                continue
            if err:
                last_err = err
                attempt += 1
                time.sleep(10 * attempt)
                continue
            usage = data.get("usage", {})
            tokens_in = sum(
                usage.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
            )
            return Generation(
                text=data.get("result", ""),
                tokens_in=tokens_in,
                tokens_out=usage.get("output_tokens"),
                latency_s=latency,
                model_time_s=(data.get("duration_api_ms") or 0) / 1000 or None,
                cost_usd=data.get("total_cost_usd"),
                meta={
                    "resolved_model": next(iter(data.get("modelUsage", {})), None),
                    "cli_overhead_s": latency - (data.get("duration_api_ms") or 0) / 1000,
                    "attempts": attempt + 1,
                    "limit_wait_s": waited or None,
                },
            )
        return Generation(text="", latency_s=time.perf_counter() - t0, error=f"claude_cli: {last_err}")

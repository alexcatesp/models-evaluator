"""Common interface for model backends: messages in, text out, plus measurements."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Protocol


@dataclass
class Generation:
    text: str
    tokens_in: int | None = None
    tokens_out: int | None = None
    latency_s: float = 0.0
    # Time measured by the provider itself (Ollama eval time, Anthropic API time). Comparable across backends,
    # unlike latency_s, which for claude_cli includes CLI start-up overhead.
    model_time_s: float | None = None
    cost_usd: float | None = None
    energy_wh: float | None = None
    vram_peak_mb: float | None = None
    error: str | None = None
    meta: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class Backend(Protocol):
    """A pure LLM: no tools, no memory. Harnesses own the loop."""

    model_id: str

    def generate(
        self,
        messages: list[dict[str, str]],
        system: str,
        *,
        json_schema: dict | None = None,
        max_tokens: int = 4096,
        num_ctx: int | None = None,
    ) -> Generation: ...

    def describe(self) -> dict[str, Any]:
        """Stable description used in cache keys (backend + model + decoding params)."""
        ...

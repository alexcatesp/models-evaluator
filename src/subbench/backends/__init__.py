"""Model catalog (models.yaml) -> backend instances."""

from __future__ import annotations

from typing import Any

import yaml

from subbench import MODELS_FILE
from subbench.backends.agy_cli import AgyCliBackend
from subbench.backends.base import Backend, Generation
from subbench.backends.claude_cli import ClaudeCliBackend
from subbench.backends.ollama import OllamaBackend

__all__ = ["Backend", "Generation", "load_catalog", "make_backend"]


def load_catalog() -> dict[str, dict[str, Any]]:
    data = yaml.safe_load(MODELS_FILE.read_text(encoding="utf-8"))
    return {m["id"]: m for m in data["models"]}


def make_backend(entry: dict[str, Any]) -> Backend:
    kind = entry["backend"]
    if kind == "ollama":
        return OllamaBackend(
            entry["model"],
            think=entry.get("think"),
            num_ctx=entry.get("num_ctx", 8192),
            options=entry.get("options"),
        )
    if kind == "claude_cli":
        return ClaudeCliBackend(entry["model"])
    if kind == "agy_cli":
        return AgyCliBackend(entry["model"])
    raise ValueError(f"unknown backend {kind!r} for model {entry['id']}")

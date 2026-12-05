"""Aggregates raw.jsonl records into per-model (× harness) summaries."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


def load_records(run_dir: Path) -> list[dict[str, Any]]:
    path = run_dir / "raw.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _avg(vals: list[float | None]) -> float | None:
    v = [x for x in vals if x is not None]
    return mean(v) if v else None


def summarize(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in records:
        groups[(r["model_id"], r["harness"])].append(r)
    rows = []
    for (model, harness), rs in sorted(groups.items()):
        by_cat: dict[str, list[float]] = defaultdict(list)
        for r in rs:
            by_cat[r["category"]].append(r["score"])
        rows.append(
            {
                "model_id": model,
                "harness": harness,
                "tier": rs[0].get("tier"),
                "n": len(rs),
                "score": mean(r["score"] for r in rs),
                "pass_rate": mean(1.0 if r["passed"] else 0.0 for r in rs),
                "format_ok": mean(0.0 if r["status"] == "format_error" else 1.0 for r in rs),
                "by_category": {c: mean(v) for c, v in sorted(by_cat.items())},
                "latency_s": _avg([r["totals"]["latency_s"] for r in rs]),
                "model_time_s": _avg([r["totals"]["model_time_s"] for r in rs]),
                "cost_usd": _avg([r["totals"]["cost_usd"] for r in rs]),
                "energy_wh": _avg([r["totals"]["energy_wh"] for r in rs]),
                "tokens_out": _avg([r["totals"]["tokens_out"] for r in rs]),
                "turns": _avg([r["stats"].get("turns") for r in rs]),
            }
        )
    return rows

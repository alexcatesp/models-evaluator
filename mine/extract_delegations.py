"""Extract every subagent delegation (Agent tool calls) from local Claude Code transcripts.

PRIVATE: output goes to mine/out/ (git-ignored). It contains real prompts and must never be published;
the public benchmark only contains synthetic tasks that replicate the *shape* of these delegations.

Usage: uv run python mine/extract_delegations.py [--projects-dir ~/.claude/projects]
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

OUT_DIR = Path(__file__).parent / "out"


def _text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def scan(projects_dir: Path) -> list[dict]:
    calls: dict[str, dict] = {}
    results: dict[str, dict] = {}
    for f in projects_dir.rglob("*.jsonl"):
        rel = f.relative_to(projects_dir)
        nested = "subagents" in rel.parts
        with f.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"Agent"' not in line and "tool_result" not in line:
                    continue
                try:
                    d = json.loads(line)
                except json.JSONDecodeError:
                    continue
                content = (d.get("message") or {}).get("content")
                if not isinstance(content, list):
                    continue
                for b in content:
                    if not isinstance(b, dict):
                        continue
                    if b.get("type") == "tool_use" and b.get("name") == "Agent" and b.get("id") not in calls:
                        inp = b.get("input", {})
                        calls[b["id"]] = {
                            "id": b["id"],
                            "project": rel.parts[0],
                            "session": d.get("sessionId"),
                            "nested": nested,
                            "timestamp": d.get("timestamp"),
                            "description": inp.get("description"),
                            "subagent_type": inp.get("subagent_type") or "general-purpose",
                            "model": inp.get("model"),
                            "effort": inp.get("effort"),
                            "background": bool(inp.get("run_in_background")),
                            "prompt": inp.get("prompt", ""),
                        }
                    elif b.get("type") == "tool_result" and b.get("tool_use_id"):
                        text = _text_of(b.get("content"))
                        prev = results.get(b["tool_use_id"])
                        if prev is None or len(text) > prev["chars"]:
                            results[b["tool_use_id"]] = {
                                "chars": len(text),
                                "is_error": bool(b.get("is_error")),
                                "excerpt": text[:1500],
                            }
    out = []
    for cid, c in calls.items():
        r = results.get(cid, {})
        c |= {
            "prompt_chars": len(c["prompt"]),
            "result_chars": r.get("chars"),
            "result_is_error": r.get("is_error"),
            "result_excerpt": r.get("excerpt"),
        }
        out.append(c)
    return sorted(out, key=lambda c: c["timestamp"] or "")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--projects-dir", type=Path, default=Path.home() / ".claude" / "projects")
    args = ap.parse_args()
    rows = scan(args.projects_dir)
    OUT_DIR.mkdir(exist_ok=True)
    with (OUT_DIR / "delegations.jsonl").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(rows)} delegaciones -> {OUT_DIR / 'delegations.jsonl'}")
    print("por tipo de subagente:", Counter(r["subagent_type"] for r in rows).most_common())
    print("por proyecto:", Counter(r["project"] for r in rows).most_common(12))
    print("anidadas:", sum(r["nested"] for r in rows))


if __name__ == "__main__":
    main()

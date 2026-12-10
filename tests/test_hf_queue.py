import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("hf_queue", Path(__file__).parents[1] / "tools" / "hf_queue.py")
hfq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hfq)


def test_pass_rates_compare_on_shared_items(tmp_path, monkeypatch):
    monkeypatch.setattr(hfq, "MIN_SHARED", 2)
    rows = [(hfq.REFERENCE, "a", True), (hfq.REFERENCE, "b", False), (hfq.REFERENCE, "c", False),
            ("new", "a", True), ("new", "b", True), ("short", "a", True)]  # fmt: skip
    raw = tmp_path / "raw.jsonl"
    raw.write_text("".join(
        json.dumps({"model_id": m, "task_id": t, "lang": "es", "harness": "single", "passed": p}) + "\n"
        for m, t, p in rows
    ), encoding="utf-8")  # fmt: skip
    assert hfq.pass_rates(["new", "short"], raw) == {"new": (1.0, 0.5)}


def test_archive_copies_and_verifies(tmp_path):
    store, dest = tmp_path / "store", tmp_path / "dest"
    data = b"weights"
    digest = hashlib.sha256(data).hexdigest()
    (store / "blobs").mkdir(parents=True)
    (store / "blobs" / f"sha256-{digest}").write_bytes(data)
    mf = store / "manifests" / "registry.ollama.ai" / "library" / "tiny" / "q8"
    mf.parent.mkdir(parents=True)
    mf.write_text(json.dumps({"layers": [{"digest": f"sha256:{digest}"}]}), encoding="utf-8")
    assert hfq.archive(["tiny:q8"], dest, store) == 1
    assert (dest / "blobs" / f"sha256-{digest}").read_bytes() == data
    assert (dest / mf.relative_to(store)).is_file()
    (store / "blobs" / f"sha256-{digest}").write_bytes(b"corrupt")
    with pytest.raises(RuntimeError):
        hfq.archive(["tiny:q8"], dest, store)
    with pytest.raises(RuntimeError):
        hfq.archive(["missing:q8"], dest, store)


def test_leftovers_only_lists_catalogue_models():
    ps = "\n".join(["NAME  ID  SIZE", "subbench/a:q8  1  5 GB", "somebody-else:7b  2  4 GB"])
    assert hfq.leftovers(ps, {"subbench/a:q8"}) == ["subbench/a:q8"]
    assert hfq.leftovers("NAME  ID  SIZE", {"subbench/a:q8"}) == []

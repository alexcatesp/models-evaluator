import json
import os
import threading
import time

from test_core import ScriptedBackend

from subbench import runner
from subbench.backends import ollama
from subbench.backends.claude_cli import LIMIT_RE, limit_wait_s
from subbench.sandbox import docker
from subbench.tasks import load_tasks


def answer(t):
    return t.reference if isinstance(t.reference, str) else json.dumps(t.reference)


def test_limit_detection_and_wait():
    assert LIMIT_RE.search("rate_limit: Claude AI usage limit reached|1765300000")
    assert LIMIT_RE.search("api_error: overloaded_error")
    assert not LIMIT_RE.search("took 4290 ms")
    assert limit_wait_s("usage limit reached|1765300000", now=1765296400) == 3660
    assert limit_wait_s("overloaded", now=0) == 60
    assert limit_wait_s("you hit your limit", now=0) == 900


def test_sandbox_slot_is_exclusive_and_recovers_stale(tmp_path, monkeypatch):
    monkeypatch.setattr(docker, "LOCK_DIR", tmp_path)
    monkeypatch.setenv("SUBBENCH_SANDBOX_SLOTS", "1")
    inside, overlap = [], []

    def worker():
        with docker._slot(60):
            if inside:
                overlap.append(True)
            inside.append(1)
            time.sleep(0.2)
            inside.pop()

    ts = [threading.Thread(target=worker) for _ in range(3)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert not overlap
    stale = tmp_path / "slot0.lock"
    stale.write_text("999")
    old = time.time() - 3600
    os.utime(stale, (old, old))
    with docker._slot(60):  # a lock left by a dead process does not block forever
        pass


class PausingBackend(ScriptedBackend):
    """Raises GpuPaused on its first call, as the Ollama backend does when the pause file appears."""

    def __init__(self, answers):
        super().__init__(answers)
        self.unloaded = 0
        self.paused_once = False

    def warmup(self, num_ctx=None):
        pass

    def unload(self):
        self.unloaded += 1

    def generate(self, messages, system, **kw):
        if not self.paused_once:
            self.paused_once = True
            raise ollama.GpuPaused
        return super().generate(messages, system, **kw)


def test_gpu_pause_drops_item_unloads_and_retries(tmp_path, monkeypatch):
    pause = tmp_path / "pause"
    monkeypatch.setenv("SUBBENCH_GPU_PAUSE_FILE", str(pause))
    t = load_tasks(ids=["cls-001"])[0]
    be = PausingBackend([answer(t)])
    rec = runner._run_with_gpu_pauses({"id": "fake"}, be, t, "es", "single", 0)
    assert be.unloaded == 1 and rec["passed"]
    pause.write_text("x")
    assert ollama.gpu_paused()


def test_resumed_run_does_not_duplicate_records(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(runner, "CACHE_DIR", tmp_path / "cache")
    t = load_tasks(ids=["cls-001"])[0]
    entry = {"id": "fake", "backend": "fake"}
    monkeypatch.setattr(runner, "make_backend", lambda e: ScriptedBackend([answer(t)] * 4))
    for _ in range(2):
        run_dir = runner.run([entry], [t], langs=["es"], reps=2, run_id="r")
    lines = (run_dir / "raw.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2


def test_own_loaded_model_is_not_taken_for_another_workload(monkeypatch):
    """Before the GPU snapshot, the model's own earlier copy is unloaded too."""
    from subbench.backends import ollama

    loaded = ["m:q4", "other:q4"]

    class Resp:
        def json(self):
            return {"models": [{"name": n} for n in loaded]}

    def post(url, json, timeout):
        if json.get("keep_alive") == 0:
            loaded.remove(json["model"])
        return Resp()

    monkeypatch.delenv("SUBBENCH_GPU_PAUSE_FILE", raising=False)
    monkeypatch.setattr(ollama, "UNLOAD_SETTLE_S", 0)
    monkeypatch.setattr(ollama.httpx, "get", lambda url, timeout: Resp())
    monkeypatch.setattr(ollama.httpx, "post", post)
    monkeypatch.setattr(ollama, "gpu_snapshot", lambda: {"vram_mb": 1500.0 + 14000 * len(loaded), "util_pct": 0.0})
    b = ollama.OllamaBackend("m:q4")
    b.warmup()
    assert b.gpu_context == {"others_vram_mb": 1500.0, "others_util_pct": 0.0}


def test_crawling_model_is_reloaded_a_few_times_at_most(monkeypatch):
    from subbench.backends import ollama

    speed = [0.7]  # tok/s

    class Resp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"message": {"content": "x"}, "eval_count": 100, "eval_duration": 100 / speed[0] * 1e9}

    monkeypatch.delenv("SUBBENCH_GPU_PAUSE_FILE", raising=False)
    monkeypatch.setattr(ollama.httpx, "post", lambda *a, **k: Resp())
    b = ollama.OllamaBackend("m:q4")
    reloads = []
    monkeypatch.setattr(b, "warmup", lambda ctx=None: reloads.append(ctx))
    first = b.generate([], "s")
    assert first.meta["slow"] and not reloads
    speed[0] = 40
    assert not b.generate([], "s").meta["slow"] and len(reloads) == 1
    b.generate([], "s")
    assert len(reloads) == 1
    speed[0] = 0.7
    for _ in range(10):
        b.generate([], "s")
    assert len(reloads) == 1 + ollama.MAX_RELOADS

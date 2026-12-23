import json
import shutil

import httpx
import pytest
from test_core import ScriptedBackend, task

from subbench.backends.base import Generation
from subbench.harnesses import HARNESS_VERSION, HARNESSES, applies, map_reduce, plan_execute, verify_retry
from subbench.sandbox import docker
from subbench.scorers import score
from subbench.tools import Workspace

needs_docker = pytest.mark.skipif(
    shutil.which("docker") is None or not docker.image_exists(), reason="sandbox image not built"
)


def test_every_harness_is_versioned():
    assert set(HARNESSES) == set(HARNESS_VERSION)


# --- plan_execute -----------------------------------------------------------------------------------------


def test_plan_execute_atomic_sees_plan():
    t = task("panel-001")
    be = ScriptedBackend([json.dumps({"pasos": ["leer", "criticar"]}), json.dumps(t.reference)])
    res = plan_execute.run(t, be, "es", None)
    assert res.status == "ok" and res.stats["plan_ok"] and res.stats["plan_steps"] == 2
    assert "1. leer" in be.seen[1][1][0]["content"]
    assert len(res.generations) == 2 and score(t, res.output, None).passed


def test_plan_execute_agentic_verifies_once():
    t = task("fix-002")
    ws = Workspace.for_task(t)
    try:
        be = ScriptedBackend(["sin plan", "tampoco", '{"final": "hecho"}', '{"final": "hecho, revisado"}'])
        res = plan_execute.run(t, be, "es", ws)
    finally:
        ws.cleanup()
    assert res.status == "ok" and res.output == "hecho, revisado"
    assert res.stats["plan_ok"] is False and res.stats["verified"] is True
    assert "repasa el plan" in be.seen[3][1][-1]["content"]


# --- verify_retry -----------------------------------------------------------------------------------------


@needs_docker
def test_verify_retry_feeds_back_failing_tests():
    t = task("fix-002")
    good = (t.fixture_dir / "reference" / "listados" / "paginacion.py").read_text(encoding="utf-8")
    ws = Workspace.for_task(t)
    try:
        assert verify_retry.has_visible_tests(ws)
        be = ScriptedBackend([
            json.dumps({"tool": "write_file", "args": {"path": "listados/paginacion.py", "content": "def x(:\n"}}),
            '{"final": "listo"}',
            json.dumps({"tool": "write_file", "args": {"path": "listados/paginacion.py", "content": good}}),
            '{"final": "corregido"}',
        ])  # fmt: skip
        res = verify_retry.run(t, be, "es", ws)
        assert res.status == "ok" and res.output == "corregido"
        assert res.stats["verifications"] == 2 and res.stats["verification_failures"] == 1
        assert "fallan" in be.seen[2][1][-1]["content"]
        assert score(t, res.output, ws).passed
    finally:
        ws.cleanup()


def test_verify_retry_atomic_has_two_format_retries():
    t = task("panel-001")
    res = verify_retry.run(t, ScriptedBackend(["a", "b", json.dumps(t.reference)]), "es", None)
    assert res.status == "ok" and res.stats["retries"] == 2


# --- map_reduce -------------------------------------------------------------------------------------------


def test_chunks_respect_size_and_keep_text():
    text = "\n\n".join(f"párrafo {i} " + "x" * 900 for i in range(20))
    parts = map_reduce.chunks(text, size=3000)
    assert len(parts) > 1 and all(len(p) <= 3000 for p in parts)
    assert "".join(parts).replace("\n", "") == text.replace("\n", "")


class MapBackend(ScriptedBackend):
    def generate(self, messages, system, **kw):
        if system == map_reduce.MAP_SYSTEM:
            self.seen.append((system, messages))
            return Generation(text="- nota del fragmento", tokens_in=1, tokens_out=1)
        return super().generate(messages, system, **kw)


def test_map_reduce_answers_from_notes():
    t = task("lec-002")
    be = MapBackend([json.dumps(t.reference) if t.output == "json" else str(t.reference)])
    res = map_reduce.run(t, be, "es", None)
    maps = [s for s in be.seen if s[0] == map_reduce.MAP_SYSTEM]
    assert res.status == "ok" and res.stats["mapped"] and res.stats["chunks"] == len(maps) >= 1
    reduce_prompt = be.seen[-1][1][0]["content"]
    assert "<notas" in reduce_prompt and "<documento" not in reduce_prompt


def test_map_reduce_without_attachments_falls_back():
    t = task("cls-001")
    assert not t.attachments
    res = map_reduce.run(t, ScriptedBackend([json.dumps(t.reference)]), "es", None)
    assert res.stats["mapped"] is False


# --- tool_loop_native -------------------------------------------------------------------------------------


class NativeBackend:
    model_id = "fake-native"
    supports_native_tools = True

    def __init__(self, turns):
        self.turns = list(turns)
        self.seen = []

    def describe(self):
        return {"backend": "fake-native"}

    def generate(self, messages, system, **kw):
        self.seen.append(([dict(m) for m in messages], kw.get("tools")))
        text, calls = self.turns.pop(0)
        return Generation(text=text, tokens_in=1, tokens_out=1, meta={"tool_calls": calls})


def test_tool_loop_native_runs_tools_and_finishes():
    t = task("fix-002")
    ws = Workspace.for_task(t)
    try:
        be = NativeBackend([
            ("", [{"function": {"name": "list_dir", "arguments": {}}}]),
            ("", [{"function": {"name": "read_file", "arguments": '{"path": "listados/paginacion.py"}'}}]),
            ("He revisado el código.", []),
        ])  # fmt: skip
        res = HARNESSES["tool_loop_native"](t, be, "es", ws)
    finally:
        ws.cleanup()
    assert res.status == "ok" and res.output == "He revisado el código."
    assert res.stats["tool_calls"] == 2 and res.stats["tool_errors"] == 0
    assert be.seen[0][1] and be.seen[0][1][0]["type"] == "function"
    tool_msgs = [m for m in be.seen[2][0] if m["role"] == "tool"]
    assert len(tool_msgs) == 2 and "import math" in tool_msgs[1]["content"]


def test_tool_loop_native_only_where_it_applies():
    agentic, atomic = task("fix-002"), task("panel-001")
    assert applies("tool_loop_native", agentic, NativeBackend([]))
    assert not applies("tool_loop_native", agentic, ScriptedBackend([]))  # e.g. the Claude CLI
    assert not applies("tool_loop_native", atomic, NativeBackend([]))
    res = HARNESSES["tool_loop_native"](agentic, ScriptedBackend([]), "es", None)
    assert res.status == "unsupported"


class BadCallBackend(NativeBackend):
    """`None` in the script is a tool call that Ollama could not parse."""

    def generate(self, messages, system, **kw):
        if self.turns[0] is None:
            self.turns.pop(0)
            self.seen.append(([dict(m) for m in messages], kw.get("tools")))
            return Generation(text="", meta={"tool_call_error": "error parsing tool call: raw='{'"})
        return super().generate(messages, system, **kw)


def test_tool_loop_native_lets_the_model_fix_an_unreadable_call():
    t = task("fix-002")
    ws = Workspace.for_task(t)
    listing = ("", [{"function": {"name": "list_dir", "arguments": {}}}])
    try:
        be = BadCallBackend([None, None, listing, None, ("Hecho.", [])])
        res = HARNESSES["tool_loop_native"](t, be, "es", ws)
        three = HARNESSES["tool_loop_native"](t, BadCallBackend([None, None, None]), "es", ws)
    finally:
        ws.cleanup()
    assert res.status == "ok" and res.output == "Hecho."
    assert res.stats["format_errors"] == 3 and res.stats["tool_calls"] == 1
    assert "JSON" in be.seen[1][0][-1]["content"]
    assert three.status == "format_error"


@pytest.mark.parametrize(
    ("body", "tools", "is_model_error"),
    [
        ({"error": "error parsing tool call: raw='{', err=unexpected end of JSON input"}, [{}], True),
        ({"error": "error parsing tool call: raw='{'"}, None, False),
        ({"error": "model runner has unexpectedly stopped"}, [{}], False),
    ],
)
def test_ollama_tells_bad_tool_calls_from_its_own_failures(monkeypatch, body, tools, is_model_error):
    from subbench.backends import ollama

    def post(url, **kw):
        return httpx.Response(500, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(ollama.httpx, "post", post)
    monkeypatch.setattr(ollama, "gpu_paused", lambda: False)
    be = ollama.OllamaBackend("m")
    gen = be.generate([{"role": "user", "content": "x"}], "s", tools=tools)
    assert bool(gen.meta.get("tool_call_error")) is is_model_error
    assert bool(gen.error) is not is_model_error
    if gen.error:
        assert body["error"] in gen.error

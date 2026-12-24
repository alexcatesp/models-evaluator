"""agy_cli: native calls that agy rejects become the model's action; anything it really executes aborts."""

import json
import subprocess

import pytest

from subbench.backends import agy_cli
from subbench.backends.agy_cli import AgyCliBackend, parse_stream
from subbench.scorers import extract_json


def tool(index, name, args, error=None):
    info = {"name": name, "parameters": args}
    active = {"step_index": index, "state": "ACTIVE", "step_type": "tool", "tool_info": info}
    closed = {**active, "state": "ERROR" if error else "DONE"}
    if error:
        closed["tool_info"] = {**info, "error": {"type": "TOOL_ERROR", "message": error}}
    return [active, closed]


def stream(*steps, response="{}"):
    lines = [json.dumps({"event": "init"})]
    lines += [json.dumps({"event": "step_update", "step_update": s}) for s in steps]
    lines.append(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": response}}))
    return "\n".join(lines)


UNKNOWN = 'unknown tool: "run_cmd" — check spelling'


def test_rejected_native_call_is_not_a_bad_step():
    out = parse_stream(stream(*tool(2, "run_cmd", {"command": "ls"}, UNKNOWN)))
    assert out["bad_steps"] == []
    assert out["native_calls"] == [{"tool": "run_cmd", "args": {"command": "ls"}}]


@pytest.mark.parametrize(
    "steps",
    [
        tool(2, "run_command", {"command": "ls"}),  # executed
        tool(2, "run_command", {"command": "ls"}, "exit status 1"),  # executed and failed
        tool(2, "run_command", {"command": "ls"})[:1],  # announced and never closed
        tool(2, "manage_task", {"Action": "kill"}),
        [{"step_index": 2, "state": "DONE", "step_type": "browser"}],
        tool(2, "run_cmd", {}, UNKNOWN) + tool(3, "view_file", {}),  # one rejected, one executed
    ],
)
def test_anything_executed_is_a_bad_step(steps):
    assert parse_stream(stream(*steps))["bad_steps"]


def test_listing_background_tasks_is_ignored():
    out = parse_stream(stream(*tool(2, "manage_task", {"Action": "list"}), response='{"final": "x"}'))
    assert out["bad_steps"] == [] and out["native_calls"] == []


@pytest.fixture
def backend(monkeypatch):
    monkeypatch.setattr(agy_cli, "resolve_agy_bin", lambda: "agy")
    b = AgyCliBackend("m")
    monkeypatch.setattr(b, "_wait_for_quota", lambda: 0.0)
    return b


def reply(monkeypatch, stdout):
    monkeypatch.setattr(agy_cli.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout, ""))


def test_generate_returns_the_first_native_call_in_the_text_protocol(backend, monkeypatch):
    steps = tool(2, "write_file", {"path": "ñ.py", "content": 'a = "1"\n'}, 'unknown tool: "write_file"')
    reply(monkeypatch, stream(*steps, *tool(3, "run_cmd", {"command": "ls"}, UNKNOWN), response="sorry"))
    gen = backend.generate([{"role": "user", "content": "x"}], "s")
    assert gen.error is None and gen.meta["native_calls"] == 2
    assert extract_json(gen.text) == {"tool": "write_file", "args": {"path": "ñ.py", "content": 'a = "1"\n'}}


def test_generate_keeps_plain_text_and_aborts_on_execution(backend, monkeypatch):
    reply(monkeypatch, stream(response='{"final": "ok"}'))
    assert backend.generate([{"role": "user", "content": "x"}], "s").text == '{"final": "ok"}'
    reply(monkeypatch, stream(*tool(2, "run_command", {"command": "ls"})))
    assert "tool steps" in backend.generate([{"role": "user", "content": "x"}], "s").error

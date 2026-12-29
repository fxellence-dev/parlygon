"""Lending models: who gets in, what gets through, and whose turn it is."""

import fcntl
import json
import threading
import time

import httpx
import pytest
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage

from agentteam import gate, graph, settings, shared

MODEL = graph.MODELS["planner"]


@pytest.fixture
def lent(tmp_path, monkeypatch):
    """The gate, and what reached Ollama."""
    got = []
    fake = FastAPI()

    @fake.get("/api/tags")
    def tags():
        return {"models": [{"name": MODEL}, {"name": "private:1b"}]}

    @fake.post("/api/chat")
    async def chat(request: Request):
        got.append(await request.json())
        lines = [{"model": MODEL, "message": {"role": "assistant", "content": w}, "done": False} for w in ("Hel", "lo")]
        lines.append({"model": MODEL, "message": {"role": "assistant", "content": ""}, "done": True, "eval_count": 2, "prompt_eval_count": 1})
        return StreamingResponse(iter(json.dumps(x) + "\n" for x in lines))

    monkeypatch.setattr(gate, "upstream", httpx.AsyncClient(transport=httpx.ASGITransport(fake), base_url="http://ollama"))
    monkeypatch.setattr(gate, "line", gate.Line())
    monkeypatch.setattr(settings, "RUNS", tmp_path / "owner")
    return got


@pytest.fixture
def ask(lent):
    client = TestClient(gate.app)

    def send(key, path="/api/chat", **body):
        headers = {"Authorization": f"Bearer {key}"}
        if path == "/models":
            return client.get(path, headers=headers)
        return client.post(path, headers=headers, json={"model": MODEL, "messages": [{"role": "user", "content": "hi"}], **body})

    return send


def test_only_people_with_a_key_get_in(ask, lent):
    key = gate.add_key("Sam")
    assert key not in gate.keys_file().read_text() and gate.keys_file().stat().st_mode & 0o777 == 0o600
    assert ask(key, "/models").json() == [MODEL]
    with pytest.raises(ValueError):
        gate.add_key("Sam")
    for wrong in ("", "x", key[:-1], gate.hashed(key)):
        assert {ask(wrong, path).status_code for path in ("/models", "/turn", "/api/chat")} == {401}
    assert gate.remove_key("Sam") and ask(key, "/turn").status_code == 401
    assert lent == []


def test_only_plain_questions_to_approved_models_get_through(ask, lent):
    key = gate.add_key("Sam")
    assert ask(key).status_code == 409  # did not wait for a turn
    assert ask(key, "/turn").json() == {"place": 0}
    assert ask(key, model="private:1b").status_code == 404
    assert ask(key, messages="x" * gate.MAX_BODY).status_code == 413
    for wrong in ({"messages": 5}, {"options": [1]}, {"options": {"num_predict": "many"}}, {"model": ["a"]}):
        assert ask(key, **wrong).status_code in (400, 404), wrong
    for path in ("/api/pull", "/api/delete", "/api/generate", "/api/create", "/api/../api/delete", "/docs"):
        assert ask(key, path).status_code == 404, path
    assert lent == []
    assert ask(key, options={"num_ctx": 10**9, "num_predict": -1}, keep_alive=-1, format="json").status_code == 200
    assert lent[0]["options"] == {"num_ctx": 32768, "temperature": 0, "num_predict": gate.MAX_ANSWER}
    assert set(lent[0]) == {"model", "messages", "tools", "stream", "options"}
    log = settings.FILE.with_name("shared.log").read_text()
    assert "Sam: " in log and "2 tokens" in log and "hi" not in log.split()


def test_one_at_a_time_in_order_and_the_owner_first(lent, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(gate.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(gate, "note", lambda *a: None)
    line = gate.Line()
    assert [line.ask("a"), line.ask("b"), line.ask("c"), line.ask("b")] == [0, 1, 2, 1]
    now[0] += 10
    assert [line.ask("b"), line.ask("c"), line.ask("a")] == [1, 2, 0]  # a's run goes on
    line.busy = True
    assert line.ask("a") == 1  # a second run of the same person waits too
    line.done()
    for _ in range(7):  # a is reading the plan, c gave up
        now[0] += 10
        place = line.ask("b")
    assert place == 0 and line.ask("a") == 1

    run = settings.RUNS / "0123abcd"
    run.mkdir(parents=True)
    with open(run / "lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert line.ask("b") == 1 and line.ask("b") == 1
        (run / "live.json").write_text('{"phase": "queued"}')  # the owner's run itself waits for the gate
        assert line.ask("b") == 0


def test_a_guest_waits_and_then_gets_an_answer(lent, monkeypatch):
    server = uvicorn.Server(uvicorn.Config(gate.app, host="127.0.0.1", port=0, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.01)
    address = f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    monkeypatch.setattr(shared, "POLL", 0.02)
    try:
        monkeypatch.setenv("AGENTTEAM_SHARED", shared.code(address, gate.add_key("Sam")))
        assert shared.models() == [MODEL]
        gate.line.holder, gate.line.used = "Kim", time.monotonic()
        places, words = [], ""
        for chunk in shared.Shared("planner", MODEL).stream([HumanMessage("hi")]):
            if (place := chunk.additional_kwargs.get("place")) is not None:
                places.append(place)
                gate.line.holder = "" if len(places) == 3 else gate.line.holder  # Kim is done
            words += chunk.text
        assert places == [1, 1, 1, 0] and words == "Hello"
        gate.remove_key("Sam")
        with pytest.raises(graph.Stopped, match="not accepted"):
            list(shared.Shared("planner", MODEL).stream([HumanMessage("hi")]))
    finally:
        server.should_exit = True
    monkeypatch.setattr(shared, "PATIENCE", 2)
    monkeypatch.setenv("AGENTTEAM_SHARED", "http://127.0.0.1:9#atk_x")
    with pytest.raises(graph.Stopped, match="cannot be reached"):
        list(shared.Shared("planner", MODEL).stream([HumanMessage("hi")]))


def test_a_code_never_travels_unprotected():
    for wrong in ("http://mac.example#atk_x", "https://mac.example", "atk_x", "", "ftp://127.0.0.1.evil#x"):
        with pytest.raises(ValueError):
            shared.split(wrong)
    assert shared.split("https://mac.example#atk_x") == ("https://mac.example", "atk_x")

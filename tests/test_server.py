import json
import subprocess
import threading
import time

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, AIMessageChunk

from agentteam import graph, sandbox, server, settings, team


@pytest.fixture
def client(demo, tmp_path, monkeypatch):
    demo("python")
    runs = tmp_path / "runs"
    runs.mkdir()
    monkeypatch.setattr(server, "REPOS", tmp_path)
    monkeypatch.setattr(server, "RUNS", runs)
    monkeypatch.setattr(sandbox, "build_image", lambda *a: "img")
    monkeypatch.setattr(sandbox, "run_tests", lambda *a: (True, ""))

    class Model:
        def bind_tools(self, tools):
            return self

        def stream(self, messages):
            yield AIMessage("No objections.")

    monkeypatch.setattr(server, "build", lambda saver, runs: graph.build(saver, runs, lambda role: Model()))
    return TestClient(server.app, base_url=f"http://127.0.0.1:{server.PORT}")


def settle(run_id):
    run_dir = server.RUNS / run_id
    for _ in range(100):
        if not server.is_running(run_dir):
            return server.snapshot(run_dir)
        time.sleep(0.05)
    raise AssertionError("run did not settle")


def test_start_wait_and_reject(client):
    assert client.get("/api/repos").json()["repos"] == [{"name": "python-demo", "stack": "python"}]
    run_id = client.post("/api/runs", json={"repo": "python-demo", "task": "add vat"}).json()["id"]
    state = settle(run_id)
    assert state["status"] == "waiting"
    listed = lambda: tuple(client.get("/api/runs").json()[0][k] for k in ("id", "task", "kind", "state"))
    assert listed() == (run_id, "add vat", "code", "Not finished")
    url = f"/api/runs/{run_id}/continue"
    assert client.post(url, json={"question": "an older question", "approve": True}).status_code == 409
    assert client.post(url, json={"question": state["question"], "approve": False}).status_code == 200
    assert settle(run_id) == {"status": "finished", "result": "rejected at plan", "report": ""}
    assert listed() == (run_id, "add vat", "code", "Rejected")
    assert {"challenger", "human"} <= {e["actor"] for e in server.events(server.RUNS / run_id)}


def test_other_websites_and_folders_are_refused(client):
    body = {"repo": "python-demo", "task": "add vat"}
    assert client.post("/api/runs", json=body, headers={"origin": "https://evil.example"}).status_code == 403
    assert client.get("/api/runs", headers={"host": "evil.example"}).status_code == 403
    assert client.post("/api/runs", json={**body, "repo": "../python-demo"}).status_code == 400
    assert client.get("/api/runs/..%2f..%2fx/events").status_code == 404


def test_a_busy_run_cannot_be_continued(client):
    run_id = client.post("/api/runs", json={"repo": "python-demo", "task": "add vat"}).json()["id"]
    state = settle(run_id)
    lock = server.try_lock(server.RUNS / run_id)
    answer = {"question": state["question"], "approve": True}
    assert client.post(f"/api/runs/{run_id}/continue", json=answer).status_code == 409
    lock.close()


def test_repo_without_commits_is_not_offered(client):
    empty = server.REPOS / "empty"
    empty.mkdir()
    (empty / "pyproject.toml").touch()
    subprocess.run(["git", "init", "-q", empty], check=True)
    assert [r["name"] for r in client.get("/api/repos").json()["repos"]] == ["python-demo"]
    with pytest.raises(ValueError, match="no commits"):
        server.start(empty, "task", server.RUNS)
    assert not list(server.RUNS.iterdir())


def test_stop_and_continue(client, monkeypatch):
    talking, stopped = threading.Event(), threading.Event()

    class Endless:
        def bind_tools(self, tools):
            return self

        def stream(self, messages):
            while not stopped.is_set():
                talking.set()
                yield AIMessageChunk("hm ")
                time.sleep(0.01)
            yield AIMessageChunk("No objections.")

    monkeypatch.setattr(server, "build", lambda saver, runs: graph.build(saver, runs, lambda role: Endless()))
    run_id = client.post("/api/runs", json={"repo": "python-demo", "task": "add vat"}).json()["id"]
    assert talking.wait(5)
    assert client.post(f"/api/runs/{run_id}/stop").status_code == 200
    assert settle(run_id) == {"status": "paused"}
    stopped.set()
    assert client.post(f"/api/runs/{run_id}/continue", json={}).status_code == 200
    assert settle(run_id)["status"] == "waiting"


def test_live_state_and_models(client):
    assert client.get("/api/settings").json()["models"] == graph.MODELS
    run_id = client.post("/api/runs", json={"repo": "python-demo", "task": "add vat"}).json()["id"]
    settle(run_id)
    live = json.loads((server.RUNS / run_id / "live.json").read_text())
    assert live["actor"] == "challenger" and live["text"] == "No objections."


def test_a_task_without_a_repo(client, monkeypatch):
    class Model:
        def __init__(self, seat):
            self.said = "1. Sourced: the fares" if seat == "examiner" else "No objections."

        def bind_tools(self, tools):
            return self

        def stream(self, messages):
            yield AIMessage(self.said)

    monkeypatch.setattr(server, "build", lambda saver, runs: graph.build(saver, runs, Model))
    run_id = client.post("/api/runs", json={"task": "a trip to Lisbon"}).json()["id"]
    state = settle(run_id)
    assert state["question"] == "Approve this plan?" and "How the result will be checked" in state["content"]
    assert client.get(f"/api/runs/{run_id}/report").status_code == 404


def test_report_files(client, monkeypatch):
    run_dir = server.RUNS / "0123abcd"
    (run_dir / "pictures").mkdir(parents=True)
    (run_dir / "pictures/photo0.jpg").write_bytes(b"x")
    get = lambda path: client.get(f"/api/runs/0123abcd/{path}").status_code
    assert client.get("/api/runs/0123abcd/pictures").json() == {"pictures": [], "map": None}
    assert (get("pictures/photo0.jpg"), get("pictures/pictures.json"), get("report.pdf")) == (200, 404, 404)
    (run_dir / "report.md").write_text("# Hi")
    monkeypatch.setattr(server.pdf, "browser", lambda: None)
    assert get("report.pdf") == 501


def test_settings_keep_keys_to_themselves(client, monkeypatch):
    offer = [{"id": "local", "name": "On this Mac", "models": ["small:1b"], "problem": ""}]
    monkeypatch.setattr(team, "available", lambda: offer)
    monkeypatch.setattr(server, "offered", set())
    assert client.post("/api/settings", json={"models": {"coder": "small:1b"}}).status_code == 400  # nobody offered it yet
    assert client.get("/api/providers").json() == offer
    shown = client.post("/api/settings", json={"models": {"coder": "small:1b"}, "keys": {"tavily": "tvly-very-private"}})
    assert shown.json()["models"]["coder"] == "small:1b" and shown.json()["keys"]["tavily"] == "saved"
    assert "very-private" not in shown.text + client.get("/api/settings").text
    assert settings.key("tavily") == "tvly-very-private" and settings.FILE.stat().st_mode & 0o777 == 0o600
    client.post("/api/settings", json={"models": {"coder": ""}, "keys": {"tavily": ""}})
    assert team.model_for("coder") == graph.MODELS["coder"] and not settings.key("tavily")
    assert client.post("/api/settings", json={"models": {"boss": ""}}).status_code == 400
    assert client.post("/api/settings", json={"projects": "/no/such/folder"}).status_code == 400


def test_instructions_reach_only_their_agent_until_removed(client, monkeypatch):
    seen = []

    class Model:
        def bind_tools(self, tools):
            return self

        def stream(self, messages):
            seen.append(messages[0].content)
            yield AIMessage("No objections.")

    monkeypatch.setattr(server, "build", lambda saver, runs: graph.build(saver, runs, lambda role: Model()))
    add = lambda **note: client.post("/api/notes", json=note)
    assert add(role="planner", text="Prefer one file").status_code == 200
    assert add(role="planner", text="key sk-" + "a" * 30).status_code == 400
    assert add(role="boss", text="hello").status_code == 400
    run_id = client.post("/api/runs", json={"repo": "python-demo", "task": "add vat"}).json()["id"]
    settle(run_id)
    planner, challenger = seen[:2]
    assert "Prefer one file" in planner and "Prefer one file" not in challenger
    assert "told" in {e["event"] for e in server.events(server.RUNS / run_id)}

    add(role="coder", text="Only here", run=run_id)
    assert [n["text"] for n in client.get("/api/notes").json()] == ["Prefer one file"]
    both = client.get(f"/api/notes?run={run_id}").json()
    assert [(n["text"], n["always"]) for n in both] == [("Prefer one file", True), ("Only here", False)]
    left = client.post("/api/notes/remove", json={"role": "planner", "id": both[0]["id"], "run": run_id}).json()
    assert [n["text"] for n in left] == ["Only here"]
    assert client.post("/api/notes/remove", json={"run": run_id}).json() == []


def test_a_working_agent_takes_no_instructions(client):
    run_dir = server.RUNS / "0123abcd"
    run_dir.mkdir(parents=True)
    (run_dir / "live.json").write_text('{"actor": "planner"}')
    lock = server.try_lock(run_dir)
    add = lambda role: client.post("/api/notes", json={"role": role, "text": "Prefer one file"}).status_code
    assert (add("planner"), add("coder")) == (409, 200)
    lock.close()
    assert add("planner") == 200


def test_cloud_models_stop_at_the_limit(client, monkeypatch):
    settings.write(settings.FILE, {"cloud_limit": 100})

    class Model:
        def bind_tools(self, tools, **choice):
            return self

        def stream(self, messages):
            yield AIMessage("a plan", usage_metadata={"input_tokens": 90, "output_tokens": 20, "total_tokens": 110})

    monkeypatch.setattr(server, "build", lambda s, r: graph.build(s, r, lambda role: Model(), lambda seat: "claude:x"))
    run_id = client.post("/api/runs", json={"repo": "python-demo", "task": "add vat"}).json()["id"]
    assert settle(run_id) == {"status": "paused"}
    last = server.events(server.RUNS / run_id)[-1]
    assert last["event"] == "stopped" and "110 cloud tokens" in last["detail"]


def test_the_page_has_its_icons(client):
    page = client.get("/").text
    for kind, start in (("svg", b"<svg"), ("png", b"\x89PNG")):
        assert f'href="icon.{kind}?v=' in page and client.get(f"/icon.{kind}").content.startswith(start)
    assert client.get("/icon.py").status_code == 422

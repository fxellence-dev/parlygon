import json
import subprocess
import threading
import time

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, AIMessageChunk

from agentteam import graph, sandbox, server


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
    url = f"/api/runs/{run_id}/continue"
    assert client.post(url, json={"question": "an older question", "approve": True}).status_code == 409
    assert client.post(url, json={"question": state["question"], "approve": False}).status_code == 200
    assert settle(run_id) == {"status": "finished", "result": "rejected at plan", "report": ""}
    assert client.get("/api/runs").json() == [{"id": run_id, "task": "add vat"}]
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
    assert client.get("/api/team").json() == graph.MODELS
    run_id = client.post("/api/runs", json={"repo": "python-demo", "task": "add vat"}).json()["id"]
    settle(run_id)
    live = json.loads((server.RUNS / run_id / "live.json").read_text())
    assert live["actor"] == "challenger" and live["text"] == "No objections."


def test_a_task_without_a_repo(client):
    run_id = client.post("/api/runs", json={"task": "a trip to Lisbon"}).json()["id"]
    state = settle(run_id)
    assert state["question"] == "Approve this plan?" and "How the result will be checked" in state["content"]
    assert client.get(f"/api/runs/{run_id}/report").status_code == 404

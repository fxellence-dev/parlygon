"""Local web app: starts runs, streams what the agents really do, and takes approvals."""

import asyncio
import json
import os
import re
import sqlite3
import subprocess
import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from pydantic import BaseModel, Field

from . import research, stacks
from .cli import RUNS, has_commit, start, try_lock
from .gateway import audit
from .graph import MODELS, Stopped, build

PORT = 8765
APP = Path(__file__).resolve().parents[1]
# Only git repos directly inside this folder can be used from the app.
REPOS = Path(os.environ.get("AGENTTEAM_REPOS", Path(__file__).resolve().parents[2])).resolve()
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def local_only(request: Request, call_next):
    """Other websites open in the user's browser must not be able to drive this server."""
    hosts = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
    origin = request.headers.get("origin")
    if request.headers.get("host") not in hosts or (origin and origin.removeprefix("http://") not in hosts):
        return JSONResponse({"detail": "local use only"}, 403)
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = "default-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
    return response


def find_run(run_id: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{8}", run_id) or not (RUNS / run_id).is_dir():
        raise HTTPException(404, "unknown run")
    return RUNS / run_id


def repos() -> dict[str, dict]:
    found = {}
    for path in sorted(REPOS.iterdir()):
        if path == APP:  # its own tests need Docker, so they cannot pass inside the sandbox
            continue
        if (path / ".git").exists() and path.resolve().parent == REPOS and has_commit(path):
            try:
                found[path.name] = {"name": path.name, "stack": stacks.detect(path).name}
            except ValueError:
                continue
    return found


def events(run_dir: Path, after: int = 0) -> list[dict]:
    try:
        conn = sqlite3.connect(f"file:{run_dir / 'state.db'}?mode=ro", uri=True, timeout=5)
    except sqlite3.OperationalError:  # the run has not written anything yet
        return []
    try:
        rows = conn.execute("SELECT rowid, at, actor, event, detail FROM audit WHERE rowid > ? ORDER BY rowid", (after,))
        return [dict(zip(("id", "at", "actor", "event", "detail"), r, strict=True)) for r in rows]
    except sqlite3.OperationalError:
        return []
    finally:
        conn.close()


def snapshot(run_dir: Path) -> dict:
    """Where an idle run stands. Do not call while it is running."""
    if not (run_dir / "state.db").is_file():
        return {"status": "paused"}
    with SqliteSaver.from_conn_string(str(run_dir / "state.db")) as saver:
        state = build(saver, RUNS).get_state({"configurable": {"thread_id": run_dir.name}})
    if state.interrupts:
        return {"status": "waiting", **state.interrupts[0].value}
    if state.values.get("status"):
        done = state.values["status"].startswith("done")
        return {"status": "finished", "result": state.values["status"], "report": state.values.get("report", "") if done else ""}
    return {"status": "paused"}


def is_running(run_dir: Path) -> bool:
    lock = try_lock(run_dir)
    if lock:
        lock.close()
    return lock is None


def work(run_dir: Path, lock, payload) -> None:
    db = run_dir / "state.db"
    try:
        with SqliteSaver.from_conn_string(str(db)) as saver:
            build(saver, RUNS).invoke(payload, {"configurable": {"thread_id": run_dir.name}})
    except Stopped:
        audit(db, run_dir.name, "system", "stopped", "Stopped by you")
    except Exception as e:  # noqa: BLE001 - whatever went wrong, the user must see it in the app
        audit(db, run_dir.name, "system", "error", f"{type(e).__name__}: {e}")
    finally:
        lock.close()


def launch(run_dir: Path, lock, payload) -> None:
    (run_dir / "stop").unlink(missing_ok=True)
    threading.Thread(target=work, args=(run_dir, lock, payload), daemon=True).start()


class NewRun(BaseModel):
    repo: str = ""  # empty for a task that is not code
    task: str = Field(min_length=3, max_length=8000)


class Answer(BaseModel):
    question: str = ""  # what the user was looking at, so a late click cannot answer the next question
    approve: bool = False


@app.get("/")
def page():
    return FileResponse(Path(__file__).with_name("app.html"))


@app.get("/api/repos")
def list_repos():
    return {"folder": str(REPOS), "repos": list(repos().values())}


@app.get("/api/team")
def team():
    return MODELS


@app.get("/api/runs")
def list_runs():
    dirs = [d for d in RUNS.iterdir() if re.fullmatch(r"[0-9a-f]{8}", d.name)]
    found = []
    for d in sorted(dirs, key=lambda d: d.stat().st_mtime, reverse=True)[:30]:
        task = next((e["detail"] for e in events(d) if e["event"] == "task"), None)
        if task:
            found.append({"id": d.name, "task": task[:200]})
    return found


@app.post("/api/runs")
def new_run(body: NewRun):
    if body.repo and body.repo not in repos():
        raise HTTPException(400, "Choose one of the listed repos")
    try:
        payload = start(REPOS / body.repo, body.task, RUNS) if body.repo else research.start(body.task, RUNS)
    except (ValueError, RuntimeError) as e:
        raise HTTPException(400, str(e)) from e
    except subprocess.CalledProcessError as e:
        raise HTTPException(400, "Git could not copy the repo. The terminal running this app shows why.") from e
    run_dir = RUNS / payload["run_id"]
    launch(run_dir, try_lock(run_dir), payload)
    return {"id": run_dir.name}


@app.post("/api/runs/{run_id}/continue")
def continue_run(run_id: str, body: Answer):
    run_dir = find_run(run_id)
    lock = try_lock(run_dir)
    if not lock:
        raise HTTPException(409, "The team is still working")
    try:
        state = snapshot(run_dir)
        if state["status"] == "finished" or (state["status"] == "waiting" and state["question"] != body.question):
            raise HTTPException(409, "That question is no longer open")
    except BaseException:
        lock.close()
        raise
    launch(run_dir, lock, Command(resume=body.approve) if state["status"] == "waiting" else None)
    return {"ok": True}


@app.get("/api/runs/{run_id}/report")
def report(run_id: str):
    file = find_run(run_id) / "report.md"
    if not file.is_file():
        raise HTTPException(404, "no report yet")
    return FileResponse(file, media_type="text/markdown", filename=f"report-{run_id}.md")


@app.post("/api/runs/{run_id}/stop")
def stop_run(run_id: str):
    run_dir = find_run(run_id)
    if is_running(run_dir):
        (run_dir / "stop").touch()
    return {"ok": True}


@app.get("/api/runs/{run_id}/events")
def stream(run_id: str):
    run_dir = find_run(run_id)

    async def feed():
        last_id, last_state, last_live, kind = 0, None, None, "history"
        while True:
            running = is_running(run_dir)  # read before events, so a final state never precedes its events
            rows = events(run_dir, last_id)
            if rows or kind == "history":
                last_id = rows[-1]["id"] if rows else 0
                yield f"event: {kind}\ndata: {json.dumps(rows)}\n\n"
                kind = "events"
            if running:
                state = {"status": "running"}
            elif rows or last_state in (None, {"status": "running"}):
                state = snapshot(run_dir)
            if state != last_state:
                yield f"event: state\ndata: {json.dumps(state)}\n\n"
                last_state = state
            live = run_dir / "live.json"
            if running and live.is_file() and (now := live.read_text()) != last_live:
                yield f"event: live\ndata: {now}\n\n"
                last_live = now
            await asyncio.sleep(0.25)

    return StreamingResponse(feed(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})

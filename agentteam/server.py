"""Local web app: starts runs, streams what the agents really do, and takes approvals."""

import asyncio
import json
import os
import re
import sqlite3
import subprocess
import threading
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from pydantic import BaseModel, Field

from . import graph, pdf, research, settings, stacks, team
from .cli import has_commit, start, try_lock
from .gateway import ROLE_TOOLS, SECRET, audit
from .graph import Stopped
from .settings import RUNS
from .team import build

PORT = 8765
# Only git repos directly inside this folder can be used from the app.
REPOS = Path(os.environ.get("AGENTTEAM_REPOS", Path.cwd() if settings.installed() else settings.SOURCE.parent)).resolve()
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


def projects() -> Path:
    return Path(settings.settings().get("projects") or REPOS)


def repos() -> dict[str, dict]:
    found, folder = {}, projects()
    for path in sorted(folder.iterdir()) if folder.is_dir() else []:
        if path == settings.SOURCE:  # its own tests need Docker, so they cannot pass inside the sandbox
            continue
        if (path / ".git").exists() and path.resolve().parent == folder and has_commit(path):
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
    except Stopped as e:
        audit(db, run_dir.name, "system", "stopped", str(e) or "Stopped by you")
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


@app.get("/icon.{kind}")
def icon(kind: Literal["svg", "png"]):
    return FileResponse(Path(__file__).with_name(f"icon.{kind}"))


@app.get("/api/repos")
def list_repos():
    return {"folder": str(projects()), "repos": list(repos().values())}


class Changes(BaseModel):
    """Only what is given changes. An empty text goes back to the default, or removes a key."""

    models: dict[str, str] = {}
    keys: dict[str, str] = {}
    cloud_limit: int | None = Field(None, ge=0, le=100_000_000)
    projects: str | None = None


offered = set()  # what the providers listed last, so nobody can set a model that does not exist


@app.get("/api/settings")
def show_settings():
    """Keys never leave the server, only where they come from."""
    now = settings.settings()
    where = {name: "saved" if now["keys"].get(name) else "terminal" if settings.key(name) else "" for name in settings.KEYS}
    return {"models": {seat: team.model_for(seat) for seat in graph.MODELS}, "defaults": {seat: team.default(seat) for seat in graph.MODELS}, "judged_by": graph.JUDGED_BY,
            "keys": where, "cloud_limit": now["cloud_limit"], "projects": str(projects())}  # fmt: skip


@app.get("/api/providers")
def providers():
    found = team.available()
    offered.update(m for p in found for m in p["models"])
    return found


@app.post("/api/settings")
def change_settings(body: Changes):
    with settings.changing:
        now = settings.settings()
        for seat, model in body.models.items():
            if seat not in graph.MODELS or (model and model not in offered | {team.default(seat)}):
                raise HTTPException(400, "That model is not available. Check the providers again.")
            now["models"][seat] = model
        for name, value in body.keys.items():
            if name not in settings.KEYS or not re.fullmatch(r"[\x21-\x7e]{0,500}", value.strip()):
                raise HTTPException(400, "That does not look like a key")
            now["keys"][name] = value.strip()
        if body.cloud_limit is not None:
            now["cloud_limit"] = body.cloud_limit
        if body.projects is not None:
            folder = Path(body.projects.strip()).expanduser()
            if body.projects.strip() and not (folder.is_absolute() and folder.is_dir()):
                raise HTTPException(400, "That folder does not exist. Give the full path.")
            now["projects"] = str(folder.resolve()) if body.projects.strip() else ""
        now["models"] = {k: v for k, v in now["models"].items() if v}
        now["keys"] = {k: v for k, v in now["keys"].items() if v}
        settings.write(settings.FILE, now)
    return show_settings()


class Note(BaseModel):
    role: str
    text: str = Field(min_length=1, max_length=1000)
    run: str = ""  # empty: for every run until it is removed


class Unwanted(BaseModel):
    """Empty fields mean all of them."""

    role: str = ""
    id: str = ""
    run: str = ""


@app.get("/api/notes")
def list_notes(run: str = ""):
    always = settings.notes(RUNS)
    return [{**n, "always": n in always} for n in settings.notes(RUNS, find_run(run).name if run else "")]


def at_work(role: str) -> bool:
    """Whether this agent is in the middle of a turn, in any run."""
    return any(json.loads(f.read_text())["actor"] == role and is_running(f.parent) for f in RUNS.glob("*/live.json"))


@app.post("/api/notes")
def add_note(body: Note):
    if body.role not in ROLE_TOOLS or not body.text.strip():
        raise HTTPException(400, "Write an instruction for one of the agents")
    if SECRET.search(body.text):
        raise HTTPException(400, "That looks like it contains a secret. Agents never need one.")
    if at_work(body.role):
        raise HTTPException(409, "This agent is working right now. Add it when the turn is over.")
    try:
        settings.add_note(find_run(body.run) if body.run else RUNS, body.role, body.text.strip())
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return list_notes(body.run)


@app.post("/api/notes/remove")
def remove_notes(body: Unwanted):
    for folder in [RUNS, find_run(body.run)] if body.run else [RUNS]:
        settings.remove_notes(folder, body.role, body.id)
    return list_notes(body.run)


@app.get("/api/runs")
def list_runs():
    dirs = [d for d in RUNS.iterdir() if re.fullmatch(r"[0-9a-f]{8}", d.name)]
    found = []
    for d in sorted(dirs, key=lambda d: d.stat().st_mtime, reverse=True)[:30]:
        log = events(d)
        task = next((e for e in log if e["event"] == "task"), None)
        if task:
            answers = [e for e in log if e["actor"] == "human" and e["event"] != "task"]
            done = any(e["event"] == "apply" for e in log) or any((e["event"], e["detail"]) == ("report", "approved") for e in answers)
            state = "Working" if is_running(d) else "Done" if done else "Rejected" if answers and answers[-1]["detail"] == "rejected" else "Not finished"
            kind = "research" if any(e["event"] == "kind" for e in log) else "code"
            found.append({"id": d.name, "task": task["detail"][:200], "at": task["at"], "kind": kind, "state": state})
    return sorted(found, key=lambda r: r["at"], reverse=True)


@app.post("/api/runs")
def new_run(body: NewRun):
    if body.repo and body.repo not in repos():
        raise HTTPException(400, "Choose one of the listed repos")
    try:
        payload = start(projects() / body.repo, body.task, RUNS) if body.repo else research.start(body.task, RUNS)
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


@app.get("/api/runs/{run_id}/pictures")
def pictures(run_id: str):
    file = find_run(run_id) / "pictures/pictures.json"
    return json.loads(file.read_text()) if file.is_file() else {"pictures": [], "map": None}


@app.get("/api/runs/{run_id}/pictures/{name}")
def picture(run_id: str, name: str):
    file = find_run(run_id) / "pictures" / name
    if not re.fullmatch(r"(photo|map)\d+\.(jpg|png)", name) or not file.is_file():
        raise HTTPException(404, "no such picture")
    return FileResponse(file, headers={"X-Content-Type-Options": "nosniff"})


@app.get("/api/runs/{run_id}/report.pdf")
def report_pdf(run_id: str):
    run_dir = find_run(run_id)
    if not (run_dir / "report.md").is_file():
        raise HTTPException(404, "no report yet")
    if not pdf.browser():
        raise HTTPException(501, "Making a PDF needs Chrome, Edge, Chromium or Brave on this computer.")
    try:
        pdf.save(f"http://127.0.0.1:{PORT}/?print={run_id}", run_dir / "report.pdf")
    except (OSError, subprocess.SubprocessError) as e:
        raise HTTPException(500, "The PDF could not be made. Please try again.") from e
    return FileResponse(run_dir / "report.pdf", media_type="application/pdf")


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

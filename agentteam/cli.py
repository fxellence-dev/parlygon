import argparse
import fcntl
import subprocess
import sys
import uuid
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from . import gate, research, shared
from .graph import Stopped, git
from .settings import RUNS
from .team import build


def has_commit(repo: Path) -> bool:
    cmd = ["git", "-C", str(repo), "rev-parse", "--verify", "-q", "HEAD"]
    return subprocess.run(cmd, capture_output=True, check=False).returncode == 0


def start(source: Path, task: str, runs: Path) -> dict:
    """Copy the repo's committed state into a private run folder."""
    if not has_commit(source):
        raise ValueError(f"{source.name} has no commits yet. Commit your work first, then start again.")
    run_id = uuid.uuid4().hex[:8]
    run_dir = runs / run_id
    (run_dir / "repo").mkdir(parents=True)
    subprocess.run(["git", "clone", "-q", "--bare", "--no-hardlinks", str(source), str(run_dir / "git")], check=True)
    git(run_dir, "config", "core.bare", "false")
    git(run_dir, "reset", "-q", "--hard", "HEAD")
    base = git(run_dir, "rev-parse", "HEAD").strip()
    return {"run_id": run_id, "source": str(source), "task": task, "base": base}


def try_lock(run_dir: Path):
    """An open lock file, or None if another process or thread is working on this run. Close it to release."""
    handle = open(run_dir / "lock", "w")  # noqa: SIM115
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        return None
    return handle


def ask(request: dict) -> bool:
    print(f"\n{request['content']}\n")
    return input(f"{request['question']} [y/N] ").strip().lower() == "y"


def manage_keys(parser, args) -> int:
    if args.action == "list":
        print("\n".join(f"{k['name']}, since {k['made']}" for k in gate.keys().values()) or "Nobody has a key")
    elif args.action == "remove":
        if not gate.remove_key(args.name):
            parser.error(f"{args.name} has no key")
        print(f"{args.name} can no longer use the models")
    else:
        try:
            print(f"Give this code to {args.name} only. It is not shown again.\n\n{shared.code(args.address, gate.add_key(args.name))}")
        except ValueError as e:
            parser.error(str(e))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="agentteam")
    sub = parser.add_subparsers(dest="command", required=True)
    deliver = sub.add_parser("deliver", help="turn a task into a tested branch")
    deliver.add_argument("repo", type=Path)
    deliver.add_argument("task")
    sub.add_parser("research", help="turn any other task into a checked report").add_argument("task")
    sub.add_parser("resume", help="continue a paused or interrupted run").add_argument("run_id")
    sub.add_parser("app", help="open the web app")
    sub.add_parser("share", help="lend the models on this Mac to people with a key")
    people = sub.add_parser("keys", help="who may use the models on this Mac")
    people.add_argument("action", choices=("add", "remove", "list"))
    people.add_argument("name", nargs="?", default="")
    people.add_argument("--address", default=f"http://127.0.0.1:{gate.PORT}", help="where they reach this Mac")
    args = parser.parse_args()
    if args.command == "keys":
        return manage_keys(parser, args)

    RUNS.mkdir(parents=True, exist_ok=True)
    if args.command == "app":
        import uvicorn

        from .server import PORT, app

        print(f"Open http://127.0.0.1:{PORT}")
        uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning", timeout_graceful_shutdown=2)
        return 0
    if args.command == "share":
        import uvicorn

        print(f"Lending the models on port {gate.PORT}. Stop with Ctrl+C.")
        uvicorn.run(gate.app, host="127.0.0.1", port=gate.PORT, log_level="warning", timeout_graceful_shutdown=2, limit_concurrency=50)
        return 0
    if args.command == "deliver":
        source = args.repo.resolve()
        dirty = subprocess.run(["git", "-C", source, "status", "--porcelain"], capture_output=True, text=True, check=False)
        if dirty.returncode:
            parser.error(f"{source} is not a git repo")
        if dirty.stdout:
            print("Note: uncommitted changes are ignored, the run uses your last commit.", file=sys.stderr)
        try:
            payload = start(source, args.task, RUNS)
        except ValueError as e:
            parser.error(str(e))
        run_id = payload["run_id"]
        print(f"Run {run_id}", file=sys.stderr)
    elif args.command == "research":
        payload = research.start(args.task, RUNS)
        run_id = payload["run_id"]
        print(f"Run {run_id}", file=sys.stderr)
    else:
        payload, run_id = None, args.run_id

    db = RUNS / run_id / "state.db"
    if payload is None and not db.is_file():
        parser.error(f"unknown run {run_id}")
    lock = try_lock(RUNS / run_id)
    if not lock:
        parser.error(f"run {run_id} is already being worked on")
    (RUNS / run_id / "stop").unlink(missing_ok=True)
    config = {"configurable": {"thread_id": run_id}}
    with SqliteSaver.from_conn_string(str(db)) as saver:
        graph = build(saver, RUNS)
        try:
            result = graph.invoke(payload, config)
            while result.get("__interrupt__"):
                result = graph.invoke(Command(resume=ask(result["__interrupt__"][0].value)), config)
        except (EOFError, KeyboardInterrupt, Stopped) as e:
            print(f"\n{e}\nPaused. Continue in the app, or with: agentteam resume {run_id}", file=sys.stderr)
            return 130
    lock.close()
    print(result["status"])
    if (report := RUNS / run_id / "report.md").exists():
        print(report)
    return 0 if result["status"].startswith("done") else 1


if __name__ == "__main__":
    sys.exit(main())

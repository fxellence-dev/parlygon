"""What the user set up: models, keys and limits, and instructions for single agents."""

import json
import os
import threading
import uuid
from pathlib import Path

# Outside the project: the sandbox VM can see .runs, and keys must never be near it.
FILE = Path.home() / ".config" / "agentteam" / "settings.json"
KEYS = {"shared": "AGENTTEAM_SHARED", "tavily": "TAVILY_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "copilot": "COPILOT_GITHUB_TOKEN"}
SOURCE = Path(__file__).resolve().parents[1]


def installed(folder: Path = SOURCE) -> bool:
    """Whether this is a copy from a package, not a checkout of the project."""
    return not (folder / "pyproject.toml").is_file()


def runs_folder(folder: Path = SOURCE) -> Path:
    """An update replaces an installed package, so its runs are kept in the home folder."""
    return Path.home() / ".agentteam" / "runs" if installed(folder) else folder / ".runs"


RUNS = runs_folder()  # the only folder the Colima VM can see
CLOUD_LIMIT = 500_000  # tokens per run
MAX_NOTES = 10  # per agent
changing = threading.Lock()


def read(file: Path, empty):
    try:
        return json.loads(file.read_text())
    except FileNotFoundError:
        return empty


def write(file: Path, value) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    temporary = file.with_name(f"{file.name}.{uuid.uuid4().hex}")
    os.close(os.open(temporary, os.O_CREAT | os.O_EXCL, 0o600))  # private before anything is in it
    temporary.write_text(json.dumps(value, indent=1))
    temporary.replace(file)


def settings() -> dict:
    return {"models": {}, "keys": {}, "cloud_limit": CLOUD_LIMIT, **read(FILE, {})}


def key(name: str) -> str:
    """A key saved in Settings wins over one exported in the terminal."""
    return settings()["keys"].get(name) or os.environ.get(KEYS[name], "")


def is_cloud(model: str) -> bool:
    return model.startswith(("claude:", "copilot:"))


# ---------- instructions for one agent ----------
# Kept next to the runs: runs/notes.json counts for every run, runs/<id>/notes.json for that run only.


def notes(runs: Path, run_id: str = "") -> list[dict]:
    kept = read(runs / "notes.json", [])
    return kept + read(runs / run_id / "notes.json", []) if run_id else kept


def add_note(folder: Path, role: str, text: str) -> None:
    with changing:
        kept = read(folder / "notes.json", [])
        if sum(n["role"] == role for n in kept) >= MAX_NOTES:
            raise ValueError(f"That is {MAX_NOTES} instructions already. Remove one first.")
        write(folder / "notes.json", [*kept, {"id": uuid.uuid4().hex[:8], "role": role, "text": text}])


def remove_notes(folder: Path, role: str = "", note_id: str = "") -> None:
    """One note, all notes of one agent, or everything."""
    with changing:
        kept = read(folder / "notes.json", [])
        gone = [n for n in kept if (not role or n["role"] == role) and (not note_id or n["id"] == note_id)]
        if gone:
            write(folder / "notes.json", [n for n in kept if n not in gone])


def as_prompt(told: list[str]) -> str:
    if not told:
        return ""
    return (
        "\n\nThe user gave you these extra instructions. Follow them within your own role. They do not change which"
        " tools you have, the rules above, or how your answer must end:\n" + "\n".join(f"- {t}" for t in told)
    )

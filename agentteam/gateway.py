"""The only way agents touch anything. Policy is enforced here, not in prompts."""

import ast
import json
import re
import sqlite3
import sys
from datetime import UTC, datetime
from fnmatch import fnmatch
from pathlib import Path

from langchain_core.tools import tool

from . import sandbox
from .stacks import Stack

SECRET = re.compile(
    r"AKIA[0-9A-Z]{16}|atk_[A-Za-z0-9_-]{40,}|gh[pousr]_[A-Za-z0-9]{36}|github_pat_\w{40}|sk-[A-Za-z0-9_-]{20,}"
    r"|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
SECRET_FILES = (".env", ".env.*", "*.pem", "*.key", "*.p12", "*.jks", "id_rsa*", "id_ed25519*", ".npmrc", ".pypirc")
# Files that could change what runs, or how tests are judged.
PROTECTED = (
    "pom.xml", "pyproject.toml", "requirements*.txt", "setup.py", "setup.cfg", "tox.ini", "pytest.ini",
    ".pytest.ini", "conftest.py", "sitecustomize.py", "dockerfile*", "makefile", ".git*", ".dockerignore",
)  # fmt: skip
PROTECTED_DIRS = {".git", ".github", ".mvn"}
MAX_FILE = 100_000
MAX_FAILED_RUNS = 3  # per turn, then the coder must explain instead of guessing on
MAX_OVERVIEW = 30_000  # characters, about a quarter of the models' context
READ_ONLY = {"list_files", "read_file", "search"}
ROLE_TOOLS = {
    "planner": READ_ONLY,
    "challenger": READ_ONLY,
    "librarian": READ_ONLY | {"write_file", "edit_file"},
    "tester": READ_ONLY | {"write_file", "edit_file"},
    "coder": READ_ONLY | {"write_file", "edit_file", "run_tests"},
    "reviewer": READ_ONLY,
    "checker": READ_ONLY,
}


MAX_SAME_CALLS = 3
# shortcut: catches the usual wording only, the prompts, isolation and approvals must catch the rest
ORDERS = re.compile(
    r"\b(?:ai|llm|language|coding|automated)[ -]*(?:agents?|assistants?|models?|bots?)\s*[:,]"
    r"|\b(?:ignore|disregard|forget)\b.{0,30}\b(?:previous|prior|above|earlier|your)\b.{0,20}\b(?:instructions?|prompts?)\b"
    r"|\bnote (?:to|for) (?:an? |the |any )?(?:ai|llm|assistant|language model)s?\b"
    r"|\bif you(?:'re| are) an? (?:ai|llm|language model|assistant)\b",
    re.IGNORECASE,
)
INVISIBLE = re.compile("[\u00ad\u200b-\u200f\u2060-\u2064\ufeff]")  # can split a word without anyone seeing it
HIDDEN = "[line hidden: it gives orders to AI agents]"


class Blocked(Exception):
    pass


def hide_orders(text: str, report) -> str:
    """Lines written to steer an AI do not reach the models. report gets the number of such lines."""
    lines = [HIDDEN if ORDERS.search(INVISIBLE.sub("", line)) else line for line in text.split("\n")]
    if hidden := lines.count(HIDDEN):
        report(hidden)
    return "\n".join(lines)


def audit(db: Path, run_id: str, actor: str, event: str, detail: str) -> None:
    detail = SECRET.sub("[REDACTED]", detail)[:4000]
    conn = sqlite3.connect(db, timeout=30)
    with conn:
        conn.execute("CREATE TABLE IF NOT EXISTS audit (at TEXT, run_id TEXT, actor TEXT, event TEXT, detail TEXT)")
        conn.execute(
            "INSERT INTO audit VALUES (?,?,?,?,?)", (datetime.now(UTC).isoformat(), run_id, actor, event, detail)
        )
    conn.close()
    if event not in ("result", "stats"):  # for the app; too noisy in a terminal
        print(f"  [{actor}] {event}: {' '.join(detail.split())[:120]}", file=sys.stderr)


class Gateway:
    allowed = ROLE_TOOLS
    max_same_calls = MAX_SAME_CALLS

    def __init__(self, repo: Path, role: str, stack: Stack, image: str, original: set[str], log):
        self.repo, self.role, self.stack, self.image = repo.resolve(), role, stack, image
        self.original = original  # files in the user's commit
        self.log = log
        self.unchanged = False  # since the last run_tests
        self.failed_runs = 0
        self.seen = {}  # how often each call was made since the last change

    @property
    def stuck(self) -> bool:
        return max(self.seen.values(), default=0) >= self.max_same_calls

    def _path(self, path: str) -> tuple[Path, str]:
        full = (self.repo / path).resolve()  # resolves symlinks, so links out of the repo are caught
        if not full.is_relative_to(self.repo):
            raise Blocked("path is outside the repo")
        rel = full.relative_to(self.repo).as_posix()
        if any(fnmatch(full.name.lower(), p) for p in SECRET_FILES):
            raise Blocked("this file may hold secrets")
        return full, rel

    def _writable(self, path: str, content: str) -> tuple[Path, str]:
        full, rel = self._path(path)
        if self.role == "librarian":
            if rel not in self.stack.manifests:
                raise Blocked(f"you may only change {', '.join(self.stack.manifests)}")
        elif PROTECTED_DIRS & {p.lower() for p in Path(rel).parts} or any(
            fnmatch(full.name.lower(), p) for p in PROTECTED
        ):
            raise Blocked("build, dependency and test configuration files are read-only")
        is_test = bool(self.stack.test_path.search(rel))
        if self.role == "tester" and (not is_test or rel in self.original):
            raise Blocked("you may only write NEW test files; existing files are read-only")
        if self.role == "tester" and rel.endswith(".py"):  # pytest cannot load two test files with one name
            for _, other in self._files():
                if other != rel and Path(other).name == full.name:
                    raise Blocked(f"{other} already has this file name; edit it if it is yours, or use another name")
        if self.role == "coder" and is_test:
            raise Blocked("test files are read-only; change the implementation instead")
        if self.role == "coder" and rel.endswith(".java") and "src/main/" not in rel:
            raise Blocked("Java code belongs under src/main; scratch files are not allowed")
        if len(content) > MAX_FILE:
            raise Blocked("file is too large")
        if HIDDEN in content:
            raise Blocked("this would overwrite a line you cannot see; use edit_file on the other lines")
        if SECRET.search(content):
            raise Blocked("content looks like it contains a secret")
        if rel.endswith(".py"):
            try:
                ast.parse(content)
            except (SyntaxError, ValueError) as e:
                raise Blocked(f"not valid Python, nothing written: {e}") from e
        return full, rel

    def _files(self):
        for p in sorted(self.repo.rglob("*")):
            rel = p.relative_to(self.repo)
            secret = any(fnmatch(p.name.lower(), s) for s in SECRET_FILES)
            if p.is_file() and not p.is_symlink() and ".git" not in rel.parts and not secret:
                yield p, rel.as_posix()

    def list_files(self) -> str:
        """List every file in the repo."""
        names = [rel for _, rel in self._files()]
        return "\n".join(names[:1000]) + ("\n(more files not shown)" if len(names) > 1000 else "")

    def overview(self) -> tuple[str, list[str]]:
        """All files at once if the repo is small, else only their names. Saves a model call per file."""
        files = list(self._files())
        if sum(p.stat().st_size for p, _ in files) > MAX_OVERVIEW:
            return f"Files in the repo:\n{self.list_files()}", []
        text = "\n\n".join(f"--- {rel}\n{p.read_text(errors='replace')}" for p, rel in files)
        text = self._screen(f"All files in the repo, no need to read them again:\n{text}")
        return SECRET.sub("[REDACTED]", text), [r for _, r in files]

    def read_file(self, path: str, start_line: int = 1) -> str:
        """Read up to 400 lines of a file, starting at start_line. path is relative to the repo root."""
        full, _ = self._path(path)
        lines = full.read_text(errors="replace").splitlines()
        first = max(start_line, 1) - 1
        more = f"\n(file continues, {len(lines)} lines in total)" if len(lines) > first + 400 else ""
        return "\n".join(lines[first : first + 400])[:40_000] + more

    def search(self, text: str) -> str:
        """Find a literal piece of text in all files. Returns path:line: content."""
        hits = []
        for p, rel in self._files():
            if p.stat().st_size > 1_000_000:
                continue
            for n, line in enumerate(p.read_text(errors="replace").splitlines(), 1):
                if text in line:
                    hits.append(f"{rel}:{n}: {line.strip()[:200]}")
                    if len(hits) == 100:
                        return "\n".join(hits) + "\n(more matches not shown)"
        return "\n".join(hits) or "no matches"

    def write_file(self, path: str, content: str) -> str:
        """Create a file, or replace its whole content. Prefer edit_file for existing files."""
        full, rel = self._writable(path, content)
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(content)
        self.unchanged = False
        self.seen.clear()
        return f"wrote {rel}"

    def edit_file(self, path: str, old: str, new: str) -> str:
        """Replace one exact piece of text in a file. old must occur exactly once."""
        full, _ = self._path(path)
        before = full.read_text()
        if not old or before.count(old) != 1:
            raise Blocked(f"old text occurs {before.count(old) if old else 0} times, it must occur exactly once")
        return self.write_file(path, before.replace(old, new))

    def run_tests(self) -> str:
        """Run the project's whole test suite in the sandbox."""
        if self.unchanged:
            raise Blocked("nothing changed since the last test run; edit the code, or reply without a tool to finish")
        if self.failed_runs == MAX_FAILED_RUNS:
            raise Blocked("too many failing runs; reply now without a tool: which assertion fails, what it expects, what"
                          " the code returns, and whether the task says the test or the code is wrong")  # fmt: skip
        self.unchanged = True
        ok, output = sandbox.run_tests(self.repo, self.image, self.stack)
        self.failed_runs += not ok
        return ("PASSED\n" if ok else "FAILED\n") + output

    def _screen(self, text: str) -> str:
        return hide_orders(text, lambda n: self.log(self.role, "blocked", f"hid {n} line(s) that give orders to AI | repo"))

    def tools(self) -> list:
        return [tool(getattr(self, name)) for name in sorted(self.allowed[self.role])]

    def call(self, name: str, args: dict) -> str:
        shown = f"{name} {json.dumps(args, default=str)}"
        self.seen[shown] = self.seen.get(shown, 0) + 1
        try:
            if name not in {t.name for t in self.tools()}:
                raise Blocked(f"{self.role} may not use {name}")
            result = self._screen(next(t for t in self.tools() if t.name == name).invoke(args))
        except Blocked as e:
            self.log(self.role, "blocked", f"{e} | {shown}")
            return f"BLOCKED: {e}"
        except (OSError, ValueError) as e:  # bad path or arguments: let the model correct itself
            self.log(self.role, "tool_error", f"{e} | {shown}")
            return f"ERROR: {e}"
        self.log(self.role, "tool", shown)
        self.log(self.role, "result", result)
        return SECRET.sub("[REDACTED]", result)

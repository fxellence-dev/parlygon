"""Lends the models on this Mac to a few people. The only way in from outside: Ollama itself checks nobody.

It answers approved models only, for holders of a key. This Mac's own runs go first, then one person at a time.
"""

import fcntl
import hashlib
import json
import re
import secrets
import sys
import time
from datetime import UTC, datetime

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

from . import graph, settings

PORT = 8770
OLLAMA = "http://127.0.0.1:11434"
MAX_BODY = 2_000_000  # bytes, several times what fits in the models' context
MAX_ANSWER = 8192  # tokens
IDLE = 60  # seconds without a question, for example while the user reads the plan, and the turn passes on
GONE = 15  # seconds without asking for a turn, and the place in the queue is lost

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
upstream = httpx.AsyncClient(base_url=OLLAMA, timeout=httpx.Timeout(900, connect=5))


# ---------- keys: only their hashes are kept ----------


def keys_file():
    return settings.FILE.with_name("shared_keys.json")


def keys() -> dict[str, dict]:
    return settings.read(keys_file(), {})


def hashed(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()  # no salt: a key is 32 random bytes, not a password


def add_key(name: str) -> str:
    if not re.fullmatch(r"[\w .-]{1,40}", name):
        raise ValueError("Use a short name of letters and digits")
    with settings.changing:
        known = keys()
        if any(k["name"] == name for k in known.values()):
            raise ValueError(f"{name} already has a key. Remove it first to make a new one.")
        key = f"atk_{secrets.token_urlsafe(32)}"
        settings.write(keys_file(), {**known, hashed(key): {"name": name, "made": f"{datetime.now(UTC):%Y-%m-%d}"}})
    return key


def remove_key(name: str) -> bool:
    with settings.changing:
        known = keys()
        kept = {h: k for h, k in known.items() if k["name"] != name}
        settings.write(keys_file(), kept)
    return len(kept) < len(known)


def who(request: Request) -> str:
    kind, _, key = request.headers.get("authorization", "").partition(" ")
    found = keys().get(hashed(key)) if kind.lower() == "bearer" else None
    if not found:
        raise HTTPException(401, "This key is not accepted")
    return found["name"]


# ---------- whose turn it is ----------


def owner_busy() -> bool:
    """Whether a run of this Mac's own app is at work. shortcut: also counts runs on cloud models, tell them apart if guests wait too long."""
    for file in settings.RUNS.glob("*/lock"):
        with open(file) as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                if settings.read(file.with_name("live.json"), {}).get("phase") != "queued":  # it may be waiting for us
                    return True
    return False


class Line:
    def __init__(self):
        self.holder, self.used, self.busy, self.waiting = "", 0.0, False, {}

    def ask(self, name: str) -> int:
        """0: go ahead. Else the place in the queue, 1 is next."""
        now = time.monotonic()
        self.waiting = {n: at for n, at in self.waiting.items() if now - at < GONE}
        mine = self.holder == name
        if mine:
            self.used = now  # still here, only waiting for this Mac's owner
        new = name not in self.waiting
        self.waiting[name] = now  # a known name keeps its place
        place = 1 if mine else list(self.waiting).index(name) + 1
        taken = self.busy or (self.holder and not mine and now - self.used < IDLE)
        if taken or place > 1 or owner_busy():
            if new and not mine:
                note(name, "waits in the queue")
            return place
        del self.waiting[name]
        if not mine:
            note(name, "has the models")
        self.holder, self.used = name, now
        return 0

    def done(self) -> None:
        self.busy, self.used = False, time.monotonic()


line = Line()


def note(name: str, what: str) -> None:
    """Who and how much, never what about."""
    text = f"{datetime.now():%Y-%m-%d %H:%M:%S} {name}: {what}"
    print(text, file=sys.stderr)
    with open(settings.FILE.with_name("shared.log"), "a") as log:
        log.write(text + "\n")


# ---------- the three things a guest can ask ----------


@app.exception_handler(HTTPException)
async def refused(request: Request, e: HTTPException):
    return JSONResponse({"error": e.detail}, e.status_code)  # as Ollama words it, so its client understands


@app.get("/models")
async def models(request: Request):
    who(request)
    try:
        here = {m["name"] for m in (await upstream.get("/api/tags")).json()["models"]}
    except (httpx.HTTPError, ValueError, KeyError) as e:
        raise HTTPException(503, "The models are not running at the moment") from e
    return sorted(here & set(graph.MODELS.values()))


@app.post("/turn")
async def turn(request: Request):
    return {"place": line.ask(who(request))}


class Lent(StreamingResponse):
    """Gives the models free, also if the guest is gone before the first word."""

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            line.done()


async def question(request: Request) -> dict:
    """Only what our own app sends gets through. Everything else, such as another context size, is left out."""
    body = b""
    async for part in request.stream():
        body += part
        if len(body) > MAX_BODY:
            raise HTTPException(413, "That is too much text for one question")
    try:
        asked = json.loads(body)
        options = asked.get("options") or {}
        limit = int(options.get("num_predict") or MAX_ANSWER)
        sent = {
            "model": asked["model"], "messages": list(asked["messages"]), "tools": list(asked.get("tools") or []), "stream": True,
            "options": {"num_ctx": 32768, "temperature": min(max(float(options.get("temperature") or 0), 0), 2),
                        "num_predict": limit if 0 < limit <= MAX_ANSWER else MAX_ANSWER},
        }  # fmt: skip
        if isinstance(asked.get("think"), bool):
            sent["think"] = asked["think"]
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError) as e:
        raise HTTPException(400, "That is not a question this service understands") from e
    if not isinstance(sent["model"], str) or sent["model"] not in graph.MODELS.values():
        raise HTTPException(404, "That model is not shared")
    return sent


@app.post("/api/chat")
async def chat(request: Request):
    name = who(request)
    sent = await question(request)
    if line.holder != name or line.busy:
        raise HTTPException(409, "It is not your turn")
    line.busy, began = True, time.monotonic()
    try:
        answer = await upstream.send(upstream.build_request("POST", "/api/chat", json=sent), stream=True)
        if answer.status_code != 200:
            text = (await answer.aread()).decode(errors="replace")[:500]
            await answer.aclose()
            line.done()
            return JSONResponse({"error": text}, answer.status_code)
    except httpx.HTTPError as e:
        line.done()
        raise HTTPException(503, "The models are not running at the moment") from e
    except BaseException:
        line.done()
        raise

    async def words():
        last = b""
        try:
            async for part in answer.aiter_bytes():
                last = (last + part)[-4000:]
                yield part
        finally:
            await answer.aclose()
            tokens = re.search(rb'"eval_count":\s*(\d+)', last)
            note(name, f"{sent['model']}, {int(tokens[1]) if tokens else 'unfinished'} tokens, {time.monotonic() - began:.0f} s")

    return Lent(words(), media_type="application/x-ndjson")

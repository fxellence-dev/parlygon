"""The other end of gate.py: uses the models on someone else's Mac, and waits in the queue for them."""

import time
import urllib.parse

import httpx
from langchain_core.messages import AIMessageChunk
from ollama import ResponseError

from . import graph
from .settings import key

POLL = 2  # seconds
PATIENCE = 15  # failed tries in a row
LOST = "The shared models cannot be reached. Their Mac may be off or offline. Continue the run to try again."
REFUSED = "The code for the shared models is not accepted any more. Ask for a new one and put it in Settings."


def code(address: str, secret: str) -> str:
    return f"{address.rstrip('/')}#{secret}"


def split(text: str) -> tuple[str, str]:
    address, _, secret = text.partition("#")
    where = urllib.parse.urlsplit(address)
    if not secret or not where.hostname or not (where.scheme == "https" or where.hostname in ("127.0.0.1", "localhost")):
        raise ValueError("This is not a complete code. It starts with https:// and has a # in it.")
    return address, secret


def connect() -> httpx.Client:
    address, secret = split(key("shared"))
    return httpx.Client(base_url=address, headers={"Authorization": f"Bearer {secret}"}, timeout=15)


def models() -> list[str]:
    with connect() as http:
        reply = http.get("/models")
        reply.raise_for_status()
        return reply.json()


class Shared:
    def __init__(self, seat: str, model: str):
        try:
            self.http = connect()
        except ValueError as e:
            raise graph.Stopped(str(e)) from e
        headers = {"Authorization": self.http.headers["Authorization"]}
        self.model = graph.ollama(seat, model, base_url=str(self.http.base_url),
                                  client_kwargs={"headers": headers, "timeout": httpx.Timeout(900, connect=15)})  # fmt: skip

    def bind_tools(self, tools):
        self.model = self.model.bind_tools(tools)
        return self

    def _wait(self):
        failed, asked = 0, 0
        while True:
            try:
                reply = self.http.post("/turn")
                if reply.status_code == 401:
                    raise graph.Stopped(REFUSED)
                reply.raise_for_status()
                place, failed = reply.json()["place"], 0
                asked += 1
                if place and asked == 1:  # our own last answer may still be closing, that is no queue
                    time.sleep(min(POLL, 0.3))
                    continue
                yield AIMessageChunk("", additional_kwargs={"place": place})
                if not place:
                    return
            except (httpx.HTTPError, ValueError) as e:
                failed += 1
                if failed == PATIENCE:
                    raise graph.Stopped(LOST) from e
                yield AIMessageChunk("")  # lets our loop look at Stop
            time.sleep(POLL)

    def stream(self, messages: list):
        while True:
            yield from self._wait()
            begun = False
            try:
                for chunk in self.model.stream(messages):
                    begun = True
                    yield chunk
                return
            except ResponseError as e:
                if e.status_code == 409 and not begun:  # someone else was quicker
                    continue
                if e.status_code == 401:
                    raise graph.Stopped(REFUSED) from e
                if 400 <= e.status_code < 500 or e.status_code in (502, 503, 504):
                    raise graph.Stopped(f"The shared models did not answer: {e.error}. Continue the run to try again.") from e
                raise
            except (httpx.HTTPError, ConnectionError) as e:
                raise graph.Stopped(LOST) from e

    def close(self) -> None:
        self.http.close()

"""GitHub Copilot as a chat model that works like the others in our own agent loop.

Its SDK wants to run the loop itself. Here every tool call is handed to our loop and waits for the answer, so the
Gateway, Stop and the step limits work as they do for local models. Its built-in tools (shell, files, web) are off.
"""

import asyncio
import os
import queue
import tempfile
import threading

from copilot import CopilotClient, RuntimeConnection, ToolSet
from copilot.session_events import (
    AssistantMessageData,
    AssistantMessageDeltaData,
    AssistantReasoningDeltaData,
    AssistantUsageData,
    SessionErrorData,
    SessionIdleData,
)
from copilot.tools import Tool, ToolResult
from langchain_core.messages import AIMessage, AIMessageChunk, SystemMessage, ToolMessage
from langchain_core.utils.function_calling import convert_to_openai_tool

SILENCE = 600  # seconds without any sign of life


def connect(token: str, home: str) -> CopilotClient:
    keep = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "TMPDIR", "LANG")}  # not the user's other keys
    runtime = RuntimeConnection.for_spawned_stdio(
        env={**keep, "COPILOT_TELEMETRY_DISABLED": "true"}, working_directory=home, base_directory=home
    )
    return CopilotClient(mode="empty", runtime=runtime, github={"token": token} if token else None)


def copilot_models(token: str) -> list[str]:
    async def ask():
        with tempfile.TemporaryDirectory() as home:
            async with connect(token, home) as client:
                return [m.id for m in await client.list_models()]

    return asyncio.run(asyncio.wait_for(ask(), 60))


def transcript(messages: list) -> str:
    """Earlier turns as text, for a session that starts in the middle of a conversation."""
    parts = []
    for m in messages:
        if isinstance(m, ToolMessage):
            parts.append(f"[tool result]\n{m.content}")
        elif isinstance(m, AIMessage):
            calls = "".join(f"\n[you called {c['name']} {c['args']}]" for c in m.tool_calls)
            parts.append(f"[you said earlier]\n{m.text}{calls}")
        else:
            parts.append(m.text)
    return "\n\n".join(parts)


class Copilot:
    def __init__(self, model: str, token: str, inference: dict | None = None):
        self.model, self.token, self.inference = model, token, inference  # inference: another provider, for tests
        self.tools, self.events, self.answers = [], queue.Queue(), {}
        self.loop = self.done = self.session = None
        self.seen = 0  # messages the session already has

    def bind_tools(self, tools):
        self.tools = tools
        return self

    def _start(self, system: str) -> None:
        self.loop, self.done = asyncio.new_event_loop(), asyncio.Event()
        ready = queue.Queue()

        async def run():
            try:
                with tempfile.TemporaryDirectory() as home:
                    options = {"inference": self.inference, "github": {"capi": {"enabled": False}}} if self.inference else {}
                    async with (
                        connect(self.token, home) as client,
                        await client.create_session(
                            model=self.model,
                            system_message={"mode": "replace", "content": system},
                            tools={"definitions": [self._tool(t) for t in self.tools],
                                   "available_tools": ToolSet().add_custom("*")},
                            events={"streaming": True},
                            state={"infinite_sessions": {"enabled": False}},
                            **options,
                        ) as self.session,
                    ):  # fmt: skip
                        self.session.on(lambda e: self.events.put(e.data))
                        ready.put(None)
                        await self.done.wait()
            except BaseException as e:  # noqa: BLE001 - it has to reach the thread that waits
                ready.put(e)
                self.events.put(e)

        self.thread = threading.Thread(target=self.loop.run_until_complete, args=(run(),), daemon=True)
        self.thread.start()
        if problem := ready.get(timeout=SILENCE):
            raise RuntimeError(f"Copilot could not start: {problem}")

    def _tool(self, tool) -> Tool:
        told = convert_to_openai_tool(tool)["function"]

        async def handler(call):
            result = await self._answer(call.tool_call_id)
            return ToolResult(text_result_for_llm=result, result_type="success")

        return Tool(name=told["name"], description=told["description"], parameters=told["parameters"],
                    handler=handler, skip_permission=True, overrides_built_in_tool=True)  # fmt: skip

    def _answer(self, call_id: str) -> asyncio.Future:
        """Filled when our loop has run the tool. Only touched from the session's thread."""
        return self.answers.setdefault(call_id, self.loop.create_future())

    def stream(self, messages: list):
        new = messages[self.seen :]
        self.seen = len(messages) + 1  # plus the answer this call gives
        if self.session is None:
            system = "\n\n".join(m.text for m in messages if isinstance(m, SystemMessage))
            self._start(system)
            new = [m for m in new if not isinstance(m, SystemMessage)]
            asyncio.run_coroutine_threadsafe(self.session.send(transcript(new)), self.loop).result(SILENCE)
        else:
            for m in new:
                if isinstance(m, ToolMessage):
                    self.loop.call_soon_threadsafe(lambda m=m: self._answer(m.tool_call_id).set_result(m.text))
                else:
                    asyncio.run_coroutine_threadsafe(self.session.send(m.text), self.loop).result(SILENCE)
        streamed, quiet = "", 0
        while True:
            try:
                event = self.events.get(timeout=1)
                quiet = 0
            except queue.Empty:
                quiet += 1
                if quiet > SILENCE:
                    raise RuntimeError(f"Copilot gave no answer for {SILENCE // 60} minutes") from None
                yield AIMessageChunk("")  # lets our loop look at Stop
                continue
            match event:
                case AssistantReasoningDeltaData():
                    yield AIMessageChunk("", additional_kwargs={"reasoning_content": event.delta_content or ""})
                case AssistantMessageDeltaData():
                    streamed += event.delta_content or ""
                    yield AIMessageChunk(event.delta_content or "")
                case AssistantUsageData():
                    used, made = event.input_tokens or 0, event.output_tokens or 0
                    usage = {"input_tokens": used, "output_tokens": made, "total_tokens": used + made}
                    yield AIMessageChunk("", usage_metadata=usage)
                case AssistantMessageData():
                    if not streamed and event.content:
                        yield AIMessageChunk(event.content)
                    streamed = ""
                    if event.tool_requests:
                        yield AIMessageChunk("", tool_calls=[
                            {"name": c.name, "args": c.arguments or {}, "id": c.tool_call_id} for c in event.tool_requests
                        ])  # fmt: skip
                        return
                case SessionErrorData():
                    raise RuntimeError(f"Copilot: {event.message}")
                case BaseException():
                    raise RuntimeError(f"Copilot stopped: {event}")
                case SessionIdleData():
                    return

    def close(self) -> None:
        if self.loop and self.loop.is_running():
            self.loop.call_soon_threadsafe(self.done.set)
            self.thread.join(20)

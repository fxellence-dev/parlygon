"""Who does the thinking: the model behind each agent, on this Mac or in the cloud if the user chose that."""

import urllib.error

import anthropic
import httpx
from langchain_anthropic import ChatAnthropic
from ollama import Client

from . import graph, research, shared
from .copilot import Copilot, copilot_models
from .settings import key, settings


def model_for(seat: str) -> str:
    """Models on this Mac have plain names, the others start with 'shared:', 'claude:' or 'copilot:'."""
    return settings()["models"].get(seat) or default(seat)


def default(seat: str) -> str:
    """The recommended team. Whoever has a code for shared models wants to use those."""
    return f"shared:{graph.MODELS[seat]}" if key("shared") else graph.MODELS[seat]


def chat(seat: str):
    name = model_for(seat)
    provider, _, model = name.partition(":")
    if provider == "claude":
        # No temperature: current Claude models refuse it.
        return ChatAnthropic(model=model, api_key=key("anthropic") or "missing", max_tokens=32000, max_retries=3,
                             model_kwargs={"cache_control": {"type": "ephemeral"}})  # fmt: skip
    if provider == "copilot":
        return Copilot(model, key("copilot"))
    if provider == "shared":
        return shared.Shared(seat, model)
    return graph.ollama(seat, name)


def available() -> list[dict]:
    """Every provider with its models, or the reason why it cannot be used. Asks the services themselves."""
    found = [{"id": "local", "name": "On this Mac", "models": [], "problem": ""},
             {"id": "shared", "name": "Shared models", "models": [], "problem": ""},
             {"id": "claude", "name": "Claude", "models": [], "problem": ""},
             {"id": "copilot", "name": "GitHub Copilot", "models": [], "problem": ""},
             {"id": "tavily", "name": "Tavily web search", "models": [], "problem": ""}]  # fmt: skip
    local, lent, claude, github, tavily = found
    try:
        # Agents work through tools, so a model that cannot call them is of no use here.
        local["models"] = sorted(m["model"] for m in Client(timeout=5).list()["models"] if can_use_tools(m["model"]))
    except Exception:  # noqa: BLE001 - whatever is wrong, it is not usable now
        local["problem"] = "Ollama is not answering. Start it, then check again."
    if not key("shared"):
        lent["problem"] = "Needs a code"
    else:
        try:
            lent["models"] = [f"shared:{m}" for m in shared.models()]
        except httpx.HTTPStatusError as e:
            lent["problem"] = "This code is not accepted" if e.response.status_code == 401 else "The shared models are not running"
        except httpx.HTTPError:
            lent["problem"] = "The Mac with the shared models could not be reached"
        except ValueError as e:
            lent["problem"] = str(e)
    if not key("anthropic"):
        claude["problem"] = "Needs an API key"
    else:
        try:
            with anthropic.Anthropic(api_key=key("anthropic"), timeout=15, max_retries=1) as client:
                claude["models"] = [f"claude:{m.id}" for m in client.models.list()]
        except anthropic.AuthenticationError:
            claude["problem"] = "Anthropic did not accept the key"
        except anthropic.AnthropicError:
            claude["problem"] = "Anthropic could not be reached"
    if not key("copilot"):
        github["problem"] = "Needs a GitHub token"
    else:
        try:
            github["models"] = [f"copilot:{m}" for m in copilot_models(key("copilot"))]
        except Exception:  # noqa: BLE001 - its own errors may quote the token
            github["problem"] = "GitHub did not accept the token, or it could not be reached"
    if not key("tavily"):
        tavily["problem"] = "No key, so the team searches Wikivoyage and Wikipedia only"
    else:
        try:
            research.fetch("https://api.tavily.com/usage", Authorization=f"Bearer {key('tavily')}")  # costs no search
        except urllib.error.HTTPError as e:
            tavily["problem"] = "Tavily did not accept the key" if e.code in (401, 403) else "Tavily could not check the key"
        except OSError:
            tavily["problem"] = "Tavily could not be reached"
    return found


def can_use_tools(model: str) -> bool:
    return "tools" in (Client(timeout=5).show(model).capabilities or [])


def build(saver, runs):
    return graph.build(saver, runs, chat, model_for)

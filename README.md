<p align="center"><img src="docs/banner.png" alt="Parlygon. They argue. You decide." width="100%"></p>

<p align="center">
  <a href="https://github.com/fxellence-dev/parlygon/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/fxellence-dev/parlygon/ci.yml?branch=main&amp;label=build%20and%20tests" alt="Build and tests"></a>
  <a href="https://github.com/fxellence-dev/parlygon/actions/workflows/release.yml"><img src="https://img.shields.io/github/actions/workflow/status/fxellence-dev/parlygon/release.yml?label=release%20build" alt="Release build"></a>
  <a href="https://github.com/fxellence-dev/parlygon/releases/latest"><img src="https://img.shields.io/github/v/release/fxellence-dev/parlygon?label=latest%20release" alt="Latest release"></a>
  <a href="https://github.com/fxellence-dev/parlygon/releases"><img src="https://img.shields.io/github/release-date/fxellence-dev/parlygon?label=released" alt="Release date"></a>
</p>

<h3 align="center">A team of AI agents on your own computer that argues, checks and doubts,<br>so you don't have to trust the first answer.</h3>

<p align="center"><b>Free local models</b> · <b>No subscription</b> · <b>Mac, Linux, Windows (WSL2)</b></p>

<p align="center">
  <a href="#get-started"><b>Get started</b></a> ·
  <a href="docs/use.md">Use it</a> ·
  <a href="docs/share.md">Share your models</a> ·
  <a href="docs/safety.md">Safety</a> ·
  <a href="docs/develop.md">Develop</a>
</p>

<p align="center"><img src="docs/walkthrough.gif" alt="A real run from start to finish: a trip to Lisbon is typed in, the agents argue about the plan, you approve it, a wrong quote and an unproven figure are refused, and the finished report opens with photos and a map. A bar shows which local model is working." width="100%"></p>
<p align="center"><sub>A real run from start to finish, shortened from 9½ minutes. All the AI runs on one Mac with 64 GB. <a href="docs/use.md#photo-credits">Photo credits</a></sub></p>

## One answer is easy. A checked answer is better.

Ask one AI, and it sounds sure even when it's wrong. Parlygon gives your task to a whole team. They use different models, because a model often
misses its own mistakes.

<p align="center"><img src="docs/how.png" alt="Plan: one writes the plan, another attacks it. You decide. Work: they agree what good means, then do it. Doubt: others check it and argue against it. You decide." width="100%"></p>

## What can it do?

| 🔎 Research something | 🛠️ Change my code |
|---|---|
| *"Plan a 3-day trip to Lisbon for 2 people, at most 600 euros"* | *"Add a method that removes items from the stock"* |
| A report with sources, photos, a map and a PDF | Tested code on a new git branch |
| Every figure has a source or a sum behind it, or is marked as an estimate | Tests come first, and agents cannot change your existing ones |
| Trips, comparisons, questions | Python and Java projects |

## What makes it different

| | |
|---|---|
| 🎭 **Watch them argue** | Each agent is a character. Click one to see its job or give it instructions. |
| ✋ **You stay in charge** | You approve the plan and the result. New code libraries need your yes too. |
| 🧾 **Figures you can trace** | Code, not a model, checks where each figure comes from. |
| 🏠 **Private by default** | With local models, your task and files stay on your computer. [What does leave it?](docs/safety.md#safety-and-privacy) |
| 🧩 **Your choice of models** | Local, shared by a friend, Claude or GitHub Copilot, set for each agent. |
| ⏸️ **Stop and continue** | Pick a run up from its last finished step. Your computer alerts you when the team needs you. |
| 🤝 **Lend your models** | Let a few people use your computer's models, with their own keys and a queue. |

## Get started

### The easy way: let an AI assistant install it

Paste this into an assistant that can run commands, such as Claude Code or Codex. It installs, updates and checks everything, and tells you when
it needs you. ChatGPT or Claude in a browser can guide you through the same steps.

```text
Read https://raw.githubusercontent.com/fxellence-dev/parlygon/main/docs/install.md
Then install Parlygon on this computer, or update it if it is already installed.
Follow "Rules for AI assistants" and the numbered steps. Tell me when I have to do something myself.
```

### The quick way: a Mac with Homebrew and about 64 GB of memory

```sh
brew install uv git && brew install --cask ollama-app && open -a Ollama
ollama pull qwen3.5:27b && ollama pull gemma4:26b      # about 35 GB
uv tool install --force --refresh-package agentteam --python 3.12 "agentteam @ https://github.com/fxellence-dev/parlygon/releases/latest/download/agentteam.tar.gz"
uv tool update-shell
```

Open a new Terminal window, run `agentteam app`, and go to **http://127.0.0.1:8765**.

### Everything else: the [full install guide](docs/install.md)

| You have | Start here |
|---|---|
| Linux or Windows | [What you need](docs/install.md#what-you-need) |
| A normal laptop | [Smaller models](docs/install.md#smaller-models-for-a-normal-laptop) |
| A code from a friend who shares their models | [Connect through Tailscale](docs/install.md#step-2b-shared-models-through-tailscale) |
| An older version | [Update](docs/install.md#update) |
| Something that doesn't work | [Problems and fixes](docs/use.md#problems-and-fixes) |

> [!TIP]
> For research, add a free [Tavily](https://app.tavily.com/) web search key in **Settings → Connections**. Without it, the team only looks in
> Wikipedia and Wikivoyage.

> [!IMPORTANT]
> A quote proves that a page says something, not that it is true. Read the result before you rely on it, above all for health, money, legal or
> safety questions.

<p align="center"><sub>The app is called Parlygon; its command and package are called <code>agentteam</code>.<br>
Built with <a href="https://github.com/langchain-ai/langgraph">LangGraph</a>, FastAPI, Ollama and SQLite. Free to use under the <a href="LICENSE">MIT licence</a>; the photos in the demo have <a href="docs/use.md#photo-credits">their own</a>.</sub></p>

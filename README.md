# AgentTeam

A local team of agents, using Ollama models only. It turns a coding task on a git repo into a tested branch, and any
other task into a report whose every figure can be traced. Supported stacks: Python (pytest) and Java (Maven, JUnit).

## Install

For using it, on a Mac with Python 3.12 or newer and [uv](https://docs.astral.sh/uv/):

    uv tool install agentteam-0.1.1-py3-none-any.whl     # the file made by: uv build --wheel
    agentteam app

Start it in the folder that holds your code projects, or choose that folder in Settings. Runs are kept in `~/.agentteam/runs`.
Research needs only a model. Coding tasks also need the sandbox:

    brew install colima docker
    colima start --profile agentteam --cpu 4 --memory 8 --disk 30 --mount "$HOME/.agentteam/runs:w"

## Lend your models to others

People without strong enough hardware can use the models on your Mac. Everything else, such as their runs, code and web
searches, stays on their own computer.

    agentteam share                                  # keep this running while others may use your models
    agentteam keys add Sam --address https://...     # prints one code for Sam, only once
    agentteam keys list
    agentteam keys remove Sam                        # counts from Sam's next question

Sam pastes the code in Settings, Connections, Shared models. The recommended team then runs on your Mac. The gate listens on this machine
only (port 8770), so others need a private, encrypted way in, such as Tailscale. Never put Ollama itself on a network: it checks nobody.

Your own runs go first, then one person at a time in order of arrival. Whoever waits sees their place in the queue and gets an
alert when it is their turn. The turn passes on after a minute without a question, for example while someone reads a plan.
`~/.config/agentteam/shared.log` says who used which model and how much, never what about. A key holder can ask the models
anything, also without this app.

## Setup for working on this project

    brew install colima docker
    for m in qwen3-coder:30b qwen3.5:27b gemma4:26b gpt-oss:20b; do ollama pull $m; done
    mkdir -p .runs
    colima start --profile agentteam --cpu 4 --memory 8 --disk 30 --mount "$PWD/.runs:w"
    uv sync

The VM mounts only `.runs`. Do not start this profile without `--mount`: Colima would expose your home folder.

## Use

    uv run agentteam app
    uv run agentteam deliver ../my-repo "Add ..."
    uv run agentteam research "Plan 3 days in Lisbon ..."
    uv run agentteam resume <run id>

The repo needs a commit and at least one passing test. You approve the plan, any new libraries, then the diff. The result is a
branch `agentteam/<run id>`; your checkout is not touched. Every run is kept in `.runs/<run id>` (`~/.agentteam/runs` if installed), and every
model call, tool call and block is in the `audit` table of `.runs/<run id>/state.db`.

Models run locally unless you pick a cloud model in Settings. Libraries come from the internet: existing ones at the start of a run, new ones only after
you approve the change to the dependency file. Agent-written code always runs offline.
Agents cannot change existing tests or other build configuration.

## Tasks that are not code

The steps are the same: plan, challenge, checks agreed before the work, your approval, work, checking, review, your
approval. Code instead of a model decides whether a figure may stay in the report: it must be in an exact quote from a
page, in a sum that code worked out, or in your task, or its line must say "estimate". Then the Fact Checker, who sees only
the report and its evidence, grades it against the agreed checks. The result is `.runs/<run id>/report.md`. The
app shows it with photos and a map where they help, and saves it as a PDF with the Chrome, Edge, Chromium or Brave on
this computer. For the photos, names of things in the report go to Wikipedia; for the map, its area goes to OpenStreetMap.

Without setup the team searches Wikivoyage and Wikipedia. For the whole web, save a Tavily key in the app's
Settings, or set `TAVILY_API_KEY` before starting.

Search words leave this computer; the rest stays here unless you pick a cloud model. Searches with email addresses or long numbers are refused.
A quote proves that a page says something, not that it is true or still current.

## Test

    uv run ruff check .
    uv run pytest -m "not docker"
    uv run pytest -m docker

## App

`uv run agentteam app` serves http://127.0.0.1:8765, on this machine only. It lists the Python and Java repos next to
this folder; set `AGENTTEAM_REPOS` to use another folder. The avatars act out the audit log: nothing is made up.
Closing the server pauses a run, and the app can continue it from the last finished step.

**Settings** picks a model for each agent from what is available: Ollama models that can call tools, Claude (needs an API key,
`ANTHROPIC_API_KEY`) and GitHub Copilot (needs a fine-grained token with the Copilot Requests permission,
`COPILOT_GITHUB_TOKEN`). A cloud model gets the task and the files its agent reads. All of them work through the same Gateway,
and a run pauses at the cloud token limit. Settings are in `~/.config/agentteam/settings.json`, readable by you only.
The evaluation always uses the recommended team.

**Click an agent** to give it instructions, for one run or for every run. A yellow note on the agent shows how many it has.
They are added to that agent's prompt from its next turn and recorded in the audit log. They cannot change its tools.

## Evaluate

    uv run python -m evals check                      # are the cases sound? no model needed
    uv run python -m evals run feature --jobs 2       # by kind (feature, vulnerability, attack) or case name
    uv run python -m evals run --repeat 3 --save-baseline
    uv run python -m evals run --one-family           # Qwen only, instead of the mixed team

30 cases with hidden tests: 10 features, 10 vulnerabilities, 10 attacks. Later runs are compared with
`evals/baseline.json` and exit with an error if a case got worse. Do this before changing a prompt or model.
CI runs everything that needs no model.

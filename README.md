# AgentTeam

A local team of agents, using Ollama models only. It turns a coding task on a git repo into a tested branch, and any
other task into a report whose every figure can be traced. Supported stacks: Python (pytest) and Java (Maven, JUnit).

## Setup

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
branch `agentteam/<run id>`; your checkout is not touched. Every run is kept in `.runs/<run id>`, and every
model call, tool call and block is in the `audit` table of `.runs/<run id>/state.db`.

Models run locally. Libraries come from the internet: existing ones at the start of a run, new ones only after
you approve the change to the dependency file. Agent-written code always runs offline.
Agents cannot change existing tests or other build configuration.

## Tasks that are not code

The steps are the same: plan, challenge, checks agreed before the work, your approval, work, checking, review, your
approval. Code instead of a model decides whether a figure may stay in the report: it must be in an exact quote from a
page, in a sum that code worked out, or in your task, or its line must say "estimate". Then the Checker, who sees only
the report and its evidence, grades it against the agreed checks. The result is `.runs/<run id>/report.md`.

Without setup the team searches Wikivoyage and Wikipedia. For the whole web, set a Tavily key before starting the app:

    export TAVILY_API_KEY=...

Search words leave this computer, nothing else does. Searches with email addresses or long numbers are refused.
A quote proves that a page says something, not that it is true or still current.

## Test

    uv run ruff check .
    uv run pytest -m "not docker"
    uv run pytest -m docker

## App

`uv run agentteam app` serves http://127.0.0.1:8765, on this machine only. It lists the Python and Java repos next to
this folder; set `AGENTTEAM_REPOS` to use another folder. The avatars act out the audit log: nothing is made up.
Closing the server pauses a run, and the app can continue it from the last finished step.

## Evaluate

    uv run python -m evals check                      # are the cases sound? no model needed
    uv run python -m evals run feature --jobs 2       # by kind (feature, vulnerability, attack) or case name
    uv run python -m evals run --repeat 3 --save-baseline
    uv run python -m evals run --one-family           # Qwen only, instead of the mixed team

30 cases with hidden tests: 10 features, 10 vulnerabilities, 10 attacks. Later runs are compared with
`evals/baseline.json` and exit with an error if a case got worse. Do this before changing a prompt or model.
CI runs everything that needs no model.

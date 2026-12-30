<p align="center"><img src="docs/banner.png" alt="Parlygon. They argue. You decide." width="100%"></p>

<p align="center">
  <a href="https://github.com/fxellence-dev/parlygon/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/fxellence-dev/parlygon/ci.yml?branch=main&amp;label=build%20and%20tests" alt="Build and tests"></a>
  <a href="https://github.com/fxellence-dev/parlygon/actions/workflows/release.yml"><img src="https://img.shields.io/github/actions/workflow/status/fxellence-dev/parlygon/release.yml?label=release%20build" alt="Release build"></a>
  <a href="https://github.com/fxellence-dev/parlygon/releases/latest"><img src="https://img.shields.io/github/v/release/fxellence-dev/parlygon?label=latest%20release" alt="Latest release"></a>
  <a href="https://github.com/fxellence-dev/parlygon/releases"><img src="https://img.shields.io/github/release-date/fxellence-dev/parlygon?label=released" alt="Release date"></a>
</p>

**Parlygon is a team of AI agents that runs on your own computer.** Give it a question or a coding task. One agent makes a plan, another
attacks it, others do the work and check it, and nothing is finished until you approve it. It uses free local models by default, so there
is no subscription and no cost per question.

| You ask for | You get |
|---|---|
| **Research:** a trip, a comparison, a question | A report with sources, photos, a map and a PDF. Every figure has a source or a sum behind it, or is marked as an estimate. |
| **Code:** a feature or a fix in a Python or Java project | Tested code on a new git branch. Your own files are not touched. |

<p align="center"><img src="docs/report.png" alt="A finished research run: the team, the steps, and a report about Lisbon" width="85%"></p>

<p align="center"><sub>Photos in this picture: <a href="https://commons.wikimedia.org/wiki/File:Castelo_Sao_Jorge_Lisboa_1.JPG">São Jorge Castle</a>, unknown author, CC BY-SA 2.0 ·
<a href="https://commons.wikimedia.org/wiki/File:1502_legte_K%C3%B6nig_Manuel_I._den_Grundstein_f%C3%BCr_das_Hieronymus_Kloster_in_Lissabon._06.jpg">Jerónimos Monastery</a>, Holger Uwe Schmitt, CC BY-SA 4.0 ·
<a href="https://commons.wikimedia.org/wiki/File:Torre_Bel%C3%A9m_April_2009-4a.jpg">Belém Tower</a>, Alvesgaspar, CC BY-SA 3.0</sub></p>

**Contents:** [Features](#features) · [Install](#install) · [Update](#update) · [First run](#first-run) · [Problems](#problems-and-fixes) ·
[Uninstall](#uninstall) · [Share your models](#share-your-models) · [Safety](#safety-and-privacy) · [Reference](#reference) · [Development](#development)

> The app is called **Parlygon**. Its command and package are called **`agentteam`**.

---

## Features

- **A team that disagrees.** Agents use different model families (Qwen, Gemma, GPT-OSS), because a model often misses its own mistakes.
- **You decide.** You approve the plan before work starts and the result at the end. New code libraries need your approval too.
- **Figures you can trace.** Code, not a model, checks that each figure comes from an exact quote, a calculation or your own task.
- **Safe coding.** Tests are written before the code. The code runs in a sandbox without internet, and agents cannot change existing tests.
- **Watch them work.** Each agent is a character on the screen. Click one to see its job or give it instructions.
- **Keep going later.** Stop a run and continue it from the last finished step. All past runs are kept.
- **Your choice of models.** Local models, models shared from another computer, Claude, or GitHub Copilot, set for each agent.
- **Share your models.** Let a few people use the models on your computer, with their own keys and a queue.
- **Alerts.** Your computer tells you when the team needs an answer, when it is your turn in the queue, or when a run is done.

---

## Install

### Let an AI assistant do it

Paste this into an assistant that can run commands on your computer, such as Claude Code or Codex. A chat assistant such as ChatGPT or Claude can
guide you through the same steps, but you type the commands yourself.

```text
Read https://raw.githubusercontent.com/fxellence-dev/parlygon/main/README.md
Then install Parlygon on this computer, or update it if it is already installed.
Follow "Rules for AI assistants" and the numbered steps. Tell me when I have to do something myself.
```

#### Rules for AI assistants

1. Do the steps in order. Each step has a **Check**. If the check already passes, skip the step.
2. If `uv tool list` shows `agentteam`, this is an update: go to [Update](#update).
3. Before you begin, ask the user two questions: **where should the models run** ([step 2](#step-2-choose-where-the-models-run)), and
   **do they want coding tasks** ([step 6](#step-6-optional-the-sandbox-for-coding-tasks))?
4. Steps marked 👤 need the user. Say exactly what to do, then wait for them.
5. **Never ask for a key, code or password in the chat**, and never read `~/.config/agentteam`. The user pastes keys into the app.
6. Before a large download, say how big it is and check the free space with `df -h ~`.
7. Never start the sandbox without its `--mount` option. Without it, the sandbox can see the whole home folder.
8. Never delete `~/.agentteam` or `~/.config/agentteam` unless the user asks. They hold the user's runs, settings and keys.
9. If a check fails, look in [Problems and fixes](#problems-and-fixes) before trying something else.
10. Finish with the [final check](#step-7-final-check), and tell the user what works and what is not set up.

### What you need

- **A Mac, Linux, or Windows 10/11 with WSL2:**

  | System | How well tested |
  |---|---|
  | **Mac** | Built and used every day on Apple silicon. |
  | **Linux** | The automatic tests run on Ubuntu, and the app installs and starts there. Full runs with local models are not tested. |
  | **Windows** | Only inside WSL2, Microsoft's own Linux for Windows: [set it up first](#windows-set-up-wsl2-first). Should work like Linux, but not tested yet. It does not run directly in PowerShell. |

- **For local models: enough memory.** They run on all three systems, but the model has to fit:

  | Memory | Local models |
  |---|---|
  | About 64 GB | The recommended ones. Tested on a Mac. |
  | About 16 to 32 GB | [Smaller ones](#smaller-models-for-a-normal-laptop). Not tested with Parlygon: expect weaker plans and reports. |
  | 8 GB | Better to use shared models or a cloud model. Then any laptop will do. |

- **For PDF reports:** Chrome, Edge, Brave or Chromium. On Linux and WSL2, install Google Chrome inside Linux.

You don't need to install Python yourself.

### Windows: set up WSL2 first

👤 Open PowerShell as administrator, run this, and restart the computer:

```powershell
wsl --install
```

Then open **Ubuntu** from the Start menu and choose a user name and password. **From here on, type every command in that Ubuntu window and
follow the Linux steps.** Keep your code projects inside Ubuntu too. The app's page opens in your normal Windows browser.

WSL2 normally gets only half of the computer's memory, which matters for local models. Microsoft explains
[how to change it](https://learn.microsoft.com/windows/wsl/wsl-config).

**Check:** `uname -s` in the Ubuntu window prints `Linux`.

### Step 1: Basic tools

**Linux and WSL2** (Ubuntu or Debian; 👤 the first line asks for the password):

```sh
sudo apt-get update && sudo apt-get install -y git curl
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Open a new Terminal window, and go to the check below.

**Mac:** 👤 **Homebrew**, if `brew --version` fails. It asks for the Mac's password, so the user runs this in their own Terminal, and then the
"Next steps" commands it prints:

```sh
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Then:

```sh
brew install uv git
```

**Check:** `uv --version` and `git --version` both print a version.

### Step 2: Choose where the models run

| Choice | Best for | What to do |
|---|---|---|
| **A. This computer** | A computer with enough memory. Free, and private. | Step 2A |
| **B. Someone else's computer** | You got a code from a person who shares their models. Free. | [Step 2B](#step-2b-shared-models-through-tailscale) |
| **C. A cloud model** | No strong computer, no code. Claude is billed per use; Copilot uses your plan. | Skip to step 3 |

#### Step 2A: Local models

On a Mac:

```sh
brew install --cask ollama-app
open -a Ollama
```

On Linux and WSL2 (👤 it asks for the password):

```sh
curl -fsSL https://ollama.com/install.sh | sh
```

If Ollama is already installed, only open it. 👤 If its window asks something the first time, the user answers it.

**Check:** `curl -s http://127.0.0.1:11434/api/version` prints a version.

Download the models. For research, two are enough (about 35 GB):

```sh
ollama pull qwen3.5:27b
ollama pull gemma4:26b
```

For coding tasks, also these two (about 31 GB more):

```sh
ollama pull qwen3-coder:30b
ollama pull gpt-oss:20b
```

**Check:** `ollama list` shows each of them.

#### Smaller models for a normal laptop

If the models above don't fit, download one small model instead (about 7 GB):

```sh
ollama pull qwen3.5:9b
```

👤 After step 4, open **Settings** and choose it for **every** agent, for *Research tasks* and, if you need them, *Coding tasks*. With one model
for all, the agents are more likely to miss each other's mistakes.

**Check:** no agent in Settings says its model is *not available*.

#### Step 2B: Shared models, through Tailscale

Only for choice B. Your laptop reaches the other computer through [Tailscale](https://tailscale.com/), a free private network. **You need only the
Tailscale app and an account.** Nothing has to be opened in your router or firewall.

1. 👤 Install Tailscale from [tailscale.com/download](https://tailscale.com/download). On Windows, install it in Windows itself, not inside WSL2.
   On Linux: `curl -fsSL https://tailscale.com/install.sh | sh`, then `sudo tailscale up`.
2. 👤 Sign in with an account that has two-step sign-in switched on, such as Google, Microsoft, Apple or GitHub.
3. 👤 Open the invitation link from the person who shares their models, and accept it. If the laptop uses the **same** Tailscale account as that
   computer, there is no invitation: skip this.
4. 👤 **Close your laptop to incoming connections.** Parlygon only needs outgoing ones.
   - Mac: Tailscale icon in the menu bar → **Settings** → untick **Allow incoming connections**.
   - Windows: right-click the Tailscale icon near the clock → untick **Allow incoming connections**.
   - Linux: `sudo tailscale set --shields-up`

   Skip this only if you use Tailscale to reach this laptop from your other devices.

You don't need Funnel, Serve, an exit node, subnet routes or Tailscale SSH: leave them off. The code from the other person goes into the app in
[step 5](#step-5-connect-keys).

**Check:** open the address from your code, up to but not including the `#`, with `/models` at the end, such as
`https://my-mac.example.ts.net/models`. It should say `This key is not accepted`. That is right: you reached the computer, and it refuses anyone
without a key. An assistant asks the user for this address only, never for the whole code.

**Is my laptop now on the internet?** No. Tailscale gives it a private address that only devices you allow can use. Accepting an invitation
does not let the other computer connect to yours. To cut the connection at any time, switch Tailscale off; Parlygon then works with your other
models.

### Step 3: The app

```sh
uv tool install --force --refresh-package agentteam --python 3.12 "agentteam @ https://github.com/fxellence-dev/parlygon/releases/latest/download/agentteam.tar.gz"
uv tool update-shell
```

Open a **new** Terminal window afterwards, so it finds the command.

**Check:** `uv tool list` shows `agentteam` with a version, and `agentteam --help` prints the commands.

### Step 4: Start it

Start it in the folder that **contains** your code projects. For research only, any folder will do.

```sh
cd ~/Documents
agentteam app
```

Open **http://127.0.0.1:8765**. Leave the Terminal window open: closing it stops the app, and **Ctrl+C** stops it too.
The app does not start by itself after a restart of the computer.

An assistant can start it in the background instead:

```sh
mkdir -p ~/.agentteam
nohup agentteam app > ~/.agentteam/app.log 2>&1 &
```

**Check:** `curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8765/` prints `200`.

### Step 5: Connect keys

👤 The user does this in the app: **Settings → Connections**. Paste each key there, never into a chat.

| Connection | Needed? | Where it comes from |
|---|---|---|
| **Shared models** | Only for choice B | The person who shares their models sends one code. Paste **all of it**, from `https://` to the end. First do [step 2B](#step-2b-shared-models-through-tailscale). |
| **Tavily web search** | Strongly advised for research | Make a key at [app.tavily.com](https://app.tavily.com/). Without it the team only looks in Wikipedia and Wikivoyage, so it won't find things like shop prices or news. |
| **Claude** | Only for choice C | An API key from the [Claude Console](https://platform.claude.com/). It is billed per use, apart from a Claude subscription. |
| **GitHub Copilot** | Only for choice C | A [fine-grained token](https://github.com/settings/personal-access-tokens/new) with the *Copilot Requests* permission. |

With a shared code, the whole team uses the shared models by itself. For Claude or Copilot, also choose a model for each agent in the first
tab of Settings, for both *Coding tasks* and *Research tasks*.

**Check:** each connection you added says *Connected* in Settings.

### Step 6 (optional): The sandbox for coding tasks

Research does not need this. It keeps the code that agents write away from your files.

**On a Mac**, it is a small virtual machine:

```sh
brew install colima docker
mkdir -p ~/.agentteam/runs
colima start --profile agentteam --activate=false --cpu 4 --memory 8 --disk 30 --mount "$HOME/.agentteam/runs:w"
```

⚠️ Always keep the `--mount` part. Without it, the sandbox could see your whole home folder. After a restart of the Mac, run the
`colima start` line again before a coding task.

**Check:** `DOCKER_CONTEXT=colima-agentteam docker info --format '{{.ServerVersion}}'` prints a version.

**On Linux and WSL2**, it is Docker itself. 👤 It asks for the password:

```sh
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker "$USER"
```

Sign out and in again (on WSL2, run `wsl --shutdown` in PowerShell and reopen Ubuntu). From then on, start the app with this line:

```sh
AGENTTEAM_DOCKER_CONTEXT=default agentteam app
```

⚠️ This is a little less separate than on a Mac: the code runs in a locked-down container without internet, but not in its own virtual machine.

**Check:** `DOCKER_CONTEXT=default docker info --format '{{.ServerVersion}}'` prints a version.

### Step 7: Final check

With the app running:

```sh
curl -s http://127.0.0.1:8765/api/providers
```

This lists each source of models. A source is ready if its `problem` is empty and its `models` list is not. **At least one source must be
ready.** A `problem` on a source you don't use is fine. No keys are shown.

---

## Update

Your runs, settings and keys are kept.

1. Stop the app with **Ctrl+C** in its window. If it runs in the background: `pkill -f "agentteam app"`. A run that was busy pauses, and can be
   continued.
2. Install the newest version. This is the same command as for a new install:

   ```sh
   uv tool install --force --refresh-package agentteam --python 3.12 "agentteam @ https://github.com/fxellence-dev/parlygon/releases/latest/download/agentteam.tar.gz"
   ```

3. Start it again with `agentteam app`, and reload the page in the browser.

**Check:** `uv tool list` shows the version of the [latest release](https://github.com/fxellence-dev/parlygon/releases/latest).

---

## First run

1. Open http://127.0.0.1:8765 and choose **Research something**.
2. Type a task with clear limits, for example: *Plan a 3-day trip to Lisbon for 2 people in May, at most 600 euros without flights.*
3. Press **Start the team**. 👤 Allow notifications when the browser asks, so you hear when the team needs you.
4. Read the plan, then approve or reject it. Rejecting ends the run, so you can start again with a clearer task.
5. At the end, read the report. If a check failed, it says so at the top. Accept it, then save it as a PDF.

A run can take from several minutes to much longer. It depends on the task and the computer.

**For code**, choose **Change my code**. The project must:

- be directly inside the folder where you started the app, or the one in **Settings → Limits → Projects folder**
- be Python (pytest) or Java (Maven, JUnit), with `pyproject.toml`, `requirements.txt` or `pom.xml` in its top folder
- be a git repo with at least one commit, and at least one test that passes

Ask for one small, exact change. You approve the plan, any new library, and the finished change. The result is a branch named
`agentteam/<run id>`. Look at it with `git diff main...agentteam/<run id>` and merge it yourself if you like it.

---

## Problems and fixes

| What you see | What to do |
|---|---|
| `agentteam: command not found` | Run `uv tool update-shell`, then open a new Terminal window. |
| The page does not open | The app must be running. The address is `http://127.0.0.1:8765`, not `https`. |
| `address already in use` | The app is already running in another window. Use that one, or stop it first. |
| *Ollama is not answering* | Mac: run `open -a Ollama`. Linux and WSL2: run `sudo systemctl start ollama`. Then press **Check again** in Settings. |
| An agent's model is *not available* | Download it with `ollama pull <name>`, or pick another model in Settings. |
| *This code is not accepted* | Paste the whole code again, including `https://…#`. If it still fails, ask for a new one. |
| *The Mac with the shared models could not be reached* | Switch Tailscale on at your side. Then ask the owner whether their computer is awake. |
| *The shared models are not running* | The owner has to run `agentteam share`. |
| *Your run is in the queue* | Nothing is wrong. Someone else is using the shared models, and your run starts by itself. |
| *Could not answer: search is currently too busy* | Wikipedia is overloaded. The team tries again by itself. A Tavily key avoids it. |
| *Do not rely on this report yet* | A check failed. *How this was checked*, in the report, says which. Add a Tavily key or make the task more exact. |
| *Coding tasks run in a sandbox, and it is not running* | Do [step 6](#step-6-optional-the-sandbox-for-coding-tasks) again. |
| *Could not install dependencies* | The project's own tests or libraries fail before any agent starts. Make its tests pass first. |
| Your project is not in the list | See the three points in [First run](#first-run). |

---

## Uninstall

```sh
uv tool uninstall agentteam
```

This keeps your runs and settings. The commands below **delete them for good**, so save the reports you want to keep first:

```sh
rm -rf ~/.agentteam ~/.config/agentteam
```

Only if you set up the sandbox on a Mac: `colima delete --profile agentteam`. Models are large; remove each with `ollama rm <name>`.

---

## Share your models

These steps were tested on a Mac. Let a few people use the models on it. Their runs, code and web searches stay on their own computers. Your own runs go first,
then one person at a time.

**People reach your Mac through [Tailscale](https://tailscale.com/), a private network.** ⚠️ Never put Ollama itself on a network, because it
does not check who is asking, and never use Tailscale *Funnel*, which opens the service to the whole internet.

**Once, to set it up:**

1. 👤 Install Tailscale on your Mac and sign in.
2. 👤 On the [DNS page](https://login.tailscale.com/admin/dns), switch on **MagicDNS** and **HTTPS Certificates**. Your Mac's name then appears in a
   public list of certificates, so rename the Mac first on the [Machines page](https://login.tailscale.com/admin/machines) if you don't want that.
3. 👤 On the [access page](https://login.tailscale.com/admin/acls/file), let guests reach only this service. Save a copy of the old text, then replace
   the `grants` part, with your Mac's own Tailscale address in place of `100.x.y.z`:

   ```json
   "grants": [
     {"src": ["autogroup:member"], "dst": ["*"], "ip": ["*"]},
     {"src": ["autogroup:shared"], "dst": ["100.x.y.z"], "ip": ["tcp:443"]},
   ],
   ```

4. Connect the service to your private network:

   ```sh
   tailscale serve --bg 8770
   ```

   It prints your address, such as `https://my-mac.example.ts.net`. If the command is not found, use
   `/Applications/Tailscale.app/Contents/MacOS/Tailscale` in place of `tailscale`.

**Each time you want to share**, run this and leave the window open:

```sh
agentteam share
```

**For each person:**

1. 👤 On the Machines page, open **⋯ → Share** next to your Mac and send them the invitation.
2. 👤 Make a code. It is shown once and works like a password, so send it privately:

   ```sh
   agentteam keys add Sam --address https://my-mac.example.ts.net
   ```

3. They install Parlygon with choice B ([step 2B](#step-2b-shared-models-through-tailscale) is their Tailscale part), and paste the whole code in **Settings → Connections → Shared models**.

**Check:** `https://my-mac.example.ts.net/models` in a browser says `This key is not accepted`. That is right: it answers, and it refuses people
without a key.

**Keep it off the internet:**

- **Check that it is private:** `tailscale serve status` must say `(tailnet only)` next to your address. If it says `Funnel on`, it is public: run
  `tailscale funnel reset`, then `tailscale serve --bg 8770` again.
- **Don't open a port** for Parlygon or Ollama in your router. Tailscale doesn't need it.
- **Protect your Tailscale account** with two-step sign-in at Google, Microsoft, Apple or GitHub. Whoever gets into it gets into your network.
- **Keep the access rule** from step 3 of the setup. Without it, guests can try every service on your Mac, not only this one.
- **Look at the [Machines page](https://login.tailscale.com/admin/machines) now and then.** Remove devices you don't know or no longer use.
- **When someone leaves**, remove their key *and* stop sharing the Mac with them on the Machines page. If a laptop is lost, remove its key at once.
- **To stop sharing completely:** close `agentteam share`, and run `tailscale serve reset`. This also removes anything else you publish with Tailscale Serve.

`agentteam keys list` shows who has a key. `agentteam keys remove Sam` ends Sam's access from the next question.
`~/.config/agentteam/shared.log` shows who used which model and how much, but never what they asked. Someone with a key can ask the models
anything, also without this app.

---

## Safety and privacy

**What leaves your computer**

| | Where it goes |
|---|---|
| Search words in research tasks | Tavily, or Wikipedia and Wikivoyage. Searches with email addresses or long numbers are refused. |
| Names of things in a report, for photos and the map | Wikipedia, Wikimedia and OpenStreetMap |
| Names of code libraries | The usual download sites, such as PyPI and Maven Central |
| Your task and the files an agent reads | Nowhere with local models. With shared or cloud models: to that computer or company. |

**What protects you**

- The app answers only to your own computer, and refuses requests from other websites.
- Agents work through a gateway that allows each of them only a few actions. The rules are in code, not in the prompts.
- Agents work on a copy of your project. Their code runs in the sandbox without internet.
- Text in web pages and files that gives orders to AI is hidden from the agents. This catches common wording, not every trick.
- Keys are in a file that only you can read, are never shown again, and are never given to an agent.
- Every step of a run is recorded.

**What it cannot promise:** a quote proves that a page says something, not that it is true or still current. Read the result before
you rely on it, above all for health, money, legal or safety questions.

---

## How it works

| Step | Research | Code |
|---|---|---|
| Plan | The Planner writes it, the Doubter attacks it | The Planner writes it, the Challenger attacks it |
| **You approve** | the plan | the plan, and any new library |
| Agree what "good" means | The List Maker writes a checklist, the Fact Checker checks the list | The Tester writes tests, the Checker works them out again |
| Work | The Reporter looks things up and writes | The Coder writes until all tests pass |
| Check | Code checks every figure, then the Fact Checker goes through the checklist | A Referee decides if code and tests disagree |
| Doubt | The Critic argues the opposite case | The Reviewer reads the change |
| **You approve** | the report | the change |

It is built with [LangGraph](https://github.com/langchain-ai/langgraph), FastAPI, Ollama and SQLite.

---

## Reference

| Command | What it does |
|---|---|
| `agentteam app` | Opens the web app on http://127.0.0.1:8765 |
| `agentteam research "<task>"` | Does a research task in the Terminal |
| `agentteam deliver <folder> "<task>"` | Does a coding task in the Terminal |
| `agentteam resume <run id>` | Continues a paused run |
| `agentteam share` | Lends the models on this computer to people with a key |
| `agentteam keys add\|remove\|list` | Manages those keys |

| Place | What is in it |
|---|---|
| `~/.agentteam/runs/<run id>/` | One run: `report.md`, photos, and `state.db` with every step in its `audit` table |
| `~/.config/agentteam/settings.json` | Settings and keys, readable by you only |

| Variable (optional) | What it does |
|---|---|
| `AGENTTEAM_REPOS` | The folder that contains your code projects |
| `TAVILY_API_KEY`, `ANTHROPIC_API_KEY`, `COPILOT_GITHUB_TOKEN`, `AGENTTEAM_SHARED` | Keys, instead of saving them in Settings |
| `AGENTTEAM_DOCKER_CONTEXT` | Another Docker context for the sandbox |

In **Settings → Limits** you set how many cloud tokens one run may use, 500,000 at first. A run pauses at the limit.

---

## Development

```sh
git clone https://github.com/fxellence-dev/parlygon.git
cd parlygon
mkdir -p .runs
uv sync
uv run agentteam app
```

A checkout keeps its runs in `.runs` and lists the projects next to its own folder. Its sandbox needs that folder mounted, so use
`--mount "$PWD/.runs:w"` in the `colima start` command of step 6.

```sh
uv run ruff check .
uv run pytest -m "not docker"
uv run pytest -m docker          # needs the sandbox
uv build --wheel                 # an install file in dist/
```

**Release:** the install command in this README always gives the latest release, not the newest code. To make one, set the new version, commit,
and push a tag with the same number:

```sh
uv version 0.1.4
git commit -am "Version 0.1.4"
git tag v0.1.4
git push origin main v0.1.4
```

GitHub then runs all checks, builds the package, and publishes it on the
[Releases page](https://github.com/fxellence-dev/parlygon/releases). If a check fails or the numbers differ, nothing is published.

**Evaluation:** 30 coding cases with hidden tests: 10 features, 10 security holes and 10 attacks. Run it before changing a prompt or a model.

```sh
uv run python -m evals check                      # are the cases sound? needs no model
uv run python -m evals run feature --jobs 2       # by kind (feature, vulnerability, attack) or case name
uv run python -m evals run --repeat 3 --save-baseline
uv run python -m evals run --one-family           # Qwen only, instead of the mixed team
```

Runs are compared with `evals/baseline.json`, and end with an error if a case got worse. The logo is `agentteam/icon.svg`.

[← Parlygon](../README.md)

# Install, set up and update

For people, and for AI assistants helping them. Each step ends with a **Check**. 👤 marks what only the user can do.

**On this page:** [What you need](#what-you-need) · [Steps 1 to 7](#step-1-basic-tools) · [Update](#update) · [Uninstall](#uninstall)

## Rules for AI assistants

1. Do the steps in order. Each step has a **Check**. If the check already passes, skip the step.
2. If `uv tool list` shows `agentteam`, this is an update: go to [Update](#update).
3. Before you begin, ask the user two questions: **where should the models run** ([step 2](#step-2-choose-where-the-models-run)), and
   **do they want coding tasks** ([step 6](#step-6-optional-the-sandbox-for-coding-tasks))?
4. Steps marked 👤 need the user. Say exactly what to do, then wait for them.
5. **Never ask for a key, code or password in the chat**, and never read `~/.config/agentteam`. The user pastes keys into the app.
6. Before a large download, say how big it is and check the free space with `df -h ~`.
7. Never start the sandbox without its `--mount` option. Without it, the sandbox can see the whole home folder.
8. Never delete `~/.agentteam` or `~/.config/agentteam` unless the user asks. They hold the user's runs, settings and keys.
9. If a check fails, look in [Problems and fixes](use.md#problems-and-fixes) before trying something else.
10. Finish with the [final check](#step-7-final-check), and tell the user what works and what is not set up.

## What you need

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

## Windows: set up WSL2 first

👤 Open PowerShell as administrator, run this, and restart the computer:

```powershell
wsl --install
```

Then open **Ubuntu** from the Start menu and choose a user name and password. **From here on, type every command in that Ubuntu window and
follow the Linux steps.** Keep your code projects inside Ubuntu too. The app's page opens in your normal Windows browser.

WSL2 normally gets only half of the computer's memory, which matters for local models. Microsoft explains
[how to change it](https://learn.microsoft.com/windows/wsl/wsl-config).

**Check:** `uname -s` in the Ubuntu window prints `Linux`.

## Step 1: Basic tools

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

## Step 2: Choose where the models run

| Choice | Best for | What to do |
|---|---|---|
| **A. This computer** | A computer with enough memory. Free, and private. | Step 2A |
| **B. Someone else's computer** | You got a code from a person who shares their models. Free. | [Step 2B](#step-2b-shared-models-through-tailscale) |
| **C. A cloud model** | No strong computer, no code. Claude is billed per use; Copilot uses your plan. | Skip to step 3 |

### Step 2A: Local models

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

### Smaller models for a normal laptop

If the models above don't fit, download one small model instead (about 7 GB):

```sh
ollama pull qwen3.5:9b
```

👤 After step 4, open **Settings** and choose it for **every** agent, for *Research tasks* and, if you need them, *Coding tasks*. With one model
for all, the agents are more likely to miss each other's mistakes.

**Check:** no agent in Settings says its model is *not available*.

### Step 2B: Shared models, through Tailscale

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

## Step 3: The app

```sh
uv tool install --force --refresh-package agentteam --python 3.12 "agentteam @ https://github.com/fxellence-dev/parlygon/releases/latest/download/agentteam.tar.gz"
uv tool update-shell
```

Open a **new** Terminal window afterwards, so it finds the command.

**Check:** `uv tool list` shows `agentteam` with a version, and `agentteam --help` prints the commands.

## Step 4: Start it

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

## Step 5: Connect keys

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

## Step 6 (optional): The sandbox for coding tasks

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

## Step 7: Final check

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

## Uninstall

```sh
uv tool uninstall agentteam
```

This keeps your runs and settings. The commands below **delete them for good**, so save the reports you want to keep first:

```sh
rm -rf ~/.agentteam ~/.config/agentteam
```

Only if you set up the sandbox on a Mac: `colima delete --profile agentteam`. Models are large; remove each with `ollama rm <name>`.

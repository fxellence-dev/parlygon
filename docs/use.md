[← Parlygon](../README.md)

# Use Parlygon

<p align="center"><img src="report.png" alt="A finished research run: the team, the steps, and a report about Lisbon" width="85%"></p>

## First run

<p align="center"><img src="home.png" alt="The start page: choose Research something or Change my code, and type your task" width="70%"></p>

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
| *Coding tasks run in a sandbox, and it is not running* | Do [step 6](install.md#step-6-optional-the-sandbox-for-coding-tasks) again. |
| *Could not install dependencies* | The project's own tests or libraries fail before any agent starts. Make its tests pass first. |
| Your project is not in the list | See the three points in [First run](#first-run). |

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

## Photo credits

Photos in the picture above and in the moving demo: <a href="https://commons.wikimedia.org/wiki/File:Castelo_Sao_Jorge_Lisboa_1.JPG">São Jorge Castle</a>, unknown author, CC BY-SA 2.0 ·
<a href="https://commons.wikimedia.org/wiki/File:1502_legte_K%C3%B6nig_Manuel_I._den_Grundstein_f%C3%BCr_das_Hieronymus_Kloster_in_Lissabon._06.jpg">Jerónimos Monastery</a>, Holger Uwe Schmitt, CC BY-SA 4.0 ·
<a href="https://commons.wikimedia.org/wiki/File:Torre_Bel%C3%A9m_April_2009-4a.jpg">Belém Tower</a>, Alvesgaspar, CC BY-SA 3.0 ·
<a href="https://commons.wikimedia.org/wiki/File:Convento_da_Madre_de_Deus_-_Lisboa_-_Portugal_(46913633574).jpg">National Tile Museum</a>, Vitor Oliveira, CC BY-SA 2.0 ·
<a href="https://commons.wikimedia.org/wiki/File:Lisbon_alfalma.jpg">Alfama</a>, Arne Müseler, CC BY-SA 3.0 de · Map: © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors

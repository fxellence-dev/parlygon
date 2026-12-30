[← Parlygon](../README.md)

# How it works, and how it keeps you safe

<p align="center"><img src="how.png" alt="Plan, you decide, work, doubt, you decide" width="100%"></p>

## The steps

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

[← Parlygon](../README.md)

# Development

```sh
git clone https://github.com/fxellence-dev/parlygon.git
cd parlygon
mkdir -p .runs
uv sync
uv run agentteam app
```

A checkout keeps its runs in `.runs` and lists the projects next to its own folder. Its sandbox needs that folder mounted, so use
`--mount "$PWD/.runs:w"` in the `colima start` command of [step 6](install.md#step-6-optional-the-sandbox-for-coding-tasks).

```sh
uv run ruff check .
uv run pytest -m "not docker"
uv run pytest -m docker          # needs the sandbox
uv build --wheel                 # an install file in dist/
```

**Release:** the install command always gives the latest release, not the newest code. To make one, set the new version, commit,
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

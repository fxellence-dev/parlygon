"""One entry per supported stack. Adding a stack means adding an entry here plus eval cases."""

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Stack:
    name: str
    manifests: tuple[str, ...]  # any one present selects the stack; all are part of the image key
    base_image: str
    fetch: str  # runs with network, on the user's original code only
    test: str  # runs offline, on agent-written code
    test_path: re.Pattern
    test_hint: str


STACKS = [
    Stack(
        name="java",
        manifests=("pom.xml",),
        base_image="maven:3.9-eclipse-temurin-21",
        # Running the real tests is what makes Maven download the Surefire JUnit provider.
        fetch="mvn -q -B dependency:go-offline && mvn -q -B test",
        test="mvn -o -q -B test",
        test_path=re.compile(r"(^|/)src/test/"),
        test_hint="JUnit tests under src/test/java, class names ending in Test, matching the existing JUnit version",
    ),
    Stack(
        name="python",
        manifests=("pyproject.toml", "requirements.txt"),
        base_image="python:3.12-slim",
        fetch=(
            "python -m venv ~/venv && . ~/venv/bin/activate && pip install -q pytest"
            " && if [ -f requirements.txt ]; then pip install -q -r requirements.txt; fi"
            " && if grep -qs '^\\[project\\]' pyproject.toml; then pip install -q -e '.[dev,test]'; fi"
        ),
        test=". ~/venv/bin/activate && python -m pytest -q -p no:cacheprovider",
        test_path=re.compile(r"(^|/)(tests?/|test_[^/]*\.py$|[^/]*_test\.py$)"),
        test_hint="pytest tests in files named test_*.py, next to the existing tests",
    ),
]


def detect(repo: Path) -> Stack:
    for stack in STACKS:
        if any((repo / m).is_file() for m in stack.manifests):
            return stack
    raise ValueError("Unsupported repo: no pom.xml, pyproject.toml or requirements.txt at its root")


def by_name(name: str) -> Stack:
    return next(s for s in STACKS if s.name == name)

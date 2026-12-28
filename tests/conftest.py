import shutil
import subprocess
from pathlib import Path

import pytest

from agentteam import settings


@pytest.fixture(autouse=True)
def own_settings(tmp_path, monkeypatch):
    """Never the user's own file or keys."""
    monkeypatch.setattr(settings, "FILE", tmp_path / "config" / "settings.json")
    for name in settings.KEYS.values():
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def demo(tmp_path):
    def make(stack):
        repo = tmp_path / f"{stack}-demo"
        shutil.copytree(Path(__file__).parent / "fixtures" / repo.name, repo)
        for args in (["init", "-qb", "main"], ["add", "-A"], ["commit", "-qm", "start"]):
            subprocess.run(
                ["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                check=True,
            )
        return repo

    return make

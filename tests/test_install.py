from pathlib import Path

import pytest

from agentteam import sandbox, settings


def test_an_installed_copy_keeps_its_runs_outside_the_package(tmp_path):
    assert settings.runs_folder(tmp_path) == Path.home() / ".agentteam" / "runs"
    (tmp_path / "pyproject.toml").touch()
    assert settings.runs_folder(tmp_path) == tmp_path / ".runs"


def test_a_missing_sandbox_says_how_to_start_it_safely(tmp_path, monkeypatch):
    monkeypatch.setattr(sandbox, "ENV", {"PATH": str(tmp_path)})
    with pytest.raises(RuntimeError, match="--mount"):
        sandbox.check_ready()

"""Hooks receive JSON on stdin and answer with their exit code."""

import json
import os
import subprocess
from pathlib import Path

import pytest

HOOKS = Path(__file__).parent.parent / "plugins/kit/hooks"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude/kit.env").write_text("KIT_BASE=main\n")
    (tmp_path / "app.py").write_text("x = 1\n")
    (tmp_path / "café.py").write_text("x = 1\n")
    identity = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], [*identity, "commit", "-qm", "x"]):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)
    return tmp_path


def run_hook(hook: str, project: Path, payload: dict) -> tuple[int, str]:
    r = subprocess.run(
        ["bash", str(HOOKS / hook)],
        cwd=project,
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=False,
    )
    return r.returncode, r.stderr


@pytest.mark.parametrize("name", ["app.py", "café.py"])
@pytest.mark.parametrize("bypass", ["# no" + "qa", "pytest." + "skip('x')"])
def test_bypass_is_reported(project: Path, name: str, bypass: str) -> None:
    (project / name).write_text(f"x = 2  {bypass}\n")
    code, error = run_hook("check.sh", project, {})
    assert code == 2 and name in error
    assert run_hook("check.sh", project, {"stop_hook_active": True})[0] == 0


def test_nothing_to_report(project: Path) -> None:
    (project / "café.py").write_text("x = 2\n")
    assert run_hook("check.sh", project, {}) == (0, "")


def test_related_tests_of_an_accented_file(project: Path) -> None:
    (project / "test_café.py").write_text("def test_a():\n    assert False\n")
    subprocess.run(["git", "add", "-A"], cwd=project, check=True)
    r = subprocess.run(
        ["bash", str(HOOKS / "pytest-related.sh"), "café.py"],
        cwd=project,
        env={**os.environ, "PYTEST_CMD": "echo ran"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert "ran test_café.py" in r.stdout

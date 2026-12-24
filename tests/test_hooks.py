"""Les hooks reçoivent le JSON de Claude Code sur stdin et répondent par leur code de sortie."""

import json
import os
import subprocess
from pathlib import Path

import pytest

HOOKS = Path(__file__).parent.parent / "plugins/kit/hooks"


@pytest.fixture
def projet(tmp_path: Path) -> Path:
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude/kit.env").write_text("KIT_BASE=main\n")
    (tmp_path / "app.py").write_text("x = 1\n")
    (tmp_path / "création.py").write_text("x = 1\n")
    identite = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], [*identite, "commit", "-qm", "x"]):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)
    return tmp_path


def lancer(hook: str, projet: Path, entree: dict) -> tuple[int, str]:
    r = subprocess.run(
        ["bash", str(HOOKS / hook)],
        cwd=projet,
        input=json.dumps(entree),
        capture_output=True,
        text=True,
        check=False,
    )
    return r.returncode, r.stderr


@pytest.mark.parametrize("nom", ["app.py", "création.py"])
@pytest.mark.parametrize("saut", ["# no" + "qa", "pytest." + "skip('x')"])
def test_contournement_signale(projet: Path, nom: str, saut: str) -> None:
    (projet / nom).write_text(f"x = 2  {saut}\n")
    code, erreur = lancer("check.sh", projet, {})
    assert code == 2 and nom in erreur
    assert lancer("check.sh", projet, {"stop_hook_active": True})[0] == 0


def test_rien_a_signaler(projet: Path) -> None:
    (projet / "création.py").write_text("x = 2\n")
    assert lancer("check.sh", projet, {}) == (0, "")


def test_tests_lies_a_un_fichier_accentue(projet: Path) -> None:
    (projet / "test_création.py").write_text("def test_a():\n    assert False\n")
    subprocess.run(["git", "add", "-A"], cwd=projet, check=True)
    r = subprocess.run(
        ["bash", str(HOOKS / "pytest-related.sh"), "création.py"],
        cwd=projet,
        env={**os.environ, "PYTEST_CMD": "echo lancé"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert "lancé test_création.py" in r.stdout

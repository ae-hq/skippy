"""Les hooks reçoivent le JSON de Claude Code sur stdin et répondent par leur code de sortie."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

HOOKS = Path(__file__).parent.parent / "plugins/kit/hooks"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}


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


def lancer(hook: str, projet: Path, entree: dict, **env: str) -> tuple[int, str]:
    r = subprocess.run(
        ["bash", str(HOOKS / hook)],
        cwd=projet,
        env={**ENV, **env},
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


def agent(type_: str | None = None, model: str | None = None, **autres: str) -> dict:
    """L'entrée que Claude Code 2.1.358 envoie pour l'outil Agent."""
    appel = {"description": "Chercher", "prompt": "Où est la TVA ?", "run_in_background": False}
    if type_:
        appel["subagent_type"] = type_
    if model:
        appel["model"] = model
    return {
        "session_id": "s",
        "transcript_path": "/tmp/t.jsonl",
        "permission_mode": "default",
        "hook_event_name": "PreToolUse",
        "tool_name": "Agent",
        "tool_input": appel,
        "tool_use_id": "toolu_1",
        **autres,
    }


@pytest.mark.parametrize("type_", ["general-purpose", "claude", "Explore", None])
def test_generaliste_sans_modele_refuse(projet: Path, type_: str | None) -> None:
    code, erreur = lancer("guard-agent.sh", projet, agent(type_))
    assert code == 2 and "kit:eclaireur" in erreur
    assert lancer("guard-agent.sh", projet, agent(type_, "haiku")) == (0, "")


@pytest.mark.parametrize("type_", ["fork", "Plan", "kit:codeur", "mon-agent"])
def test_agent_deja_regle_accepte(projet: Path, type_: str) -> None:
    assert lancer("guard-agent.sh", projet, agent(type_)) == (0, "")


def test_agent_accepte_hors_de_la_conversation(projet: Path) -> None:
    imbrique = agent("general-purpose", agent_id="a1", agent_type="general-purpose")
    assert lancer("guard-agent.sh", projet, imbrique) == (0, "")


@pytest.mark.parametrize("reglage", ["CLAUDE_CODE_SUBAGENT_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL_FORCE"])
def test_agent_accepte_si_modele_deja_choisi(projet: Path, reglage: str) -> None:
    assert lancer("guard-agent.sh", projet, agent(), **{reglage: "1"}) == (0, "")


def test_inherit_ne_choisit_pas_de_modele(projet: Path) -> None:
    code, _ = lancer("guard-agent.sh", projet, agent(), CLAUDE_CODE_SUBAGENT_MODEL="inherit")
    assert code == 2


@pytest.mark.parametrize("hook", ["guard-agent.sh", "guard.sh", "guard-bash.sh", "check.sh"])
def test_inactif_sans_kit_env(projet: Path, hook: str) -> None:
    (projet / ".claude/kit.env").unlink()
    entree = agent()
    entree["tool_input"] |= {"file_path": str(projet / "CLAUDE.md"), "command": "rm CLAUDE.md"}
    (projet / "app.py").write_text("x = 2  # no" + "qa\n")
    assert lancer(hook, projet, entree) == (0, "")


@pytest.mark.parametrize("outil", ["jq", "python3", "node", None])
def test_lecture_du_json_avec_chaque_outil(projet: Path, tmp_path_factory, outil: str | None) -> None:
    """Sans aucun lecteur de JSON, le hook laisse passer au lieu de tout bloquer."""
    if outil and not shutil.which(outil):
        pytest.skip(f"{outil} absent")  # kit-allow: outil absent de la machine
    bin_ = tmp_path_factory.mktemp("bin")
    for nom in ["bash", "git", "cat", "dirname", outil]:
        if nom:
            (bin_ / nom).symlink_to(shutil.which(nom))
    code, _ = lancer("guard-agent.sh", projet, agent("general-purpose"), PATH=str(bin_))
    assert code == (2 if outil else 0)
    assert lancer("guard-agent.sh", projet, agent("fork"), PATH=str(bin_))[0] == 0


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

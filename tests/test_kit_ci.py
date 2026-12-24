"""Le garde-fou de la CI doit bloquer ce qu'il promet de bloquer."""

import re
import subprocess
from pathlib import Path

import pytest

KIT = Path(__file__).parent.parent / "plugins/kit"
SCRIPT = KIT / "ci/kit-ci.sh"
SAUT = "@pytest.mark." + "skip"
REGLES = r"""
CODE_EXT_REGEX='\.py$'
PROTECTED_PATHS='^REGLES\.md$'
MIGRATIONS_REGEX='(^|/)migrations/[^/]+\.sql$'
INVARIANTS_FILE="INVARIANTS.md"
"""


@pytest.fixture
def depot(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    for nom, texte in {
        ".claude/kit.env": REGLES,
        ".github/workflows/ci.yml": "name: CI\njobs: {}\n",
        "INVARIANTS.md": "- **A1.** jamais\n- **A2.** toujours\n",
        "REGLES.md": "règle\n",
        "migrations/001_init.sql": "create table a();\n",
        "migrations/002_création.sql": "create table b();\n",
        "app.py": "x = 1\n",
    }.items():
        ecrire(tmp_path, nom, texte)
    commit(tmp_path)
    git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    return tmp_path


def git(d: Path, *a: str) -> None:
    identite = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", *identite, *a], cwd=d, check=True, capture_output=True)


def commit(d: Path) -> None:
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "x")


def ecrire(d: Path, nom: str, texte: str) -> None:
    (d / nom).parent.mkdir(parents=True, exist_ok=True)
    (d / nom).write_text(texte)


def controler(d: Path, base: str = "main") -> tuple[int, str]:
    r = subprocess.run(
        ["bash", str(SCRIPT), base], cwd=d, capture_output=True, text=True, check=False
    )
    return r.returncode, r.stdout


def test_changement_normal_accepte(depot: Path) -> None:
    ecrire(depot, "app.py", "x = 2\n")
    ecrire(depot, "INVARIANTS.md", "- **A1.** jamais\n- **A2.** toujours\n- **A3.** en plus\n")
    ecrire(depot, "migrations/003_suite.sql", "create table c();\n")
    commit(depot)
    assert controler(depot) == (0, "")


@pytest.mark.parametrize("nom", ["001_init.sql", "002_création.sql"])
def test_migration_figee(depot: Path, nom: str) -> None:
    ecrire(depot, f"migrations/{nom}", "drop table a;\n")
    commit(depot)
    code, sortie = controler(depot)
    assert code == 1 and nom in sortie


def test_la_pr_ne_change_pas_ses_propres_regles(depot: Path) -> None:
    ecrire(depot, ".claude/kit.env", "MIGRATIONS_REGEX=''\n")
    (depot / "migrations/001_init.sql").unlink()
    commit(depot)
    assert controler(depot)[0] == 1


def test_invariant_retire(depot: Path) -> None:
    ecrire(depot, "INVARIANTS.md", "- **A1.** jamais\n")
    commit(depot)
    assert controler(depot)[0] == 1


def test_invariant_reformule_signale(depot: Path) -> None:
    ecrire(depot, "INVARIANTS.md", "- **A1.** jamais, sans exception\n- **A2.** toujours\n")
    commit(depot)
    code, sortie = controler(depot)
    assert code == 0 and "reformulé" in sortie


def test_fichier_d_invariants_renomme(depot: Path) -> None:
    (depot / "INVARIANTS.md").rename(depot / "vieux.md")
    commit(depot)
    assert controler(depot)[0] == 1


def test_fichier_protege_renomme_signale(depot: Path) -> None:
    (depot / ".github/workflows/ci.yml").rename(depot / "ancien.txt")
    commit(depot)
    code, sortie = controler(depot)
    assert code == 0 and "::warning file=.github/workflows/ci.yml" in sortie


def test_test_desactive_sans_raison(depot: Path) -> None:
    ecrire(depot, "test_app.py", f"import pytest\n\n\n{SAUT}\ndef test_a(): ...\n")
    commit(depot)
    code, sortie = controler(depot)
    assert code == 1 and "file=test_app.py,line=4" in sortie


def test_test_desactive_avec_raison_signale(depot: Path) -> None:
    ecrire(depot, "test_app.py", f"{SAUT}  # kit-allow: panne connue\ndef test_a(): ...\n")
    commit(depot)
    code, sortie = controler(depot)
    assert code == 0 and "Exception kit-allow" in sortie


def test_base_introuvable_bloque(depot: Path) -> None:
    assert controler(depot, "inconnue")[0] == 1


@pytest.mark.parametrize("marque", ["- ", "1. "])
def test_invariant_sans_numero_retire(depot: Path, marque: str) -> None:
    ecrire(depot, "INVARIANTS.md", f"{marque}jamais\n{marque}toujours\n")
    commit(depot)
    git(depot, "update-ref", "refs/remotes/origin/main", "HEAD")
    ecrire(depot, "INVARIANTS.md", f"{marque}jamais\n{marque}toujours, sauf exception\n")
    commit(depot)
    code, sortie = controler(depot)
    assert code == 0 and "reformulé" in sortie
    ecrire(depot, "INVARIANTS.md", f"{marque}jamais\n")
    commit(depot)
    assert controler(depot)[0] == 1


def test_premiere_pr_sans_regles_sur_la_base(depot: Path) -> None:
    git(depot, "rm", "-q", ".claude/kit.env")
    commit_vide = ["commit", "-q", "--allow-empty", "-m", "x"]
    git(depot, *commit_vide)
    git(depot, "update-ref", "refs/remotes/origin/main", "HEAD")
    ecrire(depot, ".claude/kit.env", REGLES)
    (depot / "migrations/001_init.sql").unlink()
    commit(depot)
    assert controler(depot)[0] == 1


def test_memes_listes_que_les_hooks() -> None:
    def motif(fichier: str, debut: str) -> str:
        trouve = re.search(rf"^{re.escape(debut)}(.*)$", (KIT / fichier).read_text(), re.M)
        assert trouve, debut
        return trouve[1]

    assert motif("ci/kit-ci.sh", "default=") == motif("hooks/lib.sh", "KIT_PROTECTED_DEFAULT=")
    assert motif("ci/kit-ci.sh", "bypass=") == motif("hooks/check.sh", "bypass_re=")

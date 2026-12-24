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
        return trouve[1].split(" # kit-allow:")[0]

    assert motif("ci/kit-ci.sh", "default=") == motif("hooks/lib.sh", "KIT_PROTECTED_DEFAULT=")
    assert motif("ci/kit-ci.sh", "bypass=") == motif("hooks/check.sh", "bypass_re=")
    assert motif("ci/kit-ci.sh", "config=") == motif("hooks/check.sh", "config_re=")


def test_invariant_sans_numero_retire_parmi_des_numerotes(depot: Path) -> None:
    ecrire(depot, "INVARIANTS.md", "- **A1.** jamais\n- toujours\n")
    commit(depot)
    git(depot, "update-ref", "refs/remotes/origin/main", "HEAD")
    ecrire(depot, "INVARIANTS.md", "- **A1.** jamais\n")
    commit(depot)
    assert controler(depot)[0] == 1


def test_invariant_retire_sans_liste(depot: Path) -> None:
    ecrire(depot, "INVARIANTS.md", "## Jamais\n\n## Toujours\n")
    commit(depot)
    git(depot, "update-ref", "refs/remotes/origin/main", "HEAD")
    ecrire(depot, "INVARIANTS.md", "## Jamais\n")
    commit(depot)
    assert controler(depot)[0] == 1


def test_base_avancee_depuis_la_pr(depot: Path) -> None:
    """Un invariant ajouté sur la base après le départ de la PR n'est pas « retiré » par elle."""
    git(depot, "switch", "-q", "-c", "pr")
    ecrire(depot, "app.py", "x = 2\n")
    commit(depot)
    git(depot, "switch", "-q", "main")
    ecrire(depot, "INVARIANTS.md", "- **A1.** jamais\n- **A2.** toujours\n- **A3.** nouveau\n")
    commit(depot)
    git(depot, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(depot, "switch", "-q", "pr")
    assert controler(depot) == (0, "")


def test_verification_desactivee_hors_des_extensions_de_code(depot: Path) -> None:
    ecrire(depot, "Page.vue", "// @ts-" + "ignore\n")
    commit(depot)
    assert controler(depot)[0] == 1


def test_exception_signalee_hors_du_code_mais_pas_dans_la_doc(depot: Path) -> None:
    ecrire(depot, "pyproject.toml", "addopts = '--deselect x'  # kit-allow: instable\n")
    ecrire(depot, "README.md", "Écris `kit-allow: raison` sur la ligne, pas # no" + "qa.\n")
    commit(depot)
    code, sortie = controler(depot)
    assert code == 0 and "file=pyproject.toml,line=1::Exception" in sortie and "README" not in sortie


def test_script_de_test_change_signale(depot: Path) -> None:
    ecrire(depot, "package.json", '{\n  "scripts": {\n    "test": "true"\n  }\n}\n')
    commit(depot)
    code, sortie = controler(depot)
    assert code == 0 and "::warning file=package.json,line=3" in sortie


def test_gitattributes_ne_cache_pas_les_lignes(depot: Path) -> None:
    ecrire(depot, ".gitattributes", "*.py -diff\n")
    ecrire(depot, "test_app.py", f"{SAUT}\ndef test_a(): ...\n")
    commit(depot)
    assert controler(depot)[0] == 1


def test_regles_qui_citent_kit_hooks(depot: Path) -> None:
    ecrire(depot, ".claude/kit.env", REGLES + 'TEST_RELATED_CMD="bash $KIT_HOOKS/pytest-related.sh"\n')
    commit(depot)
    git(depot, "update-ref", "refs/remotes/origin/main", "HEAD")
    assert controler(depot) == (0, "")


def test_le_script_s_installe_sans_se_bloquer(depot: Path) -> None:
    ecrire(depot, ".github/kit/kit-ci.sh", SCRIPT.read_text())
    ecrire(depot, ".github/workflows/kit.yml", (KIT / "ci/kit-ci.yml").read_text())
    commit(depot)
    assert controler(depot)[0] == 0


def test_ce_depot_cherche_les_cles_comme_le_kit() -> None:
    def etape(fichier: Path) -> str:
        return fichier.read_text().split("      # Every commit of the PR")[1]

    ici = KIT.parent.parent / ".github/workflows/ci.yml"
    assert etape(ici) == etape(KIT / "ci/kit-ci.yml")

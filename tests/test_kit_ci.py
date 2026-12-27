"""The CI check must block what it promises to block."""

import re
import subprocess
from pathlib import Path

import pytest

KIT = Path(__file__).parent.parent / "plugins/kit"
SCRIPT = KIT / "ci/kit-ci.sh"
SKIP = "@pytest.mark." + "skip"
RULES = r"""
CODE_EXT_REGEX='\.py$'
PROTECTED_PATHS='^RULES\.md$'
MIGRATIONS_REGEX='(^|/)migrations/[^/]+\.sql$'
INVARIANTS_FILE="INVARIANTS.md"
"""


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    for name, text in {
        ".claude/kit.env": RULES,
        ".github/workflows/ci.yml": "name: CI\njobs: {}\n",
        "INVARIANTS.md": "- **A1.** never\n- **A2.** always\n",
        "RULES.md": "rule\n",
        "migrations/001_init.sql": "create table a();\n",
        "migrations/002_café.sql": "create table b();\n",
        "app.py": "x = 1\n",
    }.items():
        write(tmp_path, name, text)
    commit(tmp_path)
    git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    return tmp_path


def git(d: Path, *a: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", *identity, *a], cwd=d, check=True, capture_output=True)


def commit(d: Path) -> None:
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "x")


def write(d: Path, name: str, text: str) -> None:
    (d / name).parent.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(text)


def run_check(d: Path, base: str = "main") -> tuple[int, str]:
    r = subprocess.run(
        ["bash", str(SCRIPT), base], cwd=d, capture_output=True, text=True, check=False
    )
    return r.returncode, r.stdout


def test_normal_change_passes(repo: Path) -> None:
    write(repo, "app.py", "x = 2\n")
    write(repo, "INVARIANTS.md", "- **A1.** never\n- **A2.** always\n- **A3.** one more\n")
    write(repo, "migrations/003_next.sql", "create table c();\n")
    commit(repo)
    assert run_check(repo) == (0, "")


@pytest.mark.parametrize("name", ["001_init.sql", "002_café.sql"])
def test_frozen_migration(repo: Path, name: str) -> None:
    write(repo, f"migrations/{name}", "drop table a;\n")
    commit(repo)
    code, output = run_check(repo)
    assert code == 1 and name in output


def test_pr_does_not_change_its_own_rules(repo: Path) -> None:
    write(repo, ".claude/kit.env", "MIGRATIONS_REGEX=''\n")
    (repo / "migrations/001_init.sql").unlink()
    commit(repo)
    assert run_check(repo)[0] == 1


def test_removed_invariant(repo: Path) -> None:
    write(repo, "INVARIANTS.md", "- **A1.** never\n")
    commit(repo)
    assert run_check(repo)[0] == 1


def test_reworded_invariant_is_reported(repo: Path) -> None:
    write(repo, "INVARIANTS.md", "- **A1.** never, without exception\n- **A2.** always\n")
    commit(repo)
    code, output = run_check(repo)
    assert code == 0 and "reworded" in output


def test_renamed_invariants_file(repo: Path) -> None:
    (repo / "INVARIANTS.md").rename(repo / "old.md")
    commit(repo)
    assert run_check(repo)[0] == 1


def test_renamed_protected_file_is_reported(repo: Path) -> None:
    (repo / ".github/workflows/ci.yml").rename(repo / "old.txt")
    commit(repo)
    code, output = run_check(repo)
    assert code == 0 and "::warning file=.github/workflows/ci.yml" in output


def test_disabled_test_without_reason(repo: Path) -> None:
    write(repo, "test_app.py", f"import pytest\n\n\n{SKIP}\ndef test_a(): ...\n")
    commit(repo)
    code, output = run_check(repo)
    assert code == 1 and "file=test_app.py,line=4" in output


def test_disabled_test_with_reason_is_reported(repo: Path) -> None:
    write(repo, "test_app.py", f"{SKIP}  # kit-allow: known failure\ndef test_a(): ...\n")
    commit(repo)
    code, output = run_check(repo)
    assert code == 0 and "kit-allow exception" in output


@pytest.mark.parametrize(
    ("name", "line"),
    [("a_test.go", "\tt.Sk" + 'ip("later")'), ("a.go", "x() //no" + "lint"), ("a.py", "# ruff: no" + "qa")],
)
def test_disabled_check_in_python_and_go(repo: Path, name: str, line: str) -> None:
    write(repo, name, f"{line}\n")
    commit(repo)
    code, output = run_check(repo)
    assert code == 1 and f"file={name},line=1" in output
    write(repo, name, f"{line} // kit-allow: known\n")
    commit(repo)
    code, output = run_check(repo)
    assert code == 0 and "kit-allow exception" in output


def test_changed_go_lint_settings_are_reported(repo: Path) -> None:
    write(repo, ".golangci.yml", "version: '2'\n")
    commit(repo)
    code, output = run_check(repo)
    assert code == 0 and "::warning file=.golangci.yml" in output


@pytest.mark.parametrize("line", ['LINT_CMD="ruff', "PROTECTED_PATHS='('"])
def test_mistake_in_kit_env(repo: Path, line: str) -> None:
    write(repo, ".claude/kit.env", f"{RULES}{line}\n")
    commit(repo)
    code, output = run_check(repo)
    assert code == 1 and "::error file=.claude/kit.env::Mistake" in output
    # Already on the base: the PR that repairs it can go through.
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    write(repo, ".claude/kit.env", RULES)
    commit(repo)
    code, output = run_check(repo)
    assert code == 0 and "::warning file=.claude/kit.env::Mistake in the kit.env of main" in output


def test_missing_base_fails(repo: Path) -> None:
    assert run_check(repo, "unknown")[0] == 1


@pytest.mark.parametrize("marker", ["- ", "1. "])
def test_removed_unnumbered_invariant(repo: Path, marker: str) -> None:
    write(repo, "INVARIANTS.md", f"{marker}never\n{marker}always\n")
    commit(repo)
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    write(repo, "INVARIANTS.md", f"{marker}never\n{marker}always, with one exception\n")
    commit(repo)
    code, output = run_check(repo)
    assert code == 0 and "reworded" in output
    write(repo, "INVARIANTS.md", f"{marker}never\n")
    commit(repo)
    assert run_check(repo)[0] == 1


def test_first_pr_when_the_base_has_no_rules(repo: Path) -> None:
    git(repo, "rm", "-q", ".claude/kit.env")
    empty_commit = ["commit", "-q", "--allow-empty", "-m", "x"]
    git(repo, *empty_commit)
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    write(repo, ".claude/kit.env", RULES)
    (repo / "migrations/001_init.sql").unlink()
    commit(repo)
    assert run_check(repo)[0] == 1


def test_same_lists_as_the_hooks() -> None:
    def pattern(file: str, prefix: str) -> str:
        found = re.search(rf"^{re.escape(prefix)}(.*)$", (KIT / file).read_text(), re.M)
        assert found, prefix
        return found[1].split(" # kit-allow:")[0]

    assert pattern("ci/kit-ci.sh", "default=") == pattern("hooks/lib.sh", "KIT_PROTECTED_DEFAULT=")
    assert pattern("ci/kit-ci.sh", "bypass=") == pattern("hooks/check.sh", "bypass_re=")
    assert pattern("ci/kit-ci.sh", "config=") == pattern("hooks/check.sh", "config_re=")


def test_same_kit_env_check_as_the_hooks() -> None:
    def function(file: str) -> str:
        return (KIT / file).read_text().split("kit_env_problem() {")[1].split("\n}\n")[0]

    assert function("ci/kit-ci.sh") == function("hooks/lib.sh")


def test_removed_unnumbered_invariant_among_numbered_ones(repo: Path) -> None:
    write(repo, "INVARIANTS.md", "- **A1.** never\n- always\n")
    commit(repo)
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    write(repo, "INVARIANTS.md", "- **A1.** never\n")
    commit(repo)
    assert run_check(repo)[0] == 1


def test_removed_invariant_without_a_list(repo: Path) -> None:
    write(repo, "INVARIANTS.md", "## Never\n\n## Always\n")
    commit(repo)
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    write(repo, "INVARIANTS.md", "## Never\n")
    commit(repo)
    assert run_check(repo)[0] == 1


def test_base_moved_since_the_pr_started(repo: Path) -> None:
    """An invariant added to the base after the PR started was not removed by the PR."""
    git(repo, "switch", "-q", "-c", "pr")
    write(repo, "app.py", "x = 2\n")
    commit(repo)
    git(repo, "switch", "-q", "main")
    write(repo, "INVARIANTS.md", "- **A1.** never\n- **A2.** always\n- **A3.** new one\n")
    commit(repo)
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(repo, "switch", "-q", "pr")
    assert run_check(repo) == (0, "")


def test_disabled_check_outside_code_extensions(repo: Path) -> None:
    write(repo, "Page.vue", "// @ts-" + "ignore\n")
    commit(repo)
    assert run_check(repo)[0] == 1


def test_exception_is_reported_outside_code_but_not_in_docs(repo: Path) -> None:
    write(repo, "pyproject.toml", "addopts = '--deselect x'  # kit-allow: flaky\n")
    write(repo, "README.md", "Write `kit-allow: reason` on the line, not # no" + "qa.\n")
    commit(repo)
    code, output = run_check(repo)
    assert code == 0 and "file=pyproject.toml,line=1::kit-allow exception" in output and "README" not in output


def test_changed_test_script_is_reported(repo: Path) -> None:
    write(repo, "package.json", '{\n  "scripts": {\n    "test": "true"\n  }\n}\n')
    commit(repo)
    code, output = run_check(repo)
    assert code == 0 and "::warning file=package.json,line=3" in output


def test_gitattributes_does_not_hide_lines(repo: Path) -> None:
    write(repo, ".gitattributes", "*.py -diff\n")
    write(repo, "test_app.py", f"{SKIP}\ndef test_a(): ...\n")
    commit(repo)
    assert run_check(repo)[0] == 1


def test_rules_that_mention_kit_hooks(repo: Path) -> None:
    write(repo, ".claude/kit.env", RULES + 'TEST_RELATED_CMD="bash $KIT_HOOKS/pytest-related.sh"\n')
    commit(repo)
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    assert run_check(repo) == (0, "")


def test_script_can_be_installed_without_blocking_itself(repo: Path) -> None:
    write(repo, ".github/kit/kit-ci.sh", SCRIPT.read_text())
    write(repo, ".github/workflows/kit.yml", (KIT / "ci/kit-ci.yml").read_text())
    commit(repo)
    assert run_check(repo)[0] == 0


def test_this_repo_scans_secrets_like_the_kit() -> None:
    def step(file: Path) -> str:
        return file.read_text().split("      # Every commit of the PR")[1]

    here = KIT.parent.parent / ".github/workflows/ci.yml"
    assert step(here) == step(KIT / "ci/kit-ci.yml")

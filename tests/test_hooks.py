"""Hooks receive JSON on stdin and answer with their exit code."""

import json
import os
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

HOOKS = Path(__file__).parent.parent / "plugins/kit/hooks"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}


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


def run_hook(hook: str, project: Path, payload: dict, **env: str) -> tuple[int, str]:
    r = subprocess.run(
        ["bash", str(HOOKS / hook)],
        cwd=project,
        env={**ENV, **env},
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


# Cut in two, so that this file does not disable anything itself.
DISABLED = {
    "a.py": [
        "# ruff: no" + "qa",
        "# flake8: no" + "qa",
        "x = 1  # NO" + "QA",
        "# ruff: file-" + "ignore[F401]",
        "x = 1  # pyright: " + "ignore[reportCall]",
        "# pyright: strict, reportCall=" + "false",
        "# mypy: " + "ignore-errors",
        "# pylint: " + "disable=all",
        "self.skip" + "Test('x')",
        "raise unittest.Skip" + "Test('x')",
        "x = 1  # no" + "sec",
    ],
    "a.go": [
        "x() //no" + "lint:errcheck",
        "x() // #no" + "sec G104",
        "//lint:" + "ignore U1000 later",
    ],
    "a_test.go": [
        "\tt.Sk" + 'ip("later")',
        "\ttb.Sk" + 'ipf("later %d", 1)',
        "\tb.Skip" + "Now()",
        "\ts.T().Sk" + "ip()",
    ],
    "a.test.ts": ["it.sk" + "ip('x', f)"],
}


@pytest.mark.parametrize(("name", "line"), [(n, x) for n, lines in DISABLED.items() for x in lines])
def test_disabled_check_is_reported_in_each_language(project: Path, name: str, line: str) -> None:
    (project / name).write_text(f"{line}\n")
    code, error = run_hook("check.sh", project, {})
    assert code == 2 and f"{name}: +{line}" in error
    comment = "#" if name.endswith(".py") else "//"
    (project / name).write_text(f"{line} {comment} kit-allow: known\n")
    assert run_hook("check.sh", project, {}) == (0, "")


@pytest.mark.parametrize(
    ("name", "line"),
    [
        ("a.go", "reader.Skip(4)"),
        ("a.go", "buf.Skip(n)"),
        ("a.go", "// Skip returns the next token"),
        ("a.py", "# pyright: strict"),
        ("a.py", "# mypy: disallow-untyped-defs"),
        ("a.py", "skip_tests = False"),
        ("a.ts", "const shouldSkipTests = isSkipTest(x)"),
    ],
)
def test_ordinary_line_is_not_reported(project: Path, name: str, line: str) -> None:
    (project / name).write_text(f"{line}\n")
    assert run_hook("check.sh", project, {}) == (0, "")


@pytest.mark.parametrize("name", ["a.ts", "a.py", "a.pyi", "a.go"])
def test_checks_run_for_each_language(project: Path, name: str) -> None:
    (project / ".claude/kit.env").write_text("TYPECHECK_CMD='echo ran; false'\n")
    (project / name).write_text("\n")
    code, error = run_hook("check.sh", project, {})
    assert code == 2 and "Typecheck failed" in error


@pytest.mark.parametrize(
    "name",
    ["pytest.toml", ".pytest.ini", ".mypy.ini", "pyrightconfig.json", ".flake8", ".pylintrc"]
    + ["pylintrc.toml", "api/.golangci.yml", ".golangci.yaml", ".golangci.toml", "staticcheck.conf"],
)
def test_settings_of_each_language_are_protected(project: Path, name: str) -> None:
    edit = {"tool_input": {"file_path": str(project / name)}}
    assert run_hook("guard.sh", project, edit)[0] == 2


@pytest.mark.parametrize(
    "line", ['reportCall = "none"', 'typeCheckingMode = "off"', "extend-exclude = ['a']", "ignore_missing_imports = true"]
)
def test_weaker_python_settings_are_reported(project: Path, line: str) -> None:
    (project / "pyproject.toml").write_text(f"[tool.x]\n{line}\n")
    code, error = run_hook("check.sh", project, {})
    assert code == 2 and line in error


def test_pytest_command_of_kit_env_is_used(project: Path) -> None:
    (project / ".claude/kit.env").write_text(
        "PYTEST_CMD='echo my-runner'\nTEST_OK_CODES=9\nTEST_RELATED_CMD='bash \"$KIT_HOOKS/pytest-related.sh\"'\n"
    )
    (project / "test_new.py").write_text("x = 1\n")
    assert "my-runner test_new.py" in run_hook("check.sh", project, {})[1]


def test_each_command_receives_only_its_files(project: Path) -> None:
    (project / ".claude/kit.env").write_text(
        """lint() { kit_only '\\.py$' echo python -- "$@"; kit_only '\\.ts$' false -- "$@" && kit_only '\\.go$' echo go run -- "$@"; }
LINT_CMD=lint
TEST_OK_CODES=9
"""
    )
    (project / "a b.py").write_text("x = 1\n")
    (project / "a.go").write_text("package a\n")
    lines = run_hook("check.sh", project, {})[1].splitlines()
    assert "python a b.py" in lines and "go run a.go" in lines


def test_go_runs_the_tests_of_dependent_packages(project: Path) -> None:
    if not shutil.which("go"):
        pytest.skip("go is missing")  # kit-allow: tool missing on this machine
    (project / ".claude/kit.env").write_text('TYPECHECK_CMD="go vet ./..."\nTEST_CMD="go test ./..."\n')
    for name, text in {
        "go.mod": "module x\n\ngo 1.21\n",
        "a/a.go": "package a\n\nfunc A() int { return 1 }\n",
        "b/b_test.go": 'package b\n\nimport (\n\t"testing"\n\n\t"x/a"\n)\n\n'
        'func TestB(t *testing.T) {\n\tif a.A() != 1 {\n\t\tt.Fatal("wrong")\n\t}\n}\n',
    }.items():
        (project / name).parent.mkdir(exist_ok=True)
        (project / name).write_text(text)
    assert run_hook("check.sh", project, {}) == (0, "")
    (project / "a/a.go").write_text("package a\n\nfunc A() int { return 2 }\n")
    code, error = run_hook("check.sh", project, {})
    assert code == 2 and "Tests failed" in error and "TestB" in error


BROKEN = {
    'LINT_CMD="ruff': "line 2",
    'LINT_CMD = "ruff check"': "LINT_CMD",
    "PROTECTED_PATHS='('": "PROTECTED_PATHS is not a valid regular expression",
    "CODE_EXT_REGEX='*.[py'": "CODE_EXT_REGEX is not a valid regular expression",
}


@pytest.mark.parametrize(("line", "expected"), BROKEN.items())
def test_mistake_in_kit_env_is_reported(project: Path, line: str, expected: str) -> None:
    (project / ".claude/kit.env").write_text(f"KIT_BASE=main\n{line}\n")
    (project / "app.py").write_text("x = 2\n")
    code, error = run_hook("check.sh", project, {})
    assert code == 2 and expected in error and "Show this message to the user" in error
    # Once per stop, and the guards keep their default list without blocking the rest.
    assert run_hook("check.sh", project, {"stop_hook_active": True})[0] == 0
    for name, answer in {"app.py": 0, "CLAUDE.md": 2}.items():
        assert run_hook("guard.sh", project, {"tool_input": {"file_path": str(project / name)}})[0] == answer


def test_mistake_in_kit_env_is_silent_when_nothing_changed(project: Path) -> None:
    (project / ".claude/kit.env").write_text("PROTECTED_PATHS='('\n")
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "x"], cwd=project, check=True)
    assert run_hook("check.sh", project, {}) == (0, "")


def test_unknown_variable_in_kit_env_does_not_stop_the_checks(project: Path) -> None:
    (project / ".claude/kit.env").write_text('TOOLS="$NOT_SET/bin"\nTYPECHECK_CMD="echo ran; false"\n')
    (project / "app.py").write_text("x = 2\n")
    code, error = run_hook("check.sh", project, {})
    assert code == 2 and "Typecheck failed" in error


def test_nothing_to_report(project: Path) -> None:
    (project / "café.py").write_text("x = 2\n")
    assert run_hook("check.sh", project, {}) == (0, "")


def agent(type_: str | None = None, model: str | None = None, **extra: str) -> dict:
    """The input Claude Code 2.1.358 sends for the Agent tool."""
    call = {"description": "Search", "prompt": "Where is the VAT computed?", "run_in_background": False}
    if type_:
        call["subagent_type"] = type_
    if model:
        call["model"] = model
    return {
        "session_id": "s",
        "transcript_path": "/tmp/t.jsonl",
        "permission_mode": "default",
        "hook_event_name": "PreToolUse",
        "tool_name": "Agent",
        "tool_input": call,
        "tool_use_id": "toolu_1",
        **extra,
    }


@pytest.mark.parametrize("type_", ["general-purpose", "claude", "Explore", None])
def test_generalist_without_model_is_refused(project: Path, type_: str | None) -> None:
    code, error = run_hook("guard-agent.sh", project, agent(type_))
    assert code == 2 and "kit:scout" in error
    assert run_hook("guard-agent.sh", project, agent(type_, "haiku")) == (0, "")


@pytest.mark.parametrize("type_", ["fork", "Plan", "kit:coder", "my-agent"])
def test_agent_with_its_own_model_is_allowed(project: Path, type_: str) -> None:
    assert run_hook("guard-agent.sh", project, agent(type_)) == (0, "")


def test_nested_agent_is_allowed(project: Path) -> None:
    nested = agent("general-purpose", agent_id="a1", agent_type="general-purpose")
    assert run_hook("guard-agent.sh", project, nested) == (0, "")


@pytest.mark.parametrize("setting", ["CLAUDE_CODE_SUBAGENT_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL_FORCE"])
def test_agent_is_allowed_when_a_model_is_already_set(project: Path, setting: str) -> None:
    assert run_hook("guard-agent.sh", project, agent(), **{setting: "1"}) == (0, "")


def test_inherit_does_not_choose_a_model(project: Path) -> None:
    code, _ = run_hook("guard-agent.sh", project, agent(), CLAUDE_CODE_SUBAGENT_MODEL="inherit")
    assert code == 2


@pytest.mark.parametrize("name", ["CLAUDE.local.md", "api/CLAUDE.local.md", ".claude/settings.local.json"])
def test_local_instructions_and_settings_are_protected(project: Path, name: str) -> None:
    edit = {"tool_input": {"file_path": str(project / name)}}
    assert run_hook("guard.sh", project, edit)[0] == 2


def test_local_mode_works_without_committing_kit_env(tmp_path: Path) -> None:
    """In local mode, kit.env is hidden in .git/info/exclude and never committed."""
    identity = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    (tmp_path / "app.py").write_text("x = 1\n")
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], [*identity, "commit", "-qm", "x"]):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)
    (tmp_path / ".git/info/exclude").write_text(".claude/kit.env\nCLAUDE.local.md\n")
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude/kit.env").write_text("KIT_BASE=main\nTYPECHECK_CMD='echo ran; false'\n")
    (tmp_path / "CLAUDE.local.md").write_text("kit lines\n")
    status = subprocess.run(["git", "status", "--short"], cwd=tmp_path, capture_output=True, text=True, check=True)
    assert status.stdout == ""
    # Nothing changed: the checks stay quiet. A changed code file: they run.
    assert run_hook("check.sh", tmp_path, {}) == (0, "")
    (tmp_path / "app.py").write_text("x = 2\n")
    code, error = run_hook("check.sh", tmp_path, {})
    assert code == 2 and "Typecheck failed" in error


@pytest.mark.parametrize("hook", ["guard-agent.sh", "guard.sh", "guard-bash.sh", "check.sh"])
def test_does_nothing_without_kit_env(project: Path, hook: str) -> None:
    (project / ".claude/kit.env").unlink()
    payload = agent()
    payload["tool_input"] |= {"file_path": str(project / "CLAUDE.md"), "command": "rm CLAUDE.md"}
    (project / "app.py").write_text("x = 2  # no" + "qa\n")
    assert run_hook(hook, project, payload) == (0, "")


@pytest.mark.parametrize("tool", ["jq", "python3", "node", None])
def test_json_is_read_with_each_tool(project: Path, tmp_path_factory, tool: str | None) -> None:
    """With no JSON reader at all, the hook lets the call through instead of blocking everything."""
    if tool and not shutil.which(tool):
        pytest.skip(f"{tool} is missing")  # kit-allow: tool missing on this machine
    bin_ = tmp_path_factory.mktemp("bin")
    for name in ["bash", "git", "cat", "dirname", tool]:
        if name:
            (bin_ / name).symlink_to(shutil.which(name))
    code, _ = run_hook("guard-agent.sh", project, agent("general-purpose"), PATH=str(bin_))
    assert code == (2 if tool else 0)
    assert run_hook("guard-agent.sh", project, agent("fork"), PATH=str(bin_))[0] == 0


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


def codex(tool: str, tool_input: dict, cwd: Path) -> dict:
    """The input Codex 0.161.0 sends, recorded in a real session."""
    return {
        "session_id": "s",
        "turn_id": "t",
        "transcript_path": "/tmp/t.jsonl",
        "cwd": str(cwd),
        "hook_event_name": "PreToolUse",
        "model": "gpt-6-luna",
        "permission_mode": "bypassPermissions",
        "tool_name": tool,
        "tool_input": tool_input,
        "tool_use_id": "call_1",
    }


def patch(*lines: str) -> dict:
    return {"command": "\n".join(["*** Begin Patch", *lines, "*** End Patch"])}


@pytest.mark.parametrize(
    "lines",
    [
        ["*** Update File: AGENTS.md", "@@", "-a", "+b"],
        ["*** Add File: ok.txt", "+a", "*** Delete File: ruff.toml"],
        ["*** Update File: app.py", "*** Move to: .codex/config.toml", "@@", "-a", "+b"],
        ["*** Update File: {root}/AGENTS.md", "@@", "-a", "+b"],
    ],
)
def test_codex_patch_to_a_protected_file_is_refused(project: Path, lines: list[str]) -> None:
    edit = patch(*[x.format(root=project.resolve()) for x in lines])
    assert run_hook("guard.sh", project, codex("apply_patch", edit, project.resolve()))[0] == 2
    shell = {"command": f"apply_patch <<'EOF'\n{edit['command']}\nEOF"}
    assert run_hook("guard-bash.sh", project, codex("Bash", shell, project.resolve()))[0] == 2


def test_codex_patch_to_an_ordinary_file_is_allowed(project: Path) -> None:
    # The text of the patch may name a protected file.
    edit = patch("*** Update File: app.py", "@@", "-x = 1", "+x = 'AGENTS.md'", "*** Add File: my file.py", "+y = 1")
    assert run_hook("guard.sh", project, codex("apply_patch", edit, project.resolve())) == (0, "")


def test_codex_patch_from_a_subfolder(project: Path) -> None:
    (project / ".claude/kit.env").write_text("KIT_BASE=main\nMIGRATIONS_REGEX='^db/.*\\.sql$'\nFORMAT_CMD='echo done >>'\n")
    (project / "db").mkdir()
    (project / "db/1.sql").write_text("a\n")
    subprocess.run(["git", "add", "-A"], cwd=project, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"], cwd=project, check=True)
    edit = codex("apply_patch", patch("*** Update File: 1.sql", "@@", "-a", "+b"), (project / "db").resolve())
    assert run_hook("guard.sh", project / "db", edit)[0] == 2
    assert run_hook("format.sh", project / "db", edit) == (0, "")
    assert (project / "db/1.sql").read_text() == "a\ndone\n"


def test_codex_formats_every_file_of_a_patch(project: Path) -> None:
    (project / ".claude/kit.env").write_text("FORMAT_CMD='echo done >>'\n")
    (project / "my file.py").write_text("")
    edit = patch("*** Update File: app.py", "@@", "-a", "+b", "*** Add File: my file.py", "+y", "*** Delete File: old.py")
    assert run_hook("format.sh", project, codex("apply_patch", edit, project.resolve())) == (0, "")
    assert (project / "app.py").read_text().endswith("done\n")
    assert (project / "my file.py").read_text() == "done\n"
    assert not (project / "old.py").exists()


@pytest.mark.parametrize(
    ("extra", "expected"),
    [
        ({"fork_turns": "none"}, 2),
        ({"fork_turns": "none", "agent_type": "explorer"}, 2),
        ({"fork_turns": "none", "agent_type": "kit-scout"}, 0),
        ({"fork_turns": "none", "model": "gpt-6-luna"}, 0),
        ({}, 0),
    ],
)
def test_codex_agent_from_scratch_needs_a_model(project: Path, extra: dict, expected: int) -> None:
    call = codex("collaborationspawn_agent", {"task_name": "search", "message": "x", **extra}, project)
    assert run_hook("guard-agent.sh", project, call)[0] == expected


def test_codex_agents_are_the_same_as_claude_code() -> None:
    kit = HOOKS.parent
    sources = sorted((kit / "agents").glob("*.md"))
    assert [f"kit-{s.stem}" for s in sources] == sorted(f.stem for f in (kit / "codex/agents").glob("*.toml"))
    for source in sources:
        _, front, body = source.read_text().split("---\n", 2)
        fields = dict(line.split(": ", 1) for line in front.splitlines())
        agent_ = tomllib.loads((kit / f"codex/agents/kit-{source.stem}.toml").read_text())
        assert agent_["name"] == f"kit-{source.stem}"
        assert agent_["description"] == fields["description"]
        assert agent_["model_reasoning_effort"] == fields["effort"]
        assert agent_["developer_instructions"].strip() == body.strip()

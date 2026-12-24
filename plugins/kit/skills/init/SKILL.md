---
name: init
description: Sets up the kit on the current project by writing .claude/kit.env (check commands, red zones, migrations) and the kit's CI job. Use when the user wants to enable the kit on a project, or when kit.env is missing.
---

# Set up the kit on a project

The kit does nothing in a project without `.claude/kit.env`. A project carries only this file from the kit, plus the CI job (step 7).

**Plugin folder** (for the scripts and templates mentioned here):

```bash
KIT_DIR="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));print(d.get("plugins",d)["kit@claude-kit"][0]["installPath"])')"
```

1. **Detect the stack.** Read `package.json` and the lockfile (npm, pnpm, yarn, bun), `pyproject.toml` (uv, poetry, pip), `go.mod`, `Cargo.toml`, `pubspec.yaml`. Note the scripts that already exist. Do not install any dependency without agreement.

2. **Choose fast commands.** The end-of-task hook runs them at the end of every task: less than a minute. Prefer tests related to the changed files:
   - Vitest: `npx vitest related --run --passWithNoTests`;
   - Jest: `npx jest --findRelatedTests --passWithNoTests`;
   - pytest: `bash "$KIT_HOOKS/pytest-related.sh"` (`KIT_HOOKS` is set by the hook; the script finds `test_<name>.py` for each changed file and treats "no tests collected" as a success), with `PYTEST_CMD="uv run pytest -q"` if the project uses uv. Never put `pytest` alone in `TEST_RELATED_CMD`: it would receive source files, collect nothing and exit with code 5 at the end of every task.

   An empty command turns its step off.

3. **Run the typecheck once.** If it already fails on the existing code, tell the user: every task would be sent back once for errors it did not cause. Offer to fix it first, or to leave `TYPECHECK_CMD` empty for now.

4. **Ask for the red zones**: money, permissions, auth, secrets, migrations, external effects. Suggest a list based on the code (auth, billing, migrations folders…) and have the user confirm it.

5. **Add to `CLAUDE.md`** (create it if missing), **before writing `kit.env`** (after that, `CLAUDE.md` is protected), in three lines at most and in the language of the file: "Before a PR: `kit:review` skill. A task is done when the kit's checks pass. No test or check is disabled without `kit-allow: reason` on the line."

6. **Write `.claude/kit.env`** last:

```bash
# Read by the kit plugin. An empty command turns its step off.
# Commands marked (files) receive the changed files at the end of the line.
KIT_BASE="main"                       # branch the PRs go to
TYPECHECK_CMD=""                      # whole project
LINT_CMD=""                           # (files)
FORMAT_CMD=""                         # (one file), after each edit, never blocks
TEST_RELATED_CMD=""                   # (files)
TEST_CMD=""                           # when there are no related tests
TEST_OK_CODES="0"                     # accepted exit codes
CODE_EXT_REGEX='\.(ts|tsx|js|jsx|py)$'
RED_ZONES=''                          # path regex: stronger review before a PR
PROTECTED_PATHS=''                    # regex: protected in addition to the default list
MIGRATIONS_REGEX=''                   # regex: a migration already on KIT_BASE can no longer change
INVARIANTS_FILE=''                    # e.g. TESTS_INVARIANTS.md: add to it, never remove from it
```

   The default protected list (`hooks/lib.sh`) covers `CLAUDE.md`, `AGENTS.md`, `.claude/settings*.json`, `kit.env`, the ESLint / Biome / Prettier / tsconfig / Vitest / Jest / Playwright / pytest / ruff / mypy configs, CI and `CODEOWNERS`. `package.json` and `pyproject.toml` are not protected (dependencies change), but the end-of-task hook reports any change to their test and lint scripts, or to their exclusions.

7. **Install the barrier in CI.** Hooks are a net: a session can always get around them. Offer to copy `"$KIT_DIR/ci/kit-ci.sh"` to `.github/kit/` and `"$KIT_DIR/ci/kit-ci.yml"` to `.github/workflows/kit.yml`. The job fails if a PR changes a migration already on the base, removes an invariant, disables a check without `kit-allow: reason` or contains a secret key (Gitleaks), and shows the protected files that changed and the `kit-allow` lines as warnings. Also recommend that the project's own CI runs the same typecheck and tests, and a `CODEOWNERS` file on the red zones.

8. **Verify.** After changing a code file, run `echo '{}' | bash "$KIT_DIR/hooks/check.sh"; echo $?`: 0 if everything passes. Show the output. Add `.claude/review/` to `.gitignore`.

If the project already has hooks from an older kit in `.claude/hooks/`, declared in `.claude/settings.json`, say so: they would run twice. The user removes those entries themselves (protected file).

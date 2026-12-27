---
name: init
description: Sets up the kit on the current project by writing .claude/kit.env (check commands, red zones, migrations) and the kit's CI job. Use when the user wants to enable the kit on a project, or when kit.env is missing.
---

# Set up the kit on a project

The kit does nothing in a project without `.claude/kit.env`. A project carries only this file from the kit, plus the CI job (step 8).

**Plugin folder.** The commands below call it `KIT_DIR`: it is two levels above the folder of this file (it contains `hooks/`, `ci/` and `skills/`). Check that `"$KIT_DIR/hooks/check.sh"` exists before you go on.

**Follow the order.** As soon as `kit.env` exists (step 7), the hooks refuse any change to `CLAUDE.md`, `AGENTS.md`, `.claude/settings.json` and `.codex/config.toml`: finish steps 5 and 6 first.

**In Codex**, the sandbox makes `.codex/` read-only. For step 6, ask to run the command outside the sandbox. If that is refused, give the user the exact commands to run themselves.

1. **Detect the stack.** Read `package.json` and the lockfile (npm, pnpm, yarn, bun), `pyproject.toml` (uv, poetry, pip), `go.mod`, `Cargo.toml`, `pubspec.yaml`. Note the scripts that already exist. Do not install any dependency without agreement.

2. **Choose fast commands.** The end-of-task hook runs them at the end of every task: less than a minute. Prefer tests related to the changed files:
   - Vitest: `npx vitest related --run --passWithNoTests`;
   - Jest: `npx jest --findRelatedTests --passWithNoTests`;
   - pytest: `bash "$KIT_HOOKS/pytest-related.sh"` (`KIT_HOOKS` is set by the hook; the script finds `test_<name>.py` for each changed file and treats "no tests collected" as a success), plus a line `PYTEST_CMD="uv run pytest -q"` in `kit.env` if the project uses uv. Never put `pytest` alone in `TEST_RELATED_CMD`: it would receive source files, collect nothing and exit with code 5 at the end of every task.

   - Go: leave `TEST_RELATED_CMD` empty and set `TEST_CMD="go test ./..."`. Go keeps the results of unchanged packages and runs again only those the change can affect.

   Then the other commands, with the tools the project already uses:
   - **Python**: `TYPECHECK_CMD="uv run mypy ."` or `"uv run pyright"`, `LINT_CMD="uv run ruff check --force-exclude"`, `FORMAT_CMD="uv run ruff format --force-exclude"`. Without `--force-exclude`, ruff also checks the files the project excludes. Without uv, use the tools of the project's virtual environment (`.venv/bin/ruff`): the hook does not activate it.
   - **Go**: `TYPECHECK_CMD="go vet ./..."`, `FORMAT_CMD="gofmt -w"`. If the project uses golangci-lint, which refuses files from several folders at once, define a function in `kit.env` that ignores the files it receives: `lint() { golangci-lint run --new-from-rev=HEAD; }`, then `LINT_CMD="lint"`. When `go.mod` is in a subfolder: `go -C <folder> vet ./...`.
   - **Several languages**: a command must only receive the files it understands. In `kit.env`, `kit_only` runs a command on the files that match a regex. Join whole-project commands with `&&`.

     ```bash
     lint() { kit_only '\.pyi?$' uv run ruff check --force-exclude -- "$@" && kit_only '\.[jt]sx?$' npx eslint -- "$@"; }
     LINT_CMD="lint"
     ```

   An empty command turns its step off.

3. **Run the typecheck once.** If it already fails on the existing code, tell the user: every task would be sent back once for errors it did not cause. Offer to fix it first, or to leave `TYPECHECK_CMD` empty for now.

4. **Ask for the red zones**: money, permissions, auth, secrets, migrations, external effects. Suggest a list based on the code (auth, billing, migrations folders…) and have the user confirm it.

5. **Add to `CLAUDE.md`, or `AGENTS.md` in Codex** (create it if missing; if both exist and one does not import the other, add to both), **before writing `kit.env`** (after that, they are protected), in three lines at most and in the language of the file: "Before a PR: `kit:review` skill. A task is done when the kit's checks pass. No test or check is disabled without `kit-allow: reason` on the line."

6. **Offer a cap of 6 subagents at once**, also before `kit.env`, which protects the settings. The default is much higher, and a plugin cannot set it. If the user agrees, merge this into `.claude/settings.json` without touching the rest:

   ```json
   { "env": { "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS": "6" } }
   ```

   In Codex, merge this into `.codex/config.toml` instead:

   ```toml
   [agents]
   max_concurrent_threads_per_session = 6
   ```

   **In Codex, also offer the agents of the kit**: a plugin cannot ship them. Copy `"$KIT_DIR"/codex/agents/*.toml` to `.codex/agents/`. They are available in the next session.

7. **Write `.claude/kit.env`** last (same file for Claude Code and Codex):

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
CODE_EXT_REGEX='\.(ts|tsx|js|jsx|py|pyi|go)$'   # keep the project's languages
RED_ZONES=''                          # path regex: stronger review before a PR
PROTECTED_PATHS=''                    # regex: protected in addition to the default list
MIGRATIONS_REGEX=''                   # regex: a migration already on KIT_BASE can no longer change
INVARIANTS_FILE=''                    # e.g. TESTS_INVARIANTS.md: add to it, never remove from it
```

   The default protected list (`hooks/lib.sh`) covers `CLAUDE.md`, `AGENTS.md`, `.claude/settings*.json`, `.codex/config.toml`, `.codex/hooks.json`, `kit.env`, the ESLint / Biome / Prettier / tsconfig / Vitest / Jest / Playwright / pytest / ruff / flake8 / pylint / mypy / pyright / golangci-lint / staticcheck configs, CI and `CODEOWNERS`. `package.json` and `pyproject.toml` are not protected (dependencies change), but the end-of-task hook reports any change to their test and lint scripts, or to their exclusions.

8. **Install the barrier in CI.** Hooks are a net: a session can always get around them. Offer to copy `"$KIT_DIR/ci/kit-ci.sh"` to `.github/kit/` and `"$KIT_DIR/ci/kit-ci.yml"` to `.github/workflows/kit.yml`. The job fails if a PR changes a migration already on the base, removes an invariant, disables a check without `kit-allow: reason` or contains a secret key (Gitleaks), and shows the protected files that changed and the `kit-allow` lines as warnings. Also recommend that the project's own CI runs the same typecheck and tests, and a `CODEOWNERS` file on the red zones.

9. **Verify.** After changing a code file, run `echo '{}' | bash "$KIT_DIR/hooks/check.sh"; echo $?`: 0 if everything passes. Show the output. Add `.claude/review/` to `.gitignore`. In Codex, remind the user that hooks do nothing until they trust them with `/hooks`, and again after each update of the kit.

If the project already has hooks from an older kit in `.claude/hooks/`, declared in `.claude/settings.json`, say so: they would run twice. The user removes those entries themselves (protected file).

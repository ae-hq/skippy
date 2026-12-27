# MCK

**Mada Coding Kit**: a small set of guardrails for AI coding agents.

[![CI](https://github.com/madaagain/mck/actions/workflows/ci.yml/badge.svg)](https://github.com/madaagain/mck/actions/workflows/ci.yml)

An agent can say "done" while the tests fail, skip a test to make it pass, or edit an old migration. MCK catches these mistakes early, and checks them again in CI, where a session cannot get around them.

- **Checks at the end of every task**: typecheck, lint and the tests related to the changed files.
- **Protected files**: the agent cannot quietly change your lint, test or CI settings.
- **The right model for each subagent**: a small one to search, a strong one for hard bugs.
- **A CI job**: frozen migrations, disabled tests and leaked keys fail the PR.

It knows TypeScript, JavaScript, Python and Go, alone or together in one project.

It is opt-in: nothing happens in a project until you set it up there.

## Requirements

- [Claude Code](https://code.claude.com/docs). Codex support is planned ([#18](https://github.com/madaagain/mck/issues/18)).
- macOS or Linux, with `bash`, `git`, and one of `jq`, `python3` or `node`.
- GitHub Actions, for the CI job.

## Quick start

1. Install the plugin, once per machine:

   ```bash
   claude plugin marketplace add madaagain/mck
   claude plugin install kit@claude-kit
   ```

2. Open Claude Code in your project and run:

   ```text
   /kit:init
   ```

   It detects your stack, asks which parts of the code are sensitive, and writes `.claude/kit.env`. It also offers to add the CI job.

3. Work as usual. Before you open a PR, run `/kit:review`.

## What is included

### Hooks

| When | What it does |
|---|---|
| The agent finishes a task | Runs your checks. Reports skipped tests, new ignore comments, changed test settings and removed invariants. Sends the agent back to work once, never in a loop. |
| The agent edits a file or runs a command | Refuses to change a protected file, or a migration that is already on the base branch. |
| The agent launches a subagent | Refuses a general-purpose agent without a model, and says which one to choose. |
| A file was edited | Formats it. Never blocks. |

### Agents

| Agent | Model | Effort | Use it to |
|---|---|---|---|
| `scout` | haiku | low | search code, docs or logs (read-only) |
| `coder` | sonnet | medium | code one well-described subtask |
| `expert` | opus | high | find a subtle bug, or settle an architecture choice |
| `breaker` | opus | high | write tests that try to break a change |
| `invariants` | opus | high | check a sensitive change against your project's rules (read-only) |

### Skills

| Skill | Use it to |
|---|---|
| `/kit:init` | set up the kit on a project |
| `/kit:review` | review a branch before its PR, with extra checks on sensitive code |
| `/kit:orchestrate` | decide when to use subagents, how to split the work and what to tell them |

### CI job

The job fails when a PR:

- changes or deletes a migration that is already on the base branch;
- removes an invariant, a rule your project must never break;
- disables a test or a check without giving a reason;
- contains a secret key in any of its commits, found with [Gitleaks](https://github.com/gitleaks/gitleaks).

It also points the reviewer to protected files, test settings and exceptions that changed. The rules come from the base branch, so a PR cannot change the rules that judge it.

## Configuration

Everything is in `.claude/kit.env`. An empty value turns the step off.

| Setting | Purpose |
|---|---|
| `KIT_BASE` | branch your PRs go to |
| `TYPECHECK_CMD`, `LINT_CMD`, `FORMAT_CMD` | your commands |
| `TEST_RELATED_CMD` | runs the tests related to the changed files |
| `TEST_CMD` | runs all the tests, when there is no command for related ones |
| `TEST_OK_CODES` | exit codes that count as a success |
| `CODE_EXT_REGEX` | which files count as code |
| `RED_ZONES` | sensitive paths, such as money, auth or permissions: they get a stronger review |
| `PROTECTED_PATHS` | files to protect, on top of the [default list](plugins/kit/hooks/lib.sh) |
| `MIGRATIONS_REGEX` | where your migrations are |
| `INVARIANTS_FILE` | file that lists the rules your project must never break |

### Allow an exception

Sometimes a skipped test is the right choice. Say why, on the same line:

```python
@pytest.mark.skip  # kit-allow: the payment sandbox is down
```

The exception goes through, and the review and the CI job both show it to a human.

In Go, it goes after the marker:

```go
t.Skip("needs a printer") // kit-allow: no printer in CI
```

### Languages

`/kit:init` suggests these commands. Any other command works too.

| | TypeScript, JavaScript | Python | Go |
|---|---|---|---|
| Typecheck | `tsc` | mypy or pyright | `go vet` |
| Lint | ESLint, Biome | ruff | golangci-lint |
| Tests | Vitest or Jest, related files | pytest, related files | `go test`, affected packages |

For another language, set your commands and `CODE_EXT_REGEX`. Its skipped tests and ignore comments are not recognized until you set `BYPASS_REGEX`.

### Subagents that need no model

These go through without naming one:

- agents with their own definition, including those of the kit;
- forks and `Plan`, which are meant to use the conversation's model;
- agents launched by another agent;
- every agent, if you set `CLAUDE_CODE_SUBAGENT_MODEL`.

## When CI finds a secret key

1. **Revoke the key** at its provider and create a new one. Deleting it from the code is not enough: it stays in the git history.
2. Put the new key in a file that git ignores, such as `.env`.
3. If it is a false alarm, such as an example key, copy the `Fingerprint` shown by the job into `.gitleaksignore`.

## Limits

- Hooks are a net, not a wall. The one on shell commands only reads the command: a script that writes a protected file without naming it goes through.
- A PR can change the CI job itself. The job points it out, but only a human review can stop it.
- An agent can write `kit-allow` on its own. That is why every exception is shown to a human.
- The CI job is copied into your project. Copy it again when it changes here.

## Update

```bash
claude plugin marketplace update claude-kit
claude plugin update kit@claude-kit
```

## Contributing

Issues and pull requests are welcome. Please open an issue before you write code. The kit stays small on purpose: an addition must bring something you can measure.

Run the same checks as CI:

```bash
shellcheck -S error -s bash plugins/kit/hooks/*.sh plugins/kit/ci/*.sh
pipx run pytest==9.0.2 -q tests
```

Commits follow [Conventional Commits](https://www.conventionalcommits.org).

## License

Not chosen yet: see [#9](https://github.com/madaagain/mck/issues/9).

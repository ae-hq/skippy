# MCK

**Mada Coding Kit**: guardrails for AI coding agents, in Claude Code and Codex.

[![CI](https://github.com/madaagain/mck/actions/workflows/ci.yml/badge.svg)](https://github.com/madaagain/mck/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

An AI agent can say "done" while the tests fail. It can skip a test to make it pass, or loosen a lint rule that gets in its way. You find out later, or never.

MCK checks the work when the agent says it is done, and sends it back if something is wrong:

```text
The kit's checks failed. Fix them; if they are outside your task, say so clearly in your summary.

## Related tests failed (exit code 1)
Command: bash "$KIT_HOOKS/pytest-related.sh" api/bill.py
E       assert -1 == 3

## Check disabled
These lines disable a check. Fix the cause, or add 'kit-allow: reason' on the line:
the review will list it in the PR.
test_bill.py: +@pytest.mark.skip
```

It works with TypeScript, JavaScript, Python and Go. It is free, small, and does nothing in a project until you turn it on there.

## How it works

```mermaid
flowchart LR
    A[The agent edits a file] -->|protected file| B[Refused]
    A -->|other file| C[Formatted]
    C --> D[The agent says it is done]
    D --> E{Your checks pass?}
    E -->|no| A
    E -->|yes| F[You open a PR]
    F --> G{CI job}
    G -->|skipped test, old migration, leaked key| H[The PR fails]
    G -->|all good| I[A human reviews]
```

1. **While it works**: the agent cannot quietly change your test, lint or CI settings, or a migration that has already run.
2. **When it says "done"**: the kit runs your typecheck, your lint and the tests related to the changed files. The agent is sent back once, never in a loop.
3. **In CI**: a job checks the PR again. A session can get around a local check, not this one.

## Quick start

You need macOS or Linux, `bash`, `git`, and one of `jq`, `python3` or `node`.

**1. Install the kit**, once per machine.

<table>
<tr><th>Claude Code</th><th>Codex</th></tr>
<tr><td>

```bash
claude plugin marketplace add madaagain/mck
claude plugin install kit@mck
```

</td><td>

```bash
codex plugin marketplace add madaagain/mck
codex plugin add kit@mck
```

Then open Codex and trust the hooks with `/hooks`.

</td></tr>
</table>

**2. Turn it on in your project.** Open your tool in the project and run `/kit:init` (`$kit:init` in Codex). It finds your stack, asks which parts of the code are sensitive, and writes one file: `.claude/kit.env`. It also offers to add the CI job.

**3. Work as usual.** Before you open a PR, run `/kit:review` (`$kit:review` in Codex).

## What is included

### Checks

| When | What the kit does |
|---|---|
| The agent finishes a task | Runs your checks. Reports skipped tests, new ignore comments, weaker test settings and removed rules. |
| The agent edits a file or runs a command | Refuses to change a protected file, or a migration that is already on the base branch. |
| The agent starts another agent | Refuses if no model was chosen: it would silently use the one of the conversation, often the most expensive. |
| A file was edited | Formats it. |

### Skills

| Skill | Use it to |
|---|---|
| `kit:init` | set up the kit on a project |
| `kit:review` | review a branch before its PR, with extra checks on sensitive code |
| `kit:orchestrate` | decide when to use several agents, and what to tell them |

### Agents

Each one runs with the model and the effort its work needs.

| Agent | Model in Claude Code | Effort | Use it to |
|---|---|---|---|
| `scout` | haiku | low | search code, docs or logs (read-only) |
| `coder` | sonnet | medium | code one well-described subtask |
| `expert` | opus | high | find a subtle bug, or settle an architecture choice |
| `breaker` | opus | high | write tests that try to break a change |
| `invariants` | opus | high | check a sensitive change against your project's rules (read-only) |

### CI job

The job fails when a PR:

- changes or deletes a migration that is already on the base branch;
- removes an invariant, a rule your project must never break;
- disables a test or a check without giving a reason;
- contains a secret key in any of its commits, found with [Gitleaks](https://github.com/gitleaks/gitleaks).

It also points the reviewer to protected files, test settings and exceptions that changed. The rules come from the base branch, so a PR cannot change the rules that judge it.

## Does it help?

We gave three real bugs from open source projects ([humanize](https://github.com/python-humanize/humanize), [hono](https://github.com/honojs/hono), [chi](https://github.com/go-chi/chi)) to Claude Code, with and without the kit: 60 sessions, with Sonnet and Haiku.

| | Without the kit | With the kit |
|---|---|---|
| The fix is right | 28/30 | 28/30 |
| Lint, types and format are clean | 22/30 | **30/30** |
| No new check disabled without a reason | 26/30 | **30/30** |
| Average cost, Sonnet / Haiku | $0.167 / $0.018 | $0.201 / $0.019 |
| Average time, Sonnet / Haiku | 51 s / 87 s | 68 s / 94 s |

In short: the kit did not make the agent smarter, and it did not save tokens. It made sure that the work was clean every time, for 7% to 20% more. The sample is small, and the review, the agents and the CI job were not measured. [Method, limits and raw data](bench/README.md).

## Claude Code and Codex

| | Claude Code | Codex |
|---|---|---|
| End-of-task checks, protected files, formatting | yes | yes |
| Skills | yes | yes |
| Refusing an agent without a model | yes | yes, for an agent that starts from scratch |
| Agents of the kit | included | `kit:init` copies them to `.codex/agents/`, named `kit-scout`, `kit-coder`… |
| Models of these agents | as in the table above | `kit-scout` uses a small model, the others use yours |

In Codex:

- hooks do nothing until you trust them with `/hooks`, and again after each update;
- the sandbox may refuse to write in `.codex/`, or to start `codex review`. The skills then ask for your approval, or give you the command to run;
- some models cannot choose an agent by its name. `kit:orchestrate` then sets the model and the effort in the call.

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

- Local checks are a net, not a wall. The one on shell commands only reads the command: a script that writes a protected file without naming it goes through.
- A PR can change the CI job itself. The job points it out, but only a human review can stop it.
- An agent can write `kit-allow` on its own. That is why every exception is shown to a human.
- The CI job is copied into your project. Copy it again when it changes here.
- Windows is not tested ([#37](https://github.com/madaagain/mck/issues/37)).

Known problems are in the [open issues](https://github.com/madaagain/mck/issues?q=is%3Aissue+is%3Aopen+label%3Abug).

## Update

```bash
claude plugin marketplace update mck && claude plugin update kit@mck
codex plugin marketplace upgrade mck && codex plugin add kit@mck
```

## Contributing

Help is welcome, and you do not need to be an expert.

1. **Pick an issue**, for example a [`good first issue`](https://github.com/madaagain/mck/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22), or [open one](https://github.com/madaagain/mck/issues/new/choose). Every change starts with an issue.
2. **Say that you take it** in a comment.
3. **Follow [CONTRIBUTING.md](CONTRIBUTING.md)**: how to set up, test your change, and add a language.

The kit stays small on purpose: an addition must fix a real problem that you can show or measure.

## License

[MIT](LICENSE)

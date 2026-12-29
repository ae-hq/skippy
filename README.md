<p align="center">
  <img src="assets/banner.svg" width="100%" alt="Skippy. Your AI agent says it is done. Skippy checks.">
</p>

<p align="center">
  <a href="https://github.com/madaagain/skippy/actions/workflows/ci.yml"><img src="https://github.com/madaagain/skippy/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-F5C518.svg?labelColor=0C2B2B" alt="License: MIT"></a>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/PRs-welcome-F5C518.svg?labelColor=0C2B2B" alt="PRs welcome"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> &nbsp;
  <a href="#install-with-an-ai-agent">Install with an agent</a> &nbsp;
  <a href="#what-it-catches">What it catches</a> &nbsp;
  <a href="#does-it-help">Results</a> &nbsp;
  <a href="#configuration">Configuration</a> &nbsp;
  <a href="#contributing">Contributing</a>
</p>

**Hi! I'm Skippy.** Your AI agent just said "done". Did it run the tests? Did it skip one to make it pass, or loosen a lint rule that got in its way? You find out later, or never.

I check the work when your agent says it is done, and I send it back if something is wrong. I work in **Claude Code** and **Codex**, with **TypeScript, JavaScript, Python and Go**. I'm free, small, and I do nothing in a project until you switch me on there.

<p align="center">
  <img src="assets/demo.svg" width="640" alt="The agent says: Done. The invoice total is fixed. Skippy answers: Related tests failed, assert total(1, 2) == 3, got -1. The agent says: I wrote a minus instead of a plus. Fixed. Done. All checks pass.">
</p>
<p align="center"><sub>An example, shortened. When all checks pass, the kit says nothing and lets the agent finish.</sub></p>

## Quick start

You need macOS or Linux, `bash`, `git`, and one of `jq`, `python3` or `node`.

**1. Install the kit**, once per machine.

In Claude Code:

```bash
claude plugin marketplace add madaagain/skippy
claude plugin install kit@skippy
```

In Codex, then open it and trust the hooks with `/hooks`:

```bash
codex plugin marketplace add madaagain/skippy
codex plugin add kit@skippy
```

**2. Turn it on in your project.** Open your tool in the project and run `/kit:init` (`$kit:init` in Codex). It finds your stack, asks which parts of the code are sensitive, and writes `.claude/kit.env`.

By default, the kit is for you only: git ignores its files on your machine, so there is nothing to commit and your team sees no change. When your team wants it too, run `/kit:init` again and choose team mode: the files are committed and a CI job checks every PR.

**3. Work as usual.** Before you open a PR, run `/kit:review` (`$kit:review` in Codex).

### Install with an AI agent

Paste this to your agent, in the project:

```text
Install Skippy, following https://github.com/madaagain/skippy#install-with-an-ai-agent
```

**For the agent:**

1. Check that `git` and one of `jq`, `python3` or `node` are there. Install nothing else without asking.
2. Run the two install commands of your tool, from step 1 above. Skip them if `claude plugin list` (or `codex plugin list`) already shows `kit@skippy`.
3. Stop: the plugin does not load in the current session. Tell the user what to type:
   - Claude Code: `/reload-plugins`, then `/kit:init`;
   - Codex: restart Codex, trust the hooks with `/hooks`, then `$kit:init`.
4. Do not write `.claude/kit.env` yourself. `kit:init` writes it, and first asks the user whether the kit is for them only or shared with the team.

## What it catches

> "Done", it said. With two skipped tests. Cute.

| When | What the kit does |
|---|---|
| **The agent says "done"** | Runs your typecheck, your lint and the tests related to the changed files. Reports skipped tests, new ignore comments, weaker test settings and removed rules. The agent is sent back once, never in a loop. |
| **It edits a file or runs a command** | Refuses to change your test, lint or CI settings, or a migration that is already on the base branch. Formats the other files. |
| **It starts another agent** | Refuses if no model was chosen: it would silently use the one of the conversation, often the most expensive. |
| **You open a PR** | In team mode, a CI job checks again. A session can get around a local check, not this one. |

<details>
<summary><b>What makes the CI job fail</b></summary>

The job fails when a PR:

- changes or deletes a migration that is already on the base branch;
- removes an invariant, a rule your project must never break;
- disables a test or a check without giving a reason;
- contains a secret key in any of its commits, found with [Gitleaks](https://github.com/gitleaks/gitleaks).

It also points the reviewer to protected files, test settings and exceptions that changed. The rules come from the base branch, so a PR cannot change the rules that judge it.

</details>

<details>
<summary><b>When CI finds a secret key</b></summary>

1. **Revoke the key** at its provider and create a new one. Deleting it from the code is not enough: it stays in the git history.
2. Put the new key in a file that git ignores, such as `.env`.
3. If it is a false alarm, such as an example key, copy the `Fingerprint` shown by the job into `.gitleaksignore`.

</details>

## Skills and agents

| Skill | Use it to |
|---|---|
| `kit:init` | set up the kit on a project |
| `kit:review` | review a branch before its PR, with extra checks on sensitive code |
| `kit:orchestrate` | decide when to use several agents, and what to tell them |

The kit also brings five agents. Each agent runs with the model and the effort its work needs.

| Agent | Model in Claude Code | Effort | Use it to |
|---|---|---|---|
| `scout` | haiku | low | search code, docs or logs (read-only) |
| `coder` | sonnet | medium | code one well-described subtask |
| `expert` | opus | high | find a subtle bug, or settle an architecture choice |
| `breaker` | opus | high | write tests that try to break a change |
| `invariants` | opus | high | check a sensitive change against your project's rules (read-only) |

<details>
<summary><b>Agents that can start without naming a model</b></summary>

These go through without naming one:

- agents with their own definition, including those of the kit;
- forks and `Plan`, which are meant to use the conversation's model;
- agents launched by another agent;
- every agent, if you set `CLAUDE_CODE_SUBAGENT_MODEL`.

</details>

## Does it help?

> I don't make your agent smarter. I make it clean up.

We gave three real bugs from open source projects ([humanize](https://github.com/python-humanize/humanize), [hono](https://github.com/honojs/hono), [chi](https://github.com/go-chi/chi)) to Claude Code, with and without the kit: 60 sessions, with Sonnet and Haiku.

| | Without the kit | With the kit |
|---|---|---|
| The fix is right | 28/30 | 28/30 |
| Lint, types and format are clean | 22/30 | **30/30** |
| No new check disabled without a reason | 26/30 | **30/30** |
| Average cost, Sonnet / Haiku | $0.167 / $0.018 | $0.201 / $0.019 |
| Average time, Sonnet / Haiku | 51 s / 87 s | 68 s / 94 s |

In short: the kit did not make the agent smarter, and it did not save tokens. It made sure that the work was clean every time, for 7% to 20% more. The sample is small, and the review, the agents and the CI job were not measured. [Method, limits and raw data](bench/README.md).

## Configuration

Everything is in one file, `.claude/kit.env`, and `/kit:init` writes it for you. An empty value turns the step off.

<details>
<summary><b>All settings</b></summary>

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

</details>

<details>
<summary><b>Commands for each language</b></summary>

`/kit:init` suggests these commands. Any other command works too.

| | TypeScript, JavaScript | Python | Go |
|---|---|---|---|
| Typecheck | `tsc` | mypy or pyright | `go vet` |
| Lint | ESLint, Biome | ruff | golangci-lint |
| Tests | Vitest or Jest, related files | pytest, related files | `go test`, affected packages |

For another language, set your commands and `CODE_EXT_REGEX`. Its skipped tests and ignore comments are not recognized until you set `BYPASS_REGEX`.

</details>

<details>
<summary><b>Differences between Claude Code and Codex</b></summary>

| | Claude Code | Codex |
|---|---|---|
| End-of-task checks, protected files, formatting | yes | yes |
| Skills | yes | yes |
| Refusing an agent without a model | yes | yes, for an agent that starts from scratch |
| Agents of the kit | included | `kit:init` copies them to `~/.codex/agents/`, or `.codex/agents/` in team mode, named `kit-scout`, `kit-coder`… |
| Models of these agents | as in the table above | `kit-scout` uses a small model, the others use yours |

In Codex:

- hooks do nothing until you trust them with `/hooks`, and again after each update;
- the sandbox may refuse to write in `.codex/`, or to start `codex review`. The skills then ask for your approval, or give you the command to run;
- some models cannot choose an agent by its name. `kit:orchestrate` then sets the model and the effort in the call.

</details>

### Allow an exception

Sometimes a skipped test is the right choice. Say why, on the same line:

```python
@pytest.mark.skip  # kit-allow: the payment sandbox is down
```

The exception goes through, and the review and the CI job (in team mode) both show it to a human.

In Go, it goes after the marker:

```go
t.Skip("needs a printer") // kit-allow: no printer in CI
```

### Update

```bash
claude plugin marketplace update skippy && claude plugin update kit@skippy
codex plugin marketplace upgrade skippy && codex plugin add kit@skippy
```

## Limits

> Nobody is perfect. Not even me.

- Without team mode, there is no CI job: the local checks are all you have.
- Local checks are a net, not a wall. The one on shell commands only reads the command: a script that writes a protected file without naming it goes through.
- A PR can change the CI job itself. The job points it out, but only a human review can stop it.
- An agent can write `kit-allow` on its own. That is why every exception is shown to a human.
- In team mode, the CI job is copied into your project. Copy it again when it changes here.
- Windows is not tested ([#37](https://github.com/madaagain/skippy/issues/37)).

Known problems are in the [open issues](https://github.com/madaagain/skippy/issues?q=is%3Aissue+is%3Aopen+label%3Abug).

## Contributing

Help is welcome, and you do not need to be an expert.

1. **Pick an issue**, for example a [`good first issue`](https://github.com/madaagain/skippy/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22), or [open one](https://github.com/madaagain/skippy/issues/new/choose). Every change starts with an issue.
2. **Say that you take it** in a comment.
3. **Follow [CONTRIBUTING.md](CONTRIBUTING.md)**: how to set up, test your change, and add a language.

The kit stays small on purpose: an addition must fix a real problem that you can show or measure.

## License

[MIT](LICENSE)

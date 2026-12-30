<p align="center">
  <img src="assets/banner.svg" width="100%" alt="Skippy. Your AI agent says it is done. Skippy checks.">
</p>

<p align="center">
  <a href="https://github.com/madaagain/skippy/actions/workflows/ci.yml"><img src="https://github.com/madaagain/skippy/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-F5C518.svg?labelColor=0C2B2B" alt="License: MIT"></a>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/PRs-welcome-F5C518.svg?labelColor=0C2B2B" alt="PRs welcome"></a>
</p>

**Hi! I'm Skippy.** An AI agent that checks its own work always finds it great. So I send other agents to attack it, and it starts again until nothing real is left.

I am one command and five agents, for **Claude Code** and **Codex**. Only Markdown: no script, no setup, no file added to your project.

## Install

In Claude Code:

```bash
claude plugin marketplace add madaagain/skippy
claude plugin install kit@skippy
```

In Codex:

```bash
codex plugin marketplace add madaagain/skippy
codex plugin add kit@skippy
```

Then open a new session. That's all.

## Use

```text
/kit:task the invoice total is wrong when there is a discount
```

Already have changes on your branch? Run `/kit:task` alone: it checks them.

In Codex, write `$kit:task` instead of `/kit:task`.

## What happens

1. **Frame.** The goal, and how we will know that it is done.
2. **Code.** One agent, or 2 or 3 when the pieces are separate.
3. **Check.** Your project's own typecheck, lint and tests.
4. **Attack.** Three fresh agents, at the same time, on code they did not write.
5. **Fix, and go back to 3.** One agent checks the fix. 3 rounds at most. If something is left, it tells you.

| Agent | What it does | Model in Claude Code |
|---|---|---|
| `coder` | codes one clear piece of the work | sonnet |
| `reviewer` | looks for bugs | opus |
| `invariants` | checks your project's rules, and security | opus |
| `breaker` | writes tests that try to break the code | opus |
| `expert` | is called when a problem resists | opus |

You can also call one alone: "run `kit:breaker` on my branch".

**Your own rules.** Does your project have rules it must never break, such as "a customer never sees another customer's invoices"? Write them in a file named `INVARIANTS.md`, one per line. It is optional: without it, `invariants` reads your `CLAUDE.md` or `AGENTS.md`, and checks the usual security points.

## Good to know

- **It costs more than a simple prompt**, since several agents read your code. In one of our tests, checking a 15-line change took 2 minutes and $0.55. Keep it for work that matters, not for a typo.
- **It is a method, not a lock.** An agent can skip a step. Keep your CI, and read the code before you merge.
- In Codex, the agents use the model of your session.
- Windows is not tested.

<details>
<summary><b>Update, remove, or come from version 1</b></summary>

Update:

```bash
claude plugin marketplace update skippy && claude plugin update kit@skippy
codex plugin marketplace upgrade skippy && codex plugin add kit@skippy
```

Remove:

```bash
claude plugin uninstall kit@skippy
codex plugin remove kit@skippy
```

Version 1 had hooks and a setup. They are gone, and these files are no longer used. Delete the ones you have:

- `.claude/kit.env` and `.claude/review/`;
- the lines about `kit:review` and `kit-allow` in `CLAUDE.md`, `CLAUDE.local.md` or `AGENTS.md`;
- `.github/kit/` and `.github/workflows/kit.yml`, if your team used the CI job;
- `kit-*.toml` in `.codex/agents/` or `~/.codex/agents/`.

</details>

## Contributing

Every change starts with an [issue](https://github.com/madaagain/skippy/issues). See [CONTRIBUTING.md](CONTRIBUTING.md). The kit stays small on purpose.

## License

[MIT](LICENSE)

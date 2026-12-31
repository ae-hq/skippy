<p align="center">
  <img src="assets/banner.svg" width="100%" alt="Skippy. Your AI agent says it is done. Skippy checks.">
</p>

<p align="center">
  <a href="https://github.com/madaagain/skippy/actions/workflows/ci.yml"><img src="https://github.com/madaagain/skippy/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-F5C518.svg?labelColor=0C2B2B" alt="License: MIT"></a>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/PRs-welcome-F5C518.svg?labelColor=0C2B2B" alt="PRs welcome"></a>
</p>

**Hi! I'm Skippy.** An AI agent that checks its own work always finds it great. So I send other agents to attack it, and it starts again until nothing real is left.

I am two commands and five agents, for **Claude Code** and **Codex**. Only Markdown: no script, and no file added to your project.

## Install

**The easy way.** Paste this to your agent, in Claude Code or Codex, and say yes when it asks for permission:

```text
Install Skippy for me: do steps 1 and 2 of "By hand" in https://github.com/madaagain/skippy/blob/main/README.md, check that it is installed, then tell me what to do for step 3.
```

**By hand:**

1. Install me. In Claude Code:

   ```bash
   claude plugin marketplace add madaagain/skippy
   claude plugin install kit@skippy
   ```

   In Codex:

   ```bash
   codex plugin marketplace add madaagain/skippy
   codex plugin add kit@skippy
   ```

2. Tell your agent to always use me. **Do not skip this step**: your tool may show it only my name, not when to use me. Add these lines at the end of `~/.claude/CLAUDE.md` for Claude Code, or `~/.codex/AGENTS.md` for Codex. Create the file if it does not exist, keep what is already in it, and do not add the lines twice.

   ```text
   For any feature, bug fix or refactoring, use the `kit:task` skill before reading or editing the code, even if I do not ask. Write and run tests for what you change.
   Before opening a pull request, merging or putting code online, use the `kit:review` skill.
   ```

   The sentence about tests matters in Codex, which is told not to write any unless you ask.

3. Open a new session: the ones already open may not see me.

**To check:** `claude plugin list` or `codex plugin list` shows `kit@skippy`. Then ask for a small fix in a project: your agent should start with `kit:task`, without you naming it.

## Use

Ask for what you want, as usual. To be sure that I am used, type the command:

```text
/kit:task the invoice total is wrong when there is a discount
/kit:review
```

In Codex, write `$kit:task` and `$kit:review`.

## What happens

| | `/kit:task` | `/kit:review` |
|---|---|---|
| **When** | every feature and every bug | before a pull request, or before going online |
| **Who** | your agent leads, `coder` writes, `reviewer` reads | `reviewer`, `invariants` and `breaker`, at the same time |
| **Why** | code that works, not judged by the one who wrote it | find the bugs and the security holes before your users do |

Both run your project's own typecheck, lint and tests, fix what is real, and start again: 3 rounds at most. If something is left, they tell you.

| Agent | What it does | Model in Claude Code |
|---|---|---|
| `coder` | writes one clear piece of the work, easy to change later | opus |
| `reviewer` | looks for bugs, and code that will be hard to change | opus |
| `invariants` | checks your project's rules, and security | opus |
| `breaker` | writes tests that try to break the code | opus |
| `expert` | is called when a problem resists | opus |

**Clean code from the start.** On a new project, I decide a simple structure before the first feature. On yours, I follow the one you have.

You can also call one alone: "run `kit:breaker` on my branch".

**Your own rules.** Does your project have rules it must never break, such as "a customer never sees another customer's invoices"? Write them in a file named `INVARIANTS.md`, one per line. It is optional: without it, `invariants` reads your `CLAUDE.md` or `AGENTS.md`, and checks the usual security points.

## Good to know

- **It costs more than a simple prompt**, since several agents read your code. In one of our tests, the three agents of the review took 2 minutes and $0.55 on a 15-line change. A bug found by your users costs more.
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

Coming from version 2.0? Do step 2 of the install too.

To get updates without thinking about it in Claude Code, type `/plugin`, open **Marketplaces**, choose `skippy` and turn on auto-update.

Remove:

```bash
claude plugin uninstall kit@skippy
codex plugin remove kit@skippy
```

Then delete the two lines of step 2 from your instructions.

Version 1 had hooks and a setup. They are gone, and these files are no longer used. Delete the ones you have:

- `.claude/kit.env` and `.claude/review/`;
- the old lines about `kit-allow` and "the kit's checks" in `CLAUDE.md`, `CLAUDE.local.md` or `AGENTS.md`;
- `.github/kit/` and `.github/workflows/kit.yml`, if your team used the CI job;
- `kit-*.toml` in `.codex/agents/` or `~/.codex/agents/`.

</details>

## Contributing

Every change starts with an [issue](https://github.com/madaagain/skippy/issues). See [CONTRIBUTING.md](CONTRIBUTING.md). The kit stays small on purpose.

## License

[MIT](LICENSE)

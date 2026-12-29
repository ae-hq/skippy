# MCK (Mada Coding Kit)

A small plugin of guardrails for AI coding agents: checks at the end of a task, protected files, review before a PR, and the right model for each subagent. It will be open sourced for beginner developers.

## Principles

- **Stay small.** This is not a big kit like ECC. An addition that brings nothing measurable is removed.
- **Save tokens without losing quality.** Each subagent runs on the right model at the right effort.
- **Local first.** By default the kit is for one developer and changes nothing that git tracks. A team opts in to commit it and add the CI job.
- **Hooks are a net, CI is the barrier.** A session can get around a hook; in team mode, CI and a human reviewer have the last word.
- **Opt-in.** Every hook does nothing in a project without `.claude/kit.env`.
- **Do not rebuild what the tools already ship**, such as the built-in code review.
- **Write for a beginner.** Plain words, clear error messages that say what to do next.

## Language and compatibility

- Everything is in English: code, comments, hook messages, agents, skills, tests, docs, issues, PRs, branches, commits. Chat with the owner in French.
- The kit works with both **Claude Code and Codex**. Share the same scripts and skills, and add a tool-specific file only when there is no common way. Test every change in both.
- The README reads like a well-kept open source project: what it does, install for each tool, quick start, what is included, configuration, limits, contributing, license. Short and clean.

## Git and GitHub

- Issue first, then code. One branch and one PR per issue.
- [Conventional Commits](https://www.conventionalcommits.org) in English: `feat: …`, `fix: …`, `docs: …`, `test: …`, `ci: …`, `chore: …`. Branches follow the same types: `feat/agent-guard`, `fix/ci-check`.
- Never merge a PR, and never make the repository public. The owner does both.
- No AI tool or agent is ever credited as an author: no `Co-Authored-By`, no "Generated with", in commits, PRs, issues or comments. Product names appear only where the text is about the product.

## Working rules

- Read the current docs before coding, never rely on memory: [subagents](https://code.claude.com/docs/en/sub-agents.md), [hooks](https://code.claude.com/docs/en/hooks.md) and [models](https://code.claude.com/docs/en/model-config.md) for Claude Code; [hooks](https://learn.chatgpt.com/docs/hooks.md), [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents.md) and [plugins](https://developers.openai.com/plugins/build/plugins.md) for Codex.
- Never edit the installed copy in `~/.claude/plugins/cache`.
- In Claude Code, name models by alias (`haiku`, `sonnet`, `opus`), never by a dated ID.
- Hooks need only bash and git, plus jq, python3 or node to read JSON. They must run on macOS's bash 3.2.
- Leaked keys are found with a known tool, never a homemade regular expression. Pentesting is out of scope: it will be another kit.

## Scope of version 1.2

1. **Agents**: a read-only `scout` (haiku, low), a `coder` for one well-described subtask that stops when the brief is unclear (sonnet, medium), an `expert` for subtle bugs and architecture (opus, high). `breaker` and `invariants` run at high effort.
2. **Agent guard**: a hook refuses a generalist agent launched without a model and says which one to choose. Forks, Plan and agents with their own model go through.
3. **Orchestration skill**: when to delegate and when not to, how to split, what to put in a brief (goal, files, limits, done when), then review the result. No agent for a small task, 2 or 3 to code and never on the same files, 6 at most to search or review.
4. **Cap of 6 agents at once**. A plugin cannot set it, so the init skill offers it.
5. **CI check**: the PR never chooses the rules that judge it.
6. **Leaked key detection in CI**, on every commit of the PR.

Later: an init skill that never asks a beginner to write a regular expression (#10), and the issues open to contributors (#30 to #42).

## Before calling it done

- Test each hook with real JSON input, on macOS and Linux.
- Run each agent for real, and check its model and effort in `/tasks`.
- Measure with and without the kit on 3 real tasks: tokens, cost, time, quality. Look at `claude plugin eval`. Ask the owner for a budget first. Never make up a number.
- Say what was not tested.

## Where work stopped (2026-12-27)

Delete this section once work resumes and these points are handled.

- Merged: #28 (Python and Go), #43 (MIT, `kit@mck`), #44 (cap), #45 (Codex), #46 (measurements), #47 (documentation). To merge: #48 (unreadable `kit.env`) and the README PR for #49, in any order.
- Before the repository is public: turn on private vulnerability reporting, which `CONTRIBUTING.md` mentions, and run the install commands of the README from GitHub.
- Measured: the end-of-task checks, in Claude Code (`bench/README.md`). Not measured: the agents, `kit:review`, `kit:orchestrate`, the CI job, and Codex (#40).
- Not run in a real session since the translation: `kit:review` and `kit:orchestrate` in Claude Code, `coder`, `expert`, `breaker` and `invariants` in Claude Code.
- Codex 0.161.0: its agent tool is named `collaborationspawn_agent` in the hook input, unlike in the docs, and offers no agent type with some models. Its sandbox may refuse to write in `.codex/`.
- `/simplify` launches its reviewers without a model, so the agent guard makes it name one.

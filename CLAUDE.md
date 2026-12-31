# Skippy

A small kit for AI coding agents: `/kit:task` leads a small team that codes and reviews every change, and `/kit:review` has fresh agents attack it before a PR. It is open source, for professional developers and for people who build with AI without knowing how to code.

## Principles

- **Only Markdown.** No hook, no script, no file added to the user's project. Version 1 had all of them, and was too hard to use. The only setup is two lines in the user's own instructions: without them, a tool may show the agent only the names of the skills.
- **It works right after the install**, those two lines included, in a project that knows nothing about it.
- **The one who writes is not the one who judges.** Usually 2 or 3 agents, 6 at once at most, 3 rounds at most.
- **Quality before cost.** Technical debt costs more later than an agent now.
- **Stay small.** An addition that brings nothing you can show is removed.
- **The right model for each agent**, at the right effort.
- **It is a method, not a lock.** CI and a human reviewer have the last word.
- **Write for a beginner.** Plain words, clear messages that say what to do next.

## Language and compatibility

- Everything is in English: code, comments, agents, skills, tests, docs, issues, PRs, branches, commits. Chat with the owner in French.
- The kit works with both **Claude Code and Codex**. Share the same files: Codex reads the agents of `plugins/kit/agents/` too. Test every change in both.
- The README reads like a well-kept open source project: what it does, install for each tool, use, what happens, limits, contributing, license. Short and clean: about one screen.

## Git and GitHub

- Issue first, then code. One branch and one PR per issue.
- [Conventional Commits](https://www.conventionalcommits.org) in English: `feat: …`, `fix: …`, `docs: …`, `test: …`, `ci: …`, `chore: …`. Branches follow the same types: `feat/agent-guard`, `fix/ci-check`.
- Never merge a PR. The owner does it.
- No AI tool or agent is ever credited as an author: no `Co-Authored-By`, no "Generated with", in commits, PRs, issues or comments. Product names appear only where the text is about the product.

## Working rules

- Read the current docs before coding, never rely on memory: [subagents](https://code.claude.com/docs/en/sub-agents.md), [skills](https://code.claude.com/docs/en/skills.md) and [models](https://code.claude.com/docs/en/model-config.md) for Claude Code; [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents.md) and [plugins](https://developers.openai.com/plugins/build/plugins.md) for Codex.
- Never edit the installed copy in `~/.claude/plugins/cache`.
- In Claude Code, name models by alias (`haiku`, `sonnet`, `opus`), never by a dated ID.
- Pentesting is out of scope: it will be another kit.

## Before calling it done

- Run `/kit:task` and `/kit:review` for real, in both tools, on a real bug, and check which agents ran and on which model.
- Ask the owner for a budget before a series of measurements. Never make up a number.
- Say what was not tested.

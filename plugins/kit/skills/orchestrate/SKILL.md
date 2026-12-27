---
name: orchestrate
description: When to delegate to subagents, how to split the work and what to write in their brief. Load BEFORE launching one or more agents (Agent tool), and when the user asks to work in parallel, delegate or orchestrate.
---

# Orchestrate

An agent starts from scratch and returns only a summary. It is worth its cost when it keeps a lot of reading out of the conversation, or when parts of the work can really move in parallel.

**Do it yourself** if the task is small, if you already know the files, if each step depends on the previous one, or if writing the brief takes as long as the work.

## Who and how many

| Work | Agent | At the same time |
|---|---|---|
| Search, read docs or logs | `kit:scout` | 6 at most |
| Review a diff | `kit:review` skill | 6 at most |
| Code a clear subtask | `kit:coder` | 2 or 3 |
| Subtle bug, architecture | `kit:expert` | 1 |

In Codex, the agents are named `kit-scout`, `kit-coder` and `kit-expert`, once `kit:init` has copied them to `.codex/agents/`. If your tool cannot choose an agent type, give `model` and `reasoning_effort` in the call: the smallest model at low to search, the everyday one at medium to code, the strongest at high for a hard problem.

Use the smallest number that is enough. Start with one if you are not sure how to split.

## Split

- A subtask has a result that can be checked on its own.
- Two agents that code **never** touch the same files. Otherwise, run them one after the other.
- Do what the others share yourself, first: types, interface, migration.

## The brief

The agent does not see the conversation. Write:

1. **Goal**: the expected result, and why.
2. **Files**: where to read, which ones to change.
3. **Limits**: what it must not touch, what is already decided or ruled out.
4. **Done when**: the command that must pass, or the shape of the answer.

If you cannot fill in these four points, the task is not ready to be delegated.

## Review the result

An agent's summary is a claim, not a proof. Read the diff, run the "done when" check yourself and open the `file:line` that matter. A small mistake: fix it. A stuck agent: make the brief more precise, or move to `kit:expert`, but do not launch the same one again unchanged.

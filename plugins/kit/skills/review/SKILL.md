---
name: review
description: Deep check of a change before it leaves the machine. Three fresh agents attack it at the same time (bugs, broken rules and security, tests that try to break it), then the real problems are fixed. Use it EVERY time before opening a pull request, merging or putting code online, even if the user does not name the kit, and when the user asks to check or review their changes. Not for a change without behavior, such as docs or wording.
argument-hint: "[nothing, or what to look at]"
---

# Review

The change works for the one who wrote it. Three fresh agents now try to prove the opposite, and you stop when nothing real is left.

**Are you yourself an agent, launched with a brief?** Then ignore this file: do your brief, and launch no one.

## 1. Frame

Note the **base**: the point where the branch left the default branch. If the work is on the default branch itself, it is the last commit that was pushed. The change is everything since then, committed or not, with the new files git does not track yet.

Read the diff and say in one or two lines what the change is for. If it has no behavior to break (docs, wording, colors), say so and stop here.

## 2. Check

Find the project's own commands (its instructions, scripts, CI) and run the typecheck, the lint and the tests related to the change. Read the output, and fix what fails.

- If the project says that something must not run here, do not run it.
- Never make a check pass by weakening it: no skipped test, no ignore comment, no looser setting.
- A check that cannot run, or that already failed before this change (missing tool, not enough memory, old error), is not a bug in it. Go on, and say in the report that it was not checked.

## 3. Attack

Launch these three agents in the same message, so that they work at the same time:

| Agent | Looks for |
|---|---|
| `reviewer` | bugs, and code that will be hard to change |
| `invariants` | broken rules and security problems |
| `breaker` | cases that make the code fail, by writing tests |

Give each one the goal, the base commit, the list of changed files (with the new files git does not track yet) and, for `breaker`, the command that runs a test, or that tests must not run here. Do not tell them what you think of the code.

## 4. Fix, and start again

A report is a claim, not a proof: open each `file:line` and check it yourself.

- Fix what is wrong, unsafe or against a rule, with the smallest change that works. A fix of more than a few lines goes to a `coder`. Fix the code that will be hard to change too, when this change added it. Ignore taste, and cases that nobody will meet.
- Do not fix a problem outside the goal of the change, or one that needs a decision from the user: put it in the report.
- For each failing test of `breaker`, fix the code, or delete the test if the case cannot happen.
- Keep only the tests that protect the goal, in the project's usual test files. Leave no failing test behind: a problem you do not fix is described in the report, not left as a red test.

Then go back to step 2. From the second round, one agent is enough in step 3: the one that found the worst problem. It looks at the fix, not at everything again.

- **Stop** when the checks pass and nothing real is left.
- A problem that resists two attempts goes to `expert`, once.
- **3 rounds at most.** After that, stop and say what is left. Never say it is ready when it is not.

## 5. Report

Short, in words that someone who does not code understands:

1. is it ready, yes or no;
2. what the agents found, and what you did about it;
3. the checks you ran, with their result;
4. what is left, or was not checked.

Do not commit, push or open a PR unless the user asked for it. If they did and it is ready, go on. If something serious is left, ask them first.

## The agents

3 at once is usual, 6 is the maximum. An agent does not see this conversation: write in its brief the goal, the files, the limits, and when it is done.

Their names are `kit:reviewer`, `kit:invariants`, `kit:breaker`, `kit:coder` and `kit:expert`. If your tool does not know these names (Codex), start an ordinary subagent for each and begin its brief with: "You are an agent with a brief: do not use the kit's skills, and launch no one. Read `<path>` and follow it". The path is the full path of `agents/<name>.md`, in the folder two levels above the one of this file.

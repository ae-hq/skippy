---
name: task
description: Does a coding task in a loop until it is right. Plans, codes, runs the project's checks, has fresh agents attack the result (bugs, rules and security, tests that try to break it), fixes, and starts again. Without a task, checks the changes already on the branch. Use when the user asks for the kit, for a feature or a fix that must be solid, or for a check before a PR. Not for a question or a tiny edit.
argument-hint: "[what to do, or nothing to check the current changes]"
---

# Task

The one who writes the code is not the one who judges it. You lead the loop, fresh agents attack the result, and you stop when nothing real is left.

**No task given?** The work is the changes already on the branch: do step 1 quickly, then go to step 3.

## 1. Frame

Read the code involved and the project's instructions. Then say, in a few lines:

- the **goal**;
- the **files** to change, and what you will not touch;
- **done when**: a check that can fail, such as a test, a command, or something visible in the app.

Ask a question only if two readings of the request lead to different results. Otherwise, start.

Note the **base**: the commit the work is compared to. It is `HEAD` for a new task, or the point where the branch left the default branch for changes already made. Changes the user had not committed are theirs: do not undo them.

## 2. Code

- For a bug, write the test that fails first.
- One piece of work: code it yourself, you have the context.
- Several pieces in separate files: do what they share first (types, interface), then launch 2 or 3 `coder` agents together. Never two agents on the same file.

## 3. Check

Find the project's own commands (its instructions, scripts, CI) and run the typecheck, the lint and the tests related to the change. Read the output, and fix what fails.

- If the project says that something must not run here, do not run it.
- Never make a check pass by weakening it: no skipped test, no ignore comment, no looser setting.
- A check that cannot run, or that already failed before you (missing tool, not enough memory, old error), is not a bug in your change. Go on, and say in the report that it was not checked.

## 4. Attack

If the change has no behavior to break (docs, wording, colors), go to step 6.

Otherwise, launch these three agents in the same message, so that they work at the same time:

| Agent | Looks for |
|---|---|
| `reviewer` | bugs |
| `invariants` | broken rules and security problems |
| `breaker` | cases that make the code fail, by writing tests |

Give each one the goal, the base commit, the list of changed files (with the new files git does not track yet) and, for `breaker`, the command that runs a test, or that tests must not run here. Do not tell them what you think of the code.

## 5. Fix, and start again

A report is a claim, not a proof: open each `file:line` and check it yourself.

- Fix what is wrong, unsafe or against a rule, with the smallest change that works. Ignore style, and cases that nobody will meet.
- Do not fix a problem outside the goal, or one that needs a decision from the user: put it in the report.
- For each failing test of `breaker`, fix the code, or delete the test if the case cannot happen.
- Keep only the tests that protect the goal, in the project's usual test files. Leave no failing test behind: a problem you do not fix is described in the report, not left as a red test.

Then go back to step 3. From the second round, one agent is enough in step 4: the one that found the worst problem. It looks at the fix, not at everything again.

- **Stop** when the checks pass and nothing real is left.
- A problem that resists two attempts goes to the `expert` agent, once.
- **3 rounds at most.** After that, stop and say what is left. Never say it is done when it is not.

## 6. Report

In plain words, short:

1. what changed;
2. the checks you ran, with their result;
3. what the agents found, and what you did about it;
4. what is left, or was not checked.

Do not commit, push or open a PR unless the user asked for it.

## The agents

3 at once is usual, 6 is the maximum. An agent does not see this conversation: write in its brief the goal, the files, the limits, and when it is done.

Their names are `kit:coder`, `kit:reviewer`, `kit:invariants`, `kit:breaker` and `kit:expert`. If your tool does not know these names (Codex), start an ordinary subagent for each and begin its brief with: "Read `<path>` and follow it". The path is the full path of `agents/<name>.md`, in the folder two levels above the one of this file.

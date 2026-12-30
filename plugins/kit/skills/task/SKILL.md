---
name: task
description: Builds a feature, a bug fix or a refactoring with a small team - you lead, agents write the code, and a fresh one reviews it. Use it EVERY time the user asks to build, add, change, fix or refactor code, BEFORE reading or editing the code, even if they do not name the kit and even if the change looks small or easy. Only a question, a typo or a change of wording does without it. To check changes that are already made, use the review skill of the kit.
argument-hint: "[what to do]"
---

# Task

The one who writes the code is not the one who judges it. You lead: you frame, split, check and decide. Agents write the code, and a fresh one reviews it.

Quality comes before cost: a bug or a messy codebase costs more later.

**Are you yourself an agent, launched with a brief?** Then ignore this file: do your brief, and launch no one.

**No task given?** Use the kit's `review` skill on the changes already on the branch.

## 1. Frame

Read the code involved and the project's instructions. Then say, in a few lines:

- the **goal**;
- the **files** to change, and what you will not touch;
- **done when**: a check that can fail, such as a test, a command, or something visible in the app.

Ask a question only if two readings of the request lead to different results. Ask it about what the app must do, in plain words: the user may not be a programmer. The technical choices are yours: make them, and say why in the report.

Note the **base**: the commit the work is compared to, usually `HEAD`. Changes the user had not committed are theirs: do not undo them.

## 2. Code

Give the code to `coder` agents:

- **One piece of work, or pieces that share files:** one `coder`.
- **Pieces in separate files:** 2 or 3 `coder` agents together, after one has done what they share (types, interface). Never two agents on the same file.
- **A bug:** the `coder` writes the test that fails first. If the cause is not clear, ask `expert` to find it before anyone writes the fix.

## 3. Check

Read the diff. Then find the project's own commands (its instructions, scripts, CI) and run the typecheck, the lint and the tests related to the change. Read the output.

- If the project says that something must not run here, do not run it.
- Never make a check pass by weakening it: no skipped test, no ignore comment, no looser setting.
- A check that cannot run, or that already failed before you (missing tool, not enough memory, old error), is not a bug in your change. Go on, and say in the report that it was not checked.

## 4. Review

If the change has no behavior to break (docs, wording, colors), go to step 6.

Otherwise, launch `reviewer`. If the change touches permissions, money, secrets, or deletes or migrates data, launch `invariants` at the same time.

Give them the goal, the base commit and the list of changed files, with the new files git does not track yet. Do not tell them what you think of the code.

## 5. Fix

A report is a claim, not a proof: open each `file:line` and check it yourself.

- Give the real problems to a `coder`, with the smallest change that works. Fix one or two obvious lines yourself. Ignore style, and cases that nobody will meet.
- Do not fix a problem outside the goal, or one that needs a decision from the user: put it in the report.

Then go back to step 3. A fix of one or two obvious lines needs the checks, not a new review.

- **Stop** when the checks pass and nothing real is left.
- A problem that resists two attempts goes to `expert`, once.
- **3 rounds at most.** After that, stop and say what is left. Never say it is done when it is not.

## 6. Report

Short, in words that someone who does not code understands:

1. what changed, and how to see it work;
2. the checks you ran, with their result;
3. what the review found, and what you did about it;
4. what is left, or was not checked.

Do not commit, push or open a PR unless the user asked for it. If they did, or if they want to merge or put it online, use the kit's `review` skill first.

## The agents

2 or 3 for a task is usual, 6 at once is the maximum. An agent does not see this conversation: write in its brief the goal, the files, the limits, and when it is done.

Their names are `kit:coder`, `kit:reviewer`, `kit:invariants` and `kit:expert`. If your tool does not know these names (Codex), start an ordinary subagent for each and begin its brief with: "You are an agent with a brief: do not use the kit's skills, and launch no one. Read `<path>` and follow it". The path is the full path of `agents/<name>.md`, in the folder two levels above the one of this file.

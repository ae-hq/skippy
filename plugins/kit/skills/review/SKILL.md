---
name: review
description: Reviews a branch before its PR is opened. A bug review in every case; on a red zone, also an invariants check and tests that try to break the code. Use before every PR, or when the user asks for a review.
---

# Review before a PR

The level of review follows the risk of the diff, not its size. A long PR without a red zone gets the bug review; a short PR that touches a red zone gets everything.

1. **The diff.** Base: `KIT_BASE` in `.claude/kit.env`, otherwise the default branch of the remote. Run `git fetch origin <base>`, then write `git diff origin/<base>...HEAD` to `.claude/review/current.diff` and the list of files to `.claude/review/files.txt`. Check that `.claude/review/` is ignored by git.

2. **Bug review, always.** In Claude Code, run the built-in `code-review` skill on the branch, at the `high` level. In Codex, run `codex review --base origin/<base>`, outside the sandbox: it cannot start inside. If that is refused, ask the user to run `/review` against the base branch and to come back with the result.
   **If this review is not available, or if it refuses the `high` level, stop and tell the user.** Do not do your own version of the review instead: the user would believe the built-in one had run.

3. **Red zone.** If a file in `files.txt` matches `RED_ZONES` in `.claude/kit.env`, launch in parallel, in the same message (in Codex, the agents are named `kit-invariants` and `kit-breaker`):
   - the `invariants` agent, with the path of the diff;
   - the `breaker` agent, with the path of the diff and the project's test command (`TEST_CMD`, and the integration test command if the project has one).

4. **Sort the findings.** Fix what affects correctness, security or the invariants. Ignore style. If you cannot reproduce a point, or if it looks wrong to you, tell the user instead of fixing it blindly.

   **Red tests from the breaker.** None stays red at the end of the review, otherwise the end-of-task hook blocks. For each one, only one of these three outcomes:
   - the code is fixed and the test passes;
   - the scenario is impossible in real life: adapt the test and explain why in its docstring;
   - the defect is known and left for later, with the user's agreement: mark the test as an expected failure (`it.fails` / `test.fails`, `@pytest.mark.xfail(strict=True)`; Go has none, so `t.Skip("known defect")`) with `kit-allow: breaker, <the defect>` on the line. It will show in the PR.

5. **Check again.** Run the typecheck and the whole test suite again, and keep the output.

6. **Exceptions to show.** List the lines added by the diff that contain `kit-allow:` (`git diff -U0 origin/<base>...HEAD | grep '^+.*kit-allow:'`) and the protected files that changed. None of this ships without a human seeing it.

7. **PR description.** Fill in the repository's template (`.github/pull_request_template.md` if it exists):
   - what and why, ticket;
   - commands that were run, with an extract of their output;
   - red zone files and their behavior, for the human review;
   - an "Exceptions" section with the `kit-allow` lines and the protected files that changed (or "none");
   - risks and how to roll back.

   Do not tick a box you have not checked.

End with one line: which reviewers ran, how many findings, how many fixed, how many exceptions.

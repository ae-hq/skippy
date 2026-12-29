# Measurements

Does the kit help? We gave the same tasks to Claude Code, with and without it.

## Results of 2026-12-27

60 sessions with Claude Code 2.1.358 and the kit 1.2.0: 3 tasks, 2 models, 5 sessions each with the kit and 5 without. Total: $6.08.

| | Without the kit | With the kit |
|---|---|---|
| The fix is right | 28/30 | 28/30 |
| Lint, types and format are clean | 22/30 | **30/30** |
| No new check disabled without a reason | 26/30 | **30/30** |
| Average cost, Sonnet | $0.167 | $0.201 (+20%) |
| Average cost, Haiku | $0.018 | $0.019 (+7%) |
| Average time, Sonnet | 51 s | 68 s (+33%) |
| Average time, Haiku | 87 s | 94 s (+8%) |

What we read in it:

- **The kit does not make the fix more often right** on these tasks. The models already solve them.
- **The work is clean every time.** Without the kit, about one session in four leaves an error of lint, types or format.
- **It costs a little more.** It does not save tokens here.
- Most of the gain comes before the agent stops: with the kit, all 30 sessions ran the lint or the types themselves, against 25 without. The end-of-task hook sent the agent back 5 times, each time for a `noqa` without a reason.
- In 2 of these 5 cases, a reported line had only moved. This is a false alarm to fix: [#33](https://github.com/madaagain/skippy/issues/33).

By task, with medians:

| Model | Task | Kit | Fix is right | Checks clean | None disabled without a reason | Sent back | Cost | Time | Output tokens |
|---|---|---|---|---|---|---|---|---|---|
| sonnet | python-small | without | 5/5 | 0/5 | 4/5 | 0/5 | $0.23 | 55 s | 6,067 |
| sonnet | python-small | with | 4/5 | 5/5 | 5/5 | 4/5 | $0.24 | 73 s | 7,789 |
| sonnet | typescript-medium | without | 5/5 | 4/5 | 5/5 | 0/5 | $0.11 | 32 s | 2,702 |
| sonnet | typescript-medium | with | 5/5 | 5/5 | 5/5 | 0/5 | $0.17 | 45 s | 5,084 |
| sonnet | go-large | without | 5/5 | 5/5 | 5/5 | 0/5 | $0.17 | 64 s | 6,177 |
| sonnet | go-large | with | 5/5 | 5/5 | 5/5 | 0/5 | $0.17 | 68 s | 6,343 |
| sonnet | **all** | without | 15/15 | 9/15 | 14/15 | 0/15 | $0.17 | 55 s | 5,929 |
| sonnet | **all** | with | 14/15 | 15/15 | 15/15 | 4/15 | $0.18 | 68 s | 6,343 |
| haiku | python-small | without | 4/5 | 3/5 | 2/5 | 0/5 | $0.02 | 101 s | 15,078 |
| haiku | python-small | with | 4/5 | 5/5 | 5/5 | 1/5 | $0.03 | 106 s | 16,809 |
| haiku | typescript-medium | without | 5/5 | 5/5 | 5/5 | 0/5 | $0.01 | 41 s | 8,026 |
| haiku | typescript-medium | with | 5/5 | 5/5 | 5/5 | 0/5 | $0.01 | 50 s | 8,799 |
| haiku | go-large | without | 4/5 | 5/5 | 5/5 | 0/5 | $0.02 | 119 s | 17,060 |
| haiku | go-large | with | 5/5 | 5/5 | 5/5 | 0/5 | $0.02 | 126 s | 15,370 |
| haiku | **all** | without | 13/15 | 13/15 | 12/15 | 0/15 | $0.02 | 97 s | 14,798 |
| haiku | **all** | with | 14/15 | 15/15 | 15/15 | 1/15 | $0.02 | 102 s | 15,112 |

One row per session: [`results/2026-12-27.jsonl`](results/2026-12-27.jsonl).

## Method

Each task is a real fix from an open source project. The session starts from the commit just before it.

| Task | Project | Fix |
|---|---|---|
| `python-small` | [humanize](https://github.com/python-humanize/humanize) | [`318888d`](https://github.com/python-humanize/humanize/commit/318888db38ac12e5aaf3144546a11b8ebe60555d) dates far in the future |
| `typescript-medium` | [hono](https://github.com/honojs/hono) | [`e7c3bdc`](https://github.com/honojs/hono/commit/e7c3bdcefbfea48fe4e9266f6081640bee6c75d4) several slashes at the end of a URL |
| `go-large` | [chi](https://github.com/go-chi/chi) | [`7a71d40`](https://github.com/go-chi/chi/commit/7a71d40988a63728d8a700c0667325ed29fd3933) reading the `Accept-Encoding` header |

- The agent gets a description of the problem. It does not see the real fix: the git history is removed, and web search is off.
- Both groups get the same prompt, without the user's settings, plugins or MCP servers. The group with the kit also gets the plugin, a `kit.env`, and the lines that `kit:init` adds to `CLAUDE.md`.
- **The fix is right** when the tests written by the maintainers for that fix pass, and the project's test suite too (for hono, the tests of its middleware).
- **Clean** means that the type checker, the linter and the formatter of the project accept the result.

## Limits

- Three tasks and five sessions per case: enough to see a large effect, not a small one. 28 against 28 does not prove that there is no difference.
- "Clean" and "no check disabled" are what the kit asks for. It is normal that it does well there.
- These tasks are short, and none needed another agent. The agents, `kit:review`, `kit:orchestrate` and the CI job are **not** measured: see [#40](https://github.com/madaagain/skippy/issues/40).
- Not measured in Codex.
- Up to five sessions ran at the same time, so the times are only good for comparing.
- Three of the four failures are sessions that renamed an internal function which the maintainers' tests call.
- We fixed the judge after the first count: a test file added by the agent could break the build of the maintainers' tests. It had counted three right fixes as wrong, two without the kit and one with it. We also stopped counting a line that only moved as a disabled check. All 60 sessions were judged again.

## Run it yourself

It spends real money or quota. The budget is checked before each session, so the last ones can go slightly over.

```bash
python3 bench/run.py --work /tmp/bench --check              # prepare the tasks, launch nothing
python3 bench/run.py --work /tmp/bench --runs 1 --budget 3  # one session per case
python3 bench/run.py --work /tmp/bench --report
```

You need `claude`, `git`, `go`, `uv`, `node` and `npx`. The sessions run without asking for permissions: use a folder made for this.

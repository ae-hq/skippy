# Contributing

Thank you for helping. You do not need to be an expert: the kit is a few Markdown files.

## Open an issue first

Every change starts with an [issue](https://github.com/madaagain/skippy/issues), even a small one. It avoids work that would not be merged. Only a typo can go straight to a pull request.

**You found a security problem?** Do not open an issue. Use "Report a vulnerability" in the [Security tab](https://github.com/madaagain/skippy/security).

## What gets accepted

- It fixes a real problem, that you can show with an example.
- It needs no setup beyond the two lines of the README, and adds no script and no file to the user's project.
- It works in Claude Code and in Codex. If it cannot, say why.
- It is short. Removing a line that changes nothing is a good contribution.

## Where things are

| Path | What it is |
|---|---|
| `plugins/kit/skills/task/SKILL.md` | `/kit:task`, for every day |
| `plugins/kit/skills/review/SKILL.md` | `/kit:review`, before a pull request |
| `plugins/kit/agents/` | the agents, for both tools |
| `tests/` | checks that the files can be read by the tools |

## Try your change

In Claude Code, load your copy for one session, from any project:

```bash
claude --plugin-dir /path/to/skippy/plugins/kit
```

In Codex, install your copy, and again after each change:

```bash
codex plugin marketplace add /path/to/skippy
codex plugin add kit@skippy
```

Run the command you changed on a real change, then the tests, with [`uv`](https://docs.astral.sh/uv/):

```bash
uvx --with pyyaml pytest -q tests
```

## Open the pull request

- One pull request per issue, with `Closes #<number>` in its description.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org): `feat: …`, `fix: …`, `docs: …`.
- Say what you tested, in which tool, and what you did not test.
- You may use an AI tool. You are the author: read every line, and do not credit the tool in commits.

By contributing, you agree that your work is published under the [MIT license](LICENSE).

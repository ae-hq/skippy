# Contributing

Thank you for helping. You do not need to be an expert: the kit is a few short bash scripts and Markdown files.

## Open an issue first

Every change starts with an issue, even a small one. It avoids work that would not be merged.

1. Look at the [open issues](https://github.com/madaagain/skippy/issues). Those marked [`good first issue`](https://github.com/madaagain/skippy/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) are a good start.
2. If yours is not there, [open it](https://github.com/madaagain/skippy/issues/new/choose).
3. Say in a comment that you are taking it, and how you plan to do it. Wait for an answer before a big change.

Only a typo can go straight to a pull request.

**You found a security problem?** Do not open an issue. Use "Report a vulnerability" in the [Security tab](https://github.com/madaagain/skippy/security).

## What gets accepted

The kit stays small on purpose.

- An addition fixes a real problem, that you can show or measure.
- It does nothing in a project without `.claude/kit.env`.
- It works in Claude Code and in Codex. If it cannot, say why.
- It does not rebuild what the tools already do.
- Messages use plain words, and say what to do next.

## Set up

You need `bash`, `git`, [`shellcheck`](https://www.shellcheck.net) and [`pipx`](https://pipx.pypa.io). Go is optional: one test uses it, and is skipped without it.

```bash
git clone https://github.com/<you>/skippy && cd skippy
git switch -c fix/short-name
```

Run the same checks as CI:

```bash
shellcheck -S error -s bash plugins/kit/hooks/*.sh plugins/kit/ci/*.sh
pipx run pytest==9.0.2 -q tests
```

## Try your change

In Claude Code, load your copy for one session, from any project that has a `.claude/kit.env`:

```bash
claude --plugin-dir /path/to/skippy/plugins/kit
```

In Codex, install your copy, and again after each change:

```bash
codex plugin marketplace add /path/to/skippy
codex plugin add kit@skippy
```

You can also run a hook by hand. It reads JSON, and exit code 2 means "refused":

```bash
echo '{"tool_input":{"file_path":"'"$PWD"'/CLAUDE.md"}}' | bash /path/to/skippy/plugins/kit/hooks/guard.sh; echo $?
```

## Where things are

| Path | What it is |
|---|---|
| `plugins/kit/hooks/` | the hooks. `lib.sh` holds what they share |
| `plugins/kit/ci/` | the job copied into projects |
| `plugins/kit/agents/`, `plugins/kit/codex/agents/` | the agents, for each tool |
| `plugins/kit/skills/` | `init`, `review` and `orchestrate` |
| `tests/` | the tests, in Python |
| `bench/` | the measurements |

## Rules for the code

- The scripts run on bash 3.2, the version of macOS: no `mapfile`, no associative arrays. Expand an array that may be empty with `"${a[@]+"${a[@]}"}"`.
- They need only bash, git, and one of `jq`, `python3` or `node`.
- The lists of patterns are the same in `hooks/` and in `ci/kit-ci.sh`, and the agents are the same for both tools. A test checks both.
- A fix comes with a test that fails without it.

## Add a language

1. `hooks/check.sh`: add its extensions to `CODE_EXT_REGEX`, and its ways to disable a check to `bypass_re`.
2. `hooks/lib.sh`: add its lint and test settings to `KIT_PROTECTED_DEFAULT`.
3. `ci/kit-ci.sh`: make the same changes.
4. `skills/init/SKILL.md`: give the commands to suggest.
5. `tests/test_hooks.py`: add the lines that must be reported, and ordinary lines that must not.
6. Run the hooks on a real project in that language, and say in the pull request what you saw.

[#28](https://github.com/madaagain/skippy/pull/28) did this for Python and Go.

## Open the pull request

- One pull request per issue, with `Closes #<number>` in its description.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org): `feat: …`, `fix: …`, `docs: …`.
- Say what you tested, in which tool, and what you did not test.
- You may use an AI tool. You are the author: read every line, and do not credit the tool in commits.

By contributing, you agree that your work is published under the [MIT license](LICENSE).

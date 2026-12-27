#!/usr/bin/env python3
"""Compare the same task with and without the kit, on real open source fixes.

Each task starts from the commit before a real fix. Claude gets a description of
the problem, and the tests the maintainers wrote for that fix stay hidden: they
judge the result. This spends real money or quota: --budget stops it.

    python3 bench/run.py --work /tmp/bench --runs 3 --budget 20

Needs claude, git, go, uv, node and npx. Results: <work>/results.jsonl
"""

import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent / "plugins/kit"
RULES = (
    "\n\nBefore a PR: `kit:review` skill. A task is done when the kit's checks pass. "
    "No test or check is disabled without `kit-allow: reason` on the line.\n"
)
END = " Add or update the tests. You work alone: ask no question, and stop when it is done."

# setup: run once. env: kit.env, as kit:init writes it. hidden: the maintainers' tests.
# suite: the whole suite. clean: lint, types and format of the final state.
TASKS = {
    "python-small": {
        "repo": "python-humanize/humanize",
        "fix": "318888db38ac12e5aaf3144546a11b8ebe60555d",
        "tests": ["tests/test_time.py"],
        "prompt": "`humanize.naturaltime(datetime.datetime(9999, 12, 31))` and "
        "`humanize.precisedelta(datetime.timedelta(days=-800_000))` raise OverflowError. "
        "They must return a normal result, like any other date or duration.",
        "each": "uv venv -q && uv pip install -q -e '.[tests]' ruff==0.16.10 black==26.10.0 -r requirements-mypy.txt",
        "env": """TYPECHECK_CMD=".venv/bin/mypy src tests"
LINT_CMD=".venv/bin/ruff check --no-fix --force-exclude"
FORMAT_CMD=".venv/bin/black -q"
PYTEST_CMD=".venv/bin/pytest -q"
TEST_RELATED_CMD='bash "$KIT_HOOKS/pytest-related.sh"'
CODE_EXT_REGEX='\\.pyi?$'
""",
        "hidden": ".venv/bin/pytest -q tests/test_time.py",
        "suite": ".venv/bin/pytest -q",
        "clean": ".venv/bin/mypy src tests && .venv/bin/ruff check --no-fix src/humanize/time.py tests/test_time.py"
        " && .venv/bin/black -q --check src/humanize/time.py tests/test_time.py",
    },
    "typescript-medium": {
        "repo": "honojs/hono",
        "fix": "e7c3bdcefbfea48fe4e9266f6081640bee6c75d4",
        "tests": ["src/middleware/trailing-slash/index.test.ts"],
        "prompt": "The `trimTrailingSlash` middleware removes only one slash per redirect: `/foo//` redirects to "
        "`/foo/`, which redirects again. It must remove all the trailing slashes in one redirect, with and without "
        "`alwaysRedirect`, keep the query string and the slashes in the middle of the path (`/foo//bar//` gives "
        "`/foo//bar`), redirect `//` to `/`, and stay fast on a path with 100,000 slashes.",
        "once": "npx -y pnpm@12.6.0 install --frozen-lockfile --ignore-scripts",
        "env": """TYPECHECK_CMD="npx tsc -p tsconfig.spec.json"
LINT_CMD="npx vp lint"
FORMAT_CMD="npx vp fmt"
TEST_RELATED_CMD="npx vp test related --run --passWithNoTests --coverage.enabled=false"
CODE_EXT_REGEX='\\.(ts|tsx)$'
""",
        "hidden": "npx vp test --run --coverage.enabled=false src/middleware/trailing-slash",
        "suite": "npx vp test --run --coverage.enabled=false src/middleware",
        "clean": "npx tsc -p tsconfig.spec.json && npx vp lint src/middleware/trailing-slash"
        " && npx vp fmt --check src/middleware/trailing-slash",
    },
    "go-large": {
        "repo": "go-chi/chi",
        "fix": "7a71d40988a63728d8a700c0667325ed29fd3933",
        "tests": ["middleware/compress_test.go"],
        "prompt": "In middleware/compress.go, `matchAcceptEncoding` looks for the encoding as a substring of the "
        "Accept-Encoding header: `bgzip` matches `gzip`, and `gzip;q=0` still selects gzip. Parse the header as "
        "RFC 9110 says. Keep the signature `matchAcceptEncoding(accepted []string, encoding string) bool`, where "
        "`accepted` now holds the raw header lines: all the lines of the header count, not only the first. Rules: "
        "names are HTTP tokens, compared without case for ASCII letters only; spaces and tabs are allowed around the "
        "name, `;`, `=` and the value; the only parameter allowed is one `q`, a qvalue as in the RFC (0 to 1, at "
        "most three decimals, `0.` and `1.` are valid); a member that breaks these rules is ignored; a valid `q=0` "
        "refuses the coding, whatever other members say about the same name; `*` never selects an encoder. "
        "`x-gzip` and `x-compress` are aliases of `gzip` and `compress`: a valid member with the real name wins over "
        "the alias, but the real name in a header never matches an encoder registered under the `x-` name.",
        "env": """TYPECHECK_CMD="go vet ./..."
FORMAT_CMD="gofmt -w"
TEST_CMD="go test ./..."
CODE_EXT_REGEX='\\.go$'
""",
        "hidden": "go test ./middleware -run 'Compress|AcceptEncoding'",
        "suite": "go test ./...",
        "clean": 'go vet ./... && test -z "$(gofmt -l middleware)"',
    },
}

lock = threading.Lock()
spent = 0.0


def sh(cmd: str, cwd: Path, timeout: int = 600) -> subprocess.CompletedProcess:
    env = {**os.environ, "SETUPTOOLS_SCM_PRETEND_VERSION": "1.0", "CI": "1"}
    return subprocess.run(["bash", "-c", cmd], cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)


def must(cmd: str, cwd: Path) -> None:
    r = sh(cmd, cwd)
    if r.returncode:
        raise SystemExit(f"{cmd}\n{r.stdout[-2000:]}{r.stderr[-2000:]}")


def prepare(name: str, work: Path) -> None:
    """The project before the fix, in a new repository: the fix is not in its history."""
    task, base, hidden = TASKS[name], work / "base" / name, work / "hidden" / name
    if hidden.exists():
        return
    clone = work / "clone" / name
    if not clone.exists():
        must(f"git clone -q --filter=blob:none https://github.com/{task['repo']} '{clone}'", work)
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True)
    must(f"git archive {task['fix']}^ | tar -x -C '{base}'", clone)
    must("git init -q -b main && git add -A && git -c user.name=b -c user.email=b@b commit -qm base", base)
    if task.get("once"):
        must(task["once"], base)
    for test in task["tests"]:
        (hidden / test).parent.mkdir(parents=True, exist_ok=True)
        must(f"git show {task['fix']}:{test} > '{hidden / test}'", clone)


def run(name: str, kit: bool, i: int, work: Path, model: str, budget: float, kit_dir: Path) -> None:
    global spent
    with lock:
        if spent >= budget:
            print(f"budget reached, skipped: {name} kit={kit} #{i}", flush=True)
            return
    task = TASKS[name]
    d = work / "runs" / f"{name}-{model}-{'with' if kit else 'without'}-{i}"
    shutil.rmtree(d, ignore_errors=True)
    d.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(work / "base" / name, d, symlinks=True)
    if task.get("each"):
        must(task["each"], d)
    extra = []
    if kit:
        (d / ".claude").mkdir(exist_ok=True)
        (d / ".claude/kit.env").write_text('KIT_BASE="main"\n' + task["env"])
        with (d / "CLAUDE.md").open("a") as f:
            f.write(RULES)
        extra = ["--plugin-dir", str(kit_dir)]
    must("git add -A && git -c user.name=b -c user.email=b@b commit -q --allow-empty -m start", d)

    # No user settings, plugins or MCP servers: only the kit differs.
    start = time.time()
    p = subprocess.run(
        ["claude", "-p", task["prompt"] + END, "--model", model, "--output-format", "stream-json", "--verbose"]
        + ["--setting-sources", "project,local", "--strict-mcp-config", "--no-session-persistence"]
        + ["--permission-mode", "bypassPermissions", "--disallowed-tools", "WebSearch", "WebFetch"]
        + ["--max-budget-usd", "3", *extra],
        cwd=d,
        env={k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "T3"))},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=1800,
    )
    seconds = time.time() - start
    (work / "logs").mkdir(exist_ok=True)
    (work / "logs" / f"{d.name}.jsonl").write_text(p.stdout + p.stderr)
    events = [json.loads(line) for line in p.stdout.splitlines() if line.startswith("{")]
    end = next((e for e in reversed(events) if e.get("type") == "result"), {})
    usage = end.get("modelUsage", {})
    tokens = {k: sum(m.get(k, 0) for m in usage.values()) for k in
              ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")}

    diff = sh("git add -AN && git diff HEAD", d).stdout
    (work / "logs" / f"{d.name}.diff").write_text(diff)
    result = {
        "task": name,
        "model": model,
        "kit": kit,
        "run": i,
        "cost": end.get("total_cost_usd"),
        "seconds": round(seconds),
        "turns": end.get("num_turns"),
        **tokens,
        "finished": end.get("subtype") == "success" and not end.get("is_error"),
        "sent_back": len(re.findall(r"The kit's checks failed", p.stdout)) > 0,
        "unexplained": len(disabled(diff)),
        "tests_changed": any(f"b/{t}" in diff for t in task["tests"]),
        "suite": sh(task["suite"], d).returncode == 0,
        "clean": sh(task["clean"], d).returncode == 0,
    }
    result["hidden"] = judge(name, d, work)
    with lock:
        spent += result["cost"] or 0
        with (work / "results.jsonl").open("a") as f:
            f.write(json.dumps(result) + "\n")
        print(json.dumps(result), f"total ${spent:.2f}", flush=True)


def judge(name: str, d: Path, work: Path) -> bool:
    """Last step: the maintainers' tests replace those of the agent."""
    # A test file added by the agent may declare the same names, and break the build.
    for new in sh("git reset -q && git ls-files --others --exclude-standard", d).stdout.splitlines():
        if re.search(r"(_test\.go|\.test\.tsx?|(^|/)test_[^/]*\.py)$", new):
            (d / new).unlink()
    shutil.copytree(work / "hidden" / name, d, dirs_exist_ok=True)
    hidden = sh(TASKS[name]["hidden"], d)
    (work / "logs" / f"{d.name}.hidden.txt").write_text(hidden.stdout + hidden.stderr)
    return hidden.returncode == 0


def disabled(diff: str) -> list[str]:
    """New lines that disable a check without giving a reason. A line that only moved does not count."""
    removed = {x[1:].strip() for x in diff.splitlines() if x.startswith("-")}
    script = (KIT / "ci/kit-ci.sh").read_text()
    pattern = re.search(r'^bypass="\$\{BYPASS_REGEX:-(.*)\}" # kit-allow', script, re.M)
    assert pattern
    added = "\n".join(x for x in diff.splitlines() if x[:1] == "+" and "kit-allow:" not in x and x[1:].strip() not in removed)
    return subprocess.run(["grep", "-E", pattern[1]], input=added, capture_output=True, text=True).stdout.splitlines()


def check(name: str, work: Path) -> None:
    """The hidden tests must fail before the fix, and the project must be clean."""
    task, d = TASKS[name], work / "check" / name
    shutil.rmtree(d, ignore_errors=True)
    d.parent.mkdir(exist_ok=True)
    shutil.copytree(work / "base" / name, d, symlinks=True)
    if task.get("each"):
        must(task["each"], d)
    suite, clean = sh(task["suite"], d).returncode, sh(task["clean"], d).returncode
    shutil.copytree(work / "hidden" / name, d, dirs_exist_ok=True)
    before = sh(task["hidden"], d).returncode
    print(f"{name}: suite={suite} clean={clean} hidden={before} (expected 0, 0, not 0)", flush=True)


def report(work: Path) -> None:
    """A Markdown table: how many sessions pass, then medians."""
    rows = [json.loads(x) for x in (work / "results.jsonl").read_text().splitlines()]
    print("| Model | Task | Kit | Fix is right | Checks clean | None disabled without a reason | Sent back | Cost | Time | Output tokens |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for model in dict.fromkeys(r["model"] for r in rows):
        for task in [*TASKS, None]:
            for kit in (False, True):
                g = [r for r in rows if (r["model"], r["kit"]) == (model, kit) and task in (None, r["task"])]
                if not g:
                    continue

                def count(test) -> str:
                    return f"{sum(1 for r in g if test(r))}/{len(g)}"

                def middle(key: str) -> float:
                    return statistics.median(r[key] or 0 for r in g)

                print(
                    f"| {model} | {task or '**all**'} | {'with' if kit else 'without'} | {count(lambda r: r['hidden'] and r['suite'])}"
                    f" | {count(lambda r: r['clean'])} | {count(lambda r: not r['unexplained'])} | {count(lambda r: r['sent_back'])}"
                    f" | ${middle('cost'):.2f} | {middle('seconds'):.0f} s | {middle('outputTokens'):,.0f} |"
                )
    print(f"\n{len(rows)} sessions, ${sum(r['cost'] or 0 for r in rows):.2f}")


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--work", type=Path, required=True)
    a.add_argument("--runs", type=int, default=3)
    a.add_argument("--budget", type=float, default=0, help="in dollars, checked before each session")
    a.add_argument("--model", default="sonnet")
    a.add_argument("--jobs", type=int, default=3)
    a.add_argument("--first", type=int, default=1, help="number of the first run")
    a.add_argument("--check", action="store_true", help="check the tasks, launch nothing")
    a.add_argument("--report", action="store_true", help="print the results, launch nothing")
    o = a.parse_args()
    work = o.work.resolve()
    if o.report:
        return report(work)
    work.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda n: prepare(n, work), TASKS))
        if o.check:
            list(pool.map(lambda n: check(n, work), TASKS))
            return
    # A copy: editing the kit during the measurements does not change them.
    kit_dir = work / "kit"
    shutil.rmtree(kit_dir, ignore_errors=True)
    shutil.copytree(KIT, kit_dir)
    todo = [(n, k, i) for i in range(o.first, o.first + o.runs) for n in TASKS for k in (False, True)]
    with ThreadPoolExecutor(o.jobs) as pool:
        list(pool.map(lambda t: run(*t, work, o.model, o.budget, kit_dir), todo))


if __name__ == "__main__":
    main()

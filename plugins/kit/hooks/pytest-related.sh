#!/usr/bin/env bash
# Runs the pytest tests related to the given files (repo-relative):
# a test file runs itself; a source file foo.py runs test_foo.py / foo_test.py
# wherever they are. Nothing related: success. pytest's "no tests collected"
# (exit 5) is a success too.
# In kit.env: TEST_RELATED_CMD='bash "$KIT_HOOKS/pytest-related.sh"'
# PYTEST_CMD overrides the runner (default: pytest -q), e.g. "uv run pytest -q".
set -uo pipefail

tests=()
add() { local t; for t in "$@"; do [ -f "$t" ] && tests+=("$t"); done; }
for f in "$@"; do
  case "$f" in *.py) ;; *) continue ;; esac
  base="$(basename "$f")"
  case "$base" in
    test_*.py|*_test.py) add "$f" ;;
    conftest.py) ;;
    *)
      name="${base%.py}"
      while IFS= read -r t; do add "$t"; done < <(git -c core.quotePath=false ls-files "*test_${name}.py" "*${name}_test.py" 2>/dev/null)
      ;;
  esac
done
[ "${#tests[@]}" -eq 0 ] && exit 0

uniq=()
while IFS= read -r t; do uniq+=("$t"); done < <(printf '%s\n' "${tests[@]}" | sort -u)

# Run from the project that owns the tests (nearest pyproject.toml), paths relative to it.
root="$(git rev-parse --show-toplevel)"
dir="$(dirname "${uniq[0]}")"
while [ "$dir" != "." ] && [ ! -f "$root/$dir/pyproject.toml" ]; do dir="$(dirname "$dir")"; done
args=()
for t in "${uniq[@]}"; do args+=("${t#"$dir"/}"); done
cd "$root/$dir" || exit 1
${PYTEST_CMD:-pytest -q} "${args[@]}"
rc=$?
[ $rc -eq 5 ] && exit 0
exit $rc

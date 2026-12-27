#!/usr/bin/env bash
# Stop: sends the agent back to work, once, while
#   - kit.env has a mistake that turns checks off;
#   - the typecheck, the lint or the tests related to the changed files fail;
#   - the diff adds a bypass (skipped test, ignore comment) without
#     "kit-allow: reason" on the line;
#   - the diff weakens the test or lint config in package.json / pyproject.toml;
#   - the diff deletes lines of the invariants file.
# Blocks once per stop: if the agent was already sent back (stop_hook_active),
# it may stop and must report what still fails. A failure it cannot fix
# never traps the session in a loop.
set -uo pipefail
. "$(dirname "$0")/lib.sh"

input="$(cat)"
kit_load || exit 0
[ "$(kit_json "$input" stop_hook_active)" = "true" ] && exit 0

ext="${CODE_EXT_REGEX:-\.(ts|tsx|js|jsx|mjs|cjs|py|pyi|go)$}"
ok_codes=" ${TEST_OK_CODES:-0} "

# Without quotePath=false, a name with an accent comes quoted and is missed.
git() { command git -c core.quotePath=false "$@"; }

# Every changed file (tracked changes and new files).
all=()
while IFS= read -r f; do
  [ -n "$f" ] && [ -f "$f" ] && all+=("$f")
done < <({ git diff --name-only HEAD 2>/dev/null; git ls-files --others --exclude-standard 2>/dev/null; } | sort -u)
[ "${#all[@]}" -eq 0 ] && exit 0

problem="$(kit_env_problem ./.claude/kit.env)"
if [ -n "$problem" ]; then
  printf '%s\n' "The kit cannot read .claude/kit.env, so your work was not checked:" "$problem" "" \
    "This file is protected: do not change it. Show this message to the user and suggest the corrected line." >&2
  exit 2
fi

code=()
for f in "${all[@]}"; do printf '%s\n' "$f" | grep -qE "$ext" && code+=("$f"); done
quoted=""
for f in "${code[@]+"${code[@]}"}"; do quoted+=" $(printf '%q' "$f")"; done

report=""
step() {
  local name="$1" cmd="$2" out rc
  [ -z "$cmd" ] && return 0
  out="$(eval "$cmd" 2>&1)"; rc=$?
  case "$ok_codes" in *" $rc "*) return 0 ;; esac
  report+=$'\n'"## ${name} failed (exit code ${rc})"$'\n'"Command: ${cmd}"$'\n'"$(printf '%s\n' "$out" | tail -n 60)"$'\n'
}

if [ "${#code[@]}" -gt 0 ]; then
  step "Typecheck" "${TYPECHECK_CMD:-}"
  [ -n "${LINT_CMD:-}" ] && step "Lint" "${LINT_CMD}${quoted}"
  if [ -n "${TEST_RELATED_CMD:-}" ]; then
    step "Related tests" "${TEST_RELATED_CMD}${quoted}"
  else
    step "Tests" "${TEST_CMD:-}"
  fi
fi

# Lines this diff adds, in every changed file.
added_in() {
  if git ls-files --error-unmatch "$1" >/dev/null 2>&1; then
    git diff -U0 HEAD -- "$1" 2>/dev/null | grep -E '^\+' | grep -vE '^\+\+\+ (b/|/dev/null)' || true
  else
    sed 's/^/+/' "$1"
  fi
}

bypass_re="${BYPASS_REGEX:-eslint-disable|@ts-ignore|@ts-nocheck|@ts-expect-error|biome-ignore|(^|[^[:alnum:]_])(it|test|describe)\.(skip|only|fails)\(|(^|[^[:alnum:]_])x(it|describe)\(|# *type: *ignore|# *((ruff|flake8): *)?(noqa|NOQA)|# *ruff: *(ignore|disable|file-ignore)\[|# *pyright: *(ignore|basic|.*= *(false|none))|# *mypy: *(ignore|disable|allow|no-)|# *pylint: *(disable|skip-file)|# *pragma: *no cover|pytest\.mark\.(skip|xfail)|pytest\.skip\(|unittest\.(skip|expectedFailure)|self\.skipTest\(|raise +(unittest\.)?SkipTest|//nolint|# *nosec|//gosec:disable|//lint:(ignore|file-ignore)|(^|[^[:alnum:]_])(t|b|f|tb|T\(\))\.Skip(f|Now)?\(}"
config_re="${CONFIG_REGEX:-\"(test|lint|typecheck|check)[^\"]*\"[[:space:]]*:|addopts|--ignore|--deselect|testpathignorepatterns|coveragepathignorepatterns|ignore_errors|per-file-ignores|extend-ignore|ignore_missing_imports|disable_error_code|typecheckingmode|^\+[[:space:]]*(report[a-z]+|(extend-)?exclude|omit|ignore)[[:space:]]*=}"
bypass=""
config=""
for f in "${all[@]}"; do
  added="$(added_in "$f")"
  [ -z "$added" ] && continue
  b="$(printf '%s\n' "$added" | grep -E "$bypass_re" | grep -v 'kit-allow:' | sed "s|^|${f}: |" || true)"
  [ -n "$b" ] && bypass+="$b"$'\n'
  if printf '%s\n' "$f" | grep -qE '(^|/)(package\.json|pyproject\.toml)$'; then
    c="$(printf '%s\n' "$added" | grep -iE "$config_re" | grep -v 'kit-allow:' | sed "s|^|${f}: |" || true)"
    [ -n "$c" ] && config+="$c"$'\n'
  fi
done
[ -n "$bypass" ] && report+=$'\n'"## Check disabled"$'\n'"These lines disable a check. Fix the cause, or add 'kit-allow: reason' on the line: the review will list it in the PR."$'\n'"$(printf '%s' "$bypass" | head -n 20)"$'\n'
[ -n "$config" ] && report+=$'\n'"## Test or lint settings changed"$'\n'"These lines change what is checked. If that is intended, add 'kit-allow: reason' on the line when the format allows it, otherwise tell the user:"$'\n'"$(printf '%s' "$config" | head -n 20)"$'\n'

if [ -n "${INVARIANTS_FILE:-}" ] && [ -f "$INVARIANTS_FILE" ]; then
  removed="$(git diff -U0 HEAD -- "$INVARIANTS_FILE" 2>/dev/null | grep -E '^-' | grep -vE '^--- (a/|/dev/null)' | head -n 10 || true)"
  [ -n "$removed" ] && report+=$'\n'"## Lines removed from ${INVARIANTS_FILE}"$'\n'"Invariants can be added or made more precise, never removed. Put these lines back, or ask the user:"$'\n'"${removed}"$'\n'
fi

if [ -n "$report" ]; then
  printf '%s\n' "The kit's checks failed. Fix them; if they are outside your task, say so clearly in your summary." "$report" >&2
  exit 2
fi
exit 0

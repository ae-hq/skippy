#!/usr/bin/env bash
# Stop: sends Claude back to work, once, while
#   - the typecheck, the lint or the tests related to the changed files fail;
#   - the diff adds a bypass (skipped test, ignore comment) without
#     "kit-allow: reason" on the line;
#   - the diff weakens the test or lint config in package.json / pyproject.toml;
#   - the diff deletes lines of the invariants file.
# Blocks once per stop: if Claude was already sent back (stop_hook_active),
# it may stop and must report what still fails. A failure it cannot fix
# never traps the session in a loop.
set -uo pipefail
. "$(dirname "$0")/lib.sh"

input="$(cat)"
kit_load || exit 0
[ "$(kit_json "$input" stop_hook_active)" = "true" ] && exit 0

ext="${CODE_EXT_REGEX:-\.(ts|tsx|js|jsx|mjs|cjs|py)$}"
ok_codes=" ${TEST_OK_CODES:-0} "

# Without quotePath=false, a name with an accent comes quoted and is missed.
git() { command git -c core.quotePath=false "$@"; }

# Every changed file (tracked changes and new files).
all=()
while IFS= read -r f; do
  [ -n "$f" ] && [ -f "$f" ] && all+=("$f")
done < <({ git diff --name-only HEAD 2>/dev/null; git ls-files --others --exclude-standard 2>/dev/null; } | sort -u)
[ "${#all[@]}" -eq 0 ] && exit 0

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
  report+=$'\n'"## ${name} a échoué (code ${rc})"$'\n'"Commande : ${cmd}"$'\n'"$(printf '%s\n' "$out" | tail -n 60)"$'\n'
}

if [ "${#code[@]}" -gt 0 ]; then
  step "Typecheck" "${TYPECHECK_CMD:-}"
  [ -n "${LINT_CMD:-}" ] && step "Lint" "${LINT_CMD}${quoted}"
  if [ -n "${TEST_RELATED_CMD:-}" ]; then
    step "Tests liés" "${TEST_RELATED_CMD}${quoted}"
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

bypass_re="${BYPASS_REGEX:-eslint-disable|@ts-ignore|@ts-nocheck|@ts-expect-error|biome-ignore|(^|[^[:alnum:]_])(it|test|describe)\.(skip|only|fails)\(|(^|[^[:alnum:]_])x(it|describe)\(|# *type: *ignore|# *noqa|# *pragma: *no cover|pytest\.mark\.(skip|xfail)|pytest\.skip\(|unittest\.skip}"
config_re="${CONFIG_REGEX:-\"(test|lint|typecheck|check)[^\"]*\"[[:space:]]*:|addopts|--ignore|--deselect|testpathignorepatterns|coveragepathignorepatterns|ignore_errors|per-file-ignores|extend-ignore|^\+[[:space:]]*(exclude|omit|ignore)[[:space:]]*=}"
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
[ -n "$bypass" ] && report+=$'\n'"## Contournement ajouté"$'\n'"Ces lignes désactivent une vérification. Corrige à la source, ou ajoute 'kit-allow: raison' sur la ligne : la revue la listera dans la PR."$'\n'"$(printf '%s' "$bypass" | head -n 20)"$'\n'
[ -n "$config" ] && report+=$'\n'"## Config de test ou de lint modifiée"$'\n'"Ces lignes changent ce qui est vérifié. Si c'est voulu, ajoute 'kit-allow: raison' sur la ligne quand le format le permet, sinon dis-le à l'utilisateur :"$'\n'"$(printf '%s' "$config" | head -n 20)"$'\n'

if [ -n "${INVARIANTS_FILE:-}" ] && [ -f "$INVARIANTS_FILE" ]; then
  removed="$(git diff -U0 HEAD -- "$INVARIANTS_FILE" 2>/dev/null | grep -E '^-' | grep -vE '^--- (a/|/dev/null)' | head -n 10 || true)"
  [ -n "$removed" ] && report+=$'\n'"## Lignes retirées de ${INVARIANTS_FILE}"$'\n'"On ajoute ou on précise un invariant, on n'en retire pas. Remets ces lignes, ou demande à l'utilisateur :"$'\n'"${removed}"$'\n'
fi

if [ -n "$report" ]; then
  printf '%s\n' "Vérifications du kit en échec. Corrige ; si c'est hors de ta tâche, dis-le clairement dans ton résumé." "$report" >&2
  exit 2
fi
exit 0

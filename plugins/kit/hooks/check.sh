#!/usr/bin/env bash
# Stop: a task does not end while the typecheck, the lint or the tests
# related to the changed files fail, or while the diff adds a bypass (skipped
# test, ignore comment) without "kit-allow: reason" on the line.
#
# Blocks once per stop: if Claude was already sent back (stop_hook_active),
# it may stop and must report what still fails. A failure it cannot fix (a
# broken test elsewhere) never traps the session in a loop.
# Exit 2 = the report goes back to Claude and the work continues.
set -uo pipefail
. "$(dirname "$0")/lib.sh"

input="$(cat)"
kit_load || exit 0
[ "$(kit_json "$input" stop_hook_active)" = "true" ] && exit 0

ext="${CODE_EXT_REGEX:-\.(ts|tsx|js|jsx|mjs|cjs|py)$}"

files=()
while IFS= read -r f; do
  [ -n "$f" ] && [ -f "$f" ] && files+=("$f")
done < <({ git diff --name-only HEAD 2>/dev/null; git ls-files --others --exclude-standard 2>/dev/null; } | grep -E "$ext" | sort -u)
[ "${#files[@]}" -eq 0 ] && exit 0

quoted=""
for f in "${files[@]}"; do quoted+=" $(printf '%q' "$f")"; done

report=""
step() {
  local name="$1" cmd="$2" out
  [ -z "$cmd" ] && return 0
  out="$(eval "$cmd" 2>&1)" && return 0
  report+=$'\n'"## ${name} a échoué"$'\n'"Commande : ${cmd}"$'\n'"$(printf '%s\n' "$out" | tail -n 60)"$'\n'
}

step "Typecheck" "${TYPECHECK_CMD:-}"
[ -n "${LINT_CMD:-}" ] && step "Lint" "${LINT_CMD}${quoted}"
if [ -n "${TEST_RELATED_CMD:-}" ]; then
  step "Tests liés" "${TEST_RELATED_CMD}${quoted}"
else
  step "Tests" "${TEST_CMD:-}"
fi

# Bypasses added by this diff (tracked changes and new files).
bypass_re="${BYPASS_REGEX:-eslint-disable|@ts-ignore|@ts-nocheck|@ts-expect-error|\b(it|test|describe)\.(skip|only)\(|\bx(it|describe)\(|# *type: *ignore|# *noqa|pytest\.mark\.skip|@pytest\.mark\.xfail}"
added="$(git diff -U0 HEAD -- "${files[@]}" 2>/dev/null | grep -E '^\+[^+]' || true)"
for f in "${files[@]}"; do
  git ls-files --error-unmatch "$f" >/dev/null 2>&1 || added+=$'\n'"$(cat "$f")"
done
bypass="$(printf '%s\n' "$added" | grep -E "$bypass_re" | grep -v 'kit-allow:' | head -n 20 || true)"
[ -n "$bypass" ] && report+=$'\n'"## Contournement ajouté"$'\n'"Ces lignes désactivent une vérification. Corrige à la source, ou ajoute 'kit-allow: raison' sur la ligne et dis-le dans ton résumé :"$'\n'"${bypass}"$'\n'

if [ -n "$report" ]; then
  printf '%s\n' "Vérifications du kit en échec. Corrige, ou si c'est hors de ta tâche, dis-le clairement dans ton résumé." "$report" >&2
  exit 2
fi
exit 0

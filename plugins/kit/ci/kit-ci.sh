#!/usr/bin/env bash
# CI check of the kit: what a local session cannot skip. Copied by kit:init
# to .github/kit/kit-ci.sh and run on every PR (kit-ci.yml).
# Fails when the PR:
#   - changes or deletes a migration already on the base;
#   - removes an invariant;
#   - disables a test or a check without "kit-allow: reason" on the line.
# Warns, for the human reviewer, about protected files, kit-allow lines and
# test or lint settings that change.
# Usage: bash .github/kit/kit-ci.sh <base branch>   (needs the base fetched)
set -uo pipefail

base="${1:-main}"
ref="origin/${base}"
if ! fork_point="$(git merge-base "$ref" HEAD)"; then
  echo "::error::Comparaison avec ${ref} impossible : rien n'a été contrôlé."
  exit 1
fi

# A PR does not choose the rules that judge it: they come from the base,
# except for the very first PR, when the base has none yet.
rules="$(mktemp)"
trap 'rm -f "$rules"' EXIT
if ! git show "${ref}:.claude/kit.env" >"$rules" 2>/dev/null; then
  cat .claude/kit.env >"$rules" 2>/dev/null
fi
set +u # kit.env may name $KIT_HOOKS, which only the hooks define
# shellcheck disable=SC1090
. "$rules"
set -u

# Same lists as the hooks (lib.sh and check.sh); tests/test_kit_ci.py checks it.
default='(^|/)(CLAUDE\.md|AGENTS\.md|\.claude/settings(\.local)?\.json|\.claude/kit\.env|eslint\.config\.[cm]?[jt]s|\.eslintrc[^/]*|\.eslintignore|biome\.jsonc?|\.prettierrc[^/]*|tsconfig[^/]*\.json|(vitest|jest|playwright)\.config\.[cm]?[jt]s|jest\.setup\.[cm]?[jt]s|pytest\.ini|tox\.ini|setup\.cfg|\.coveragerc|ruff\.toml|\.ruff\.toml|mypy\.ini|\.gitleaks\.toml|\.gitleaksignore|\.github/workflows/[^/]+|\.github/CODEOWNERS|\.github/kit/[^/]+)$'
protected="${PROTECTED_DEFAULT-$default}"
bypass="${BYPASS_REGEX:-eslint-disable|@ts-ignore|@ts-nocheck|@ts-expect-error|biome-ignore|(^|[^[:alnum:]_])(it|test|describe)\.(skip|only|fails)\(|(^|[^[:alnum:]_])x(it|describe)\(|# *type: *ignore|# *noqa|# *pragma: *no cover|pytest\.mark\.(skip|xfail)|pytest\.skip\(|unittest\.skip}" # kit-allow: the patterns searched for, nothing is disabled
config="${CONFIG_REGEX:-\"(test|lint|typecheck|check)[^\"]*\"[[:space:]]*:|addopts|--ignore|--deselect|testpathignorepatterns|coveragepathignorepatterns|ignore_errors|per-file-ignores|extend-ignore|^\+[[:space:]]*(exclude|omit|ignore)[[:space:]]*=}"
fail=0

# Without quotePath=false, a name with an accent comes quoted and matches nothing.
# Attributes come from the base too: "*.py -diff" would hide the added lines.
export GIT_ATTR_SOURCE="$fork_point"
diff() { git -c core.quotePath=false diff "$@"; }
names="$(diff --name-status -M "${ref}...HEAD")" || exit 1
lines="$(diff -U0 "${ref}...HEAD")" || exit 1

matches() { [ -n "$2" ] && grep -qE "$2" <<<"$1"; }

while IFS=$'\t' read -r status path rest; do
  [ -z "$status" ] && continue
  # A rename reports the old path first: both count.
  case "$status" in R* | C*) old="$path"; path="$rest" ;; *) old="$path" ;; esac

  if matches "$old" "${MIGRATIONS_REGEX:-}" && [ "${status:0:1}" != "A" ] &&
    git cat-file -e "${ref}:${old}" 2>/dev/null; then
    echo "::error file=${old}::Migration déjà sur ${base}, modifiée ou supprimée par cette PR. Corriger par une nouvelle migration."
    fail=1
  fi

  for p in "$old" "$path"; do
    if matches "$p" "$protected" || matches "$p" "${PROTECTED_PATHS:-}"; then
      echo "::warning file=${p}::Fichier de garde-fou modifié : à relire par un humain."
      break
    fi
  done
done <<<"$names"

# Rewording an invariant is allowed and reported; losing one fails: a number
# that disappears ("- **A1.** …"), or fewer items than before.
if [ -n "${INVARIANTS_FILE:-}" ] && git cat-file -e "${fork_point}:${INVARIANTS_FILE}" 2>/dev/null; then
  content() { git show "$1:${INVARIANTS_FILE}" 2>/dev/null; }
  numbers() { content "$1" | sed -nE 's/^[-*] +(\*\*)?([A-Z]+-?[0-9]+).*/\2/p' | LC_ALL=C sort -u; }
  item='^[[:space:]]*([-*+]|[0-9]+[.)])[[:space:]]'
  content "$fork_point" | grep -E "$item" >/dev/null || item='[^[:space:]]' # no list: count the lines
  before="$(content "$fork_point" | grep -cE "$item")"
  after="$(content HEAD | grep -cE "$item")"
  lost="$(LC_ALL=C comm -23 <(numbers "$fork_point") <(numbers HEAD) | tr '\n' ' ')"
  [ -z "$lost" ] && [ "$after" -lt "$before" ] && lost="${before} avant, ${after} après"
  if [ -n "$lost" ]; then
    echo "::error file=${INVARIANTS_FILE}::Invariants retirés : ${lost}"
    fail=1
  elif [ "$(diff --no-renames -U0 "${ref}...HEAD" -- "$INVARIANTS_FILE" | sed -n '/^@@/,$p' | grep -c '^-')" -gt 0 ]; then
    echo "::warning file=${INVARIANTS_FILE}::Invariant reformulé : à relire par un humain."
  fi
fi

# Added lines, as file<TAB>line number<TAB>text.
added="$(printf '%s\n' "$lines" | awk '
  /^diff --git / { header = 1; next }
  header && /^\+\+\+ b\// { file = substr($0, 7); sub(/\t$/, "", file); next }
  /^@@/ { header = 0; split($3, a, ","); line = substr(a[1], 2); next }
  !header && /^\+/ { print file "\t" line "\t" substr($0, 2); line++ }
')"
# Docs explain these markers: they are skipped.
while IFS=$'\t' read -r file line text; do
  matches "$file" '\.(md|mdx|txt)$' && continue
  if [[ "$text" == *kit-allow:* ]]; then
    echo "::warning file=${file},line=${line}::Exception kit-allow : ${text}"
  elif matches "$text" "$bypass"; then
    echo "::error file=${file},line=${line}::Vérification désactivée sans « kit-allow: raison »."
    fail=1
  fi
done < <(printf '%s\n' "$added" | grep -E "kit-allow:|${bypass}")

# JSON has no comments, so no kit-allow there: a warning, not a failure.
while IFS=$'\t' read -r file line text; do
  [[ "$text" == *kit-allow:* ]] && continue
  grep -qiE "$config" <<<"+$text" &&
    echo "::warning file=${file},line=${line}::Config de test ou de lint modifiée : à relire par un humain."
done < <(printf '%s\n' "$added" | grep -E $'^([^\t]*/)?(package\\.json|pyproject\\.toml)\t')

exit $fail

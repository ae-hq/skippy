#!/usr/bin/env bash
# CI check of the kit, the part a session cannot bypass. Copied by kit:init
# to .github/kit/kit-ci.sh and run on every PR (kit-ci.yml):
#   - fails if the PR changes or deletes a migration already on the base;
#   - lists, as warnings on the PR, the protected files it changes and the
#     code lines it adds with "kit-allow:" (docs that explain the rule are
#     skipped), for the human reviewer.
# Usage: bash .github/kit/kit-ci.sh <base branch>   (needs the base fetched)
set -uo pipefail

base="${1:-${KIT_BASE:-main}}"
[ -f .claude/kit.env ] && . ./.claude/kit.env
range="origin/${base}...HEAD"
fail=0

# Same default list as the hooks (plugins/kit/hooks/lib.sh).
default='(^|/)(CLAUDE\.md|AGENTS\.md|\.claude/settings(\.local)?\.json|\.claude/kit\.env|eslint\.config\.[cm]?[jt]s|\.eslintrc[^/]*|\.eslintignore|biome\.jsonc?|\.prettierrc[^/]*|tsconfig[^/]*\.json|(vitest|jest|playwright)\.config\.[cm]?[jt]s|jest\.setup\.[cm]?[jt]s|pytest\.ini|tox\.ini|setup\.cfg|\.coveragerc|ruff\.toml|\.ruff\.toml|mypy\.ini|\.github/workflows/[^/]+|\.github/CODEOWNERS|\.github/kit/[^/]+)$'
protected="${PROTECTED_DEFAULT-$default}"

while IFS=$'\t' read -r status path rest; do
  [ -z "$status" ] && continue
  # A rename reports the old path first.
  case "$status" in R*|C*) old="$path"; path="$rest" ;; *) old="$path" ;; esac

  if [ -n "${MIGRATIONS_REGEX:-}" ] && printf '%s\n' "$old" | grep -qE "$MIGRATIONS_REGEX" \
     && git cat-file -e "origin/${base}:${old}" 2>/dev/null \
     && [ "${status:0:1}" != "A" ]; then
    echo "::error file=${old}::Migration déjà sur ${base}, modifiée ou supprimée par cette PR. Corriger par une nouvelle migration."
    fail=1
  fi

  if { [ -n "$protected" ] && printf '%s\n' "$path" | grep -qE "$protected"; } ||
     { [ -n "${PROTECTED_PATHS:-}" ] && printf '%s\n' "$path" | grep -qE "$PROTECTED_PATHS"; }; then
    echo "::warning file=${path}::Fichier de garde-fou modifié : à relire par un humain."
  fi
done < <(git diff --name-status -M "$range")

git diff -U0 "$range" | awk '
  /^\+\+\+ b\// { file = substr($0, 7); next }
  /^@@/ { split($3, a, ","); line = substr(a[1], 2); next }
  /^\+/ { if ($0 ~ /kit-allow:/ && file !~ /\.(md|mdx|txt)$/) printf "::warning file=%s,line=%s::Exception kit-allow : %s\n", file, line, substr($0, 2); line++; next }
'

exit $fail

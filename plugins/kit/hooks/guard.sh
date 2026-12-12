#!/usr/bin/env bash
# PreToolUse (Edit|Write|MultiEdit): refuses an edit to
#   - a file that defines the project's guardrails (PROTECTED_PATHS);
#   - a migration already merged on the base branch (MIGRATIONS_REGEX).
#     A migration that exists only on this branch can still be edited.
# Exit 2 = refused, the reason goes back to Claude.
set -uo pipefail
. "$(dirname "$0")/lib.sh"

input="$(cat)"
kit_load || exit 0

file="$(kit_json "$input" tool_input.file_path)"
[ -z "$file" ] && exit 0
rel="${file#"$KIT_ROOT"/}"

if [ -n "${PROTECTED_PATHS:-}" ] && printf '%s\n' "$rel" | grep -qE "$PROTECTED_PATHS"; then
  echo "Refusé par le kit : ${rel} définit un garde-fou du projet. Dis à l'utilisateur ce que tu veux y changer et pourquoi ; il le fera lui-même." >&2
  exit 2
fi

if [ -n "${MIGRATIONS_REGEX:-}" ] && printf '%s\n' "$rel" | grep -qE "$MIGRATIONS_REGEX"; then
  base="$(kit_base)"
  if git cat-file -e "origin/${base}:${rel}" 2>/dev/null || git cat-file -e "${base}:${rel}" 2>/dev/null; then
    echo "Refusé par le kit : ${rel} est déjà sur ${base}, donc jouée quelque part. Corrige par une nouvelle migration." >&2
    exit 2
  fi
fi

exit 0

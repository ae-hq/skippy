#!/usr/bin/env bash
# PreToolUse (Edit|Write|MultiEdit): refuses an edit to a protected file
# (lib.sh: config that defines how the work is checked) or to a migration
# already on the base branch. A migration only on this branch stays editable.
# Exit 2 = refused, the reason goes back to Claude.
set -uo pipefail
. "$(dirname "$0")/lib.sh"

input="$(cat)"
kit_load || exit 0

file="$(kit_json "$input" tool_input.file_path)"
[ -z "$file" ] && exit 0
rel="${file#"$KIT_ROOT"/}"

if kit_protected "$rel"; then
  echo "Refusé par le kit : ${rel} définit comment le travail est vérifié. Dis à l'utilisateur ce que tu veux y changer et pourquoi ; il le fera lui-même. Ne passe pas par Bash pour le modifier." >&2
  exit 2
fi
if kit_frozen "$rel"; then
  echo "Refusé par le kit : ${rel} est déjà sur $(kit_base), donc jouée quelque part. Corrige par une nouvelle migration." >&2
  exit 2
fi
exit 0

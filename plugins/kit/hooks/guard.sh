#!/usr/bin/env bash
# PreToolUse (Edit|Write|MultiEdit, and apply_patch in Codex): refuses an edit to a protected file
# (lib.sh: config that defines how the work is checked) or to a migration
# already on the base branch. A migration only on this branch stays editable.
# Exit 2 = refused, the reason goes back to the agent.
set -uo pipefail
. "$(dirname "$0")/lib.sh"

input="$(cat)"
kit_load || exit 0

while IFS= read -r rel; do
  [ -z "$rel" ] && continue
  if kit_protected "$rel"; then
    echo "Refused by the kit: ${rel} defines how the work is checked. Tell the user what you want to change in it and why; they will do it themselves. Do not use the shell to change it." >&2
    exit 2
  fi
  if kit_frozen "$rel"; then
    echo "Refused by the kit: ${rel} is already on $(kit_base), so it has run somewhere. Fix it with a new migration." >&2
    exit 2
  fi
done < <(kit_edited "$input")
exit 0

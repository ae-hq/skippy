#!/usr/bin/env bash
# PostToolUse (Edit|Write|MultiEdit): formats each edited file with FORMAT_CMD
# (the file path is appended). Never blocks: a formatter error is ignored.
set -uo pipefail
. "$(dirname "$0")/lib.sh"

input="$(cat)"
kit_load || exit 0
[ -z "${FORMAT_CMD:-}" ] && exit 0

while IFS= read -r rel; do
  [ -n "$rel" ] && [ -f "$rel" ] || continue
  printf '%s\n' "$rel" | grep -qE "${CODE_EXT_REGEX:-.}" || continue
  eval "$FORMAT_CMD $(printf '%q' "$rel")" >/dev/null 2>&1 </dev/null || true
done < <(kit_edited "$input")
exit 0

#!/usr/bin/env bash
# PostToolUse (Edit|Write|MultiEdit): formats the edited file with FORMAT_CMD
# (the file path is appended). Never blocks: a formatter error is ignored.
set -uo pipefail
. "$(dirname "$0")/lib.sh"

input="$(cat)"
kit_load || exit 0
[ -z "${FORMAT_CMD:-}" ] && exit 0

file="$(kit_json "$input" tool_input.file_path)"
[ -z "$file" ] || [ ! -f "$file" ] && exit 0
rel="${file#"$KIT_ROOT"/}"
printf '%s\n' "$rel" | grep -qE "${CODE_EXT_REGEX:-.}" || exit 0

eval "$FORMAT_CMD $(printf '%q' "$rel")" >/dev/null 2>&1 || true
exit 0

#!/usr/bin/env bash
# PreToolUse (Bash): the same refusal as guard.sh when a shell command writes
# a protected file or a frozen migration (redirect, sed -i, tee, mv, cp, rm…).
# A heuristic: it reads the command text, not what it will really do. CI
# (ci/kit-ci.sh) is the guarantee.
set -uo pipefail
. "$(dirname "$0")/lib.sh"

input="$(cat)"
kit_load || exit 0
cmd="$(kit_json "$input" tool_input.command)"
[ -z "$cmd" ] && exit 0

norm() {
  local p="${1#\"}"; p="${p%\"}"; p="${p#\'}"; p="${p%\'}"
  p="${p#"$KIT_ROOT"/}"; p="${p#./}"
  printf '%s' "$p"
}

hit=""
check_path() {
  local rel
  rel="$(norm "$1")"
  [ -z "$rel" ] && return
  if kit_protected "$rel" || kit_frozen "$rel"; then hit="$rel"; fi
}

# 1. Redirect targets: > file, >> file (not >&2, not /dev/null).
while IFS= read -r t; do
  [ -n "$t" ] && [ "$t" != "/dev/null" ] && check_path "$t"
done < <(printf '%s\n' "$cmd" | grep -oE '[0-9]?>>?[[:space:]]*[^[:space:]&;|<>()]+' | sed -E 's/^[0-9]?>>?[[:space:]]*//')

# A patch given to the shell (Codex: apply_patch <<EOF).
while IFS= read -r t; do check_path "$t"; done < <(kit_edited "$input")

# 2. Commands that change files in place: every path-looking word counts.
write_verbs='(^|[;&|[:space:](])(sed[[:space:]]+(-[a-zA-Z]*i|--in-place)|perl[[:space:]]+-[a-zA-Z]*i|tee|mv|cp|rm|truncate|dd|install|ln|git[[:space:]]+(checkout|restore|rm|mv|apply)|patch)([[:space:]]|$)'
if [ -z "$hit" ] && printf '%s\n' "$cmd" | grep -qE "$write_verbs"; then
  while IFS= read -r t; do check_path "$t"; done < <(printf '%s\n' "$cmd" | grep -oE "[^[:space:];&|<>()]+")
fi

# 3. Scripts that open a file for writing (python/node one-liners).
if [ -z "$hit" ] && printf '%s\n' "$cmd" | grep -qE "open\([^)]*['\"][wa]|writeFile|write_text"; then
  while IFS= read -r t; do check_path "$t"; done < <(printf '%s\n' "$cmd" | grep -oE "[A-Za-z0-9_./-]+\.[A-Za-z0-9]+")
fi

if [ -n "$hit" ]; then
  echo "Refused by the kit: this command seems to change ${hit}, which is protected (guardrail file, or migration already on $(kit_base)). Do not work around the guard: tell the user what you want to change. If the command only reads this file, rewrite it without a redirect or a command that writes." >&2
  exit 2
fi
exit 0

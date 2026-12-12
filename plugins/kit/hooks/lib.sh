# Shared by the kit hooks. Sourced, not run.
# Every hook is a no-op outside a git repo or without .claude/kit.env:
# installing the kit never changes a project that did not opt in.

kit_load() {
  KIT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || return 1
  [ -f "$KIT_ROOT/.claude/kit.env" ] || return 1
  cd "$KIT_ROOT" || return 1
  # shellcheck disable=SC1091
  . ./.claude/kit.env
  return 0
}

# Read one top-level or nested string field from the hook's JSON input.
# kit_json '<json>' tool_input.file_path
kit_json() {
  local json="$1" path="$2"
  if command -v jq >/dev/null 2>&1; then
    printf '%s' "$json" | jq -r ".${path} // empty" 2>/dev/null
  elif command -v python3 >/dev/null 2>&1; then
    printf '%s' "$json" | python3 -c '
import json, sys
v = json.load(sys.stdin)
for k in sys.argv[1].split("."):
    v = v.get(k) if isinstance(v, dict) else None
print("" if v is None else (str(v).lower() if isinstance(v, bool) else v), end="")
' "$path" 2>/dev/null
  elif command -v node >/dev/null 2>&1; then
    printf '%s' "$json" | node -e '
let s = ""; process.stdin.on("data", d => (s += d)).on("end", () => {
  try { let v = JSON.parse(s); for (const k of process.argv[1].split(".")) v = v?.[k];
        process.stdout.write(v == null ? "" : String(v)); } catch {} });' "$path" 2>/dev/null
  fi
}

# The branch PRs go to: KIT_BASE, else the remote's default branch, else main.
kit_base() {
  if [ -n "${KIT_BASE:-}" ]; then printf '%s' "$KIT_BASE"; return; fi
  local head
  head="$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null)"
  printf '%s' "${head#origin/}" | grep . || printf 'main'
}

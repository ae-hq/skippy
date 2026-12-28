# Shared by the kit hooks. Sourced, not run.
# Every hook is a no-op outside a git repo or without .claude/kit.env:
# installing the kit never changes a project that did not opt in.
# The hooks are a net that catches mistakes early, not a barrier: the
# barrier is CI (ci/kit-ci.sh) and a human reading the red zones.

KIT_HOOKS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export KIT_HOOKS

# Files that define how the work is checked: changing one could make a
# failing check pass. Applied in every project; kit.env can replace it
# (PROTECTED_DEFAULT) or add to it (PROTECTED_PATHS).
KIT_PROTECTED_DEFAULT='(^|/)(CLAUDE(\.local)?\.md|AGENTS\.md|\.claude/settings(\.local)?\.json|\.claude/kit\.env|\.codex/(config\.toml|hooks\.json)|eslint\.config\.[cm]?[jt]s|\.eslintrc[^/]*|\.eslintignore|biome\.jsonc?|\.prettierrc[^/]*|tsconfig[^/]*\.json|(vitest|jest|playwright)\.config\.[cm]?[jt]s|jest\.setup\.[cm]?[jt]s|\.?pytest\.(ini|toml)|tox\.ini|setup\.cfg|\.coveragerc|ruff\.toml|\.ruff\.toml|\.?mypy\.ini|pyrightconfig\.json|\.flake8|\.?pylintrc(\.toml)?|\.golangci\.(ya?ml|toml|json)|staticcheck\.conf|\.gitleaks\.toml|\.gitleaksignore|\.github/workflows/[^/]+|\.github/CODEOWNERS|\.github/kit/[^/]+)$'

kit_load() {
  KIT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || return 1
  [ -f "$KIT_ROOT/.claude/kit.env" ] || return 1
  cd "$KIT_ROOT" || return 1
  set +u # an unknown variable in kit.env must not stop the hook
  # shellcheck disable=SC1091
  . ./.claude/kit.env 2>/dev/null # check.sh reports what is wrong in it
  set -u
  export PYTEST_CMD # read by pytest-related.sh
  PROTECTED_DEFAULT="${PROTECTED_DEFAULT-$KIT_PROTECTED_DEFAULT}"
  return 0
}

# What is wrong in a kit.env, or nothing: a typo would turn checks off silently.
kit_env_problem() {
  (
    set +u
    # shellcheck disable=SC1090
    . "$1" 2>&1 >/dev/null
    for name in CODE_EXT_REGEX RED_ZONES PROTECTED_DEFAULT PROTECTED_PATHS MIGRATIONS_REGEX BYPASS_REGEX CONFIG_REGEX; do
      grep -E -- "${!name}" </dev/null >/dev/null 2>&1
      [ $? -gt 1 ] && echo "$name is not a valid regular expression: ${!name}"
    done
  )
}

# For a project with several languages, in kit.env: runs a command on the files
# that match a regex, and succeeds when there are none.
#   lint() { kit_only '\.py$' ruff check -- "$@"; }
kit_only() {
  local re="$1" cmd=() files=() f
  shift
  while [ $# -gt 0 ] && [ "$1" != "--" ]; do cmd+=("$1"); shift; done
  [ $# -gt 0 ] && shift
  for f in "$@"; do printf '%s\n' "$f" | grep -qE "$re" && files+=("$f"); done
  [ "${#files[@]}" -eq 0 ] || "${cmd[@]}" "${files[@]}"
}

# Read one field (dotted path) from the hook's JSON input.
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
  head="${head#origin/}"
  printf '%s' "${head:-main}"
}

# Fetch the base branch at most every 5 minutes, failing fast offline: a
# migration merged by someone else since the last fetch is then frozen too.
kit_fresh_base() {
  local base stamp now last
  base="$(kit_base)"
  stamp="$(git rev-parse --git-path kit-fetch-stamp 2>/dev/null)" || return 0
  now="$(date +%s)"
  last="$(cat "$stamp" 2>/dev/null || echo 0)"
  [ $((now - last)) -lt 300 ] && return 0
  GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND="ssh -o ConnectTimeout=5 -o BatchMode=yes" \
    git -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=5 fetch -q origin "$base" 2>/dev/null \
    && printf '%s' "$now" > "$stamp"
  return 0
}

# The repo-relative files a call edits, one per line. Claude Code gives an
# absolute tool_input.file_path. Codex gives a patch in tool_input.command,
# with paths relative to the session's folder.
kit_edited() {
  local json="$1" file cwd
  file="$(kit_json "$json" tool_input.file_path)"
  if [ -n "$file" ]; then printf '%s\n' "${file#"$KIT_ROOT"/}"; return; fi
  cwd="$(kit_json "$json" cwd)"
  kit_json "$json" tool_input.command | tr -d '\r' |
    sed -nE 's/^[[:space:]]*\*\*\* (Add File|Update File|Delete File|Move to): (.*[^[:space:]])[[:space:]]*$/\2/p' |
    while IFS= read -r file; do
      file="${file#./}"
      case "$file" in /*) ;; *) file="${cwd:-$KIT_ROOT}/$file" ;; esac
      printf '%s\n' "${file#"$KIT_ROOT"/}"
    done
}

# Is this repo-relative path protected?
kit_protected() {
  local rel="$1"
  { [ -n "${PROTECTED_DEFAULT:-}" ] && printf '%s\n' "$rel" | grep -qE "$PROTECTED_DEFAULT"; } ||
    { [ -n "${PROTECTED_PATHS:-}" ] && printf '%s\n' "$rel" | grep -qE "$PROTECTED_PATHS"; }
}

# Is this repo-relative path a migration already on the base branch?
kit_frozen() {
  local rel="$1" base
  [ -n "${MIGRATIONS_REGEX:-}" ] && printf '%s\n' "$rel" | grep -qE "$MIGRATIONS_REGEX" || return 1
  kit_fresh_base
  base="$(kit_base)"
  git cat-file -e "origin/${base}:${rel}" 2>/dev/null || git cat-file -e "${base}:${rel}" 2>/dev/null
}

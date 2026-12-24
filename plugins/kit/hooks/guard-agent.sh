#!/usr/bin/env bash
# PreToolUse (Agent): refuses a generalist agent launched without a model,
# since it would silently run on the conversation's, often the most expensive.
#   refused  general-purpose, claude, Explore, or no type at all
#   allowed  any call that names a model
#   allowed  fork: always keeps its parent's model, and reuses its cache
#   allowed  Plan: a plan is worth the conversation's model
#   allowed  any other agent: its definition is where its model is chosen
#   allowed  calls made inside a subagent: a built-in skill that runs in one,
#            such as code-review, follows its own recipe
set -uo pipefail
. "$(dirname "$0")/lib.sh"

input="$(cat)"
kit_load || exit 0
# The user already chose a model for every subagent.
chosen="${CLAUDE_CODE_SUBAGENT_MODEL:-}"
[ "$chosen" = "inherit" ] && chosen="" # same as unset
[ -n "$chosen${CLAUDE_CODE_SUBAGENT_MODEL_FORCE:-}" ] && exit 0
[ "$(kit_json "$input" tool_name)" = "Agent" ] || exit 0
[ -n "$(kit_json "$input" agent_id)" ] && exit 0
[ -n "$(kit_json "$input" tool_input.model)" ] && exit 0

type="$(kit_json "$input" tool_input.subagent_type)"
case "${type:-general-purpose}" in
  general-purpose | claude | Explore) ;;
  *) exit 0 ;;
esac

cat >&2 <<MSG
Refused by the kit: '${type:-general-purpose}' without a model would run on the conversation's model. Choose by the work to do:
- kit:scout (haiku): search the code, read docs or logs;
- kit:coder (sonnet): code a well-described subtask;
- kit:expert (opus): subtle bug, architecture.
Reviewing or judging code is not a job for kit:scout: keep your agent and add model: sonnet, or opus if the risk is high.
Other work: add model: haiku, sonnet or opus. Small task: do it yourself, without an agent.
MSG
exit 2

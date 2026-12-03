#!/usr/bin/env bash
# Shared config library for ~/.config/ai-notify/config
# This file only defines functions — it does NOT write anything on source.

AI_NOTIFY_CONFIG="${HOME}/.config/ai-notify/config"
NOTIFY_CATEGORY_KEYS=(NOTIFY_COMPLETION NOTIFY_AUTHORIZATION NOTIFY_USER_INPUT NOTIFY_FAILURE)
NOTIFY_LEGACY_CATEGORY_KEYS=(NOTIFY_ACTION_REQUIRED NOTIFY_CODEX_HUMAN_APPROVAL NOTIFY_CODEX_USER_INPUT)
# Handoff loop progress switches; attention notices have no switch.
NOTIFY_HANDOFF_KEYS=(NOTIFY_HANDOFF_IMPLEMENT NOTIFY_HANDOFF_REVIEW NOTIFY_HANDOFF_FINISH)

# Snapshot category keys from the environment before any config file is sourced,
# so the environment and the file stay separate sources (design decision 2).
for _notify_key in "${NOTIFY_CATEGORY_KEYS[@]}" "${NOTIFY_LEGACY_CATEGORY_KEYS[@]}" "${NOTIFY_HANDOFF_KEYS[@]}"; do
  printf -v "_NOTIFY_ENV_${_notify_key}" '%s' "${!_notify_key:-}"
done
unset _notify_key

# Only the exact strings true and false count as defined.
_notify_bool() { case "$1" in true|false) printf '%s\n' "$1" ;; *) return 1 ;; esac; }

_notify_file_value() {
  local key="$1" line value="" found=false
  [[ -r "${AI_NOTIFY_CONFIG}" ]] || return 1
  while IFS= read -r line || [[ -n "${line}" ]]; do
    [[ "${line}" == "${key}="* ]] && { value="${line#*=}"; found=true; }
  done < "${AI_NOTIFY_CONFIG}"
  [[ "${found}" == true ]] || return 1
  value="${value#\"}"; value="${value%\"}"; value="${value#\'}"; value="${value%\'}"
  _notify_bool "${value}"
}

_notify_env_value() { local var="_NOTIFY_ENV_$1"; _notify_bool "${!var:-}"; }

# Legacy keys of one source: any true wins; otherwise any false; otherwise undefined.
_notify_legacy() {
  local source="$1" key value any_false=false
  shift
  for key in "$@"; do
    value="$("_notify_${source}_value" "${key}")" || continue
    [[ "${value}" == true ]] && { echo true; return 0; }
    any_false=true
  done
  [[ "${any_false}" == true ]] && echo false
}

# Order: env new key → env legacy keys → file new key → file legacy keys → default.
notify_category_value() {
  local key="$1" legacy=() value
  case "${key}" in
    NOTIFY_AUTHORIZATION) legacy=(NOTIFY_ACTION_REQUIRED NOTIFY_CODEX_HUMAN_APPROVAL) ;;
    NOTIFY_USER_INPUT) legacy=(NOTIFY_ACTION_REQUIRED NOTIFY_CODEX_USER_INPUT) ;;
    NOTIFY_COMPLETION|NOTIFY_FAILURE|NOTIFY_HANDOFF_IMPLEMENT|NOTIFY_HANDOFF_REVIEW|NOTIFY_HANDOFF_FINISH) ;;
    *) return 1 ;;
  esac
  for source in env file; do
    value="$("_notify_${source}_value" "${key}")" && { echo "${value}"; return 0; }
    if [[ ${#legacy[@]} -gt 0 ]]; then
      value="$(_notify_legacy "${source}" "${legacy[@]}")"
      [[ -n "${value}" ]] && { echo "${value}"; return 0; }
    fi
  done
  case "${key}" in
    NOTIFY_COMPLETION)
      case "${NOTIFY_LEVEL:-all}" in attention_required|notify_only) echo false ;; *) echo true ;; esac ;;
    *) echo true ;;
  esac
}

notify_category_enabled() { [[ "$(notify_category_value "$1")" == "true" ]]; }

# Return a canonical notification level; keep the old value as a read-time alias.
normalize_notify_level() {
  case "${1:-all}" in
    all|attention_required) printf '%s\n' "${1:-all}" ;;
    notify_only) printf '%s\n' "attention_required" ;;
    *) return 1 ;;
  esac
}

# Read (source) the config file into the current shell environment.
# Usage: read_config
read_config() {
  if [[ -f "${AI_NOTIFY_CONFIG}" ]]; then
    # shellcheck source=/dev/null
    source "${AI_NOTIFY_CONFIG}"
  fi
}

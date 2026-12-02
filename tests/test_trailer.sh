#!/usr/bin/env bash
set -euo pipefail

repo="$(cd "$(dirname "$0")/.." && pwd)"
skills="$repo/template/common/skills"
trailer="$skills/git-commit-writer/scripts/trailer"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
unset PI_CODING_AGENT PI_MODEL PI_SUBAGENT_PARENT_SESSION

check_output() {
    local name="$1" expected="$2"
    shift 2
    if ! env "$@" > "$tmp/actual"; then
        printf '❌ %s: expected the trailer command to succeed\n' "$name" >&2
        exit 1
    fi
    printf '%s\n' "$expected" > "$tmp/expected"
    if ! diff -u "$tmp/expected" "$tmp/actual"; then
        printf '❌ %s: trailer output differs\n' "$name" >&2
        exit 1
    fi
}

check_output 'Claude Code mapping' $'Co-Authored-By: Claude Code <noreply@anthropic.com>\nAI-Assisted-By: Claude Opus 5.5' \
    "$trailer" --tool 'Claude Code' --model 'Claude Opus 5.5'
check_output 'Codex mapping' $'Co-Authored-By: Codex <noreply@openai.com>\nAI-Assisted-By: gpt-6.2-sol' \
    "$trailer" --tool Codex --model gpt-6.2-sol
check_output 'unmapped tool' $'Co-Authored-By: Antigravity\nAI-Assisted-By: Gemini 3' \
    "$trailer" --tool Antigravity --model 'Gemini 3'
check_output 'case-insensitive mapping' $'Co-Authored-By: Claude Code <noreply@anthropic.com>\nAI-Assisted-By: model' \
    "$trailer" --tool 'cLaUdE cOdE' --model model

check_error() {
    local name="$1"
    shift
    if "$trailer" "$@" > "$tmp/actual" 2> "$tmp/error" ||
        [[ -s "$tmp/actual" || ! -s "$tmp/error" ]]; then
        printf '❌ %s: expected failure with stderr and no stdout\n' "$name" >&2
        exit 1
    fi
}

check_output 'omitted model' 'Co-Authored-By: Pi' "$trailer" --tool Pi
check_output 'empty model' 'Co-Authored-By: Pi' "$trailer" --tool Pi --model ''
check_error 'omitted tool' --model model
check_error 'empty tool' --tool '' --model model
check_error 'unknown flag' --tool Codex --model model --unknown
check_error 'missing flag value' --tool --model model
check_error 'multiline input' --tool Codex --model $'model\nRefs: #19'

check_output 'Pi runtime model' $'Co-Authored-By: Pi\nAI-Assisted-By: model' \
    PI_CODING_AGENT=true PI_MODEL=model "$trailer" --tool Pi
check_output 'Pi subagent runtime model' $'Co-Authored-By: Pi\nAI-Assisted-By: model' \
    PI_CODING_AGENT=true PI_MODEL=model PI_SUBAGENT_PARENT_SESSION=parent "$trailer" --tool Pi
check_output 'empty Pi runtime model' 'Co-Authored-By: Pi' \
    PI_CODING_AGENT=true PI_MODEL= "$trailer" --tool Pi
check_output 'Pi model outside Pi' 'Co-Authored-By: Codex <noreply@openai.com>' \
    PI_MODEL=stale "$trailer" --tool Codex
check_output 'unrelated model environment variable' 'Co-Authored-By: Codex <noreply@openai.com>' \
    model=stale "$trailer" --tool Codex
check_output 'explicit model takes priority' $'Co-Authored-By: Pi\nAI-Assisted-By: explicit' \
    PI_CODING_AGENT=true PI_MODEL=runtime "$trailer" --tool Pi --model explicit
check_output 'explicit empty model takes priority' 'Co-Authored-By: Pi' \
    PI_CODING_AGENT=true PI_MODEL=runtime "$trailer" --tool Pi --model ''

for skill in git-commit-writer repo-issue repo-pr; do
    copy="$skills/$skill/scripts/trailer"
    if [[ ! -x "$copy" ]]; then
        printf '❌ Missing or non-executable trailer: %s\n' "$copy" >&2
        exit 1
    fi
    if ! cmp -s "$trailer" "$copy"; then
        printf '❌ Trailer copies differ: %s and %s\n' "$trailer" "$copy" >&2
        exit 1
    fi
done

printf '✓ Trailer output, errors, Pi model and bundled copies\n'

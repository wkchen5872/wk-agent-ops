#!/usr/bin/env bash
# Run the handoff test suite (tests/test_agent_handoff.sh all) in a debian:trixie-slim container, as an ordinary
# user "dev" with a copy of this checkout in its home. Prints the number of ok and FAIL lines; exits with the
# suite's exit code. Requires docker.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
log="$(mktemp "${TMPDIR:-/tmp}/wk-handoff-linux.XXXXXX")"; trap 'rm -f "$log"' EXIT

docker run --rm -i -v "$ROOT:/src:ro" debian:trixie-slim bash -s <<'SH' 2>&1 | tee "$log"
set -e
apt-get update -qq >/dev/null
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends git jq rsync python3 >/dev/null
useradd -m dev
rsync -a --exclude .git /src/ /home/dev/repo/
chown -R dev:dev /home/dev/repo
cd /home/dev/repo
su dev -c 'bash tests/test_agent_handoff.sh all'
SH
rc="${PIPESTATUS[0]}"
printf 'linux: ok %s, FAIL %s, exit %s\n' "$(grep -c '^  ok ' "$log")" "$(grep -c '^  FAIL ' "$log")" "$rc"
exit "$rc"

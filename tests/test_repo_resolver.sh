#!/usr/bin/env bash
# Executable tests for the repo-issue / repo-pr target resolver, scripts/resolve-repo
# (neutralize-repo-skills tasks 3.1–3.5, design D2). Each case builds a throwaway repository,
# runs the script with an isolated HOME, git configuration and SSH configuration, and compares
# its complete output and exit code. A fake `ssh` and a fake `gh` that fail when invoked sit
# first on PATH, so a run that starts either program is caught.
#
# gh-resolved fixture values follow cli/cli trunk (read 2026-11-30):
#   pkg/cmd/repo/setdefault/setdefault.go writes `git config --add remote.<name>.gh-resolved <value>`,
#   where <value> is the literal `base` when the chosen repository is a remote, otherwise
#   ghrepo.FullName (OWNER/REPO) on the first remote; context/context.go BaseRepo reads `base`
#   as the remote's own repository and parses anything else with ghrepo.FromFullName, which
#   accepts OWNER/REPO, HOST/OWNER/REPO and a URL.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RES="$ROOT/template/common/skills/repo-issue/scripts/resolve-repo"
fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }

TMPROOT="$(mktemp -d)"
trap 'rm -rf "$TMPROOT"' EXIT
FAKEBIN="$TMPROOT/fakebin"; NOGHBIN="$TMPROOT/noghbin"; MARK="$TMPROOT/invoked"
mkdir -p "$FAKEBIN" "$NOGHBIN" "$TMPROOT/home"
for p in ssh gh; do
  printf '#!/bin/sh\necho %s >> "%s"\nexit 99\n' "$p" "$MARK" > "$FAKEBIN/$p"; chmod +x "$FAKEBIN/$p"
done
cp "$FAKEBIN/ssh" "$NOGHBIN/ssh"
USER_SSH="$TMPROOT/ssh_config.user"; SYS_SSH="$TMPROOT/ssh_config.system"   # absent unless a case writes them

new_repo() { local d; d="$(mktemp -d "$TMPROOT/r.XXXXXX")"; git init -q "$d"; printf '%s\n' "$d"; }
# res <dir> [args...]: run the resolver isolated; sets OUT and RC.
res() {
  local d="$1"; shift
  OUT="$(cd "$d" && env -u GIT_SSH -u GIT_SSH_COMMAND HOME="$TMPROOT/home" GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 \
    PATH="${RES_PATH:-$FAKEBIN}:/usr/bin:/bin" RESOLVE_REPO_SSH_CONFIG="$USER_SSH" RESOLVE_REPO_SSH_SYSTEM_CONFIG="$SYS_SSH" \
    ${RES_ENV:-} bash "$RES" "$@" 2>&1)"; RC=$?
}
state() { (cd "$1" && git status --porcelain && git config --list --local && find . -path ./.git/index -prune -o -print | LC_ALL=C sort) 2>/dev/null; }
# expect <label> <dir> <rc> <expected output> [args...]: compares the output without push lines.
expect() {
  local label="$1" d="$2" want_rc="$3" want="$4"; shift 4
  local before; before="$(state "$d")"
  rm -f "$MARK"; res "$d" "$@"
  local got; got="$(grep -v '^push' <<<"$OUT")"
  if [[ "$got" == "$want" && "$RC" == "$want_rc" ]]; then ok "$label"
  else bad "$label (rc=$RC, want $want_rc)"; diff <(printf '%s\n' "$want") <(printf '%s\n' "$got") | sed 's/^/       /'; fi
  [[ "$(state "$d")" == "$before" ]] || bad "$label: working tree, git config or files changed"
  [[ ! -e "$MARK" ]] || bad "$label: started $(tr '\n' ' ' < "$MARK")"
}
resolved() {  # host confirmed owner repo platform remote source cli candidate-lines...
  printf 'status=resolved\nreason=\nhost=%s\nhost_confirmed=%s\nowner=%s\nrepo=%s\nplatform=%s\nremote=%s\nsource=%s\ncli=%s' "$1" "$2" "$3" "$4" "$5" "$6" "$7" "$8"
  shift 8; local c; for c in "$@"; do printf '\ncandidate=%s' "$c"; done
}
unresolved() {  # status reason candidate-lines...
  printf 'status=%s\nreason=%s\nhost=\nhost_confirmed=\nowner=\nrepo=\nplatform=\nremote=\nsource=\ncli=' "$1" "$2"
  shift 2; local c; for c in "$@"; do printf '\ncandidate=%s' "$c"; done
}
WIDGETS="$(resolved github.com yes acme widgets github origin single gh 'origin github.com/acme/widgets github confirmed')"

# ── 3.1 single remote and URL forms ───────────────────────────────────────────
echo "3.1 single remote and URL forms"
[[ -x "$RES" ]] && ok "resolve-repo exists and is executable" || bad "resolve-repo exists and is executable"
for url in https://github.com/acme/widgets.git git@github.com:acme/widgets.git ssh://git@github.com:22/acme/widgets \
           ssh://git@github.com:2222/acme/widgets.git https://github.com/acme/widgets; do
  d="$(new_repo)"; git -C "$d" remote add origin "$url"
  expect "$url resolves to github.com/acme/widgets" "$d" 0 "$WIDGETS"
done
d="$(new_repo)"; git -C "$d" remote add origin gh:acme/widgets; git -C "$d" config url.https://github.com/.insteadOf gh:
expect "a URL rewritten by url.insteadOf resolves as rewritten" "$d" 0 "$WIDGETS"
d="$(new_repo)"; git -C "$d" remote add origin https://gitlab.com/group/team/widgets.git
expect "a GitLab subgroup keeps every segment before the last as the owner" "$d" 0 \
  "$(resolved gitlab.com yes group/team widgets gitlab origin single none 'origin gitlab.com/group/team/widgets gitlab confirmed')"
d="$(new_repo)"; git -C "$d" remote add origin https://user:secret@github.com/acme/widgets.git
expect "a URL carrying a user and a token" "$d" 0 "$WIDGETS"
grep -qE 'user|secret' <<<"$OUT" && bad "output contains neither the user nor the secret" || ok "output contains neither the user nor the secret"
d="$TMPROOT/not-a-repo"; mkdir -p "$d"
expect "not a git repository" "$d" 3 "$(unresolved none not-a-repository)"
d="$(new_repo)"
expect "no remote" "$d" 3 "$(unresolved none no-remote)"
d="$(new_repo)"; git -C "$d" remote add origin /srv/git/widgets.git
expect "the only remote cannot be parsed" "$d" 3 "$(unresolved none unparsed 'origin unparsed')"
d="$(new_repo)"; git -C "$d" remote add origin /srv/git/widgets.git; git -C "$d" remote add mirror ./local-copy
expect "two remotes that cannot be parsed are none/unparsed, not ambiguous" "$d" 3 "$(unresolved none unparsed 'mirror unparsed' 'origin unparsed')"
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/acme/widgets.git
res "$d"; first="$OUT"; git -C "$d" remote set-url origin https://github.com/acme/gadgets.git; res "$d"
[[ "$first" == *"repo=widgets"* && "$OUT" == *"repo=gadgets"* ]] && ok "a changed remote URL is read again on the next run" || bad "a changed remote URL is read again on the next run"

# ── 3.2 several remotes and the recorded default ──────────────────────────────
echo "3.2 several remotes and defaults"
ME='origin github.com/me/widgets github confirmed'; UP='upstream github.com/acme/widgets github confirmed'
fork() { local d; d="$(new_repo)"; git -C "$d" remote add origin https://github.com/me/widgets.git; git -C "$d" remote add upstream https://github.com/acme/widgets.git; printf '%s\n' "$d"; }
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/acme/widgets.git; git -C "$d" remote add backup git@github.com:acme/widgets.git
expect "HTTPS and SSH remotes for the same repository count as one" "$d" 0 \
  "$(resolved github.com yes acme widgets github backup same-repo gh 'backup github.com/acme/widgets github confirmed' 'origin github.com/acme/widgets github confirmed')"
for v in base github.com/acme/widgets acme/widgets; do
  d="$(fork)"; git -C "$d" config remote.upstream.gh-resolved "$v"
  expect "fork with default '$v' on upstream" "$d" 0 "$(resolved github.com yes acme widgets github upstream default gh "$ME" "$UP")"
done
d="$(fork)"; git -C "$d" config remote.origin.gh-resolved acme/widgets
expect "fork with default 'acme/widgets' written on the first remote, as gh does" "$d" 0 "$(resolved github.com yes acme widgets github upstream default gh "$ME" "$UP")"
d="$(fork)"
expect "fork without a default chooses neither origin nor upstream" "$d" 2 "$(unresolved ambiguous several-repositories "$ME" "$UP")"
d="$(fork)"; git -C "$d" config remote.origin.gh-resolved base; git -C "$d" config remote.upstream.gh-resolved base
expect "two defaults pointing at different repositories conflict" "$d" 2 "$(unresolved ambiguous conflicting-defaults "$ME" "$UP")"
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/acme/widgets.git; git -C "$d" remote add ghe https://git.example.com/acme/widgets.git
git -C "$d" config remote.origin.gh-resolved acme/widgets
expect "an owner/repo default matching candidates on two hosts is not unique" "$d" 2 \
  "$(unresolved ambiguous default-not-unique 'ghe git.example.com/acme/widgets unknown confirmed' 'origin github.com/acme/widgets github confirmed')"
d="$(fork)"; git -C "$d" config remote.upstream.gh-resolved other/thing
expect "a default matching no candidate is ignored" "$d" 2 "$(unresolved ambiguous several-repositories "$ME" "$UP")"
d="$(fork)"; git -C "$d" config remote.upstream.gh-resolved 'not a repository'
expect "a default of unrecognised form is ignored" "$d" 2 "$(unresolved ambiguous several-repositories "$ME" "$UP")"
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/acme/widgets.git; git -C "$d" config remote.origin.gh-resolved other/thing
expect "one repository with an unusable default is still resolved" "$d" 0 "$WIDGETS"
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/acme/widgets.git; git -C "$d" remote add mirror /srv/git/widgets.git
expect "one parsed and one unparsed remote are ambiguous" "$d" 2 \
  "$(unresolved ambiguous unparsed-remote 'mirror unparsed' 'origin github.com/acme/widgets github confirmed')"
d="$(fork)"
expect "--remote upstream is used as named" "$d" 0 "$(resolved github.com yes acme widgets github upstream named gh "$ME" "$UP")" --remote upstream
expect "--remote naming a missing remote does not fall back" "$d" 3 "$(unresolved none unknown-remote "$ME" "$UP")" --remote nope
git -C "$d" remote add mirror /srv/git/widgets.git
expect "--remote naming an unparsable remote does not fall back" "$d" 3 "$(unresolved none unparsed 'mirror unparsed' "$ME" "$UP")" --remote mirror

# ── 3.3 host confirmation, platform and CLI ───────────────────────────────────
echo "3.3 host confirmation, platform and cli"
val() { grep -m1 "^$1=" <<<"$OUT" | cut -d= -f2-; }
# hc <label> <url> <host> <confirmed> <platform> <cli> [user config] [system config]
hc() {
  local label="$1" url="$2" wh="$3" wc="$4" wp="$5" wcli="$6" d before_u before_s
  rm -f "$USER_SSH" "$SYS_SSH"
  [[ $# -ge 7 && -n "$7" ]] && printf '%b' "$7" > "$USER_SSH"
  [[ $# -ge 8 && -n "$8" ]] && printf '%b' "$8" > "$SYS_SSH"
  before_u="$(cat "$USER_SSH" 2>/dev/null)"; before_s="$(cat "$SYS_SSH" 2>/dev/null)"
  d="$(new_repo)"; : > "$d/README"   # a file in the working directory must not expand a `Host *` pattern
  git -C "$d" remote add origin "$url"; [[ -n "${HC_GIT:-}" ]] && git -C "$d" config core.sshCommand "$HC_GIT"
  rm -f "$MARK"; res "$d"
  local got="$(val host) $(val host_confirmed) $(val platform) $(val cli)"
  [[ "$got" == "$wh $wc $wp $wcli" ]] && ok "$label" || bad "$label (got: $got; want: $wh $wc $wp $wcli)"
  [[ ! -e "$MARK" ]] || bad "$label: started $(tr '\n' ' ' < "$MARK")"
  [[ "$(cat "$USER_SSH" 2>/dev/null)" == "$before_u" && "$(cat "$SYS_SSH" 2>/dev/null)" == "$before_s" ]] || bad "$label: an SSH configuration file changed"
}
W=acme/widgets.git
hc "HTTPS remote ignores an SSH configuration with Match" "https://github.com/$W" github.com yes github gh 'Match host *\n  User git\n'
hc "literal alias mapped statically" "git@work:$W" github.com yes github gh 'Host work\n  HostName github.com\n'
hc "dotted alias mapped statically" "git@gh.work:$W" github.com yes github gh 'Host gh.work\n  HostName github.com\n'
hc "user configuration with Match" "git@github.com:$W" github.com no unknown gh 'Match host github.com\n  User git\n'
hc "user configuration with Include" "git@github.com:$W" github.com no unknown gh 'Include ~/.ssh/extra\n'
hc "user configuration with CanonicalizeHostname" "git@github.com:$W" github.com no unknown gh 'CanonicalizeHostname yes\n'
hc "system configuration with Include" "git@github.com:$W" github.com no unknown gh '' 'Include /etc/ssh/ssh_config.d/*.conf\n'
hc "dotted host under a static wildcard HostName takes that HostName, not the written host" "git@github.com:$W" gh-proxy.example.com yes unknown gh 'Host *.com\n  HostName gh-proxy.example.com\n'
hc "wildcard entry before the literal alias, both with HostName" "git@work:$W" work no unknown gh 'Host *\n  HostName relay.example.com\nHost work\n  HostName github.com\n'
hc "Host * with options other than HostName" "git@github.com:$W" github.com yes github gh 'Host *\n  User git\n  IdentitiesOnly yes\n'
hc "only HostName entry negates this host" "git@github.com:$W" github.com no unknown gh 'Host * !github.com\n  HostName proxy.example.com\n'
hc "only HostName entry negates another host" "git@github.com:$W" github.com no unknown gh 'Host * !gitlab.com\n  HostName proxy.example.com\n'
HC_GIT='ssh -i /secret/key-file'
hc "core.sshCommand is set" "git@github.com:$W" github.com no unknown gh
grep -qF 'secret/key-file' <<<"$OUT" && bad "the replacement command is not printed" || ok "the replacement command is not printed"
HC_GIT=""
RES_ENV='GIT_SSH_COMMAND=ssh-wrapper-cmd' hc "GIT_SSH_COMMAND is set" "git@github.com:$W" github.com no unknown gh
grep -qF 'ssh-wrapper-cmd' <<<"$OUT" && bad "GIT_SSH_COMMAND is not printed" || ok "GIT_SSH_COMMAND is not printed"
RES_ENV='GIT_SSH=/opt/bin/ssh-wrap' hc "GIT_SSH is set" "git@github.com:$W" github.com no unknown gh
grep -qF 'ssh-wrap' <<<"$OUT" && bad "GIT_SSH is not printed" || ok "GIT_SSH is not printed"
hc "global HostName before any Host" "git@github.com:$W" proxy.example.com yes unknown gh 'HostName proxy.example.com\n'
hc "HostName with a %h token" "git@work:$W" work no unknown gh 'Host work\n  HostName %h.example.com\n'
hc "dotless host with no mapping" "git@work:$W" work no unknown gh 'Host other\n  HostName github.com\n'
hc "no SSH configuration files" "git@github.com:$W" github.com yes github gh
printf 'Host work\n  HostName github.com\n' > "$TMPROOT/unreadable"; chmod 000 "$TMPROOT/unreadable"
if [[ -r "$TMPROOT/unreadable" ]]; then echo "  skip unreadable configuration: running with permission to read any file"
else
  rm -f "$USER_SSH"; d="$(new_repo)"; git -C "$d" remote add origin "git@work:$W"
  USER_SSH="$TMPROOT/unreadable" res "$d"
  [[ "$(val host_confirmed)" == no && "$(val platform)" == unknown ]] && ok "an existing but unreadable configuration file" || bad "an existing but unreadable configuration file ($(val host) $(val host_confirmed))"
  d="$(new_repo)"; git -C "$d" remote add origin "git@github.com:$W"; USER_SSH="$TMPROOT/unreadable" res "$d"
  [[ "$(val host_confirmed)" == no ]] && ok "an unreadable file leaves a dotted SSH host unconfirmed" || bad "an unreadable file leaves a dotted SSH host unconfirmed"
fi
chmod 600 "$TMPROOT/unreadable"
# codex-neutralize-r01/F-01: syntax the script cannot match the way OpenSSH does is never confirmed.
# Each case checks the target and every candidate, push and pushread line.
f01() {  # <label> <user config>
  rm -f "$SYS_SSH"; printf '%b' "$2" > "$USER_SSH"
  local d; d="$(new_repo)"; : > "$d/README"; git -C "$d" remote add origin git@github.com:acme/widgets.git
  rm -f "$MARK"; res "$d"
  local lines; lines="$(grep -E '^(candidate|push|pushread)=' <<<"$OUT")"
  [[ "$(val host_confirmed)" == no && "$(val platform)" == unknown ]] && ok "$1: target unconfirmed" || bad "$1: target unconfirmed ($(val host) $(val host_confirmed))"
  [[ "$(grep -c . <<<"$lines")" == 3 && -z "$(grep -v ' unconfirmed$' <<<"$lines")" ]] && ok "$1: candidate, push and pushread unconfirmed" || bad "$1: candidate, push and pushread unconfirmed ($(echo $lines))"
  grep -qE '^(host|candidate|push|pushread)=.*#' <<<"$OUT" && bad "$1: no comment text in any host" || ok "$1: no comment text in any host"
  [[ ! -e "$MARK" ]] || bad "$1: started $(tr '\n' ' ' < "$MARK")"
}
f01 "quoted Host patterns" 'Host "github.com" "gitlab.com"\n    HostName gh.internal.example\n'
f01 "a literal bracket in a Host pattern" 'Host git[hl]ub.com\n    HostName proxy.example.com\n'
f01 "a HostName with a trailing comment" 'Host *.com\n    HostName gh.example.com # corp proxy\n'
f01 "a quoted HostName" 'Host *.com\n    HostName "gh.example.com"\n'
f01 "a Host line with a trailing comment" 'Host github.com # work\n    HostName gh.example.com\n'
rm -f "$USER_SSH"
# codex-neutralize-r02/F-01: a line the parser cannot read keeps the host unconfirmed, and Host
# patterns keep their case (OpenSSH lowercases the host it looks up, not the patterns).
f01 "a quoted directive name" 'Host github.com\n    "HostName" gh.internal.example\n'
printf 'Host GITHUB.COM\n    HostName gh.internal.example\n' > "$USER_SSH"; rm -f "$SYS_SSH"
d="$(new_repo)"; : > "$d/README"; git -C "$d" remote add origin git@github.com:acme/widgets.git; rm -f "$MARK"; res "$d"
lines="$(grep -E '^(candidate|push|pushread)=' <<<"$OUT")"
[[ "$(val host) $(val host_confirmed)" == "github.com yes" ]] && ok "an upper-case Host pattern does not match the lower-case host, as in OpenSSH" || bad "an upper-case Host pattern does not match the lower-case host, as in OpenSSH ($(val host) $(val host_confirmed))"
[[ "$(grep -c 'github.com/acme/widgets' <<<"$lines")" == 3 && -z "$(grep 'gh.internal' <<<"$lines")" ]] && ok "upper-case pattern: candidate, push and pushread keep github.com" || bad "upper-case pattern: candidate, push and pushread keep github.com ($(echo $lines))"
rm -f "$USER_SSH"
# codex-neutralize-r03/F-01: SSH blocks are matched against the host exactly as Git passes it to
# ssh (case kept); only the reported repository host is lower-cased afterwards.
mixed() {  # <label> <url> <expected host> [lower alias HostName]
  printf 'Host github.com\n    HostName %s\nHost GiTHub.com\n    HostName mixed.example\n' "${4:-lower.example}" > "$USER_SSH"; rm -f "$SYS_SSH"
  local d; d="$(new_repo)"; : > "$d/README"; git -C "$d" remote add origin "$2"; rm -f "$MARK"; res "$d"
  local lines; lines="$(grep -E '^(candidate|push|pushread)=' <<<"$OUT")"
  [[ "$(val host) $(val host_confirmed)" == "$3 yes" ]] && ok "$1: host $3, as OpenSSH selects" || bad "$1: host $3, as OpenSSH selects ($(val host) $(val host_confirmed))"
  [[ "$(grep -c "$3/acme/widgets" <<<"$lines")" == 3 ]] && ok "$1: candidate, push and pushread name $3" || bad "$1: candidate, push and pushread name $3 ($(echo $lines))"
  [[ ! -e "$MARK" ]] || bad "$1: started $(tr '\n' ' ' < "$MARK")"
}
mixed "mixed-case scp URL" git@GiTHub.com:acme/widgets.git mixed.example
mixed "mixed-case ssh:// URL" ssh://git@GiTHub.com/acme/widgets.git mixed.example
mixed "mixed-case URL while the lower-case alias maps to github.com" git@GiTHub.com:acme/widgets.git mixed.example github.com
mixed "lower-case scp URL (control)" git@github.com:acme/widgets.git lower.example
mixed "lower-case ssh:// URL (control)" ssh://git@github.com/acme/widgets.git lower.example
d="$(new_repo)"; rm -f "$USER_SSH" "$SYS_SSH"; git -C "$d" remote add origin git@GitHub.com:acme/widgets.git; res "$d"
[[ "$(val host) $(val host_confirmed) $(val platform)" == "github.com yes github" ]] && ok "a mixed-case host with no SSH entry is reported in lower case" || bad "a mixed-case host with no SSH entry is reported in lower case ($(val host) $(val host_confirmed) $(val platform))"
rm -f "$USER_SSH"
# codex-neutralize-r04/F-01: Git decodes percent-encoding in a URL-form host and path before it
# uses them; the script does not decode, so such a URL is unparsed and nothing is confirmed.
# The scp form is passed to ssh as written, so it keeps its literal value.
printf 'Host GiTHub.com\n    HostName mixed.example\n' > "$USER_SSH"; rm -f "$SYS_SSH"
enc() {  # <label> <url>
  local d; d="$(new_repo)"; : > "$d/README"; git -C "$d" remote add origin "$2"; rm -f "$MARK"; res "$d"
  local lines; lines="$(grep -E '^(candidate|push|pushread)=' <<<"$OUT")"
  [[ "$(val status) $(val reason) $RC" == "none unparsed 3" ]] && ok "$1: unparsed, nothing resolved" || bad "$1: unparsed, nothing resolved ($(val status) $(val reason) $RC)"
  [[ "$(echo $lines)" == "candidate=origin unparsed push=origin unparsed pushread=origin unparsed" ]] && ok "$1: candidate, push and pushread unparsed" || bad "$1: candidate, push and pushread unparsed ($(echo $lines))"
  grep -q '%' <<<"$OUT" && bad "$1: no encoded text in the output" || ok "$1: no encoded text in the output"
}
enc "ssh:// URL with an encoded host" 'ssh://git@GiT%48ub.com/acme/widgets.git'
enc "ssh:// URL with an encoded owner" 'ssh://git@GiTHub.com/a%63me/widgets.git'
enc "ssh:// URL with an encoded repository" 'ssh://git@GiTHub.com/acme/wid%67ets.git'
enc "https URL with an encoded owner" 'https://github.com/a%63me/widgets.git'
d="$(new_repo)"; git -C "$d" remote add origin 'ssh://git@GiTHub.com/acme/widgets.git'; res "$d"
[[ "$(val host) $(val host_confirmed) $(val owner)/$(val repo)" == "mixed.example yes acme/widgets" ]] && ok "plain ssh:// URL (control) still resolves" || bad "plain ssh:// URL (control) still resolves ($(val host) $(val host_confirmed) $(val owner)/$(val repo))"
d="$(new_repo)"; git -C "$d" remote add origin 'https://user:p%40ss@github.com/acme/widgets.git'; res "$d"
[[ "$(val status) $(val owner)/$(val repo)" == "resolved acme/widgets" ]] && ! grep -qE 'user|p%40ss' <<<"$OUT" && ok "encoded credentials are dropped, not judged" || bad "encoded credentials are dropped, not judged ($(val status))"
d="$(new_repo)"; git -C "$d" remote add origin 'git@GiTHub.com:a%63me/widgets.git'; res "$d"
[[ "$(val host) $(val owner)" == "mixed.example a%63me" ]] && ok "scp form keeps its literal path, as Git passes it" || bad "scp form keeps its literal path, as Git passes it ($(val host) $(val owner))"
rm -f "$USER_SSH"
hc "github.com is GitHub" "https://github.com/$W" github.com yes github gh
hc "*.ghe.com is GitHub" "https://acme.ghe.com/$W" acme.ghe.com yes github gh
hc "gitlab.com is GitLab" "https://gitlab.com/$W" gitlab.com yes gitlab none
hc "gitlab.<domain> is GitLab" "https://gitlab.example.com/$W" gitlab.example.com yes gitlab none
hc "another host is unknown" "https://git.example.com/$W" git.example.com yes unknown gh
RES_PATH="$NOGHBIN" hc "cli is none when gh is not on PATH" "https://github.com/$W" github.com yes github none

# ── 3.4 push destinations ─────────────────────────────────────────────────────
echo "3.4 push destinations"
rm -f "$USER_SSH" "$SYS_SSH"
pl() { grep '^push' <<<"$OUT"; }
# pcase <label> <dir> <expected push lines> [expected candidate line for origin]
pcase() {
  local label="$1" d="$2" want="$3" cand="${4:-origin github.com/acme/widgets github confirmed}"
  rm -f "$MARK"; res "$d"
  [[ "$(pl)" == "$want" ]] && ok "$label: push lines" || { bad "$label: push lines"; diff <(printf '%s\n' "$want") <(pl) | sed 's/^/       /'; }
  grep -qxF "candidate=$cand" <<<"$OUT" && ok "$label: the candidate is the fetch side" || bad "$label: the candidate is the fetch side"
  [[ ! -e "$MARK" ]] || bad "$label: started $(tr '\n' ' ' < "$MARK")"
}
A='github.com/acme/widgets'; M='github.com/me/widgets'
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/acme/widgets.git
pcase "one url, no pushurl, no push-only rewrite" "$d" "push=origin $A confirmed
pushread=origin $A confirmed"
[[ "$(val status) $(val owner)/$(val repo)" == "resolved acme/widgets" ]] && ok "status and repository are unchanged by push settings" || bad "status and repository are unchanged by push settings"
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/acme/widgets.git; git -C "$d" config url.https://github.com/me/.pushInsteadOf https://github.com/acme/
pcase "one url, no pushurl, pushInsteadOf sends pushes elsewhere" "$d" "push=origin $M confirmed
pushread=origin $M confirmed"
[[ "$(val status) $(val owner)/$(val repo)" == "resolved acme/widgets" ]] && ok "pushInsteadOf does not change the target" || bad "pushInsteadOf does not change the target"
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/acme/widgets.git; git -C "$d" remote set-url --add origin https://github.com/me/widgets.git
pcase "two urls and no pushurl push to both" "$d" "push=origin $A confirmed
pushread=origin $A confirmed
push=origin $M confirmed
pushread=origin $M confirmed"
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/acme/widgets.git; git -C "$d" remote set-url --push origin https://github.com/me/widgets.git
pcase "a pushurl for another repository" "$d" "push=origin $M confirmed
pushread=origin $M confirmed"
[[ "$(val owner)/$(val repo)" == "acme/widgets" ]] && ok "a pushurl is never reported as the target" || bad "a pushurl is never reported as the target"
git -C "$d" remote set-url --add --push origin https://github.com/team/widgets.git
pcase "two pushurls" "$d" "push=origin $M confirmed
pushread=origin $M confirmed
push=origin github.com/team/widgets confirmed
pushread=origin github.com/team/widgets confirmed"
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/acme/widgets.git; git -C "$d" remote set-url --push origin https://github.com/me/widgets.git
git -C "$d" config url.https://github.com/elsewhere/.pushInsteadOf https://github.com/me/
pcase "pushInsteadOf does not rewrite an explicit pushurl" "$d" "push=origin $M confirmed
pushread=origin $M confirmed"
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/acme/widgets.git; git -C "$d" remote set-url --push origin /srv/git/widgets.git
pcase "a push URL that cannot be parsed" "$d" "push=origin unparsed
pushread=origin unparsed"
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/acme/widgets.git; git -C "$d" remote set-url --push origin git@work:me/widgets.git
pcase "a push destination through an unconfirmed SSH host" "$d" "push=origin work/me/widgets unconfirmed
pushread=origin work/me/widgets unconfirmed"
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/me/widgets.git
git -C "$d" config url.git@github.com:.insteadOf https://github.com/; git -C "$d" config url.https://github.com/.pushInsteadOf https://github.com/
git -C "$d" config core.sshCommand 'ssh -F /dev/null'
pcase "HTTPS push whose read side is rewritten to SSH with a replaced SSH command" "$d" "push=origin $M confirmed
pushread=origin $M unconfirmed" "origin $M unknown unconfirmed"
d="$(new_repo)"; git -C "$d" remote add origin https://github.com/me/widgets.git
git -C "$d" config url.https://github.com/other/.insteadOf https://github.com/me/; git -C "$d" config url.https://github.com/me/.pushInsteadOf https://github.com/me/
pcase "reading the push destination is rewritten to another repository" "$d" "push=origin $M confirmed
pushread=origin github.com/other/widgets confirmed" "origin github.com/other/widgets github confirmed"

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }

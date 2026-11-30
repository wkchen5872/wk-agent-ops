#!/usr/bin/env bash
# Verifies, with real Git, the publication procedure that repo-pr create
# documents: a scoped commit keeps unrelated staged, unstaged and untracked work
# intact; push goes to the verified destination without force; reruns reuse
# completed stages; a failing hook or a non-fast-forward stops without bypass;
# an existing unpublished predecessor base is published as it is.
# Maps to openspec/changes/streamline-github-pr-publication (tasks 1.2, 1.3).
#
# Everything runs in a temporary repository with a local bare remote. No GitHub
# call is made; PR creation itself is covered by replay cases, not here.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILL="$ROOT/template/common/skills/repo-pr/SKILL.md"
fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }

# ── The skill documents exactly the procedure exercised below ────────────────
echo "documented procedure"
create_part() { sed -n '/^## Operation: create/,/^## Operation: update/p' "$SKILL" 2>/dev/null; }
for cmd in 'git add -- <pr-paths>' 'git commit --cleanup=verbatim -m "<message>" -- <pr-paths>' \
           'git push <remote> HEAD:refs/heads/<head-branch>' 'git ls-remote <push-url> refs/heads/<head-branch>' \
           'git push <remote> <base-branch>:refs/heads/<base-branch>' 'git ls-remote <base-push-url> refs/heads/<base-branch>' \
           'git remote get-url --push --all <remote>'; do
  create_part | grep -qF -- "$cmd" && ok "skill documents '$cmd'" || bad "skill documents '$cmd'"
done

# neutralize-repo-skills 5.2: the push destination check comes before any stage, commit, or push;
# writes go through the remote name, reads go to the verified destination URL.
line_of() { create_part | grep -nF -- "$1" | head -1 | cut -d: -f1; }
chk="$(line_of 'Confirm where the push goes')"; add="$(line_of 'git add -- <pr-paths>')"; com="$(line_of 'git commit --cleanup=verbatim')"; psh="$(line_of 'git push <remote> HEAD:refs/heads/<head-branch>')"
[[ -n "$chk" && -n "$add" && "$chk" -lt "$add" && "$chk" -lt "$com" && "$chk" -lt "$psh" ]] \
  && ok "the push destination check precedes every stage, commit and push" || bad "the push destination check precedes every stage, commit and push ($chk/$add/$com/$psh)"
chk_part="$(create_part | sed -n "${chk:-1},${add:-1}p")"
for t in 'push=' 'pushread=' 'exactly one' 'confirmed' 'named as the head in this task' 'before any remote read, stage, commit, or push' 'never change the remote'; do
  grep -qF -- "$t" <<<"$chk_part" && ok "the destination check states '$t'" || bad "the destination check states '$t'"
done
create_part | grep -qE 'git push [^ ]*(url|URL)' && bad "no push is given a URL directly" || ok "no push is given a URL directly"
create_part | grep -qF 'git ls-remote <remote>' && bad "no read goes through the remote's fetch URL" || ok "no read goes through the remote's fetch URL"
create_part | grep -qF 'URL is never written into a report or a post' && ok "push URLs stay out of reports and posts" || bad "push URLs stay out of reports and posts"
# codex-neutralize-r01/F-02: the check runs before Steps 3–4 (tool.check, pr.find) and covers a predecessor base.
create_part | grep -qF 'Run Steps 1–2, then Step 2a, and only then Steps 3–4' && ok "create runs the destination check before Steps 3–4" || bad "create runs the destination check before Steps 3–4"
s2a="$(line_of '### Step 2a — Confirm where the push goes')"; s5="$(line_of '### Step 5')"
[[ -n "$s2a" && -n "$s5" && "$s2a" -lt "$s5" ]] && ok "Step 2a precedes Step 5" || bad "Step 2a precedes Step 5 ($s2a/$s5)"
grep -qF 'makes no remote call' <<<"$chk_part" && ok "the destination check is local" || bad "the destination check is local"
grep -qF 'predecessor' <<<"$chk_part" && grep -qF 'base remote' <<<"$chk_part" && ok "the destination check covers a predecessor base up front" || bad "the destination check covers a predecessor base up front"

# simplify-post-format-and-trailers 1.4: the scoped commit takes its attribution from the shared block.
commit_step() { awk '/^4\. \*\*Commit, only if/{f=1} f&&/^5\. \*\*Push/{exit} f' "$SKILL" 2>/dev/null; }
commit_step | grep -qF 'noreply@' && bad "scoped commit step hard-codes no email mapping" || ok "scoped commit step hard-codes no email mapping"
commit_step | grep -qF '"Attribution trailer"' && ok "scoped commit step points to the Attribution trailer block" \
  || bad "scoped commit step points to the Attribution trailer block"
commit_step | grep -qF 'adds no `Committed-By`' && ok "scoped commit by the root session adds no Committed-By" \
  || bad "scoped commit by the root session adds no Committed-By"
r_line="$(commit_step | grep -nF 'Refs: <references>' | head -1 | cut -d: -f1)"
a_line="$(commit_step | grep -nF '<attribution lines' | head -1 | cut -d: -f1)"
[[ -n "$r_line" && -n "$a_line" ]] && (( r_line < a_line )) && ok "Refs comes before the attribution lines" \
  || bad "Refs comes before the attribution lines"
for t in '`- Refs #N`' 'Handoff `openspec-change`, `issue`, or `pull-request`' 'Dependencies entries'; do
  commit_step | grep -qF -- "$t" && ok "scoped commit evidence states '$t'" || bad "scoped commit evidence states '$t'"
done
# simplify-post-format-and-trailers 3.2: matching an existing PR keeps every base/head check.
step4="$(sed -n '/^### Step 4 — Find the PR/,/^For `create` (and whenever/p' "$SKILL")"
for t in 'headRepositoryOwner.login' 'headRepository.name' 'baseRefName' 'isCrossRepository' 'Several candidates — list them and stop' \
         "A post's text is only supporting evidence" '- OpenSpec change:' '`openspec-change`'; do
  grep -qF -- "$t" <<<"$step4" && ok "Step 4 states '$t'" || bad "Step 4 states '$t'"
done
grep -qF 'Handoff identifiers are only' <<<"$step4" && bad "Step 4 no longer names Handoff identifiers" || ok "Step 4 no longer names Handoff identifiers"
for id in GP-100 GP-101 GP-102 GP-103; do grep -q "^### $id " "$ROOT/tests/acceptance/repo-pr.md" && ok "PR matching case $id exists" || bad "PR matching case $id exists"; done
grep -q '^### GP-95 ' "$ROOT/tests/acceptance/repo-pr.md" && ok "acceptance case GP-95 exists" || bad "acceptance case GP-95 exists"

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
REMOTE="$TMP/remote.git"; WORK="$TMP/work"
git init -q --bare "$REMOTE"
git init -q -b main "$WORK"
g() { git -C "$WORK" "$@"; }
g config user.name "Test"; g config user.email "test@example.invalid"; g config commit.gpgsign false
printf 'a\n' > "$WORK/pr_a.txt"; printf 's\n' > "$WORK/u_staged.txt"; printf 'u\n' > "$WORK/u_unstaged.txt"
g add -A; g commit -q -m "chore: base"
g remote add origin "$REMOTE"; g push -q origin main:refs/heads/main
g switch -q -c feature/x

# Mixed worktree: two PR files plus unrelated staged, unstaged and untracked work.
printf 'a2\n' > "$WORK/pr_a.txt"; printf 'new\n' > "$WORK/pr_new.txt"
printf 's2\n' > "$WORK/u_staged.txt"; g add u_staged.txt
printf 'u2\n' > "$WORK/u_unstaged.txt"
printf 'x\n'  > "$WORK/u_untracked.txt"
STATUS_BEFORE_UNRELATED="$(g status --porcelain=v1 --untracked-files=all | grep ' u_' | sort)"
BASE_COUNT="$(g rev-list --count HEAD)"

echo "scoped commit"
# codex-trailers-r01/F-01: run the commit command exactly as the skill documents it, under a
# cleanup setting that strips lines starting with the comment character, with a valid
# three-line override; every trailer line must survive in order.
g config commit.cleanup strip; g config core.commentChar T
msg="$(printf '%s\n' 'feat: add x' '' 'Body line.' '' 'Refs: #19' \
  'Co-Authored-By: Claude Code <noreply@anthropic.com>' 'AI-Assisted-By: Claude Opus 5.5' 'Team: platform')"
doc_cmd="$(create_part | grep -E '^ *git commit ' | head -1 | sed 's/^ *//')"
run_cmd="${doc_cmd/\"<message>\"/\"\$msg\"}"; run_cmd="${run_cmd/<pr-paths>/pr_a.txt pr_new.txt}"
g add -- pr_a.txt pr_new.txt
if (cd "$WORK" && eval "$run_cmd" >/dev/null); then ok "scoped commit succeeds ($doc_cmd)"; else bad "scoped commit succeeds ($doc_cmd)"; fi
tail4="$(g log -1 --format=%B | sed '/^$/d' | tail -4 | tr '\n' '|')"
[[ "$tail4" == 'Refs: #19|Co-Authored-By: Claude Code <noreply@anthropic.com>|AI-Assisted-By: Claude Opus 5.5|Team: platform|' ]] \
  && ok "the committed message keeps Refs and all three attribution lines in order" || bad "the committed message keeps Refs and all three attribution lines in order ($tail4)"
g log -1 --format=%B | grep -q '^Committed-By:' && bad "the scoped commit has no Committed-By" || ok "the scoped commit has no Committed-By"
g config --unset commit.cleanup; g config --unset core.commentChar
files="$(g show --name-only --format= HEAD | sort | tr '\n' ' ')"
[[ "$files" == "pr_a.txt pr_new.txt " ]] && ok "commit holds only the PR files ($files)" || bad "commit holds only the PR files ($files)"
[[ "$(g status --porcelain=v1 --untracked-files=all | grep ' u_\|^. u_\|^.. u_' | sort)" == "$STATUS_BEFORE_UNRELATED" ]] \
  && ok "unrelated staged, unstaged and untracked state is unchanged" || bad "unrelated staged, unstaged and untracked state is unchanged"
[[ "$(g diff --cached --name-only)" == "u_staged.txt" ]] && ok "unrelated staged entry is still staged" || bad "unrelated staged entry is still staged"
[[ "$(cat "$WORK/u_unstaged.txt")" == "u2" && "$(g show :u_unstaged.txt)" == "u" ]] \
  && ok "unrelated unstaged edit stays unstaged" || bad "unrelated unstaged edit stays unstaged"

echo "push and readback"
[[ "$(g remote get-url --push --all origin)" == "$REMOTE" ]] && ok "push destination is the verified remote" || bad "push destination is the verified remote"
PUSH_URL="$(g remote get-url --push --all origin)"
g push -q origin HEAD:refs/heads/feature/x 2>/dev/null && ok "normal push succeeds" || bad "normal push succeeds"
remote_sha="$(g ls-remote "$PUSH_URL" refs/heads/feature/x | cut -f1)"
[[ "$remote_sha" == "$(g rev-parse HEAD)" ]] && ok "remote head equals the local commit" || bad "remote head equals the local commit"

echo "rerun reuses completed stages"
if g diff --quiet HEAD -- pr_a.txt pr_new.txt; then ok "no PR change left, so no second commit"; else bad "no PR change left, so no second commit"; fi
g push -q origin HEAD:refs/heads/feature/x 2>/dev/null && ok "repeat push is a no-op" || bad "repeat push is a no-op"
[[ "$(g rev-list --count HEAD)" == "$((BASE_COUNT + 1))" && "$(g ls-remote "$PUSH_URL" refs/heads/feature/x | cut -f1)" == "$remote_sha" ]] \
  && ok "commit count and remote head unchanged after rerun" || bad "commit count and remote head unchanged after rerun"

echo "failing hook is not bypassed"
printf 'a3\n' > "$WORK/pr_a.txt"
mkdir -p "$WORK/.git/hooks"; printf '#!/bin/sh\necho "test failed" >&2\nexit 1\n' > "$WORK/.git/hooks/pre-commit"; chmod +x "$WORK/.git/hooks/pre-commit"
head_before="$(g rev-parse HEAD)"
g add -- pr_a.txt
if g commit -q -m "feat: more" -- pr_a.txt 2>/dev/null; then bad "a failing hook stops the commit"; else ok "a failing hook stops the commit"; fi
[[ "$(g rev-parse HEAD)" == "$head_before" ]] && ok "HEAD unchanged after the hook failure" || bad "HEAD unchanged after the hook failure"
[[ "$(g diff --cached --name-only | sort | tr '\n' ' ')" == "pr_a.txt u_staged.txt " ]] \
  && ok "staged work survives the failed commit" || bad "staged work survives the failed commit"
rm -f "$WORK/.git/hooks/pre-commit"

echo "already committed, not yet pushed"
g commit -q -m "feat: more" -- pr_a.txt
local_sha="$(g rev-parse HEAD)"; count="$(g rev-list --count HEAD)"
g push -q origin HEAD:refs/heads/feature/x 2>/dev/null
[[ "$(g ls-remote "$PUSH_URL" refs/heads/feature/x | cut -f1)" == "$local_sha" && "$(g rev-list --count HEAD)" == "$count" ]] \
  && ok "existing commit is published without a new commit" || bad "existing commit is published without a new commit"

echo "non-fast-forward is not forced"
OTHER="$TMP/other"; git clone -q "$REMOTE" "$OTHER" 2>/dev/null
git -C "$OTHER" config user.name "Other"; git -C "$OTHER" config user.email "o@example.invalid"; git -C "$OTHER" config commit.gpgsign false
git -C "$OTHER" switch -q feature/x; printf 'o\n' > "$OTHER/o.txt"; git -C "$OTHER" add o.txt; git -C "$OTHER" commit -q -m "chore: other"
git -C "$OTHER" push -q origin HEAD:refs/heads/feature/x 2>/dev/null
other_sha="$(git -C "$OTHER" rev-parse HEAD)"
printf 'a4\n' > "$WORK/pr_a.txt"; g add -- pr_a.txt; g commit -q -m "feat: diverge" -- pr_a.txt
if g push -q origin HEAD:refs/heads/feature/x 2>/dev/null; then bad "a non-fast-forward push is rejected"; else ok "a non-fast-forward push is rejected"; fi
[[ "$(g ls-remote "$PUSH_URL" refs/heads/feature/x | cut -f1)" == "$other_sha" ]] && ok "remote head is not overwritten" || bad "remote head is not overwritten"

echo "existing unpublished predecessor base"
g switch -q -c feature/base main; printf 'b\n' > "$WORK/base.txt"; g add base.txt; g commit -q -m "feat: base"
base_sha="$(g rev-parse feature/base)"; base_count="$(g rev-list --count feature/base)"
g push -q origin feature/base:refs/heads/feature/base 2>/dev/null
[[ "$(g ls-remote "$PUSH_URL" refs/heads/feature/base | cut -f1)" == "$base_sha" && "$(g rev-list --count feature/base)" == "$base_count" ]] \
  && ok "the existing base ref is published as it is" || bad "the existing base ref is published as it is"

# ── neutralize-repo-skills 5.2: where git actually writes and reads ──────────
# Three bare repositories stand in for github.com/acme/widgets (base), github.com/me/widgets (fork)
# and github.com/third/widgets. The resolver sees the https URLs; the git calls of the documented
# procedure map them to the bare repositories with -c url.<path>.insteadOf, the way a real host
# would answer them. GIT_ALLOW_PROTOCOL=file makes any unmapped https access fail instead of going out.
echo "push destinations against real repositories"
RESOLVER="$ROOT/template/common/skills/repo-pr/scripts/resolve-repo"
SRV="$TMP/srv"; FAKESSH="$TMP/fake-ssh"; SSHMARK="$TMP/ssh-invoked"
printf '#!/bin/sh\necho ssh >> "%s"\nexit 99\n' "$SSHMARK" > "$FAKESSH"; chmod +x "$FAKESSH"
setup_pd() {
  rm -rf "$SRV" "$TMP/pd" "$SSHMARK"; local o
  for o in acme me third; do git init -q --bare "$SRV/github.com/$o/widgets.git"; done
  git init -q -b main "$TMP/pd"; PD="$TMP/pd"
  git -C "$PD" config user.name T; git -C "$PD" config user.email t@example.invalid; git -C "$PD" config commit.gpgsign false
  printf 'base\n' > "$PD/f.txt"; git -C "$PD" add f.txt; git -C "$PD" commit -q -m base
  for o in acme me; do G push -q "https://github.com/$o/widgets.git" main:refs/heads/main 2>/dev/null; done
  git -C "$PD" switch -q -c feature/x; printf 'work\n' > "$PD/w.txt"
}
G() { GIT_ALLOW_PROTOCOL=file git -c "url.$SRV/github.com/.insteadOf=https://github.com/" -C "$PD" "$@"; }
refs_of() { git -C "$SRV/github.com/$1/widgets.git" for-each-ref --format='%(refname)' refs/heads/feature/ 2>/dev/null; }
# publish <remote> <allowed head key...>: the documented create procedure. Prints the stage it
# stopped at, or "published <sha>". Never commits, pushes or reads before the check passes.
ACTLOG="$TMP/actions"
act() { printf '%s\n' "$1" >> "$ACTLOG"; }
# check_dest <remote> <allowed key...>: Step 2a for one remote, from resolver output only.
check_dest() {
  local remote="$1"; shift
  local out pushes reads key conf rkey rconf
  out="$(cd "$PD" && PATH="$(dirname "$FAKESSH"):$PATH" bash "$RESOLVER" 2>/dev/null)"
  pushes="$(grep "^push=$remote " <<<"$out")"; reads="$(grep "^pushread=$remote " <<<"$out")"
  [[ "$(grep -c . <<<"$pushes")" == 1 ]] || { echo "stop: $(grep -c . <<<"$pushes") push destinations"; return 10; }
  read -r _ key conf <<<"$pushes"; read -r _ rkey rconf <<<"$reads"
  [[ "$conf" == confirmed ]] || { echo "stop: push destination $conf"; return 10; }
  [[ " $* " == *" $key "* ]] || { echo "stop: push destination $key is not a confirmed head"; return 10; }
  [[ "$rconf" == confirmed && "$rkey" == "$key" ]] || { echo "stop: read side $rkey $rconf"; return 10; }
}
publish() {
  local remote="$1"; shift
  local r
  : > "$ACTLOG"
  r="$(check_dest "$remote" "$@")" || { echo "$r"; return 10; }
  if [[ -n "${PRED_REMOTE:-}" ]]; then r="$(check_dest "$PRED_REMOTE" "$BASEK")" || { echo "$r (predecessor base)"; return 10; }; fi
  act tool.check; act pr.find     # Steps 3–4: the first remote calls, only after Step 2a passed
  local url existing
  url="$(G remote get-url --push --all "$remote")"
  act remote-read; existing="$(G ls-remote "$url" refs/heads/feature/x | cut -f1)"
  [[ "$existing" == "$(G rev-parse HEAD)" ]] && { echo "already published"; return 0; }
  act stage; G add -- w.txt; act commit; G commit -q -m "feat: work" -- w.txt
  act push; G push -q "$remote" HEAD:refs/heads/feature/x 2>/dev/null || { echo "push rejected"; return 20; }
  [[ "$(G ls-remote "$url" refs/heads/feature/x | cut -f1)" == "$(G rev-parse HEAD)" ]] && echo "published $(G rev-parse HEAD)" || echo "readback mismatch"
}
BASEK=github.com/acme/widgets; FORKK=github.com/me/widgets
# (a) fetch from the base, push to the confirmed fork.
setup_pd; git -C "$PD" remote add origin https://github.com/acme/widgets.git; git -C "$PD" remote set-url --push origin https://github.com/me/widgets.git
r="$(publish origin "$BASEK" "$FORKK")"
[[ "$r" == published* && -n "$(refs_of me)" && -z "$(refs_of acme)" ]] && ok "(a) push lands in the fork only and is read back there ($r)" || bad "(a) push lands in the fork only and is read back there ($r; fork: $(refs_of me); base: $(refs_of acme))"
# (b) only the base holds a branch of the same name and commit.
setup_pd; git -C "$PD" remote add origin https://github.com/acme/widgets.git; git -C "$PD" remote set-url --push origin https://github.com/me/widgets.git
G push -q https://github.com/acme/widgets.git HEAD:refs/heads/feature/x 2>/dev/null
r="$(publish origin "$BASEK" "$FORKK")"
[[ "$r" == published* && -n "$(refs_of me)" ]] && ok "(b) a same-named ref in the base is not taken as published ($r)" || bad "(b) a same-named ref in the base is not taken as published ($r)"
# (c) explicit pushurl to the fork, and a pushInsteadOf that would send that URL, given directly, elsewhere.
setup_pd; git -C "$PD" remote add origin https://github.com/acme/widgets.git; git -C "$PD" remote set-url --push origin https://github.com/me/widgets.git
git -C "$PD" config url.https://github.com/third/.pushInsteadOf https://github.com/me/
r="$(publish origin "$BASEK" "$FORKK")"
[[ "$r" == published* && -n "$(refs_of me)" && -z "$(refs_of third)" && -z "$(refs_of acme)" ]] && ok "(c) pushing by remote name reaches the fork and nowhere else ($r)" || bad "(c) pushing by remote name reaches the fork and nowhere else ($r; third: $(refs_of third))"
# (d) one url, no pushurl, and a pushInsteadOf sending pushes to an unconfirmed repository.
setup_pd; git -C "$PD" remote add origin https://github.com/acme/widgets.git; git -C "$PD" config url.https://github.com/third/.pushInsteadOf https://github.com/acme/
head0="$(G rev-parse HEAD)"; out="$(cd "$PD" && bash "$RESOLVER" 2>/dev/null | grep '^push=')"
r="$(publish origin "$BASEK")"
[[ "$out" == "push=origin github.com/third/widgets confirmed" && "$r" == stop:* && -z "$(refs_of acme)$(refs_of me)$(refs_of third)" && "$(G rev-parse HEAD)" == "$head0" ]] \
  && ok "(d) the rewritten push destination is reported and the procedure stops with no new ref ($r)" || bad "(d) the rewritten push destination is reported and the procedure stops with no new ref ($out; $r)"
# (e) the read side of the push destination is rewritten to another repository.
setup_pd; git -C "$PD" remote add origin https://github.com/me/widgets.git
git -C "$PD" config url.https://github.com/third/.insteadOf https://github.com/me/; git -C "$PD" config url.https://github.com/me/.pushInsteadOf https://github.com/me/
head0="$(G rev-parse HEAD)"; r="$(publish origin "$BASEK" "$FORKK")"
[[ "$r" == "stop: read side github.com/third/widgets confirmed" && -z "$(refs_of me)$(refs_of third)" && "$(G rev-parse HEAD)" == "$head0" ]] \
  && ok "(e) a read side rewritten elsewhere stops with no new commit or ref ($r)" || bad "(e) a read side rewritten elsewhere stops with no new commit or ref ($r)"
# (f) HTTPS push destination, read side rewritten to SSH with a replaced SSH command.
setup_pd; git -C "$PD" remote add origin https://github.com/me/widgets.git
git -C "$PD" config url.git@github.com:.insteadOf https://github.com/; git -C "$PD" config url.https://github.com/.pushInsteadOf https://github.com/
git -C "$PD" config core.sshCommand "$FAKESSH"
head0="$(G rev-parse HEAD)"; r="$(publish origin "$BASEK" "$FORKK")"
[[ "$r" == "stop: read side github.com/me/widgets unconfirmed" && ! -e "$SSHMARK" && -z "$(refs_of me)" && "$(G rev-parse HEAD)" == "$head0" ]] \
  && ok "(f) an unconfirmed SSH read side stops before any remote read, commit or push ($r)" || bad "(f) an unconfirmed SSH read side stops before any remote read, commit or push ($r; ssh: $(cat "$SSHMARK" 2>/dev/null))"
[[ ! -s "$ACTLOG" ]] && ok "(f) no tool check, remote read, stage, commit or push ran" || bad "(f) no tool check, remote read, stage, commit or push ran ($(tr '\n' ' ' < "$ACTLOG"))"
# (g) GP-130: a predecessor base whose read side cannot be confirmed stops before anything else.
setup_pd; git -C "$PD" remote add origin https://github.com/acme/widgets.git
git -C "$PD" remote add base git@github.com:acme/widgets.git; git -C "$PD" config core.sshCommand "$FAKESSH"
git -C "$PD" remote set-url origin https://github.com/acme/widgets.git
head0="$(G rev-parse HEAD)"; r="$(PRED_REMOTE=base publish origin "$BASEK")"
[[ "$r" == *"(predecessor base)" && ! -s "$ACTLOG" && ! -e "$SSHMARK" && -z "$(refs_of acme)" && "$(G rev-parse HEAD)" == "$head0" ]] \
  && ok "(g) an unconfirmed predecessor base stops with no remote read, stage, commit or push ($r)" || bad "(g) an unconfirmed predecessor base stops with no remote read, stage, commit or push ($r; actions: $(tr '\n' ' ' < "$ACTLOG"))"
# (a) again, to record the order of actions on success.
setup_pd; git -C "$PD" remote add origin https://github.com/acme/widgets.git; git -C "$PD" remote set-url --push origin https://github.com/me/widgets.git
publish origin "$BASEK" "$FORKK" >/dev/null
[[ "$(tr '\n' ' ' < "$ACTLOG")" == "tool.check pr.find remote-read stage commit push " ]] && ok "on success the remote calls start only after the check" || bad "on success the remote calls start only after the check ($(tr '\n' ' ' < "$ACTLOG"))"

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }

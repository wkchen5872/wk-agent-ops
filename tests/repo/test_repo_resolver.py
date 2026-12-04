"""Executable tests for the repo-issue / repo-pr target resolver, shared-scripts/resolve-repo (neutralize-repo-skills
tasks 3.1-3.5, design D2). Each case builds a throwaway repository, runs the script with an isolated HOME, git
configuration and SSH configuration, and compares its complete output and exit code. PATH holds only git and fakes of
ssh, gh and the usual file and text tools, each of which leaves a mark when invoked, so a run that starts any of them
is caught.

gh-resolved fixture values follow cli/cli trunk (read 2026-11-30): pkg/cmd/repo/setdefault/setdefault.go writes
`git config --add remote.<name>.gh-resolved <value>`, where <value> is the literal `base` when the chosen repository
is a remote, otherwise ghrepo.FullName (OWNER/REPO) on the first remote; context/context.go BaseRepo reads `base` as
the remote's own repository and parses anything else with ghrepo.FromFullName, which accepts OWNER/REPO,
HOST/OWNER/REPO and a URL.

Cases run in the original order in one class and share its state (the last run's output, the SSH configuration
files, the Include case directory), as the Bash file did. Checks the Bash file printed only on failure (state and
files unchanged, no fake started, no timeout) are made in the method of the case whose run they examine.
"""
import os
import re
import shutil
import stat
import subprocess
import tempfile
import types
import unittest
import zlib

from repocases import TEMPLATE, fake_bin, install

RES = os.path.join(TEMPLATE, "shared-scripts", "resolve-repo")
BASH = shutil.which("bash")
FAKES = "ssh gh ls find sort cat sed awk tr dirname basename readlink stat realpath".split()
S = types.SimpleNamespace()  # shared state, set up in setUpClass
CASES = []


def case(desc):
    def add(fn):
        CASES.append((desc, fn))
        return fn
    return add


def write(path, text):
    """w <path> <content>: create the parent directories and write the content."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def rm_f(*paths):
    for p in paths:
        if os.path.lexists(p):
            os.remove(p)


def git(*args):
    return subprocess.run(["git", *args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def new_repo():
    d = tempfile.mkdtemp(prefix="r.", dir=S.tmp)
    git("init", "-q", d)
    return d


def readme_repo(url):
    d = new_repo()
    open(os.path.join(d, "README"), "w").close()  # a file in the working directory must not expand a `Host *` pattern
    git("-C", d, "remote", "add", "origin", url)
    return d


def res(d, *args, home=None, path=None, user_ssh=None, sys_ssh=None, env=(), timeout=None, script=None):
    """Run the resolver isolated, stdout and stderr together; sets S.out and S.rc.

    timeout bounds the run in seconds with perl's alarm; a run it stops exits 142 (a signal is reported as 128+n,
    as the shell does)."""
    argv = ["env", "-u", "GIT_SSH", "-u", "GIT_SSH_COMMAND", "HOME=" + (home or S.home), "GIT_CONFIG_GLOBAL=/dev/null",
            "GIT_CONFIG_NOSYSTEM=1", "PATH=" + (path or S.fakebin),
            "RESOLVE_REPO_SSH_CONFIG=" + (user_ssh or S.user_ssh),
            "RESOLVE_REPO_SSH_SYSTEM_CONFIG=" + (sys_ssh or S.sys_ssh), *env, BASH, script or RES, *args]
    if timeout:
        argv = ["perl", "-e", "alarm shift @ARGV; exec @ARGV or exit 127", str(timeout), *argv]
    done = subprocess.run(argv, cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    S.out = done.stdout.decode("utf-8", "surrogateescape").rstrip("\n")
    S.rc = 128 - done.returncode if done.returncode < 0 else done.returncode


def lines(text):
    """The lines a here-string of text gives: an empty text is one empty line."""
    return text.split("\n")


def grep(pattern, text=None):
    """Lines of text (default: the last output) matching the regular expression."""
    return [line for line in lines(S.out if text is None else text) if re.search(pattern, line)]


def val(key):
    """grep -m1 "^key=" | cut -d= -f2-"""
    return next((line.split("=", 1)[1] for line in lines(S.out) if line.startswith(key + "=")), "")


def walk(top):
    """find . -print, as sorted byte paths; unreadable directories are listed but not entered."""
    top = os.fsencode(top)
    out = [b"."]
    for d, dirs, files in os.walk(top):
        out += [b"./" + os.path.relpath(os.path.join(d, n), top) for n in dirs + files]
    return sorted(out)


def state(d):
    """git status --porcelain, git config --list --local and every path but .git/index."""
    parts = []
    for argv in (["git", "status", "--porcelain"], ["git", "config", "--list", "--local"]):
        parts.append(subprocess.run(argv, cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL).stdout)
    return parts + [p for p in walk(d) if p != b"./.git/index"]


def snap():
    """Every path under C and a checksum of each regular file whose owner may read it."""
    sums = []
    for p in walk(S.c):
        full = os.path.join(os.fsencode(S.c), p)
        try:
            st = os.lstat(full)
            if stat.S_ISREG(st.st_mode) and st.st_mode & stat.S_IRUSR:
                with open(full, "rb") as f:
                    sums.append((p, zlib.crc32(f.read())))
        except OSError:
            pass
    return walk(S.c), sums


def resolved(host, confirmed, owner, repo, platform, remote, source, cli, *cands):
    return "status=resolved\nreason=\nhost=%s\nhost_confirmed=%s\nowner=%s\nrepo=%s\nplatform=%s\nremote=%s\nsource=%s\ncli=%s" % (
        host, confirmed, owner, repo, platform, remote, source, cli) + "".join("\ncandidate=" + c for c in cands)


def unresolved(status, reason, *cands):
    return "status=%s\nreason=%s\nhost=\nhost_confirmed=\nowner=\nrepo=\nplatform=\nremote=\nsource=\ncli=" % (
        status, reason) + "".join("\ncandidate=" + c for c in cands)


WIDGETS = resolved("github.com", "yes", "acme", "widgets", "github", "origin", "single", "gh",
                   "origin github.com/acme/widgets github confirmed")


def no_mark(t, label):
    if os.path.exists(S.mark):
        with open(S.mark) as f:
            t.fail("%s: started %s" % (label, f.read().replace("\n", " ")))


def expect(t, label, d, want_rc, want, *args):
    """Compare the output without push lines and the exit code; the repository and its config stay as they were."""
    before = state(d)
    rm_f(S.mark)
    res(d, *args)
    got = "\n".join(line for line in lines(S.out) if not line.startswith("push"))
    t.assertEqual((want, want_rc), (got, S.rc), label)
    t.assertEqual(before, state(d), "%s: working tree, git config or files changed" % label)
    no_mark(t, label)


def add_expect(label, make, want_rc, want, *args):
    """A case that builds its repository with make() and runs expect."""
    case(label)(lambda t: expect(t, label, make(), want_rc, want, *args))


def repo_with(*remotes, config=()):
    """A new repository with the remotes (name, url) and local config (key, value) set."""
    d = new_repo()
    for name, url in remotes:
        git("-C", d, "remote", "add", name, url)
    for key, value in config:
        git("-C", d, "config", key, value)
    return d


# ── harness: every fake leaves a mark ─────────────────────────────────────────
for _p in FAKES:
    @case("a run that starts %s is caught" % _p)
    def _harness(t, p=_p):
        d = new_repo()
        probe = os.path.join(S.tmp, "probe")
        with open(probe, "w") as f:
            f.write("%s </dev/null >/dev/null 2>&1\n" % p)
        rm_f(S.mark)
        try:
            res(d, script=probe)
            with open(S.mark) as f:
                t.assertEqual(p, f.read().rstrip("\n"))
        finally:
            rm_f(S.mark, probe)


# ── 3.1 single remote and URL forms ───────────────────────────────────────────
@case("resolve-repo exists and is executable")
def _(t):
    t.assertTrue(os.path.isfile(RES) and os.access(RES, os.X_OK))


for _url in ["https://github.com/acme/widgets.git", "git@github.com:acme/widgets.git",
             "ssh://git@github.com:22/acme/widgets", "ssh://git@github.com:2222/acme/widgets.git",
             "https://github.com/acme/widgets"]:
    add_expect("%s resolves to github.com/acme/widgets" % _url,
               lambda u=_url: repo_with(("origin", u)), 0, WIDGETS)
add_expect("a URL rewritten by url.insteadOf resolves as rewritten",
           lambda: repo_with(("origin", "gh:acme/widgets"), config=[("url.https://github.com/.insteadOf", "gh:")]),
           0, WIDGETS)
add_expect("a GitLab subgroup keeps every segment before the last as the owner",
           lambda: repo_with(("origin", "https://gitlab.com/group/team/widgets.git")), 0,
           resolved("gitlab.com", "yes", "group/team", "widgets", "gitlab", "origin", "single", "none",
                    "origin gitlab.com/group/team/widgets gitlab confirmed"))
add_expect("a URL carrying a user and a token",
           lambda: repo_with(("origin", "https://user:secret@github.com/acme/widgets.git")), 0, WIDGETS)


@case("output contains neither the user nor the secret")
def _(t):
    t.assertEqual([], grep("user|secret"))


def _not_a_repo():
    d = os.path.join(S.tmp, "not-a-repo")
    os.makedirs(d, exist_ok=True)
    return d


add_expect("not a git repository", _not_a_repo, 3, unresolved("none", "not-a-repository"))
add_expect("no remote", lambda: new_repo(), 3, unresolved("none", "no-remote"))
add_expect("the only remote cannot be parsed", lambda: repo_with(("origin", "/srv/git/widgets.git")), 3,
           unresolved("none", "unparsed", "origin unparsed"))
add_expect("two remotes that cannot be parsed are none/unparsed, not ambiguous",
           lambda: repo_with(("origin", "/srv/git/widgets.git"), ("mirror", "./local-copy")), 3,
           unresolved("none", "unparsed", "mirror unparsed", "origin unparsed"))


@case("a changed remote URL is read again on the next run")
def _(t):
    d = repo_with(("origin", "https://github.com/acme/widgets.git"))
    res(d)
    first = S.out
    git("-C", d, "remote", "set-url", "origin", "https://github.com/acme/gadgets.git")
    res(d)
    t.assertIn("repo=widgets", first)
    t.assertIn("repo=gadgets", S.out)


# ── 3.2 several remotes and the recorded default ──────────────────────────────
ME = "origin github.com/me/widgets github confirmed"
UP = "upstream github.com/acme/widgets github confirmed"


def fork(*config):
    return repo_with(("origin", "https://github.com/me/widgets.git"), ("upstream", "https://github.com/acme/widgets.git"),
                     config=config)


add_expect("HTTPS and SSH remotes for the same repository count as one",
           lambda: repo_with(("origin", "https://github.com/acme/widgets.git"), ("backup", "git@github.com:acme/widgets.git")),
           0, resolved("github.com", "yes", "acme", "widgets", "github", "backup", "same-repo", "gh",
                       "backup github.com/acme/widgets github confirmed", "origin github.com/acme/widgets github confirmed"))
for _v in ["base", "github.com/acme/widgets", "acme/widgets"]:
    add_expect("fork with default '%s' on upstream" % _v, lambda v=_v: fork(("remote.upstream.gh-resolved", v)), 0,
               resolved("github.com", "yes", "acme", "widgets", "github", "upstream", "default", "gh", ME, UP))
add_expect("fork with default 'acme/widgets' written on the first remote, as gh does",
           lambda: fork(("remote.origin.gh-resolved", "acme/widgets")), 0,
           resolved("github.com", "yes", "acme", "widgets", "github", "upstream", "default", "gh", ME, UP))
add_expect("fork without a default chooses neither origin nor upstream", lambda: fork(), 2,
           unresolved("ambiguous", "several-repositories", ME, UP))
add_expect("two defaults pointing at different repositories conflict",
           lambda: fork(("remote.origin.gh-resolved", "base"), ("remote.upstream.gh-resolved", "base")), 2,
           unresolved("ambiguous", "conflicting-defaults", ME, UP))
add_expect("an owner/repo default matching candidates on two hosts is not unique",
           lambda: repo_with(("origin", "https://github.com/acme/widgets.git"), ("ghe", "https://git.example.com/acme/widgets.git"),
                             config=[("remote.origin.gh-resolved", "acme/widgets")]), 2,
           unresolved("ambiguous", "default-not-unique", "ghe git.example.com/acme/widgets unknown confirmed",
                      "origin github.com/acme/widgets github confirmed"))
add_expect("a default matching no candidate is ignored", lambda: fork(("remote.upstream.gh-resolved", "other/thing")), 2,
           unresolved("ambiguous", "several-repositories", ME, UP))
add_expect("a default of unrecognised form is ignored",
           lambda: fork(("remote.upstream.gh-resolved", "not a repository")), 2,
           unresolved("ambiguous", "several-repositories", ME, UP))
add_expect("one repository with an unusable default is still resolved",
           lambda: repo_with(("origin", "https://github.com/acme/widgets.git"),
                             config=[("remote.origin.gh-resolved", "other/thing")]), 0, WIDGETS)
add_expect("one parsed and one unparsed remote are ambiguous",
           lambda: repo_with(("origin", "https://github.com/acme/widgets.git"), ("mirror", "/srv/git/widgets.git")), 2,
           unresolved("ambiguous", "unparsed-remote", "mirror unparsed", "origin github.com/acme/widgets github confirmed"))


def _fork_d():
    S.d = fork()
    return S.d


add_expect("--remote upstream is used as named", _fork_d, 0,
           resolved("github.com", "yes", "acme", "widgets", "github", "upstream", "named", "gh", ME, UP), "--remote", "upstream")
add_expect("--remote naming a missing remote does not fall back", lambda: S.d, 3,
           unresolved("none", "unknown-remote", ME, UP), "--remote", "nope")


def _fork_mirror():
    git("-C", S.d, "remote", "add", "mirror", "/srv/git/widgets.git")
    return S.d


add_expect("--remote naming an unparsable remote does not fall back", _fork_mirror, 3,
           unresolved("none", "unparsed", "mirror unparsed", ME, UP), "--remote", "mirror")


# ── 3.3 host confirmation, platform and CLI ───────────────────────────────────
def hc(t, label, url, wh, wc, wp, wcli, user=None, system=None, env=(), path=None, hc_git=None):
    """Check host, host_confirmed, platform and cli; no fake starts and the SSH configuration files stay as they were."""
    rm_f(S.user_ssh, S.sys_ssh)
    if user:
        write(S.user_ssh, user)
    if system:
        write(S.sys_ssh, system)

    def cat(p):
        try:
            with open(p) as f:
                return f.read().rstrip("\n")
        except OSError:
            return ""
    before_u, before_s = cat(S.user_ssh), cat(S.sys_ssh)
    d = readme_repo(url)
    if hc_git:
        git("-C", d, "config", "core.sshCommand", hc_git)
    rm_f(S.mark)
    res(d, env=env, path=path)
    t.assertEqual("%s %s %s %s" % (wh, wc, wp, wcli), "%s %s %s %s" % (val("host"), val("host_confirmed"), val("platform"), val("cli")), label)
    no_mark(t, label)
    t.assertEqual((before_u, before_s), (cat(S.user_ssh), cat(S.sys_ssh)), "%s: an SSH configuration file changed" % label)


def add_hc(label, *args, **kw):
    case(label)(lambda t: hc(t, label, *args, **kw))


W = "acme/widgets.git"
add_hc("HTTPS remote ignores an SSH configuration with Match", "https://github.com/" + W, "github.com", "yes", "github", "gh",
       "Match host *\n  User git\n")
add_hc("literal alias mapped statically", "git@work:" + W, "github.com", "yes", "github", "gh", "Host work\n  HostName github.com\n")
add_hc("dotted alias mapped statically", "git@gh.work:" + W, "github.com", "yes", "github", "gh",
       "Host gh.work\n  HostName github.com\n")
add_hc("user configuration with Match", "git@github.com:" + W, "github.com", "no", "unknown", "gh",
       "Match host github.com\n  User git\n")
# follow-ssh-config-includes 1.2: a global Include naming a missing file under an enterable directory includes nothing.
add_hc("user configuration with Include of a missing file", "git@github.com:" + W, "github.com", "yes", "github", "gh",
       "Include ~/.ssh/extra\n")
add_hc("user configuration with CanonicalizeHostname", "git@github.com:" + W, "github.com", "no", "unknown", "gh",
       "CanonicalizeHostname yes\n")
add_hc("dotted host under a static wildcard HostName takes that HostName, not the written host", "git@github.com:" + W,
       "gh-proxy.example.com", "yes", "unknown", "gh", "Host *.com\n  HostName gh-proxy.example.com\n")
add_hc("wildcard entry before the literal alias, both with HostName", "git@work:" + W, "work", "no", "unknown", "gh",
       "Host *\n  HostName relay.example.com\nHost work\n  HostName github.com\n")
add_hc("Host * with options other than HostName", "git@github.com:" + W, "github.com", "yes", "github", "gh",
       "Host *\n  User git\n  IdentitiesOnly yes\n")
add_hc("only HostName entry negates this host", "git@github.com:" + W, "github.com", "no", "unknown", "gh",
       "Host * !github.com\n  HostName proxy.example.com\n")
add_hc("only HostName entry negates another host", "git@github.com:" + W, "github.com", "no", "unknown", "gh",
       "Host * !gitlab.com\n  HostName proxy.example.com\n")
add_hc("core.sshCommand is set", "git@github.com:" + W, "github.com", "no", "unknown", "gh", hc_git="ssh -i /secret/key-file")


@case("the replacement command is not printed")
def _(t):
    t.assertNotIn("secret/key-file", S.out)


add_hc("GIT_SSH_COMMAND is set", "git@github.com:" + W, "github.com", "no", "unknown", "gh", env=["GIT_SSH_COMMAND=ssh-wrapper-cmd"])


@case("GIT_SSH_COMMAND is not printed")
def _(t):
    t.assertNotIn("ssh-wrapper-cmd", S.out)


add_hc("GIT_SSH is set", "git@github.com:" + W, "github.com", "no", "unknown", "gh", env=["GIT_SSH=/opt/bin/ssh-wrap"])


@case("GIT_SSH is not printed")
def _(t):
    t.assertNotIn("ssh-wrap", S.out)


add_hc("global HostName before any Host", "git@github.com:" + W, "proxy.example.com", "yes", "unknown", "gh",
       "HostName proxy.example.com\n")
add_hc("HostName with a %h token", "git@work:" + W, "work", "no", "unknown", "gh", "Host work\n  HostName %h.example.com\n")
add_hc("dotless host with no mapping", "git@work:" + W, "work", "no", "unknown", "gh", "Host other\n  HostName github.com\n")
add_hc("no SSH configuration files", "git@github.com:" + W, "github.com", "yes", "github", "gh")

UNREADABLE_SKIP = "unreadable configuration: running with permission to read any file"


@case("an existing but unreadable configuration file")
def _(t):
    S.unreadable = os.path.join(S.tmp, "unreadable")
    write(S.unreadable, "Host work\n  HostName github.com\n")
    os.chmod(S.unreadable, 0o000)
    if os.access(S.unreadable, os.R_OK):
        t.skipTest(UNREADABLE_SKIP)
    rm_f(S.user_ssh)
    d = repo_with(("origin", "git@work:" + W))
    res(d, user_ssh=S.unreadable)
    t.assertEqual("no unknown", "%s %s" % (val("host_confirmed"), val("platform")))


@case("an unreadable file leaves a dotted SSH host unconfirmed")
def _(t):
    try:
        if os.access(S.unreadable, os.R_OK):
            t.skipTest(UNREADABLE_SKIP)
        d = repo_with(("origin", "git@github.com:" + W))
        res(d, user_ssh=S.unreadable)
        t.assertEqual("no", val("host_confirmed"))
    finally:
        os.chmod(S.unreadable, 0o600)


# codex-neutralize-r01/F-01: syntax the script cannot match the way OpenSSH does is never confirmed.
# Each case checks the target and every candidate, push and pushread line.
def f01(label, user):
    @case(label + ": target unconfirmed")
    def _run(t):
        rm_f(S.sys_ssh)
        write(S.user_ssh, user)
        d = readme_repo("git@github.com:acme/widgets.git")
        rm_f(S.mark)
        res(d)
        no_mark(t, label)
        t.assertEqual("no unknown", "%s %s" % (val("host_confirmed"), val("platform")))

    @case(label + ": candidate, push and pushread unconfirmed")
    def _lines(t):
        found = grep(r"^(candidate|push|pushread)=")
        t.assertEqual(3, len([line for line in found if line]), found)
        t.assertEqual([], [line for line in found if not line.endswith(" unconfirmed")])

    @case(label + ": no comment text in any host")
    def _comment(t):
        t.assertEqual([], grep(r"^(host|candidate|push|pushread)=.*#"))


f01("quoted Host patterns", 'Host "github.com" "gitlab.com"\n    HostName gh.internal.example\n')
f01("a literal bracket in a Host pattern", "Host git[hl]ub.com\n    HostName proxy.example.com\n")
f01("a HostName with a trailing comment", "Host *.com\n    HostName gh.example.com # corp proxy\n")
f01("a quoted HostName", 'Host *.com\n    HostName "gh.example.com"\n')
f01("a Host line with a trailing comment", "Host github.com # work\n    HostName gh.example.com\n")
# codex-neutralize-r02/F-01: a line the parser cannot read keeps the host unconfirmed, and Host patterns keep their
# case (OpenSSH lowercases the host it looks up, not the patterns).
f01("a quoted directive name", 'Host github.com\n    "HostName" gh.internal.example\n')


@case("an upper-case Host pattern does not match the lower-case host, as in OpenSSH")
def _(t):
    write(S.user_ssh, "Host GITHUB.COM\n    HostName gh.internal.example\n")
    rm_f(S.sys_ssh)
    d = readme_repo("git@github.com:acme/widgets.git")
    rm_f(S.mark)
    res(d)
    t.assertEqual("github.com yes", "%s %s" % (val("host"), val("host_confirmed")))


@case("upper-case pattern: candidate, push and pushread keep github.com")
def _(t):
    found = grep(r"^(candidate|push|pushread)=")
    t.assertEqual(3, len(grep("github.com/acme/widgets", "\n".join(found))), found)
    t.assertEqual([], grep("gh.internal", "\n".join(found)))


# codex-neutralize-r03/F-01: SSH blocks are matched against the host exactly as Git passes it to ssh (case kept);
# only the reported repository host is lower-cased afterwards.
def mixed(label, url, host, lower="lower.example"):
    @case("%s: host %s, as OpenSSH selects" % (label, host))
    def _run(t):
        write(S.user_ssh, "Host github.com\n    HostName %s\nHost GiTHub.com\n    HostName mixed.example\n" % lower)
        rm_f(S.sys_ssh)
        d = readme_repo(url)
        rm_f(S.mark)
        res(d)
        no_mark(t, label)
        t.assertEqual(host + " yes", "%s %s" % (val("host"), val("host_confirmed")))

    @case("%s: candidate, push and pushread name %s" % (label, host))
    def _lines(t):
        found = grep(r"^(candidate|push|pushread)=")
        t.assertEqual(3, len(grep(host + "/acme/widgets", "\n".join(found))), found)


mixed("mixed-case scp URL", "git@GiTHub.com:acme/widgets.git", "mixed.example")
mixed("mixed-case ssh:// URL", "ssh://git@GiTHub.com/acme/widgets.git", "mixed.example")
mixed("mixed-case URL while the lower-case alias maps to github.com", "git@GiTHub.com:acme/widgets.git", "mixed.example",
      "github.com")
mixed("lower-case scp URL (control)", "git@github.com:acme/widgets.git", "lower.example")
mixed("lower-case ssh:// URL (control)", "ssh://git@github.com/acme/widgets.git", "lower.example")


@case("a mixed-case host with no SSH entry is reported in lower case")
def _(t):
    d = new_repo()
    rm_f(S.user_ssh, S.sys_ssh)
    git("-C", d, "remote", "add", "origin", "git@GitHub.com:acme/widgets.git")
    res(d)
    t.assertEqual("github.com yes github", "%s %s %s" % (val("host"), val("host_confirmed"), val("platform")))


# codex-neutralize-r04/F-01: Git decodes percent-encoding in a URL-form host and path before it uses them; the script
# does not decode, so such a URL is unparsed and nothing is confirmed. The scp form is passed to ssh as written, so it
# keeps its literal value.
def enc(label, url, first=False):
    @case(label + ": unparsed, nothing resolved")
    def _run(t):
        if first:
            write(S.user_ssh, "Host GiTHub.com\n    HostName mixed.example\n")
            rm_f(S.sys_ssh)
        d = readme_repo(url)
        rm_f(S.mark)
        res(d)
        t.assertEqual("none unparsed 3", "%s %s %s" % (val("status"), val("reason"), S.rc))

    @case(label + ": candidate, push and pushread unparsed")
    def _lines(t):
        t.assertEqual("candidate=origin unparsed push=origin unparsed pushread=origin unparsed",
                      " ".join("\n".join(grep(r"^(candidate|push|pushread)=")).split()))

    @case(label + ": no encoded text in the output")
    def _encoded(t):
        t.assertNotIn("%", S.out)


enc("ssh:// URL with an encoded host", "ssh://git@GiT%48ub.com/acme/widgets.git", first=True)
enc("ssh:// URL with an encoded owner", "ssh://git@GiTHub.com/a%63me/widgets.git")
enc("ssh:// URL with an encoded repository", "ssh://git@GiTHub.com/acme/wid%67ets.git")
enc("https URL with an encoded owner", "https://github.com/a%63me/widgets.git")


@case("plain ssh:// URL (control) still resolves")
def _(t):
    res(repo_with(("origin", "ssh://git@GiTHub.com/acme/widgets.git")))
    t.assertEqual("mixed.example yes acme/widgets", "%s %s %s/%s" % (val("host"), val("host_confirmed"), val("owner"), val("repo")))


@case("encoded credentials are dropped, not judged")
def _(t):
    res(repo_with(("origin", "https://user:p%40ss@github.com/acme/widgets.git")))
    t.assertEqual("resolved acme/widgets", "%s %s/%s" % (val("status"), val("owner"), val("repo")))
    t.assertEqual([], grep("user|p%40ss"))


@case("scp form keeps its literal path, as Git passes it")
def _(t):
    res(repo_with(("origin", "git@GiTHub.com:a%63me/widgets.git")))
    t.assertEqual("mixed.example a%63me", "%s %s" % (val("host"), val("owner")))


add_hc("github.com is GitHub", "https://github.com/" + W, "github.com", "yes", "github", "gh")
add_hc("*.ghe.com is GitHub", "https://acme.ghe.com/" + W, "acme.ghe.com", "yes", "github", "gh")
add_hc("gitlab.com is GitLab", "https://gitlab.com/" + W, "gitlab.com", "yes", "gitlab", "none")
add_hc("gitlab.<domain> is GitLab", "https://gitlab.example.com/" + W, "gitlab.example.com", "yes", "gitlab", "none")
add_hc("another host is unknown", "https://git.example.com/" + W, "git.example.com", "yes", "unknown", "gh")
case("cli is none when gh is not on PATH")(
    lambda t: hc(t, "cli is none when gh is not on PATH", "https://github.com/" + W, "github.com", "yes", "github", "none",
                 path=S.noghbin))


# ── 3.4 push destinations ─────────────────────────────────────────────────────
A = "github.com/acme/widgets"
M = "github.com/me/widgets"


def pcase(label, make, want, cand="origin github.com/acme/widgets github confirmed"):
    @case(label + ": push lines")
    def _run(t):
        if S.pcase_first:
            rm_f(S.user_ssh, S.sys_ssh)
            S.pcase_first = False
        d = make()
        rm_f(S.mark)
        res(d)
        no_mark(t, label)
        t.assertEqual(want, "\n".join(line for line in lines(S.out) if line.startswith("push")))

    @case(label + ": the candidate is the fetch side")
    def _cand(t):
        t.assertIn("candidate=" + cand, lines(S.out))


pcase("one url, no pushurl, no push-only rewrite", lambda: repo_with(("origin", "https://github.com/acme/widgets.git")),
      "push=origin %s confirmed\npushread=origin %s confirmed" % (A, A))


@case("status and repository are unchanged by push settings")
def _(t):
    t.assertEqual("resolved acme/widgets", "%s %s/%s" % (val("status"), val("owner"), val("repo")))


pcase("one url, no pushurl, pushInsteadOf sends pushes elsewhere",
      lambda: repo_with(("origin", "https://github.com/acme/widgets.git"),
                        config=[("url.https://github.com/me/.pushInsteadOf", "https://github.com/acme/")]),
      "push=origin %s confirmed\npushread=origin %s confirmed" % (M, M))


@case("pushInsteadOf does not change the target")
def _(t):
    t.assertEqual("resolved acme/widgets", "%s %s/%s" % (val("status"), val("owner"), val("repo")))


def _two_urls():
    d = repo_with(("origin", "https://github.com/acme/widgets.git"))
    git("-C", d, "remote", "set-url", "--add", "origin", "https://github.com/me/widgets.git")
    return d


pcase("two urls and no pushurl push to both", _two_urls,
      "push=origin %s confirmed\npushread=origin %s confirmed\npush=origin %s confirmed\npushread=origin %s confirmed" % (A, A, M, M))


def _pushurl(url):
    def make():
        S.d = repo_with(("origin", "https://github.com/acme/widgets.git"))
        git("-C", S.d, "remote", "set-url", "--push", "origin", url)
        return S.d
    return make


pcase("a pushurl for another repository", _pushurl("https://github.com/me/widgets.git"),
      "push=origin %s confirmed\npushread=origin %s confirmed" % (M, M))


@case("a pushurl is never reported as the target")
def _(t):
    t.assertEqual("acme/widgets", "%s/%s" % (val("owner"), val("repo")))


def _two_pushurls():
    git("-C", S.d, "remote", "set-url", "--add", "--push", "origin", "https://github.com/team/widgets.git")
    return S.d


pcase("two pushurls", _two_pushurls,
      "push=origin %s confirmed\npushread=origin %s confirmed\npush=origin github.com/team/widgets confirmed\n"
      "pushread=origin github.com/team/widgets confirmed" % (M, M))


def _pushurl_rewrite():
    d = _pushurl("https://github.com/me/widgets.git")()
    git("-C", d, "config", "url.https://github.com/elsewhere/.pushInsteadOf", "https://github.com/me/")
    return d


pcase("pushInsteadOf does not rewrite an explicit pushurl", _pushurl_rewrite,
      "push=origin %s confirmed\npushread=origin %s confirmed" % (M, M))
pcase("a push URL that cannot be parsed", _pushurl("/srv/git/widgets.git"), "push=origin unparsed\npushread=origin unparsed")
pcase("a push destination through an unconfirmed SSH host", _pushurl("git@work:me/widgets.git"),
      "push=origin work/me/widgets unconfirmed\npushread=origin work/me/widgets unconfirmed")
pcase("HTTPS push whose read side is rewritten to SSH with a replaced SSH command",
      lambda: repo_with(("origin", "https://github.com/me/widgets.git"),
                        config=[("url.git@github.com:.insteadOf", "https://github.com/"),
                                ("url.https://github.com/.pushInsteadOf", "https://github.com/"),
                                ("core.sshCommand", "ssh -F /dev/null")]),
      "push=origin %s confirmed\npushread=origin %s unconfirmed" % (M, M), "origin %s unknown unconfirmed" % M)
pcase("reading the push destination is rewritten to another repository",
      lambda: repo_with(("origin", "https://github.com/me/widgets.git"),
                        config=[("url.https://github.com/other/.insteadOf", "https://github.com/me/"),
                                ("url.https://github.com/me/.pushInsteadOf", "https://github.com/me/")]),
      "push=origin %s confirmed\npushread=origin github.com/other/widgets confirmed" % M,
      "origin github.com/other/widgets github confirmed")


# ── follow-ssh-config-includes: Include directives ────────────────────────────
# Each case has its own directory C: the user configuration is C/u/config (relative Include paths resolve against
# C/u), the system configuration C/s/ssh_config, HOME is C/home, included files sit under C/inc. Every case checks that
# no file under C and nothing in the repository changed and that no fake was started; runs are bounded so that a loop
# fails instead of hanging.
AS_ROOT = os.geteuid() == 0


def newc(prefix="c"):
    S.c = tempfile.mkdtemp(prefix=prefix + ".", dir=S.tmp)
    for sub in ("u", "s", "home", "inc"):
        os.makedirs(os.path.join(S.c, sub))


def C(*parts):
    return os.path.join(S.c, *parts)


def ic(t, label, url, want, env=()):
    d = readme_repo(url)
    before, bstate = snap(), state(d)
    rm_f(S.mark)
    res(d, user_ssh=C("u", "config"), sys_ssh=C("s", "ssh_config"), home=C("home"), env=env, timeout=30)
    t.assertNotEqual(142, S.rc, "%s: did not finish within 30 seconds" % label)
    t.assertEqual(want, "%s %s %s" % (val("host"), val("host_confirmed"), val("platform")), label)
    t.assertEqual(before, snap(), "%s: a configuration or included file changed" % label)
    t.assertEqual(bstate, state(d), "%s: the repository changed" % label)
    no_mark(t, label)


def add_ic(label, setup, url, want, benv=None):
    """A case that runs setup() (which may use C()), then ic; with benv, BASH_ENV names C/benv holding benv."""
    @case(label)
    def _(t):
        setup()
        env = ()
        if benv is not None:
            write(C("benv"), benv)
            env = ["BASH_ENV=" + C("benv")]
        ic(t, label, url, want, env)


WORK = "Host work\n  HostName github.com\n"
GH = "git@github.com:" + W
WK = "git@work:" + W
YES = "github.com yes github"
NO = "github.com no unknown"
WNO = "work no unknown"


def steps(*fns):
    """Run each step: a callable, or (path, content) to write under C."""
    def run_all():
        for f in fns:
            if callable(f):
                f()
            else:
                write(C(*f[0].split("/")), f[1](S.c) if callable(f[1]) else f[1])
    return run_all


def rm(*rel):
    return lambda: os.remove(C(*rel))


# 1.2 global Include with settled paths
add_ic("an included file maps the alias",
       steps(newc, ("inc/work.conf", WORK), ("u/config", lambda c: "Include %s/inc/work.conf\n" % c)), WK, YES)
add_ic("control: the same Include after a Host line",
       steps(("u/config", lambda c: "Host other\n  User x\nInclude %s/inc/work.conf\n" % c)), WK, WNO)
add_ic("a missing file under an enterable directory includes nothing",
       steps(newc, ("u/config", lambda c: "Include %s/inc/missing.conf\n" % c)), GH, YES)

ROOT_DIR_SKIP = "directory permission cases: running as root"


@case("a missing file under a directory that can be entered but not listed includes nothing")
def _(t):
    if AS_ROOT:
        t.skipTest(ROOT_DIR_SKIP)
    os.chmod(C("inc"), 0o300)
    ic(t, "a missing file under a directory that can be entered but not listed includes nothing", GH, YES)


@case("control: a directory on the way cannot be entered")
def _(t):
    if AS_ROOT:
        t.skipTest(ROOT_DIR_SKIP)
    os.chmod(C("inc"), 0o600)
    try:
        ic(t, "control: a directory on the way cannot be entered", GH, NO)
    finally:
        os.chmod(C("inc"), 0o700)


add_ic("two paths on one line are both read",
       steps(newc, ("inc/a.conf", "IdentitiesOnly yes\n"), ("inc/work.conf", WORK),
             ("u/config", lambda c: "Include %s/inc/a.conf %s/inc/work.conf\n" % (c, c))), WK, YES)
add_ic("control: only the first path", steps(("u/config", lambda c: "Include %s/inc/a.conf\n" % c)), WK, WNO)
add_ic("a relative path is read from the user configuration's directory",
       steps(newc, ("u/rel.conf", WORK), ("u/config", "Include rel.conf\n")), WK, YES)
add_ic("control: a file of that name elsewhere is not read", steps(rm("u", "rel.conf"), ("inc/rel.conf", WORK)), WK, WNO)
add_ic("a ~/ path in the user configuration",
       steps(newc, ("home/.ssh/work.conf", WORK), ("u/config", "Include ~/.ssh/work.conf\n")), WK, YES)
add_ic("control: a ~/ path in the system configuration",
       steps(rm("u", "config"), ("s/ssh_config", "Include ~/.ssh/work.conf\n")), WK, WNO)
add_ic("a global HostName after an included Host entry stays global",
       steps(newc, ("inc/other.conf", "Host other\n  HostName other.example\n"),
             ("u/config", lambda c: "Include %s/inc/other.conf\nHostName proxy.example.com\n" % c)),
       GH, "proxy.example.com yes unknown")
add_ic("control: the same HostName before the Include gives the same result",
       steps(("u/config", lambda c: "HostName proxy.example.com\nInclude %s/inc/other.conf\n" % c)),
       GH, "proxy.example.com yes unknown")
add_ic("a second Include after an included Host entry is still global",
       steps(newc, ("inc/other.conf", "Host other\n  HostName other.example\n"), ("inc/work.conf", WORK),
             ("u/config", lambda c: "Include %s/inc/other.conf\nInclude %s/inc/work.conf\n" % (c, c))), WK, YES)
add_ic("control: a Host line of its own before the second Include",
       steps(("u/config", lambda c: "Include %s/inc/other.conf\nHost other\nInclude %s/inc/work.conf\n" % (c, c))), WK, WNO)
add_ic("a missing path and an existing one on one line",
       steps(newc, ("inc/proxy.conf", "HostName proxy.example.com\n"),
             ("u/config", lambda c: "Include %s/inc/missing.conf %s/inc/proxy.conf\n" % (c, c))),
       GH, "proxy.example.com yes unknown")
add_ic("text after a comment mark is never read as a path",
       steps(("u/config", lambda c: "Include %s/inc/missing.conf # %s/inc/proxy.conf\n" % (c, c))), GH, NO)


# Regression guards: unconfirmed before and after this change.
def inc_no(label, user, system=None):
    def setup():
        newc()
        write(C("inc", "a.conf"), "IdentitiesOnly yes\n")
        os.makedirs(C("inc", "dir"))
        write(C("u", "config"), user(S.c) if callable(user) else user)
        if system:
            os.remove(C("u", "config"))
            write(C("s", "ssh_config"), system)
    add_ic(label, setup, GH, NO)


inc_no("an Include after a Host line", lambda c: "Host other\n  User x\nInclude %s/inc/a.conf\n" % c)
inc_no("an Include with a trailing comment", lambda c: "Include %s/inc/a.conf # extra settings\n" % c)
inc_no("a backslash-escaped space", lambda c: "Include %s/inc/with\\ space.conf\n" % c)
inc_no("a quoted path", lambda c: 'Include "%s/inc/a.conf"\n' % c)
inc_no("a %h token", lambda c: "Include %s/inc/%%h.conf\n" % c)
inc_no("an environment variable", "Include $HOME/a.conf\n")
inc_no("a bracket pattern", lambda c: "Include %s/inc/[ab].conf\n" % c)
inc_no("a brace pattern", lambda c: "Include %s/inc/{a,b}.conf\n" % c)
inc_no("a ~user path", "Include ~other/a.conf\n")
inc_no("a ~/ path in the system configuration", "", "Include ~/a.conf\n")
inc_no("a path naming a directory", lambda c: "Include %s/inc/dir\n" % c)


@case("an included file that cannot be read")
def _(t):
    newc()
    write(C("inc", "x.conf"), WORK)
    os.chmod(C("inc", "x.conf"), 0o000)
    write(C("u", "config"), "Include %s/inc/x.conf\n" % S.c)
    try:
        if os.access(C("inc", "x.conf"), os.R_OK):
            t.skipTest("unreadable included file: running with permission to read any file")
        ic(t, "an included file that cannot be read", WK, WNO)
    finally:
        os.chmod(C("inc", "x.conf"), 0o600)


for _body in ["Match host *\n  User git\n", "CanonicalizeHostname yes\n", '"HostName" proxy.example.com\n']:
    add_ic("an included file holding " + _body.split("\n")[0],
           steps(newc, ("inc/b.conf", _body), ("u/config", lambda c: "Include %s/inc/b.conf\n" % c)), GH, NO)
add_ic("an Include after a Host line inside an included file",
       steps(newc, ("u/config", lambda c: "Include %s/inc/a.conf\nHost other\n  User x\n" % c),
             ("inc/a.conf", "IdentitiesOnly yes\nHost other\nInclude missing.conf\n")), GH, NO)
add_ic("HTTPS ignores an Include after a Host line",
       steps(newc, ("u/config", lambda c: "Host other\n  User x\nInclude %s/inc/a.conf\n" % c)), "https://github.com/" + W, YES)
add_ic("HTTPS ignores an Include with a comment",
       steps(("u/config", lambda c: "Include %s/inc/a.conf # note\n" % c)), "https://github.com/" + W, YES)

# 1.3 wildcards in the last component
# The system default shape (macOS, Debian): a global directory glob, then Host * without a HostName.
SYSDEF = "Host *\n  SendEnv LANG LC_*\n"


def _sysdef():
    newc()
    os.makedirs(C("s", "ssh_config.d"))
    write(C("s", "ssh_config"), "Include %s/s/ssh_config.d/*\n%s" % (S.c, SYSDEF))


add_ic("system default shape with an empty include directory", _sysdef, GH, YES)
add_ic("system default shape with no include directory", lambda: os.rmdir(C("s", "ssh_config.d")), GH, YES)
add_ic("a wildcard matching a file that maps the alias",
       steps(newc, ("inc/d/work.conf", WORK), ("u/config", lambda c: "Include %s/inc/d/*\n" % c)), WK, YES)
add_ic("control: the same wildcard after a Host line",
       steps(("u/config", lambda c: "Host other\n  User x\nInclude %s/inc/d/*\n" % c)), WK, WNO)
add_ic("a ? wildcard", steps(newc, ("inc/d/a.conf", WORK), ("u/config", lambda c: "Include %s/inc/d/?.conf\n" % c)), WK, YES)
add_ic("two matches, one with an applicable HostName",
       steps(newc, ("inc/d/a.conf", WORK), ("inc/d/b.conf", "IdentitiesOnly yes\n"),
             ("u/config", lambda c: "Include %s/inc/d/*\n" % c)), WK, YES)
add_ic("the same two matches with their names swapped",
       steps(("inc/d/a.conf", "IdentitiesOnly yes\n"), ("inc/d/b.conf", WORK)), WK, YES)
add_ic("two matches that both map the alias", steps(("inc/d/a.conf", "Host work\n  HostName relay.example.com\n")), WK, WNO)
add_ic("a match whose name holds a space is one file",
       steps(newc, ("inc/d/with space.conf", WORK), ("u/config", lambda c: "Include %s/inc/d/*\n" % c)), WK, YES)
add_ic("control: the same name written out is two paths",
       steps(("u/config", lambda c: "Include %s/inc/d/with space.conf\n" % c)), WK, WNO)
add_ic("a match whose name holds a line break is one file",
       steps(newc, ("inc/d/a\nb.conf", WORK), ("u/config", lambda c: "Include %s/inc/d/*\n" % c)), WK, YES)
add_ic("a hidden file is not matched by *",
       steps(newc, ("inc/d/.hidden.conf", WORK), ("u/config", lambda c: "Include %s/inc/d/*\n" % c)), WK, WNO)
add_ic("control: the same file without the leading dot",
       steps(("inc/d/visible.conf", WORK), rm("inc", "d", ".hidden.conf")), WK, YES)
add_ic("a wildcard in a directory component",
       steps(newc, ("inc/d/x/config", WORK), ("u/config", lambda c: "Include %s/inc/*/x/config\n" % c)), WK, WNO)
add_ic("a wildcard matching a directory",
       steps(newc, lambda: os.makedirs(C("inc", "d", "sub")), ("u/config", lambda c: "Include %s/inc/d/*\n" % c)), GH, NO)
add_ic("a match holding Match",
       steps(newc, ("inc/d/a.conf", "Match host *\n  User git\n"), ("u/config", lambda c: "Include %s/inc/d/*\n" % c)), GH, NO)

ROOT_WILD_SKIP = "wildcard permission cases: running as root"


@case("a wildcard in a directory that can be entered but not listed")
def _(t):
    if AS_ROOT:
        t.skipTest(ROOT_WILD_SKIP)
    newc()
    os.makedirs(C("inc", "d"))
    write(C("u", "config"), "Include %s/inc/d/*\n" % S.c)
    os.chmod(C("inc", "d"), 0o300)
    ic(t, "a wildcard in a directory that can be entered but not listed", GH, NO)


@case("a wildcard in a directory that cannot be entered")
def _(t):
    if AS_ROOT:
        t.skipTest(ROOT_WILD_SKIP)
    os.chmod(C("inc", "d"), 0o600)
    try:
        ic(t, "a wildcard in a directory that cannot be entered", GH, NO)
    finally:
        os.chmod(C("inc", "d"), 0o700)


@case("one of the matches cannot be read")
def _(t):
    if AS_ROOT:
        t.skipTest(ROOT_WILD_SKIP)
    write(C("inc", "d", "a.conf"), WORK)
    write(C("inc", "d", "b.conf"), "IdentitiesOnly yes\n")
    os.chmod(C("inc", "d", "b.conf"), 0o000)
    try:
        ic(t, "one of the matches cannot be read", WK, WNO)
    finally:
        os.chmod(C("inc", "d", "b.conf"), 0o600)


# codex-ssh-includes-r01/F-01: expansion uses fixed matching rules whatever Bash options or GLOBIGNORE a
# non-interactive startup (BASH_ENV) set. Each pair: default result, then with the option.
add_ic("an empty wildcard match with a later mapping (default options)",
       steps(newc, lambda: os.makedirs(C("inc", "d")), ("u/config", lambda c: "Include %s/inc/d/*.conf\n%s" % (c, WORK))),
       WK, YES)
add_ic("the same with failglob set at startup", lambda: None, WK, YES, "shopt -s failglob\n")
add_ic("a hidden file and *.conf (default options)",
       steps(newc, ("inc/d/.work.conf", WORK), ("u/config", lambda c: "Include %s/inc/d/*.conf\n" % c)), WK, WNO)
add_ic("the same with dotglob set at startup", lambda: None, WK, WNO, "shopt -s dotglob\n")
add_ic("an upper-case suffix and *.conf (default options)",
       steps(newc, ("inc/d/w.CONF", WORK), ("u/config", lambda c: "Include %s/inc/d/*.conf\n" % c)), WK, WNO)
add_ic("the same with nocaseglob set at startup", lambda: None, WK, WNO, "shopt -s nocaseglob\n")
add_ic("an extended-glob-looking name (default options)",
       steps(newc, ("inc/d/w.conf", WORK), ("u/config", lambda c: "Include %s/inc/d/?(w).conf\n" % c)), WK, WNO)
add_ic("the same with extglob set at startup", lambda: None, WK, WNO, "shopt -s extglob\n")


@case("a GLOBIGNORE set at startup filters no match")
def _(t):
    newc()
    write(C("inc", "d", "work.conf"), WORK)
    write(C("u", "config"), "Include %s/inc/d/*\n" % S.c)
    write(C("benv"), "GLOBIGNORE='%s/inc/d/work.conf'\n" % S.c)
    ic(t, "a GLOBIGNORE set at startup filters no match", WK, YES, ["BASH_ENV=" + C("benv")])


# codex-ssh-includes-r02/F-01: a read-only GLOBIGNORE cannot be lifted, so a non-empty one leaves the host unconfirmed
# (never a shell error); a read-only empty one filters nothing. A startup IFS does not change how an Include line is
# split.
add_ic("a writable GLOBIGNORE set at startup",
       steps(newc, ("inc/d/work.conf", WORK), ("u/config", lambda c: "Include %s/inc/d/*.conf\n" % c)), WK, YES,
       "GLOBIGNORE='*.bak'\n")
add_ic("a read-only non-empty GLOBIGNORE leaves the host unconfirmed", lambda: None, WK, WNO, "readonly GLOBIGNORE='*.bak'\n")


@case("a read-only GLOBIGNORE causes no shell error")
def _(t):
    t.assertNotIn("readonly", S.out)
    t.assertEqual("resolved", val("status"))


add_ic("a read-only empty GLOBIGNORE filters nothing", lambda: None, WK, YES, "readonly GLOBIGNORE=''\n")


@case("a read-only empty GLOBIGNORE causes no shell error")
def _(t):
    t.assertNotIn("readonly", S.out)


# codex-ssh-includes-r03/F-01: under a read-only non-empty GLOBIGNORE, a wildcard that provably matches nothing still
# includes nothing (the system default shape stays confirmed); any match, even one GLOBIGNORE would hide, leaves the
# host unconfirmed.
add_ic("system default shape with an empty directory under a read-only GLOBIGNORE", _sysdef, GH, YES,
       "readonly GLOBIGNORE='*.bak'\n")
add_ic("a match that a read-only GLOBIGNORE would hide leaves the host unconfirmed",
       steps(newc, ("inc/d/x.bak", WORK), ("u/config", lambda c: "Include %s/inc/d/*\n" % c)), WK, WNO,
       "readonly GLOBIGNORE='*.bak'\n")
# codex-ssh-includes-r04/F-01: the directory part is literal in that check too. The case directory (the base of the
# relative path) holds literal brackets, which a pattern would read as a class. The match maps the dotted host
# elsewhere, so wrongly concluding "no match" would confirm github.com as written.
add_ic("a base directory with brackets and a match (default options)",
       steps(lambda: newc("br[a]cket"), ("u/conf.d/proxy.conf", "Host github.com\n  HostName proxy.example.com\n"),
             ("u/config", "Include conf.d/*.conf\n")), GH, "proxy.example.com yes unknown")
add_ic("a base directory with brackets and a match under a read-only GLOBIGNORE", lambda: None, GH, NO,
       "readonly GLOBIGNORE='*.bak'\n")


@case("a base directory with brackets and no match under a read-only GLOBIGNORE")
def _(t):
    os.remove(C("u", "conf.d", "proxy.conf"))
    ic(t, "a base directory with brackets and no match under a read-only GLOBIGNORE", GH, YES, ["BASH_ENV=" + C("benv")])


add_ic("two paths on one line are split on blanks whatever IFS a startup file set",
       steps(newc, ("inc/a.conf", "IdentitiesOnly yes\n"), ("inc/work.conf", WORK),
             ("u/config", lambda c: "Include %s/inc/a.conf %s/inc/work.conf\n" % (c, c))), WK, YES, "IFS=:\n")


# expand_glob restores the caller's options, GLOBIGNORE and set -f, and a read-only GLOBIGNORE leaves them untouched
# (the function is run on its own, since the script's output cannot show it).
def probe_glob(setup):
    """'same' when the state after expand_glob equals the state before."""
    fn, inside = [], False
    with open(RES) as f:
        for line in f.read().split("\n"):  # sed -n '/^expand_glob() {/,/^}/p'
            if not inside and line.startswith("expand_glob() {"):
                inside = True
            if inside:
                fn.append(line)
                if len(fn) > 1 and line.startswith("}"):
                    inside = False
    script = "\n".join(fn) + '''
    st() { printf "%s|%s|%s" "$(shopt -p nullglob failglob dotglob nocaseglob extglob)" "${GLOBIGNORE-unset}" "$-"; }
    ''' + setup + '''; b="$(st)"; expand_glob "''' + S.c + '''" "*"; a="$(st)"; [[ "$a" == "$b" ]] && echo same || printf "%s\\n%s\\n" "$b" "$a"'''
    done = subprocess.run([BASH, "-c", script], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return done.stdout.decode().rstrip("\n")


for _i, _setup in enumerate(['set -f; shopt -s dotglob failglob extglob nocaseglob; GLOBIGNORE="x*"',
                             "set +f; unset GLOBIGNORE", 'set -f; readonly GLOBIGNORE="*.bak"']):
    @case("expand_glob leaves the caller's state as it was (%s)" % _setup)
    def _(t, setup=_setup, first=_i == 0):
        if first:
            newc()
        t.assertEqual("same", probe_glob(setup))


# Host patterns stay patterns: with expansion left on, `Host *` would become the README in the repository and the
# HostName below would no longer apply.
add_ic("Host * after a wildcard Include is matched, not expanded",
       steps(newc, lambda: os.makedirs(C("inc", "d")),
             ("u/config", lambda c: "Include %s/inc/d/*\nHost *\n  HostName proxy.example.com\n" % c)),
       GH, "proxy.example.com yes unknown")
add_ic("control: the same entry without the Include", steps(("u/config", "Host *\n  HostName proxy.example.com\n")),
       GH, "proxy.example.com yes unknown")

# 1.4 nested Include, depth and cycles
add_ic("two levels, the second maps the alias",
       steps(newc, ("inc/work.conf", WORK), ("inc/a.conf", lambda c: "Include %s/inc/work.conf\n" % c),
             ("u/config", lambda c: "Include %s/inc/a.conf\n" % c)), WK, YES)
add_ic("control: the nested Include after its own Host line",
       steps(("inc/a.conf", lambda c: "Host other\n  User x\nInclude %s/inc/work.conf\n" % c)), WK, WNO)


def chain(n):
    """The user configuration includes f1, each f<i> includes f<i+1>, f<n> maps the alias."""
    def setup():
        newc()
        write(C("u", "config"), "Include %s/inc/f1\n" % S.c)
        for i in range(1, n):
            write(C("inc", "f%d" % i), "Include %s/inc/f%d\n" % (S.c, i + 1))
        write(C("inc", "f%d" % n), WORK)
    return setup


add_ic("sixteen included files are all read", chain(16), WK, YES)
add_ic("a seventeenth level is not followed", chain(17), WK, WNO)
add_ic("one file included once by each of two chains is not a cycle",
       steps(newc, ("inc/s.conf", "IdentitiesOnly yes\n"), ("inc/a.conf", lambda c: "Include %s/inc/s.conf\n" % c),
             ("inc/b.conf", lambda c: "Include %s/inc/s.conf\n%s" % (c, WORK)),
             ("u/config", lambda c: "Include %s/inc/a.conf %s/inc/b.conf\n" % (c, c))), WK, YES)
add_ic("control: a file that includes its includer is a cycle",
       steps(("inc/s.conf", lambda c: "Include %s/inc/a.conf\n" % c)), WK, WNO)
add_ic("a relative path in a nested file resolves against the starting directory",
       steps(newc, ("u/rel.conf", WORK), ("inc/n/rel.conf", "Host work\n  HostName relay.example.com\n"),
             ("inc/n/nested.conf", "Include rel.conf\n"), ("u/config", lambda c: "Include %s/inc/n/nested.conf\n" % c)),
       WK, YES)
add_ic("a file that includes itself",
       steps(newc, ("inc/a.conf", lambda c: "Include %s/inc/a.conf\n%s" % (c, WORK)),
             ("u/config", lambda c: "Include %s/inc/a.conf\n" % c)), WK, WNO)
add_ic("two files that include each other",
       steps(newc, ("inc/a.conf", lambda c: "Include %s/inc/b.conf\n" % c),
             ("inc/b.conf", lambda c: "Include %s/inc/a.conf\n%s" % (c, WORK)),
             ("u/config", lambda c: "Include %s/inc/a.conf\n" % c)), WK, WNO)
add_ic("a nested file holding Match",
       steps(newc, ("inc/b.conf", "Match host *\n  User git\n"), ("inc/a.conf", lambda c: "Include %s/inc/b.conf\n" % c),
             ("u/config", lambda c: "Include %s/inc/a.conf\n" % c)), GH, NO)


# Each reported location is judged on its own: HTTPS push confirmed, its SSH read side not.
@case("push, read and candidate locations are judged separately with a followed Include")
def _(t):
    newc()
    write(C("inc", "a.conf"), "IdentitiesOnly yes\n")
    write(C("u", "config"), "Include %s/inc/a.conf\n" % S.c)
    d = repo_with(("origin", "https://github.com/me/widgets.git"),
                  config=[("url.git@github.com:.insteadOf", "https://github.com/"),
                          ("url.https://github.com/.pushInsteadOf", "https://github.com/"),
                          ("core.sshCommand", "ssh -F /dev/null")])
    rm_f(S.mark)
    res(d, user_ssh=C("u", "config"), sys_ssh=C("s", "ssh_config"), home=C("home"))
    t.assertEqual("push=origin github.com/me/widgets confirmed\npushread=origin github.com/me/widgets unconfirmed",
                  "\n".join(grep("^push")))
    no_mark(t, "separate locations")


# delivered copies match maintained source
def delivered():
    if not getattr(S, "itr", None):
        S.itr = os.path.join(S.tmp, "delivered-target")
        os.makedirs(S.itr)
        git("init", "-q", "-b", "main", S.itr)
        git("-C", S.itr, "remote", "add", "origin", "https://github.com/acme/widgets.git")
        install(S.itr)
    return S.itr


for _rel in [".claude/skills/repo-issue/scripts/resolve-repo", ".claude/skills/repo-pr/scripts/resolve-repo",
             ".agents/skills/repo-issue/scripts/resolve-repo", ".agents/skills/repo-pr/scripts/resolve-repo"]:
    @case("delivered %s is executable and matches maintained source" % _rel)
    def _(t, rel=_rel):
        path = os.path.join(delivered(), rel)
        t.assertTrue(os.path.isfile(path) and os.access(path, os.X_OK))
        with open(RES, "rb") as a, open(path, "rb") as b:
            t.assertEqual(a.read(), b.read())


class ResolverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        S.__dict__.clear()
        S.tmp = tempfile.mkdtemp()
        S.fakebin, S.noghbin = os.path.join(S.tmp, "fakebin"), os.path.join(S.tmp, "noghbin")
        S.mark, S.home = os.path.join(S.tmp, "invoked"), os.path.join(S.tmp, "home")
        os.makedirs(S.home)
        fake_bin(S.fakebin, FAKES, S.mark)
        fake_bin(S.noghbin, [p for p in FAKES if p != "gh"], S.mark)
        os.symlink(shutil.which("git"), os.path.join(S.fakebin, "git"))
        os.symlink(shutil.which("git"), os.path.join(S.noghbin, "git"))
        # absent unless a case writes them
        S.user_ssh, S.sys_ssh = os.path.join(S.tmp, "ssh_config.user"), os.path.join(S.tmp, "ssh_config.system")
        S.out, S.rc, S.pcase_first = "", 0, True

    @classmethod
    def tearDownClass(cls):
        for d, dirs, _ in os.walk(S.tmp):  # restore permissions a failed case may have left
            for n in dirs:
                os.chmod(os.path.join(d, n), 0o700)
        shutil.rmtree(S.tmp, ignore_errors=True)


for _n, (_desc, _fn) in enumerate(CASES, 1):
    def _method(self, fn=_fn):
        fn(self)
    _method.__doc__ = _desc
    _method.__name__ = "test_%03d" % _n
    setattr(ResolverTests, _method.__name__, _method)


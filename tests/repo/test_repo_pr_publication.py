"""Verifies, with real Git, the publication procedure that repo-pr create documents: a scoped commit keeps unrelated
staged, unstaged and untracked work intact; push goes to the verified destination without force; reruns reuse
completed stages; a failing hook or a non-fast-forward stops without bypass; an existing unpublished predecessor base
is published as it is. Everything runs in a temporary repository with local bare remotes; no GitHub call is made."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

from repocases import TEMPLATE, run

CREATE_REF = os.path.join(TEMPLATE, "skills", "repo-pr", "references", "create.md")
TRAILER = os.path.join(TEMPLATE, "skills", "repo-pr", "scripts", "trailer")
RESOLVER = os.path.join(TEMPLATE, "shared-scripts", "resolve-repo")
BASEK = "github.com/acme/widgets"
FORKK = "github.com/me/widgets"


def create_part():
    """sed -n '/^## Operation: create/,$p' create.md"""
    with open(CREATE_REF, encoding="utf-8") as f:
        lines = f.read().split("\n")
    start = next((i for i, line in enumerate(lines) if line.startswith("## Operation: create")), len(lines))
    return lines[start:]


def lines_of(text):
    return text.split("\n") if text else []


def spaced(text):
    """sort | tr '\\n' ' '"""
    return "".join(line + " " for line in sorted(lines_of(text)))


class PublicationTests(unittest.TestCase):
    """One work repository, scenario after scenario (original l.22-109)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.remote = os.path.join(cls.tmp, "remote.git")
        cls.work = os.path.join(cls.tmp, "work")
        run(["git", "init", "-q", "--bare", cls.remote])
        run(["git", "init", "-q", "-b", "main", cls.work])
        g = cls.g
        g("config", "user.name", "Test"); g("config", "user.email", "test@example.invalid")
        g("config", "commit.gpgsign", "false")
        cls.write("pr_a.txt", "a\n"); cls.write("u_staged.txt", "s\n"); cls.write("u_unstaged.txt", "u\n")
        g("add", "-A"); g("commit", "-q", "-m", "chore: base")
        g("remote", "add", "origin", cls.remote); g("push", "-q", "origin", "main:refs/heads/main")
        g("switch", "-q", "-c", "feature/x")
        # Mixed worktree: two PR files plus unrelated staged, unstaged and untracked work.
        cls.write("pr_a.txt", "a2\n"); cls.write("pr_new.txt", "new\n")
        cls.write("u_staged.txt", "s2\n"); g("add", "u_staged.txt")
        cls.write("u_unstaged.txt", "u2\n")
        cls.write("u_untracked.txt", "x\n")
        status = g("status", "--porcelain=v1", "--untracked-files=all").out
        cls.status_before_unrelated = "\n".join(sorted(line for line in lines_of(status) if " u_" in line))
        cls.base_count = int(g("rev-list", "--count", "HEAD").out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    @classmethod
    def g(cls, *args):
        return run(["git", "-C", cls.work, *args])

    @classmethod
    def write(cls, name, text):
        with open(os.path.join(cls.work, name), "w") as f:
            f.write(text)

    def remote_head(self, ref="refs/heads/feature/x"):
        return "\n".join(line.split("\t")[0] for line in lines_of(self.g("ls-remote", self.push_url(), ref).out))

    def push_url(self):
        return self.g("remote", "get-url", "--push", "--all", "origin").out

    def test_001(self):
        """scoped commit succeeds (git commit --cleanup=verbatim -m "<message>" -- <pr-paths>)"""
        # codex-trailers-r01/F-01: run the commit command exactly as the skill documents it, under a cleanup
        # setting that strips lines starting with the comment character. The scripted trailer must survive in order.
        g = self.g
        g("config", "commit.cleanup", "strip"); g("config", "core.commentChar", "A")
        trailers = run([TRAILER, "--tool", "Claude Code", "--model", "Claude Opus 5.5"]).out
        type(self).trailers = trailers
        msg = "\n".join(["feat: add x", "", "Body line.", "", "Refs: #19", trailers])
        doc_cmd = next(line.lstrip(" ") for line in create_part() if re.match(r" *git commit ", line))
        run_cmd = doc_cmd.replace('"<message>"', '"$msg"', 1).replace("<pr-paths>", "pr_a.txt pr_new.txt", 1)
        g("add", "--", "pr_a.txt", "pr_new.txt")
        done = subprocess.run(["bash", "-c", run_cmd], cwd=self.work, env=dict(os.environ, msg=msg),
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        self.assertEqual(0, done.returncode, doc_cmd)

    def test_002(self):
        """the committed message ends with Refs followed by the scripted trailer"""
        raw = subprocess.run(["git", "-C", self.work, "cat-file", "commit", "HEAD"], stdout=subprocess.PIPE,
                             text=True).stdout
        self.assertEqual("Refs: #19\n%s\n" % self.trailers, "".join(raw.splitlines(keepends=True)[-3:]))

    def test_003(self):
        """the scoped commit has no Committed-By"""
        body = self.g("log", "-1", "--format=%B").out
        self.assertFalse([line for line in lines_of(body) if line.startswith("Committed-By:")])

    def test_004(self):
        """commit holds only the PR files (pr_a.txt pr_new.txt )"""
        self.g("config", "--unset", "commit.cleanup"); self.g("config", "--unset", "core.commentChar")
        files = spaced(self.g("show", "--name-only", "--format=", "HEAD").out)
        self.assertEqual("pr_a.txt pr_new.txt ", files)

    def test_005(self):
        """unrelated staged, unstaged and untracked state is unchanged"""
        status = self.g("status", "--porcelain=v1", "--untracked-files=all").out
        unrelated = sorted(line for line in lines_of(status) if re.search(r" u_|^. u_|^.. u_", line))
        self.assertEqual(self.status_before_unrelated, "\n".join(unrelated))

    def test_006(self):
        """unrelated staged entry is still staged"""
        self.assertEqual("u_staged.txt", self.g("diff", "--cached", "--name-only").out)

    def test_007(self):
        """unrelated unstaged edit stays unstaged"""
        with open(os.path.join(self.work, "u_unstaged.txt")) as f:
            self.assertEqual("u2", f.read().rstrip("\n"))
        self.assertEqual("u", self.g("show", ":u_unstaged.txt").out)

    def test_008(self):
        """push destination is the verified remote"""
        self.assertEqual(self.remote, self.push_url())

    def test_009(self):
        """normal push succeeds"""
        self.assertEqual(0, self.g("push", "-q", "origin", "HEAD:refs/heads/feature/x").rc)

    def test_010(self):
        """remote head equals the local commit"""
        type(self).remote_sha = self.remote_head()
        self.assertEqual(self.g("rev-parse", "HEAD").out, self.remote_sha)

    def test_011(self):
        """no PR change left, so no second commit"""
        self.assertEqual(0, self.g("diff", "--quiet", "HEAD", "--", "pr_a.txt", "pr_new.txt").rc)

    def test_012(self):
        """repeat push is a no-op"""
        self.assertEqual(0, self.g("push", "-q", "origin", "HEAD:refs/heads/feature/x").rc)

    def test_013(self):
        """commit count and remote head unchanged after rerun"""
        self.assertEqual(str(self.base_count + 1), self.g("rev-list", "--count", "HEAD").out)
        self.assertEqual(self.remote_sha, self.remote_head())

    def test_014(self):
        """a failing hook stops the commit"""
        self.write("pr_a.txt", "a3\n")
        hooks = os.path.join(self.work, ".git", "hooks")
        os.makedirs(hooks, exist_ok=True)
        with open(os.path.join(hooks, "pre-commit"), "w") as f:
            f.write('#!/bin/sh\necho "test failed" >&2\nexit 1\n')
        os.chmod(os.path.join(hooks, "pre-commit"), 0o755)
        type(self).head_before = self.g("rev-parse", "HEAD").out
        self.g("add", "--", "pr_a.txt")
        self.assertNotEqual(0, self.g("commit", "-q", "-m", "feat: more", "--", "pr_a.txt").rc)

    def test_015(self):
        """HEAD unchanged after the hook failure"""
        self.assertEqual(self.head_before, self.g("rev-parse", "HEAD").out)

    def test_016(self):
        """staged work survives the failed commit"""
        self.assertEqual("pr_a.txt u_staged.txt ", spaced(self.g("diff", "--cached", "--name-only").out))

    def test_017(self):
        """existing commit is published without a new commit"""
        hook = os.path.join(self.work, ".git", "hooks", "pre-commit")
        if os.path.lexists(hook):
            os.remove(hook)
        self.g("commit", "-q", "-m", "feat: more", "--", "pr_a.txt")
        local_sha, count = self.g("rev-parse", "HEAD").out, self.g("rev-list", "--count", "HEAD").out
        self.g("push", "-q", "origin", "HEAD:refs/heads/feature/x")
        self.assertEqual(local_sha, self.remote_head())
        self.assertEqual(count, self.g("rev-list", "--count", "HEAD").out)

    def test_018(self):
        """a non-fast-forward push is rejected"""
        other = os.path.join(self.tmp, "other")
        run(["git", "clone", "-q", self.remote, other])
        o = lambda *a: run(["git", "-C", other, *a])  # noqa: E731
        o("config", "user.name", "Other"); o("config", "user.email", "o@example.invalid")
        o("config", "commit.gpgsign", "false")
        o("switch", "-q", "feature/x")
        with open(os.path.join(other, "o.txt"), "w") as f:
            f.write("o\n")
        o("add", "o.txt"); o("commit", "-q", "-m", "chore: other")
        o("push", "-q", "origin", "HEAD:refs/heads/feature/x")
        type(self).other_sha = o("rev-parse", "HEAD").out
        self.write("pr_a.txt", "a4\n"); self.g("add", "--", "pr_a.txt")
        self.g("commit", "-q", "-m", "feat: diverge", "--", "pr_a.txt")
        self.assertNotEqual(0, self.g("push", "-q", "origin", "HEAD:refs/heads/feature/x").rc)

    def test_019(self):
        """remote head is not overwritten"""
        self.assertEqual(self.other_sha, self.remote_head())

    def test_020(self):
        """the existing base ref is published as it is"""
        g = self.g
        g("switch", "-q", "-c", "feature/base", "main"); self.write("base.txt", "b\n")
        g("add", "base.txt"); g("commit", "-q", "-m", "feat: base")
        base_sha, base_count = g("rev-parse", "feature/base").out, g("rev-list", "--count", "feature/base").out
        g("push", "-q", "origin", "feature/base:refs/heads/feature/base")
        self.assertEqual(base_sha, self.remote_head("refs/heads/feature/base"))
        self.assertEqual(base_count, g("rev-list", "--count", "feature/base").out)


class PushDestinationTests(unittest.TestCase):
    """neutralize-repo-skills 5.2: where git actually writes and reads.

    Three bare repositories stand in for github.com/acme/widgets (base), github.com/me/widgets (fork) and
    github.com/third/widgets. The resolver sees the https URLs; the git calls of the documented procedure map them to
    the bare repositories with -c url.<path>.insteadOf, the way a real host would answer them. GIT_ALLOW_PROTOCOL=file
    makes any unmapped https access fail instead of going out."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.srv = os.path.join(cls.tmp, "srv")
        cls.fakessh = os.path.join(cls.tmp, "fake-ssh")
        cls.sshmark = os.path.join(cls.tmp, "ssh-invoked")
        cls.actlog = os.path.join(cls.tmp, "actions")
        cls.pd = os.path.join(cls.tmp, "pd")
        with open(cls.fakessh, "w") as f:
            f.write('#!/bin/sh\necho ssh >> "%s"\nexit 99\n' % cls.sshmark)
        os.chmod(cls.fakessh, 0o755)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def setup_pd(self):
        for p in (self.srv, self.pd):
            shutil.rmtree(p, ignore_errors=True)
        if os.path.lexists(self.sshmark):
            os.remove(self.sshmark)
        for o in ("acme", "me", "third"):
            run(["git", "init", "-q", "--bare", os.path.join(self.srv, "github.com", o, "widgets.git")])
        run(["git", "init", "-q", "-b", "main", self.pd])
        self.git("config", "user.name", "T"); self.git("config", "user.email", "t@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        with open(os.path.join(self.pd, "f.txt"), "w") as f:
            f.write("base\n")
        self.git("add", "f.txt"); self.git("commit", "-q", "-m", "base")
        for o in ("acme", "me"):
            self.G("push", "-q", "https://github.com/%s/widgets.git" % o, "main:refs/heads/main")
        self.git("switch", "-q", "-c", "feature/x")
        with open(os.path.join(self.pd, "w.txt"), "w") as f:
            f.write("work\n")

    def git(self, *args):
        return run(["git", "-C", self.pd, *args])

    def G(self, *args):
        return run(["git", "-c", "url.%s/github.com/.insteadOf=https://github.com/" % self.srv, "-C", self.pd, *args],
                   env=dict(os.environ, GIT_ALLOW_PROTOCOL="file"))

    def refs_of(self, owner):
        return run(["git", "-C", os.path.join(self.srv, "github.com", owner, "widgets.git"), "for-each-ref",
                    "--format=%(refname)", "refs/heads/feature/"]).out

    def act(self, name):
        with open(self.actlog, "a") as f:
            f.write(name + "\n")

    def actions(self):
        """tr '\\n' ' ' < actions"""
        try:
            with open(self.actlog) as f:
                return f.read().replace("\n", " ")
        except OSError:
            return ""

    def check_dest(self, remote, *allowed):
        """Step 2a for one remote, from resolver output only; a stop message, or None when it passes."""
        env = dict(os.environ, PATH=os.path.dirname(self.fakessh) + ":" + os.environ.get("PATH", ""))
        out = run(["bash", RESOLVER], cwd=self.pd, env=env).out
        pushes = [line for line in lines_of(out) if line.startswith("push=%s " % remote)]
        reads = [line for line in lines_of(out) if line.startswith("pushread=%s " % remote)]
        if len([line for line in pushes if line]) != 1:
            return "stop: %d push destinations" % len([line for line in pushes if line])

        def fields(line):  # read -r _ key conf
            parts = line.split(None, 2)
            return (parts + ["", "", ""])[1:3]
        key, conf = fields(pushes[0])
        rkey, rconf = fields(reads[0]) if reads else ("", "")
        if conf != "confirmed":
            return "stop: push destination %s" % conf
        if key not in allowed:
            return "stop: push destination %s is not a confirmed head" % key
        if not (rconf == "confirmed" and rkey == key):
            return "stop: read side %s %s" % (rkey, rconf)
        return None

    def publish(self, remote, *allowed, pred_remote=None):
        """The documented create procedure: the stage it stopped at, or "published <sha>". Never commits, pushes or
        reads before the check passes."""
        open(self.actlog, "w").close()
        r = self.check_dest(remote, *allowed)
        if r:
            return r
        if pred_remote:
            r = self.check_dest(pred_remote, BASEK)
            if r:
                return r + " (predecessor base)"
        self.act("tool.check"); self.act("pr.find")  # Steps 3-4: the first remote calls, only after Step 2a passed
        url = self.G("remote", "get-url", "--push", "--all", remote).out

        def remote_head():
            return "\n".join(line.split("\t")[0] for line in lines_of(self.G("ls-remote", url, "refs/heads/feature/x").out))
        self.act("remote-read")
        if remote_head() == self.G("rev-parse", "HEAD").out:
            return "already published"
        self.act("stage"); self.G("add", "--", "w.txt"); self.act("commit"); self.G("commit", "-q", "-m", "feat: work", "--", "w.txt")
        self.act("push")
        if self.G("push", "-q", remote, "HEAD:refs/heads/feature/x").rc:
            return "push rejected"
        head = self.G("rev-parse", "HEAD").out
        return "published " + head if remote_head() == head else "readback mismatch"

    def fork_origin(self):
        self.setup_pd()
        self.git("remote", "add", "origin", "https://github.com/acme/widgets.git")
        self.git("remote", "set-url", "--push", "origin", "https://github.com/me/widgets.git")

    def test_021(self):
        """(a) push lands in the fork only and is read back there (published <sha>)"""
        # (a) fetch from the base, push to the confirmed fork.
        self.fork_origin()
        r = self.publish("origin", BASEK, FORKK)
        self.assertTrue(r.startswith("published"), r)
        self.assertNotEqual("", self.refs_of("me"))
        self.assertEqual("", self.refs_of("acme"))

    def test_022(self):
        """(b) a same-named ref in the base is not taken as published (published <sha>)"""
        # (b) only the base holds a branch of the same name and commit.
        self.fork_origin()
        self.G("push", "-q", "https://github.com/acme/widgets.git", "HEAD:refs/heads/feature/x")
        r = self.publish("origin", BASEK, FORKK)
        self.assertTrue(r.startswith("published"), r)
        self.assertNotEqual("", self.refs_of("me"))

    def test_023(self):
        """(c) pushing by remote name reaches the fork and nowhere else (published <sha>)"""
        # (c) explicit pushurl to the fork, and a pushInsteadOf that would send that URL, given directly, elsewhere.
        self.fork_origin()
        self.git("config", "url.https://github.com/third/.pushInsteadOf", "https://github.com/me/")
        r = self.publish("origin", BASEK, FORKK)
        self.assertTrue(r.startswith("published"), r)
        self.assertNotEqual("", self.refs_of("me"))
        self.assertEqual("", self.refs_of("third"))
        self.assertEqual("", self.refs_of("acme"))

    def test_024(self):
        """(d) the rewritten push destination is reported and the procedure stops with no new ref (stop: push destination github.com/third/widgets is not a confirmed head)"""  # noqa: E501
        # (d) one url, no pushurl, and a pushInsteadOf sending pushes to an unconfirmed repository.
        self.setup_pd()
        self.git("remote", "add", "origin", "https://github.com/acme/widgets.git")
        self.git("config", "url.https://github.com/third/.pushInsteadOf", "https://github.com/acme/")
        head0 = self.G("rev-parse", "HEAD").out
        out = "\n".join(line for line in lines_of(run(["bash", RESOLVER], cwd=self.pd).out) if line.startswith("push="))
        r = self.publish("origin", BASEK)
        self.assertEqual("push=origin github.com/third/widgets confirmed", out)
        self.assertTrue(r.startswith("stop:"), r)
        self.assertEqual("", self.refs_of("acme") + self.refs_of("me") + self.refs_of("third"))
        self.assertEqual(head0, self.G("rev-parse", "HEAD").out)

    def test_025(self):
        """(e) a read side rewritten elsewhere stops with no new commit or ref (stop: read side github.com/third/widgets confirmed)"""  # noqa: E501
        # (e) the read side of the push destination is rewritten to another repository.
        self.setup_pd()
        self.git("remote", "add", "origin", "https://github.com/me/widgets.git")
        self.git("config", "url.https://github.com/third/.insteadOf", "https://github.com/me/")
        self.git("config", "url.https://github.com/me/.pushInsteadOf", "https://github.com/me/")
        head0 = self.G("rev-parse", "HEAD").out
        r = self.publish("origin", BASEK, FORKK)
        self.assertEqual("stop: read side github.com/third/widgets confirmed", r)
        self.assertEqual("", self.refs_of("me") + self.refs_of("third"))
        self.assertEqual(head0, self.G("rev-parse", "HEAD").out)

    def test_026(self):
        """(f) an unconfirmed SSH read side stops before any remote read, commit or push (stop: read side github.com/me/widgets unconfirmed)"""  # noqa: E501
        # (f) HTTPS push destination, read side rewritten to SSH with a replaced SSH command.
        self.setup_pd()
        self.git("remote", "add", "origin", "https://github.com/me/widgets.git")
        self.git("config", "url.git@github.com:.insteadOf", "https://github.com/")
        self.git("config", "url.https://github.com/.pushInsteadOf", "https://github.com/")
        self.git("config", "core.sshCommand", self.fakessh)
        head0 = self.G("rev-parse", "HEAD").out
        r = self.publish("origin", BASEK, FORKK)
        self.assertEqual("stop: read side github.com/me/widgets unconfirmed", r)
        self.assertFalse(os.path.lexists(self.sshmark))
        self.assertEqual("", self.refs_of("me"))
        self.assertEqual(head0, self.G("rev-parse", "HEAD").out)

    def test_027(self):
        """(f) no tool check, remote read, stage, commit or push ran"""
        self.assertEqual("", self.actions())

    def test_028(self):
        """(g) an unconfirmed predecessor base stops with no remote read, stage, commit or push (stop: push destination unconfirmed (predecessor base))"""  # noqa: E501
        # (g) GP-130: a predecessor base whose read side cannot be confirmed stops before anything else.
        self.setup_pd()
        self.git("remote", "add", "origin", "https://github.com/acme/widgets.git")
        self.git("remote", "add", "base", "git@github.com:acme/widgets.git")
        self.git("config", "core.sshCommand", self.fakessh)
        self.git("remote", "set-url", "origin", "https://github.com/acme/widgets.git")
        head0 = self.G("rev-parse", "HEAD").out
        r = self.publish("origin", BASEK, pred_remote="base")
        self.assertTrue(r.endswith("(predecessor base)"), r)
        self.assertEqual("", self.actions())
        self.assertFalse(os.path.lexists(self.sshmark))
        self.assertEqual("", self.refs_of("acme"))
        self.assertEqual(head0, self.G("rev-parse", "HEAD").out)

    def test_029(self):
        """on success the remote calls start only after the check"""
        # (a) again, to record the order of actions on success.
        self.fork_origin()
        self.publish("origin", BASEK, FORKK)
        self.assertEqual("tool.check pr.find remote-read stage commit push ", self.actions())

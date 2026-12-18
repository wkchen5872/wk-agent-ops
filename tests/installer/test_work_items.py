"""Work Item delivery, ignore rule and activation chain: installer behaviour tests.

Cases run in the original order in one class. The installer also appends the agent-handoff ignore block, so the Work
Item checks compare .gitignore with only that block removed (wi_view); they still catch any change to the user's own
lines. Log checks keep the Bash patterns: `grep -q` is a basic regular expression (a `.` matches any character) and is
run with re.search; `grep -qE` likewise.
"""
import hashlib
import os
import re
import subprocess
import unittest

from installcases import TEMPLATE, Sandbox, install, log_of, sha_of

CONVENTION = os.path.join(TEMPLATE, "work-items/AGENTS.md")
RULE = "/work-items/WI-*/"
CHAIN_OK = "Work Item activation chain"
S = {}
CASES = []


def case(desc):
    def add(fn):
        CASES.append((desc, fn))
        return fn
    return add


def p(*parts):
    return os.path.join(*parts)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def read(path):
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            return f.read()
    except OSError:
        return None


def new_target():
    t = S["box"].new_target(user=True)
    S["targets"].append(t)
    return t


def run_install(t, env=None):
    return install(t, env=env)[0]


def logged(t, pattern):
    """log_of t | grep -q[E] pattern"""
    return any(re.search(pattern, line) for line in log_of(t).split("\n"))


def count_rule(path):
    """grep -cxF RULE path"""
    data = read(path)
    return None if data is None else data.split("\n").count(RULE)


def wi_view(path):
    """The file without the agent-handoff ignore lines and without trailing empty lines."""
    data = read(path)
    if data is None:
        return []
    lines = data.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    lines = [line for line in lines if line not in ("# Local agent handoff records and role templates", "/.agent-handoff/")]
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def wi_sum(path):
    return hashlib.sha1("".join(line + "\n" for line in wi_view(path)).encode("utf-8", "surrogateescape")).hexdigest()


def git(t, *args, env=None):
    return subprocess.run(["git", "-C", t, *args], env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


def staged_matches(t, pattern):
    """git add -A; git diff --cached --name-only | grep -q pattern"""
    git(t, "add", "-A")
    return any(re.search(pattern, line) for line in git(t, "diff", "--cached", "--name-only").stdout.decode().split("\n"))


def record_files(t):
    """find work-items -mindepth 2 -type f | wc -l"""
    top = p(t, "work-items")
    return sum(1 for d, _, files in os.walk(top) if d != top for n in files if os.path.isfile(p(d, n)) and not os.path.islink(p(d, n)))


# ── 2.1 Managed delivery of the convention file ──────────────────────────────
@case("first install creates work-items/AGENTS.md byte-identical")
def _(t):
    T = S["t"] = new_target()
    write(p(T, "AGENTS.md"), "# project own AGENTS\n")
    write(p(T, "CLAUDE.md"), "see @AGENTS.md\n")
    write(p(T, "work-items/WI-20260101-keep/README.md"), "record\n")
    S["before"] = (sha_of(p(T, "AGENTS.md")), sha_of(p(T, "CLAUDE.md")), sha_of(p(T, "work-items/WI-20260101-keep/README.md")),
                   record_files(T))
    run_install(T)
    t.assertEqual(read(CONVENTION), read(p(T, "work-items/AGENTS.md")))


@case("re-install overwrites a locally edited managed file")
def _(t):
    write(p(S["t"], "work-items/AGENTS.md"), "local edit\n")
    run_install(S["t"])
    t.assertEqual(read(CONVENTION), read(p(S["t"], "work-items/AGENTS.md")))


case("managed docs still delivered")(lambda t: t.assertTrue(os.path.isfile(p(S["t"], "docs/agent-protocol.md"))))
case("seed docs still delivered")(lambda t: t.assertTrue(os.path.isfile(p(S["t"], "docs/architecture.md"))))
case("existing AGENTS.md untouched")(lambda t: t.assertEqual(S["before"][0], sha_of(p(S["t"], "AGENTS.md"))))
case("existing CLAUDE.md untouched")(lambda t: t.assertEqual(S["before"][1], sha_of(p(S["t"], "CLAUDE.md"))))
case("existing record content untouched")(
    lambda t: t.assertEqual(S["before"][2], sha_of(p(S["t"], "work-items/WI-20260101-keep/README.md"))))
case("no file added or removed inside WI-*/")(lambda t: t.assertEqual(S["before"][3], record_files(S["t"])))


# ── 2.2 Ignore rule merge keyed on the versioned project rule ────────────────
@case("rule appended once to an existing .gitignore")
def _(t):
    T = S["t"] = new_target()
    write(p(T, ".gitignore"), "build/\nnode_modules/\n")
    run_install(T)
    t.assertEqual(1, count_rule(p(T, ".gitignore")))


@case("pre-existing lines preserved in order")
def _(t):
    lines = read(p(S["t"], ".gitignore")).split("\n")
    t.assertEqual(["build/", "node_modules/"], lines[:2])


@case("exactly one rule line after two runs")
def _(t):
    run_install(S["t"])
    t.assertEqual(1, count_rule(p(S["t"], ".gitignore")))


@case("existing versioned equivalent rule is not duplicated")
def _(t):
    T2 = new_target()
    write(p(T2, ".gitignore"), "work-items/WI-*/\n")
    before = len(wi_view(p(T2, ".gitignore")))
    run_install(T2)
    run_install(T2)
    t.assertEqual(0, count_rule(p(T2, ".gitignore")))
    t.assertEqual(before, len(wi_view(p(T2, ".gitignore"))))


@case("missing .gitignore is created with the rule")
def _(t):
    T3 = new_target()
    if os.path.lexists(p(T3, ".gitignore")):
        os.remove(p(T3, ".gitignore"))
    run_install(T3)
    t.assertTrue(os.path.isfile(p(T3, ".gitignore")))
    t.assertEqual(1, count_rule(p(T3, ".gitignore")))


# ── 2.3 Effect verified in both directions; conflicts reported ───────────────
@case("untracked record resolves as ignored")
def _(t):
    # positive: untracked record ignored, convention trackable, nothing staged
    T = S["t"] = new_target()
    run_install(T)
    write(p(T, "work-items/WI-20260101-p/README.md"), "r\n")
    t.assertEqual(0, git(T, "check-ignore", "-q", "work-items/WI-20260101-p/README.md").returncode)


case("convention file stays trackable")(
    lambda t: t.assertNotEqual(0, git(S["t"], "check-ignore", "-q", "work-items/AGENTS.md").returncode))
case("git add -A stages no record")(lambda t: t.assertFalse(staged_matches(S["t"], "WI-20260101-p")))


@case("parent-level rule reported")
def _(t):
    # parent-level rule hides the convention
    T = S["t"] = new_target()
    write(p(T, ".gitignore"), "/work-items/\n")
    run_install(T)
    t.assertTrue(logged(T, "convention cannot be tracked"))


case("parent-level case does not claim protection")(lambda t: t.assertTrue(logged(S["t"], "protection is NOT in effect")))


@case("negation reported with path and responsible rule")
def _(t):
    # later negation defeats the literal rule
    T = S["t"] = new_target()
    write(p(T, ".gitignore"), "/work-items/WI-*/\n!/work-items/WI-*/\n")
    run_install(T)
    t.assertTrue(logged(T, "record path is not ignored"))
    t.assertTrue(logged(T, "protection is NOT in effect"))
    t.assertTrue(logged(T, r"matched by: \.gitignore:[0-9]+:!"))


case("negation case appends no duplicate rule")(lambda t: t.assertEqual(1, count_rule(p(S["t"], ".gitignore"))))


def index_sum(t):
    """git ls-files -s | shasum"""
    return hashlib.sha1(git(t, "ls-files", "-s").stdout).hexdigest()


@case("tracked record reported")
def _(t):
    T = S["t"] = new_target()
    write(p(T, "work-items/WI-20260101-tracked/README.md"), "r\n")
    git(T, "add", "-A")
    git(T, "commit", "-qm", "init", "--no-verify")
    S["idx"] = index_sum(T)
    run_install(T)
    t.assertTrue(logged(T, "already tracked in Git"))


case("installer leaves the Git index unmodified")(lambda t: t.assertEqual(S["idx"], index_sum(S["t"])))


# ── 2.4 Exclusion that is not versioned is not a substitute ──────────────────
@case("info/exclude effect still gets the versioned rule")
def _(t):
    # (a) effect supplied only by the repository-local exclude file
    T = S["t"] = new_target()
    write(p(T, ".gitignore"), "build/\n")
    write(p(T, ".git/info/exclude"), "/work-items/WI-*/\n")
    S["exc"] = sha_of(p(T, ".git/info/exclude"))
    run_install(T)
    t.assertEqual(1, count_rule(p(T, ".gitignore")))


case("repository-local exclude file not edited")(lambda t: t.assertEqual(S["exc"], sha_of(p(S["t"], ".git/info/exclude"))))


@case("personal excludesFile effect still gets the versioned rule")
def _(t):
    # (b) effect supplied only by a personal global excludes file (isolated config)
    T = S["t"] = new_target()
    write(p(T, ".gitignore"), "build/\n")
    g = S["g"] = S["box"].mkdtemp("g.")
    write(p(g, "personal-ignore"), "/work-items/WI-*/\n")
    write(p(g, "gitconfig"), "[core]\n\texcludesFile = %s/personal-ignore\n" % g)
    S["cfg"] = (sha_of(p(g, "gitconfig")), sha_of(p(g, "personal-ignore")))
    run_install(T, env=dict(os.environ, GIT_CONFIG_GLOBAL=p(g, "gitconfig")))
    t.assertEqual(1, count_rule(p(T, ".gitignore")))


case("personal Git configuration not changed")(
    lambda t: t.assertEqual(S["cfg"], (sha_of(p(S["g"], "gitconfig")), sha_of(p(S["g"], "personal-ignore")))))


@case("versioned rule alone supplies the effect")
def _(t):
    # (c) same project files, no local or personal exclusion
    T = S["t"] = new_target()
    run_install(T)
    out = git(T, "check-ignore", "-v", "--no-index", "--", "work-items/WI-20260101-x/README.md").stdout.decode()
    t.assertEqual(".gitignore", out.split("\n")[0].split(":")[0] if out else "")


@case("versioned rule alone keeps records out of staging")
def _(t):
    write(p(S["t"], "work-items/WI-20260101-x/README.md"), "r\n")
    t.assertFalse(staged_matches(S["t"], "WI-20260101-x"))


# ── 3.1 Provider-native activation entry ─────────────────────────────────────
@case("rules entry reaches .claude/rules and the .agents/rules mirror")
def _(t):
    T = new_target()
    run_install(T)
    src = read(p(TEMPLATE, ".claude/rules/work-items.md"))
    t.assertEqual(src, read(p(T, ".claude/rules/work-items.md")))
    t.assertEqual("---\ntrigger: always_on\n---\n\n" + src, read(p(T, ".agents/rules/work-items.md")))


# ── 3.2 Managed protocol points at the convention ────────────────────────────
@case("every protocol reference ships into the target")
def _(t):
    # every repo-relative reference the protocol makes must ship into a target
    T = new_target()
    run_install(T)
    refs = sorted({m.group(0) for line in (read(p(TEMPLATE, "docs/agent-protocol.md")) or "").split("\n")
                   for m in re.finditer(r"(docs|work-items)/[A-Za-z0-9_.-]+\.md", line)})
    t.assertEqual([], [ref for ref in refs if not os.path.exists(p(T, ref))])


# ── 3.3 Install leaves a target CLAUDE.md untouched ──────────────────────────
@case("install leaves a target CLAUDE.md byte-identical")
def _(t):
    T = new_target()
    write(p(T, "CLAUDE.md"), "see @AGENTS.md\n")
    before = sha_of(p(T, "CLAUDE.md"))
    run_install(T)
    t.assertEqual(before, sha_of(p(T, "CLAUDE.md")))


# ── 3.4 Activation chain checked from the loaded root instruction ────────────
@case("complete chain is confirmed")
def _(t):
    # (a) seeded AGENTS.md points at the protocol -> chain confirmed
    T = new_target()
    run_install(T)
    t.assertTrue(logged(T, CHAIN_OK))


@case("broken first link reported")
def _(t):
    # (b) custom AGENTS.md without the pointer -> reported, not repaired
    T = S["t"] = new_target()
    write(p(T, "AGENTS.md"), "# my project\n\nno pointer here\n")
    S["ab"] = sha_of(p(T, "AGENTS.md"))
    run_install(T)
    t.assertTrue(logged(T, "activation is NOT active"))


case("report names the examined file")(lambda t: t.assertTrue(logged(S["t"], "AGENTS.md")))
case("report states the pointer section to add")(lambda t: t.assertTrue(logged(S["t"], "Agent Operating Protocol")))
case("project AGENTS.md left byte-identical")(lambda t: t.assertEqual(S["ab"], sha_of(p(S["t"], "AGENTS.md"))))
case("broken chain is not reported as confirmed")(lambda t: t.assertFalse(logged(S["t"], CHAIN_OK)))
case("provider rules installed yet chain still reported broken")(lambda t: t.assertTrue(
    os.path.isfile(p(S["t"], ".claude/rules/work-items.md")) and os.path.isfile(p(S["t"], ".agents/rules/work-items.md"))))


@case("override file is the one examined")
def _(t):
    # (c) a non-empty override file wins over a correct AGENTS.md
    T = S["t"] = new_target()
    write(p(T, "AGENTS.md"), "# ok\n\nread `docs/agent-protocol.md` first\n")
    write(p(T, "AGENTS.override.md"), "# override\n\nno pointer here\n")
    S["ob"] = (sha_of(p(T, "AGENTS.override.md")), sha_of(p(T, "AGENTS.md")))
    run_install(T)
    t.assertTrue(logged(T, "AGENTS.override.md"))


case("override case reported broken")(lambda t: t.assertTrue(logged(S["t"], "activation is NOT active")))
case("no project-owned instruction file modified")(
    lambda t: t.assertEqual(S["ob"], (sha_of(p(S["t"], "AGENTS.override.md")), sha_of(p(S["t"], "AGENTS.md")))))


@case("undeterminable root instruction reported unverified")
def _(t):
    # (d) loaded file cannot be determined -> reported unverified
    T = new_target()
    write(p(T, "AGENTS.md"), "")
    run_install(T)
    t.assertTrue(logged(T, "UNVERIFIED"))


# ── 2.6 Per-record exceptions and equivalent rule spellings ──────────────────
@case("per-record exception reported with the concrete path")
def _(t):
    # (a) an exception for one specific existing WI must be detected and named
    T = S["t"] = new_target()
    write(p(T, ".gitignore"), "/work-items/WI-*/\n!/work-items/WI-20260101-exempt/\n")
    write(p(T, "work-items/WI-20260101-exempt/README.md"), "r\n")
    S["gi"] = wi_sum(p(T, ".gitignore"))
    run_install(T)
    t.assertTrue(logged(T, "WI-20260101-exempt"))


case("per-record exception does not claim protection")(lambda t: t.assertTrue(logged(S["t"], "protection is NOT in effect")))
case("report names the rule source and line")(lambda t: t.assertTrue(logged(S["t"], r"matched by: \.gitignore:[0-9]+")))
case("user exception is not rewritten")(lambda t: t.assertEqual(S["gi"], wi_sum(p(S["t"], ".gitignore"))))
case("staging of the exempt record is a reported gap, not a silent pass")(
    lambda t: t.assertTrue(staged_matches(S["t"], "WI-20260101-exempt")))


@case("per-file exception reported (top-level file)")
def _(t):
    # (c) an exception for individual files inside an existing record, including a nested one, must be detected per
    # file rather than via one representative
    T = S["t"] = new_target()
    write(p(T, ".gitignore"), "".join(line + "\n" for line in [
        "/work-items/WI-*/", "!/work-items/WI-20260101-files/", "/work-items/WI-20260101-files/*",
        "!/work-items/WI-20260101-files/context.md", "!/work-items/WI-20260101-files/agents/",
        "/work-items/WI-20260101-files/agents/*", "!/work-items/WI-20260101-files/agents/note.md"]))
    write(p(T, "work-items/WI-20260101-files/README.md"), "r\n")
    write(p(T, "work-items/WI-20260101-files/context.md"), "c\n")
    write(p(T, "work-items/WI-20260101-files/agents/note.md"), "n\n")
    S["gi"] = wi_sum(p(T, ".gitignore"))
    run_install(T)
    t.assertTrue(logged(T, "context.md"))


case("per-file exception reported (nested file)")(lambda t: t.assertTrue(logged(S["t"], "agents/note.md")))
case("per-file exception does not claim protection")(lambda t: t.assertTrue(logged(S["t"], "protection is NOT in effect")))
case("report names the file-specific rule that wins")(lambda t: t.assertTrue(
    logged(S["t"], r"matched by: \.gitignore:[0-9]+:!/work-items/WI-20260101-files/context\.md")))
case("per-file exception is not rewritten")(lambda t: t.assertEqual(S["gi"], wi_sum(p(S["t"], ".gitignore"))))


@case("subtree-equivalent versioned rule is not duplicated")
def _(t):
    # (b) a subtree-equivalent versioned rule must not trigger a second rule
    T = S["t"] = new_target()
    write(p(T, ".gitignore"), "/work-items/WI-*/**\n")
    before = len(wi_view(p(T, ".gitignore")))
    run_install(T)
    run_install(T)
    t.assertEqual(0, count_rule(p(T, ".gitignore")))
    t.assertEqual(before, len(wi_view(p(T, ".gitignore"))))


case("subtree-equivalent rule counts as protection in effect")(
    lambda t: t.assertFalse(logged(S["t"], "protection is NOT in effect")))


# ── harness hygiene ──────────────────────────────────────────────────────────
@case("targets are created under the single cleanup root")
def _(t):
    new_target()
    root = S["box"].root + os.sep
    t.assertEqual([], [target for target in S["targets"] if not target.startswith(root)])


class WorkItemsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        S.clear()
        S["box"] = Sandbox()
        S["targets"] = []

    @classmethod
    def tearDownClass(cls):
        S["box"].close()


for _n, (_desc, _fn) in enumerate(CASES, 1):
    def _method(self, fn=_fn):
        fn(self)
    _method.__doc__ = _desc
    _method.__name__ = "test_%03d" % _n
    setattr(WorkItemsTests, _method.__name__, _method)

"""The installer removes retired entries whatever their content, and keeps and reports symlinked ones.

Cases run in the original order in one class. `removed` (the path is gone and its removal names the replacement) gives
two cases per path, built from tables. Copies from Git history are read from this repository (read only); without
that history those cases are skipped, as before.
"""
import os
import shutil
import subprocess
import unittest

from installcases import ROOT, Sandbox, install, log_of, sha_of

S = {}
CASES = []


def case(desc):
    def add(fn):
        CASES.append((desc, fn))
        return fn
    return add


def p(*parts):
    return os.path.join(*parts)


def gone(path):
    """[[ ! -e && ! -L ]]"""
    return not os.path.lexists(path)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def cat(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().rstrip("\n")
    except OSError:
        return None


def local_copy(path):
    """A file no installer version ever shipped, with its executable bit flipped."""
    write(path, "local edit\n")
    os.chmod(path, os.stat(path).st_mode | 0o111)


def bank(path):
    """A copy of a retired acceptance bank; its content does not matter to the installer."""
    write(path, "### OC-1 local case\n")


def new_target():
    return S["box"].new_target()


def run_install(t):
    return install(t)[0]


def lines_with(t, fixed):
    return [line for line in log_of(t).split("\n") if fixed in line]


def removed(label, rel, replacement, target_key, skip=None):
    """Two cases: <label>: <rel> is removed; <label>: removal of <rel> names <replacement>."""
    @case("%s: %s is removed" % (label, rel))
    def _(t):
        if skip:
            skip(t)
        t.assertTrue(gone(p(S[target_key], rel)))

    @case("%s: removal of %s names %s" % (label, rel, replacement))
    def _(t):
        if skip:
            skip(t)
        t.assertTrue([line for line in lines_with(S[target_key], "removed retired %s (" % rel) if replacement in line])


SKILL_DIRS = ["%s/%s" % (r, s) for r in (".claude/skills", ".agents/skills") for s in ("github-issue", "github-pr", "change-review")]
AGENTS = [".claude/agents/github-issue-agent.md", ".claude/agents/github-pr-agent.md",
          ".codex/agents/github-issue-agent.toml", ".codex/agents/github-pr-agent.toml"]


def replacement(path):
    if path.endswith("/change-review"):
        return "change-design-review and change-impl-review"
    return "repo-issue" if "github-issue" in path else "repo-pr"


# ── SRC-0 a fresh install has no retired entry and reports no removal ─────────
SRC0 = ([".claude/skills/" + s for s in ("github-issue", "github-pr", "change-review")]
        + [".agents/skills/" + s for s in ("github-issue", "github-pr", "change-review")]
        + [".claude/agents/github-%s-agent.md" % s for s in ("issue", "pr")]
        + [".codex/agents/github-%s-agent.toml" % s for s in ("issue", "pr")]
        + [".%s/rules/%s-handoff.md" % (a, b) for a in ("claude", "agents") for b in ("github", "repo")]
        + ["docs/%s-handoff.md" % b for b in ("github", "repo")] + ["docs/diagrams/%s-handoff.svg" % b for b in ("github", "repo")]
        + ["docs/repo-handoff", "scripts/github/check-identity.sh"]
        + [".%s/skills/%s/references/acceptance-cases.md" % (a, s) for a in ("claude", "agents")
           for s in ("openspec-commit", "git-commit-writer")]
        + [".%s/skills/git-commit-writer/scripts/commit-scoped" % a for a in ("claude", "agents")]
        + [".%s/skills/agent-handoff/scripts" % a for a in ("claude", "agents")])


@case("no retired entry exists")
def _(t):
    T = S["t0"] = new_target()
    run_install(T)
    t.assertEqual([], [path for path in SRC0 if not gone(p(T, path))])


case("no removal is reported")(lambda t: t.assertNotIn("removed retired", log_of(S["t0"])))


# ── SRC-1 modified retired skills and agents are removed ──────────────────────
@case("install succeeds over modified retired entries")
def _(t):
    T = S["t1"] = new_target()
    for d in SKILL_DIRS:
        local_copy(p(T, d, "SKILL.md"))
        write(p(T, d, "extra/note.md"), "never shipped\n")
    for a in AGENTS:
        local_copy(p(T, a))
    t.assertEqual(0, run_install(T))


for _p in SKILL_DIRS + AGENTS:
    removed("modified", _p, replacement(_p), "t1")
for _s in ["repo-issue", "repo-pr", "change-design-review", "change-impl-review"]:
    case("%s is installed beside the removal" % _s)(lambda t, s=_s: t.assertTrue(
        os.path.isfile(p(S["t1"], ".claude/skills", s, "SKILL.md")) and os.path.isfile(p(S["t1"], ".agents/skills", s, "SKILL.md"))))


@case("a second run reports no removal")
def _(t):
    run_install(S["t1"])
    t.assertNotIn("removed retired", log_of(S["t1"]))


# ── SRC-1 unmodified retired skills from Git history are removed ──────────────
# The last revisions that shipped each retired skill: before the rename (33d7c80) and the split (6c45adc).
def unmodified_setup():
    T = S["tu"] = new_target()
    have = True
    for rev, s in [("33d7c80^", "github-issue"), ("33d7c80^", "github-pr"), ("6c45adc^", "change-review")]:
        for r in [".claude/skills", ".agents/skills"]:
            os.makedirs(p(T, r, s))
            archive = subprocess.run(["git", "-C", ROOT, "archive", rev, "template/common/skills/" + s],
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            if subprocess.run(["tar", "-x", "-C", p(T, r, s), "--strip-components=4"], input=archive.stdout,
                              stderr=subprocess.DEVNULL).returncode:
                have = False
    S["have_history"] = have
    if have:
        run_install(T)


def skip_without_history(t):
    if "have_history" not in S:
        unmodified_setup()
    if not S["have_history"]:
        t.skipTest("unmodified copies: Git history unavailable")


for _p in SKILL_DIRS:
    removed("unmodified", _p, replacement(_p), "tu", skip=skip_without_history)


# ── SRC-1 a retired skill linked from the other provider is kept ──────────────
@case("the linked skill and its target are kept")
def _(t):
    T = S["tl"] = new_target()
    local_copy(p(T, ".claude/skills/github-pr/SKILL.md"))
    os.makedirs(p(T, ".agents/skills"))
    os.symlink("../../.claude/skills/github-pr", p(T, ".agents/skills/github-pr"))
    local_copy(p(T, ".claude/skills/github-issue/SKILL.md"))
    run_install(T)
    t.assertTrue(os.path.islink(p(T, ".agents/skills/github-pr")) and os.path.isfile(p(T, ".agents/skills/github-pr/SKILL.md")))


case("the link is reported with its replacement")(lambda t: t.assertTrue([line for line in lines_with(
    S["tl"], "left .agents/skills/github-pr in place: .agents/skills/github-pr is a symlink") if "repo-pr" in line]))
case("the link's target is reported with its replacement")(lambda t: t.assertTrue([line for line in lines_with(
    S["tl"], "left .claude/skills/github-pr in place: it is needed by symlink .agents/skills/github-pr") if "repo-pr" in line]))
removed("beside a kept link", ".claude/skills/github-issue", "repo-issue", "tl")


# ── SRC-1 a retired skill under a symlinked skills root is kept ───────────────
@case("the skill behind the linked root is kept")
def _(t):
    T = S["tr"] = new_target()
    outside = S["tr_out"] = T + "/../skills-root"
    local_copy(p(outside, "github-pr/SKILL.md"))
    os.makedirs(p(T, ".agents"))
    os.symlink(outside, p(T, ".agents/skills"))
    run_install(T)
    t.assertTrue(os.path.islink(p(T, ".agents/skills")) and os.path.isfile(p(outside, "github-pr/SKILL.md")))


case("the linked skills root is reported")(lambda t: t.assertIn(
    "left .agents/skills/github-pr in place: .agents/skills is a symlink", log_of(S["tr"])))

GUIDANCE = [".claude/rules/github-handoff.md", ".agents/rules/github-handoff.md", ".claude/rules/repo-handoff.md",
            ".agents/rules/repo-handoff.md", "docs/github-handoff.md", "docs/diagrams/github-handoff.svg", "docs/repo-handoff.md",
            "docs/diagrams/repo-handoff.svg", "docs/repo-handoff/README.md", "docs/repo-handoff/diagrams/repo-handoff.svg"]


# ── SRC-2 modified handoff guidance is removed ────────────────────────────────
def guidance_setup():
    T = S["tg"] = new_target()
    for path in GUIDANCE:
        local_copy(p(T, path))
    write(p(T, "docs/repo-handoff/team.md"), "team note\n")
    run_install(T)


for _i, _p in enumerate(GUIDANCE):
    @case("modified guidance: %s is removed" % _p)
    def _(t, path=_p, first=_i == 0):
        if first:
            guidance_setup()
        t.assertTrue(gone(p(S["tg"], path)))

    case("modified guidance: removal of %s names handoff guidance is retired" % _p)(lambda t, path=_p: t.assertTrue(
        [line for line in lines_with(S["tg"], "removed retired %s (" % path) if "handoff guidance is retired" in line]))
case("a file beside the retired guide is kept")(lambda t: t.assertEqual("team note", cat(p(S["tg"], "docs/repo-handoff/team.md"))))


@case("a second run reports no guidance removal")
def _(t):
    run_install(S["tg"])
    t.assertNotIn("removed retired", log_of(S["tg"]))


# ── SRC-2 a symlinked provider rule is kept ───────────────────────────────────
@case("beside a linked rule: .claude/rules/repo-handoff.md is removed")
def _(t):
    T = S["trl"] = new_target()
    local_copy(p(T, ".claude/rules/repo-handoff.md"))
    outside = S["trl_out"] = T + "/../outside-rule.md"
    write(outside, "shared rule\n")
    os.makedirs(p(T, ".agents/rules"))
    os.symlink(outside, p(T, ".agents/rules/repo-handoff.md"))
    run_install(T)
    t.assertTrue(gone(p(T, ".claude/rules/repo-handoff.md")))


case("beside a linked rule: removal of .claude/rules/repo-handoff.md names handoff guidance is retired")(
    lambda t: t.assertTrue([line for line in lines_with(S["trl"], "removed retired .claude/rules/repo-handoff.md (")
                            if "handoff guidance is retired" in line]))
case("the linked Antigravity rule and its target are kept")(lambda t: t.assertTrue(
    os.path.islink(p(S["trl"], ".agents/rules/repo-handoff.md")) and cat(S["trl_out"]) == "shared rule"))
case("the linked rule is reported")(lambda t: t.assertTrue([line for line in lines_with(
    S["trl"], "left .agents/rules/repo-handoff.md in place: .agents/rules/repo-handoff.md is a symlink")
    if "handoff guidance is retired" in line]))

ID = "scripts/github/check-identity.sh"


# ── SRC-3 a modified identity script is removed with its emptied parents ──────
@case("modified identity script: %s is removed" % ID)
def _(t):
    T = S["tid"] = new_target()
    local_copy(p(T, ID))
    run_install(T)
    t.assertTrue(gone(p(T, ID)))


case("modified identity script: removal of %s names no longer uses it" % ID)(lambda t: t.assertTrue(
    [line for line in lines_with(S["tid"], "removed retired %s (" % ID) if "no longer uses it" in line]))
case("the emptied scripts/github and scripts are removed")(lambda t: t.assertTrue(gone(p(S["tid"], "scripts"))))


# ── SRC-3 parents that hold other files are kept ──────────────────────────────
@case("the identity script is removed")
def _(t):
    T = S["tp"] = new_target()
    local_copy(p(T, ID))
    write(p(T, "scripts/own.sh"), "own\n")
    run_install(T)
    t.assertTrue(gone(p(T, ID)))


case("only the emptied scripts/github is removed")(lambda t: t.assertTrue(
    not os.path.exists(p(S["tp"], "scripts/github")) and os.path.isfile(p(S["tp"], "scripts/own.sh"))))

# ── SRC-4 modified acceptance references and commit-scoped helpers are removed ─
REFS = ["%s/%s/references/acceptance-cases.md" % (r, s) for r in (".claude/skills", ".agents/skills")
        for s in ("openspec-commit", "git-commit-writer")]
SCOPED = ["%s/git-commit-writer/scripts/commit-scoped" % r for r in (".claude/skills", ".agents/skills")]


def src4_setup():
    T = S["t4"] = new_target()
    for path in REFS + SCOPED:
        local_copy(p(T, path))
    write(p(T, ".claude/skills/openspec-commit/references/notes.md"), "own\n")
    run_install(T)


for _i, _p in enumerate(REFS):
    @case("modified acceptance reference: %s is removed" % _p)
    def _(t, path=_p, first=_i == 0):
        if first:
            src4_setup()
        t.assertTrue(gone(p(S["t4"], path)))

    case("modified acceptance reference: removal of %s names tests/acceptance/" % _p)(lambda t, path=_p: t.assertTrue(
        [line for line in lines_with(S["t4"], "removed retired %s (" % path) if "tests/acceptance/" in line]))
for _p in SCOPED:
    removed("modified commit-scoped", _p, "native Git", "t4")


@case("a kept acceptance reference is not described as a skill")
def _(t):
    T2 = new_target()
    os.makedirs(p(T2, ".claude/skills/git-commit-writer"))
    os.symlink(T2 + "/../outside-refs", p(T2, ".claude/skills/git-commit-writer/references"))
    local_copy(T2 + "/../outside-refs/acceptance-cases.md")
    run_install(T2)
    k = lines_with(T2, "left .claude/skills/git-commit-writer/references/acceptance-cases.md in place")
    t.assertTrue(k)
    t.assertFalse([line for line in k if "can still be triggered" in line])


case("a references directory holding other files is kept")(
    lambda t: t.assertTrue(os.path.isfile(p(S["t4"], ".claude/skills/openspec-commit/references/notes.md"))))
case("an emptied references directory is removed")(
    lambda t: t.assertTrue(gone(p(S["t4"], ".agents/skills/git-commit-writer/references"))))


# ── SRC-5 acceptance references: scope, repeat runs and symlinks ──────────────
@case("a same-named file in an unlisted skill is untouched")
def _(t):
    T = S["t5"] = new_target()
    run_install(T)
    for path in REFS:
        bank(p(T, path))
    write(p(T, ".claude/skills/third-party/references/acceptance-cases.md"), "third\n")
    run_install(T)
    t.assertEqual("third", cat(p(T, ".claude/skills/third-party/references/acceptance-cases.md")))


@case("a second run removes nothing more")
def _(t):
    run_install(S["t5"])
    t.assertNotIn("removed retired", log_of(S["t5"]))


@case("a copy beside a symlinked one is removed")
def _(t):
    T = S["t5"] = new_target()
    run_install(T)
    bank(p(T, ".claude/skills/openspec-commit/references/acceptance-cases.md"))
    write(S["box"].path("outside.md"), "outside\n")
    os.makedirs(p(T, ".agents/skills/git-commit-writer/references"), exist_ok=True)
    os.symlink(S["box"].path("outside.md"), p(T, ".agents/skills/git-commit-writer/references/acceptance-cases.md"))
    run_install(T)
    t.assertFalse(os.path.exists(p(T, ".claude/skills/openspec-commit/references/acceptance-cases.md")))


case("a symlink is kept")(lambda t: t.assertTrue(os.path.islink(p(S["t5"], ".agents/skills/git-commit-writer/references/acceptance-cases.md"))))
case("a kept symlink is reported")(lambda t: t.assertIn(
    "left .agents/skills/git-commit-writer/references/acceptance-cases.md in place", log_of(S["t5"])))
case("a symlink target is untouched")(lambda t: t.assertEqual("outside", cat(S["box"].path("outside.md"))))


# codex-implementation-r01/F-01: a symlinked ancestor must not let the step reach files outside the project. Both the
# references directory and the skills root.
@case("installer completes with symlinked ancestors")
def _(t):
    T = S["t5"] = new_target()
    run_install(T)
    out1, out2 = S["out1"], S["out2"] = S["box"].path("outside-refs"), S["box"].path("outside-skills")
    bank(p(out1, "acceptance-cases.md"))
    shutil.rmtree(p(T, ".claude/skills/git-commit-writer/references"), ignore_errors=True)
    os.symlink(out1, p(T, ".claude/skills/git-commit-writer/references"))
    bank(p(out2, "git-commit-writer/references/acceptance-cases.md"))
    shutil.rmtree(p(T, ".agents/skills"), ignore_errors=True)
    os.symlink(out2, p(T, ".agents/skills"))
    S["sums"] = (sha_of(p(out1, "acceptance-cases.md")), sha_of(p(out2, "git-commit-writer/references/acceptance-cases.md")))
    t.assertEqual(0, run_install(T))


case("a file behind a symlinked references directory is untouched")(lambda t: t.assertTrue(
    os.path.isfile(p(S["out1"], "acceptance-cases.md")) and sha_of(p(S["out1"], "acceptance-cases.md")) == S["sums"][0]))
case("the symlinked references directory is kept")(
    lambda t: t.assertTrue(os.path.islink(p(S["t5"], ".claude/skills/git-commit-writer/references"))))
case("a symlinked references directory is reported")(lambda t: t.assertIn(
    "left .claude/skills/git-commit-writer/references/acceptance-cases.md in place", log_of(S["t5"])))
case("a file behind a symlinked skills root is untouched")(lambda t: t.assertTrue(
    os.path.isfile(p(S["out2"], "git-commit-writer/references/acceptance-cases.md"))
    and sha_of(p(S["out2"], "git-commit-writer/references/acceptance-cases.md")) == S["sums"][1]))
case("the symlinked skills root is kept")(lambda t: t.assertTrue(os.path.islink(p(S["t5"], ".agents/skills"))))
case("a symlinked skills root is reported")(lambda t: t.assertIn(
    "left .agents/skills/git-commit-writer/references/acceptance-cases.md in place", log_of(S["t5"])))


# ── SRC-6 the agent-handoff skill's earlier writer copies are removed ─────────
WRITER_COPIES = ["%s/agent-handoff/scripts/%s" % (r, f) for r in (".claude/skills", ".agents/skills")
                 for f in ("handoff-write", "kv.sh")]
# The last revision whose agent-handoff skill shipped handoff-write and kv.sh.
WRITER_REV = "15d6d7c"


def src6_setup():
    T = S["t6"] = new_target()
    for path in WRITER_COPIES:
        if path.startswith(".claude/"):
            shipped = subprocess.run(["git", "-C", ROOT, "show", "%s:template/common/skills/agent-handoff/scripts/%s"
                                      % (WRITER_REV, os.path.basename(path))], stdout=subprocess.PIPE, check=True).stdout
            os.makedirs(os.path.dirname(p(T, path)), exist_ok=True)
            with open(p(T, path), "wb") as f:
                f.write(shipped)
        else:
            local_copy(p(T, path))
    write(p(T, ".agents/skills/agent-handoff/scripts/handoff-author"), "#!/bin/sh\n")
    run_install(T)


for _i, _p in enumerate(WRITER_COPIES):
    @case("earlier handoff writer copy: %s is removed" % _p)
    def _(t, path=_p, first=_i == 0):
        if first:
            src6_setup()
        t.assertTrue(gone(p(S["t6"], path)))

    case("earlier handoff writer copy: removal of %s names the runtime's handoff-write" % _p)(
        lambda t, path=_p: t.assertTrue([line for line in lines_with(S["t6"], "removed retired %s (" % path)
                                         if "handoff runtime's handoff-write" in line]))
case("an installed handoff-author and its scripts directory are kept")(lambda t: t.assertTrue(
    os.path.isfile(p(S["t6"], ".agents/skills/agent-handoff/scripts/handoff-author"))))
case("an emptied agent-handoff scripts directory is removed")(
    lambda t: t.assertTrue(gone(p(S["t6"], ".claude/skills/agent-handoff/scripts"))))
case("the agent-handoff skill files stay")(lambda t: t.assertTrue(all(
    os.path.isfile(p(S["t6"], r, "agent-handoff", f)) for r in (".claude/skills", ".agents/skills")
    for f in ("SKILL.md", "roles.example.yaml", "workflows.example.yaml"))))


@case("a second run after the writer copies are removed reports no removal")
def _(t):
    run_install(S["t6"])
    t.assertNotIn("removed retired", log_of(S["t6"]))


class RetiredCleanupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        S.clear()
        S["box"] = Sandbox()

    @classmethod
    def tearDownClass(cls):
        S["box"].close()


for _n, (_desc, _fn) in enumerate(CASES, 1):
    def _method(self, fn=_fn):
        fn(self)
    _method.__doc__ = _desc
    _method.__name__ = "test_%03d" % _n
    setattr(RetiredCleanupTests, _method.__name__, _method)

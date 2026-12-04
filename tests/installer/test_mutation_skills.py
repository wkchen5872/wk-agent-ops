"""Acceptance tests for profile-driven testland/qa mutation skill installation. Uses a fake npx; no network access or
third-party install occurs. Cases run in the original order in one class."""
import os
import unittest

from installcases import TEMPLATE, Sandbox, fake_npx, install, restricted_bin

DOC = os.path.join(TEMPLATE, "docs/mutation-testing.md")
PROTO = os.path.join(TEMPLATE, "docs/agent-protocol.md")
CASES = []
S = {}


def case(desc):
    def add(fn):
        CASES.append((desc, fn))
        return fn
    return add


def text(path):
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            return f.read()
    except OSError:
        return None


def contains(path, needle):
    """grep -Fq -- needle path"""
    data = text(path)
    return data is not None and needle in data


def count_token(path, token):
    """grep -oF -- token path | wc -l"""
    data = text(path) or ""
    return sum(line.count(token) for line in data.split("\n"))


def scratch(*parts):
    return S["box"].path(*parts)


def rm_f(*paths):
    for p in paths:
        if os.path.lexists(p):
            os.remove(p)


def run_with_fake_npx(target, output, *profiles, **extra):
    env = dict(os.environ, NPX_ARGS_LOG=scratch("npx-args"), NPX_CWD_LOG=scratch("npx-cwd"), **extra)
    return install(target, *profiles, env=env, path=S["fake_bin"] + ":/usr/bin:/bin", log=output)[0]


def truncate(*paths):
    for p in paths:
        open(p, "w").close()


ARGS = lambda: scratch("npx-args")  # noqa: E731


def assert_profile(profile, runner):
    @case("%s profile installs" % profile)
    def _(t):
        S["target"] = S["box"].new_plain_target()
        truncate(scratch("npx-args"), scratch("npx-cwd"))
        t.assertEqual(0, run_with_fake_npx(S["target"], scratch(profile + ".out"), profile))

    for desc, check in [
        ("%s uses testland/qa", lambda t: t.assertTrue(contains(ARGS(), "skills add testland/qa"))),
        ("%s installs one runner", lambda t: t.assertEqual(1, count_token(ARGS(), "--skill " + runner))),
        ("%s installs triage once", lambda t: t.assertEqual(1, count_token(ARGS(), "--skill mutant-survival-triage"))),
        ("%s selects Claude Code", lambda t: t.assertTrue(contains(ARGS(), "--agent claude-code"))),
        ("%s selects Codex", lambda t: t.assertTrue(contains(ARGS(), "--agent codex"))),
        ("%s selects Antigravity", lambda t: t.assertTrue(contains(ARGS(), "--agent antigravity"))),
        ("%s installs non-interactively", lambda t: t.assertTrue(contains(ARGS(), "--yes"))),
        ("%s stays project-local", lambda t: t.assertFalse(contains(ARGS(), "--global"))),
        ("%s keeps link mode", lambda t: t.assertFalse(contains(ARGS(), "--copy"))),
        ("%s runs skills CLI in target",
         lambda t: t.assertEqual(S["target"], (text(scratch("npx-cwd")) or "").rstrip("\n"))),
    ]:
        case(desc % profile)(check)


assert_profile("node", "stryker-mutation")
assert_profile("python", "mutmut-mutation")


# Multiple profiles use one command, one runner per language, and one triage.
@case("multiple profiles install")
def _(t):
    target = S["box"].new_plain_target()
    truncate(scratch("npx-args"))
    t.assertEqual(0, run_with_fake_npx(target, scratch("multi.out"), "python", "node"))


for _runner in ["stryker-mutation", "mutmut-mutation"]:
    case("multi-profile installs %s once" % _runner)(lambda t, r=_runner: t.assertEqual(1, count_token(ARGS(), "--skill " + r)))
case("multi-profile installs triage once")(lambda t: t.assertEqual(1, count_token(ARGS(), "--skill mutant-survival-triage")))


# Common-only does not guess a language or call npx.
@case("common-only install succeeds")
def _(t):
    S["target"] = S["box"].new_plain_target()
    rm_f(scratch("npx-args"), scratch("npx-cwd"))
    t.assertEqual(0, run_with_fake_npx(S["target"], scratch("common.out")))


case("common-only skips npx")(lambda t: t.assertFalse(os.path.exists(scratch("npx-args"))))
case("playbook propagates as managed doc")(
    lambda t: t.assertEqual(text(DOC), text(os.path.join(S["target"], "docs/mutation-testing.md"))))
case("protocol propagates as managed doc")(
    lambda t: t.assertEqual(text(PROTO), text(os.path.join(S["target"], "docs/agent-protocol.md"))))

# Unsupported profiles fail before changing the target or calling npx.
for _profile in ["ruby", "jvm", "dotnet"]:
    @case("%s is rejected" % _profile)
    def _(t, profile=_profile):
        S["target"] = S["box"].new_plain_target()
        rm_f(scratch("npx-args"), scratch("npx-cwd"))
        t.assertNotEqual(0, run_with_fake_npx(S["target"], scratch("unknown-%s.out" % profile), profile))

    case("%s reports an unknown profile" % _profile)(
        lambda t, profile=_profile: t.assertTrue(contains(scratch("unknown-%s.out" % profile), "Unknown profile: '%s'" % profile)))
    case("%s lists supported profiles" % _profile)(
        lambda t, profile=_profile: t.assertTrue(contains(scratch("unknown-%s.out" % profile), "Available profiles: node python")))
    case("%s stops before install" % _profile)(
        lambda t: t.assertFalse(os.path.exists(os.path.join(S["target"], "AGENTS.md")) or os.path.exists(scratch("npx-args"))))


# A missing npx and a failed skills CLI both return non-zero with replayable guidance.
@case("missing npx fails")
def _(t):
    target = S["box"].new_plain_target()
    rc, _ = install(target, "node", path=S["no_npx_bin"], log=scratch("missing-npx.out"), bash="/bin/bash")
    t.assertNotEqual(0, rc)


case("missing npx prints replay command")(lambda t: t.assertTrue(contains(scratch("missing-npx.out"), "npx skills add testland/qa")))


@case("skills CLI failure propagates")
def _(t):
    target = S["box"].new_plain_target()
    truncate(scratch("npx-args"))
    t.assertNotEqual(0, run_with_fake_npx(target, scratch("npx-failure.out"), "python", NPX_EXIT_CODE="42"))


case("skills CLI failure prints replay command")(
    lambda t: t.assertTrue(contains(scratch("npx-failure.out"), "npx skills add testland/qa")))

# Migration removes only the two legacy skill directories.
for _i, _provider in enumerate([".claude", ".agents"]):
    @case("%s removes mutation-setup" % _provider)
    def _(t, provider=_provider, first=_i == 0):
        if first:
            S["target"] = target = S["box"].new_plain_target()
            for p in [".claude", ".agents"]:
                for name in ["mutation-setup", "mutation-check", "user-skill"]:
                    os.makedirs(os.path.join(target, p, "skills", name))
            t.assertEqual(0, run_with_fake_npx(target, scratch("cleanup.out"), "node"), "cleanup install succeeds")
        t.assertFalse(os.path.exists(os.path.join(S["target"], provider, "skills/mutation-setup")))

    case("%s removes mutation-check" % _provider)(
        lambda t, provider=_provider: t.assertFalse(os.path.exists(os.path.join(S["target"], provider, "skills/mutation-check"))))
    case("%s preserves user skill" % _provider)(
        lambda t, provider=_provider: t.assertTrue(os.path.isdir(os.path.join(S["target"], provider, "skills/user-skill"))))


@case("mutation install with linked legacy paths succeeds")
def _(t):
    S["target"] = target = S["box"].new_plain_target()
    kept = S["kept"] = scratch("kept")
    for d in [os.path.join(target, ".claude"), os.path.join(target, ".agents/skills/mutation-check"),
              os.path.join(target, "openspec"), os.path.join(kept, "skills/mutation-setup"),
              os.path.join(kept, "skills/mutation-check"), os.path.join(kept, "setup")]:
        os.makedirs(d, exist_ok=True)
    os.symlink(os.path.join(kept, "skills"), os.path.join(target, ".claude/skills"))
    os.symlink(os.path.join(kept, "setup"), os.path.join(target, ".agents/skills/mutation-setup"))
    for path, body in [(os.path.join(kept, "skills/mutation-setup/SKILL.md"), "claude-setup\n"),
                       (os.path.join(kept, "skills/mutation-check/SKILL.md"), "claude-check\n"),
                       (os.path.join(kept, "setup/SKILL.md"), "agents-setup\n"),
                       (os.path.join(target, ".mutation-state"), "equivalent: manually reviewed\n"),
                       (os.path.join(target, "openspec/.mutation-state"), "deferred: next run\n")]:
        with open(path, "w") as f:
            f.write(body)
    t.assertEqual(0, run_with_fake_npx(target, scratch("linked-cleanup.out"), "node"))


for _desc, _needle in [
    ("reports ancestor of mutation-setup", "left .claude/skills/mutation-setup in place: .claude/skills is a symlink"),
    ("reports ancestor of mutation-check", "left .claude/skills/mutation-check in place: .claude/skills is a symlink"),
    ("reports linked mutation-setup", "left .agents/skills/mutation-setup in place: .agents/skills/mutation-setup is a symlink"),
]:
    case(_desc)(lambda t, needle=_needle: t.assertTrue(contains(scratch("linked-cleanup.out"), needle)))


@case("mutation links and their contents are retained")
def _(t):
    target, kept = S["target"], S["kept"]
    t.assertEqual(os.path.join(kept, "skills"), os.readlink(os.path.join(target, ".claude/skills")))
    t.assertEqual(os.path.join(kept, "setup"), os.readlink(os.path.join(target, ".agents/skills/mutation-setup")))
    t.assertEqual("claude-setup\n", text(os.path.join(kept, "skills/mutation-setup/SKILL.md")))
    t.assertEqual("claude-check\n", text(os.path.join(kept, "skills/mutation-check/SKILL.md")))
    t.assertEqual("agents-setup\n", text(os.path.join(kept, "setup/SKILL.md")))


case("ordinary mutation-check still retires")(
    lambda t: t.assertFalse(os.path.exists(os.path.join(S["target"], ".agents/skills/mutation-check"))))


@case("manual mutation decisions remain readable")
def _(t):
    t.assertEqual("equivalent: manually reviewed\n", text(os.path.join(S["target"], ".mutation-state")))
    t.assertEqual("deferred: next run\n", text(os.path.join(S["target"], "openspec/.mutation-state")))


class MutationSkillsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        S.clear()
        S["box"] = Sandbox()
        S["fake_bin"] = os.path.dirname(fake_npx(S["box"].path("bin"), record=True))
        S["no_npx_bin"] = restricted_bin(S["box"].path("no-npx-bin"), ["git", "dirname", "basename", "mkdir", "rsync", "cp",
                                                                        "mktemp", "grep", "mv", "find", "chmod", "rm"])

    @classmethod
    def tearDownClass(cls):
        S["box"].close()


for _n, (_desc, _fn) in enumerate(CASES, 1):
    def _method(self, fn=_fn):
        fn(self)
    _method.__doc__ = _desc
    _method.__name__ = "test_%03d" % _n
    setattr(MutationSkillsTests, _method.__name__, _method)

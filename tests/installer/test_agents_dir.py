"""Verifies the repo unified on plural .agents/ (no singular .agent/ remains live), that install.sh lands workflows and
rules in .agents/, and that retired managed rules are removed (spec tooling-target-scope "Rules 必須同時送達").

Cases run in the original order in one class. Language profiles install testland/qa skills, so a fake npx keeps the
test offline. The check the Bash file printed only on failure after the "replaced" mirror case (l.229) is computed
right after that case and reported by the next one (design D2).
"""
import os
import re
import shutil
import subprocess
import unittest

from installcases import ROOT, TEMPLATE, Sandbox, fake_npx, fake_readlink, fake_rm, install

CLAUDE_ENTRYPOINT = os.path.join(TEMPLATE, ".claude/commands/opsx/commit.md")
ANTIGRAVITY_ENTRYPOINT = os.path.join(TEMPLATE, ".agents/workflows/opsx-commit.md")
CLAUDE_COMMIT_AGENT = os.path.join(TEMPLATE, ".claude/agents/git-commit-writer-agent.md")
CLAUDE_DOC_AGENT = os.path.join(TEMPLATE, ".claude/agents/doc-updater-agent.md")
CODEX_COMMIT_AGENT = os.path.join(TEMPLATE, ".codex/agents/git-commit-writer-agent.toml")
CODEX_DOC_AGENT = os.path.join(TEMPLATE, ".codex/agents/doc-updater-agent.toml")
S = {}
CASES = []


def case(desc):
    def add(fn):
        CASES.append((desc, fn))
        return fn
    return add


def p(*parts):
    return os.path.join(*parts)


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def cat(path):
    """$(cat path)"""
    data = read(path)
    return None if data is None else data.decode("utf-8", "surrogateescape").rstrip("\n")


def cmp(a, b):
    x = read(a)
    return x is not None and x == read(b)


def has(path, fixed):
    data = read(path)
    return data is not None and fixed.encode() in data


def touch(*paths):
    for path in paths:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "a").close()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def mkdirs(*paths):
    for d in paths:
        os.makedirs(d, exist_ok=True)


def git_init(d, env=None):
    subprocess.run(["git", "-C", d, "init", "-q"], env=env, check=True)


def root(*parts):
    return S["box"].path(*parts)


def npx_path():
    return S["fake_npx_dir"] + ":" + os.environ.get("PATH", "")


def nonempty_dir(d):
    try:
        return bool(os.listdir(d))
    except OSError:
        return False


# ── 1.1 install is non-no-op into .agents/ ────────────────────────────────────
@case("first install succeeds")
def _(t):
    T = S["t11"] = S["box"].mkdtemp()
    git_init(T)
    mkdirs(p(T, ".claude/rules"), p(T, ".agents/rules"), p(T, ".claude/skills/entropy-check"),
           p(T, ".agents/skills/entropy-check"), p(T, ".claude/agents"), p(T, ".codex/agents"),
           p(T, ".codex/skills/openspec-existing"), p(T, "openspec"))
    touch(p(T, ".claude/rules/openspec-commits.md"), p(T, ".agents/rules/openspec-commits.md"),
          p(T, ".claude/skills/entropy-check/SKILL.md"), p(T, ".agents/skills/entropy-check/SKILL.md"),
          p(T, ".codex/skills/openspec-existing/SKILL.md"), p(T, "openspec/.entropy-state"))
    write(p(T, ".codex/config.toml"), "user-setting = true\n")
    for f in [".claude/agents/git-commit-writer.md", ".claude/agents/doc-updater.md", ".codex/agents/git-commit-writer.toml",
              ".codex/agents/doc-updater.toml"]:
        write(p(T, f), "legacy\n")
    write(p(T, ".claude/agents/custom-agent.md"), "keep-custom\n")
    write(p(T, ".codex/agents/custom-agent.toml"), "keep-custom\n")
    write(p(T, ".gitignore"), "keep-me\nopenspec/.entropy-state\n")
    os.chmod(p(T, ".gitignore"), 0o644)
    t.assertEqual(0, install(T, "python", path=npx_path(), log=root("first.log"))[0])


def T11(*parts):
    return p(S["t11"], *parts)


case(".agents/workflows populated")(lambda t: t.assertTrue(nonempty_dir(T11(".agents/workflows"))))
case(".agents/rules populated")(lambda t: t.assertTrue(nonempty_dir(T11(".agents/rules"))))
case("Claude commit entrypoint copied exactly")(lambda t: t.assertTrue(cmp(CLAUDE_ENTRYPOINT, T11(".claude/commands/opsx/commit.md"))))
case("Antigravity commit entrypoint copied exactly")(
    lambda t: t.assertTrue(cmp(ANTIGRAVITY_ENTRYPOINT, T11(".agents/workflows/opsx-commit.md"))))
case("no singular .agent/ dir created")(lambda t: t.assertFalse(os.path.isdir(T11(".agent"))))
case("Claude commit agent copied exactly")(lambda t: t.assertTrue(cmp(CLAUDE_COMMIT_AGENT, T11(".claude/agents/git-commit-writer-agent.md"))))
case("Claude doc agent copied exactly")(lambda t: t.assertTrue(cmp(CLAUDE_DOC_AGENT, T11(".claude/agents/doc-updater-agent.md"))))
case("Codex commit agent copied exactly")(lambda t: t.assertTrue(cmp(CODEX_COMMIT_AGENT, T11(".codex/agents/git-commit-writer-agent.toml"))))
case("Codex doc agent copied exactly")(lambda t: t.assertTrue(cmp(CODEX_DOC_AGENT, T11(".codex/agents/doc-updater-agent.toml"))))


@case("unrelated Codex content preserved")
def _(t):
    t.assertEqual("user-setting = true", cat(T11(".codex/config.toml")))
    t.assertTrue(os.path.isfile(T11(".codex/skills/openspec-existing/SKILL.md")))


@case("obsolete managed agent names removed")
def _(t):
    for f in [".claude/agents/git-commit-writer.md", ".claude/agents/doc-updater.md", ".codex/agents/git-commit-writer.toml",
              ".codex/agents/doc-updater.toml"]:
        t.assertFalse(os.path.exists(T11(f)), f)


@case("unrelated custom agents preserved")
def _(t):
    t.assertEqual("keep-custom", cat(T11(".claude/agents/custom-agent.md")))
    t.assertEqual("keep-custom", cat(T11(".codex/agents/custom-agent.toml")))


case("retired openspec commit rule removed")(lambda t: t.assertFalse(
    os.path.exists(T11(".claude/rules/openspec-commits.md")) or os.path.exists(T11(".agents/rules/openspec-commits.md"))))


@case("retired entropy artifacts removed")
def _(t):
    for f in [".claude/skills/entropy-check", ".agents/skills/entropy-check", "openspec/.entropy-state"]:
        t.assertFalse(os.path.exists(T11(f)), f)


@case("unrelated ignore kept, retired rule removed, Work Item rule added once")
def _(t):
    # .gitignore is checked property by property: the installer both removes the retired entropy rule and appends
    # the Work Item records rule.
    lines = (cat(T11(".gitignore")) or "").split("\n")
    t.assertIn("keep-me", lines)
    t.assertNotIn("openspec/.entropy-state", lines)
    t.assertEqual(1, lines.count("/work-items/WI-*/"))


case(".gitignore keeps its mode when the retired rule is removed")(
    lambda t: t.assertEqual(0o644, os.stat(T11(".gitignore")).st_mode & 0o777))


def check_ignore(T, path):
    return subprocess.run(["git", "-C", T, "check-ignore", "-q", "--no-index", "--", path]).returncode == 0


@case("records effectively ignored and convention trackable")
def _(t):
    t.assertTrue(check_ignore(S["t11"], "work-items/WI-20260101-x/README.md"))
    t.assertFalse(check_ignore(S["t11"], "work-items/AGENTS.md"))


@case("second install succeeds")
def _(t):
    t.assertEqual(0, install(S["t11"], "python", path=npx_path(), log=root("second.log"))[0])


@case("second install has no further retirements and keeps custom content")
def _(t):
    t.assertFalse(has(root("second.log"), "removed retired "))
    t.assertEqual("keep-custom", cat(T11(".claude/agents/custom-agent.md")))
    t.assertEqual("keep-custom", cat(T11(".codex/agents/custom-agent.toml")))
    t.assertEqual("user-setting = true", cat(T11(".codex/config.toml")))


# ── linked retirements ────────────────────────────────────────────────────────
@case("install with linked legacy paths succeeds")
def _(t):
    T, kept = root("linked-retirements"), root("kept")
    mkdirs(p(T, ".claude/agents"), p(T, ".claude/rules"), p(T, ".agents/rules"), p(T, ".agents/skills/entropy-check"),
           p(T, ".codex"), p(T, "openspec"), p(kept, "codex"), p(kept, "skills/entropy-check"))
    git_init(T)
    write(p(kept, "agent.md"), "keep-agent\n")
    write(p(kept, "codex/git-commit-writer.toml"), "keep-codex\n")
    write(p(kept, "codex/doc-updater.toml"), "keep-doc-updater\n")
    write(p(kept, "rule.md"), "keep-rule\n")
    write(p(kept, "skills/entropy-check/SKILL.md"), "keep-entropy\n")
    os.symlink(p(kept, "agent.md"), p(T, ".claude/agents/git-commit-writer.md"))
    os.symlink(p(kept, "codex"), p(T, ".codex/agents"))
    os.symlink(p(kept, "rule.md"), p(T, ".claude/rules/openspec-commits.md"))
    os.symlink(p(kept, "rule.md"), p(T, ".agents/rules/openspec-commits.md"))
    os.symlink(p(kept, "skills"), p(T, ".claude/skills"))
    os.symlink(p(kept, "missing"), p(T, "openspec/.entropy-state"))
    touch(p(T, ".claude/agents/doc-updater.md"))
    t.assertEqual(0, install(T, log=root("linked.log"))[0])


for _rel, _dest in [(".claude/agents/git-commit-writer.md", "agent.md"), (".codex/agents", "codex"),
                    (".claude/rules/openspec-commits.md", "rule.md"), (".agents/rules/openspec-commits.md", "rule.md"),
                    (".claude/skills", "skills"), ("openspec/.entropy-state", "missing")]:
    case("%s keeps its link target" % _rel)(
        lambda t, rel=_rel, dest=_dest: t.assertEqual(root("kept", dest), os.readlink(root("linked-retirements", rel))))
for _rel, _link in [(".claude/agents/git-commit-writer.md", ".claude/agents/git-commit-writer.md"),
                    (".codex/agents/git-commit-writer.toml", ".codex/agents"), (".codex/agents/doc-updater.toml", ".codex/agents"),
                    (".claude/rules/openspec-commits.md", ".claude/rules/openspec-commits.md"),
                    (".agents/rules/openspec-commits.md", ".agents/rules/openspec-commits.md"),
                    (".claude/skills/entropy-check", ".claude/skills"), ("openspec/.entropy-state", "openspec/.entropy-state")]:
    case("%s reports its protection" % _rel)(lambda t, rel=_rel, link=_link: t.assertTrue(
        has(root("linked.log"), "left %s in place: %s is a symlink" % (rel, link))))


@case("linked agent, rule and entropy content is retained")
def _(t):
    for f, want in [("agent.md", "keep-agent"), ("codex/git-commit-writer.toml", "keep-codex"),
                    ("codex/doc-updater.toml", "keep-doc-updater"), ("rule.md", "keep-rule"),
                    ("skills/entropy-check/SKILL.md", "keep-entropy")]:
        t.assertEqual(want, cat(root("kept", f)))


case("ordinary agent and entropy paths still retire in a mixed install")(lambda t: t.assertFalse(
    os.path.exists(root("linked-retirements/.claude/agents/doc-updater.md"))
    or os.path.exists(root("linked-retirements/.agents/skills/entropy-check"))))


# ── referenced retirements ────────────────────────────────────────────────────
@case("install with referenced retirement targets succeeds")
def _(t):
    T = root("referenced-retirements")
    mkdirs(p(T, ".claude/agents"), p(T, ".claude/skills/entropy-check"), p(T, ".claude/skills/mutation-check"),
           p(T, ".codex/agents"), p(T, ".agents/skills/entropy-check"), p(T, ".agents/skills/mutation-check"), p(T, "openspec"))
    git_init(T)
    write(p(T, ".claude/agents/doc-updater.md"), "agent-content\n")
    write(p(T, ".claude/skills/entropy-check/notes"), "entropy-content\n")
    write(p(T, ".claude/skills/mutation-check/notes"), "mutation-content\n")
    os.symlink("doc-updater.md", p(T, ".claude/agents/git-commit-writer.md"))
    os.symlink("../.claude/skills/entropy-check/notes", p(T, "openspec/.entropy-state"))
    os.symlink("../../openspec/mutation-reference", p(T, ".agents/skills/mutation-setup"))
    os.symlink(T + "/.claude//skills/mutation-check/notes", p(T, "openspec/mutation-reference"))
    touch(p(T, ".codex/agents/doc-updater.toml"))
    t.assertEqual(0, install(T, log=root("referenced.log"))[0])


for _link, _dest, _content, _cleanup in [
    (".claude/agents/git-commit-writer.md", "doc-updater.md", "agent-content", ".claude/agents/doc-updater.md"),
    ("openspec/.entropy-state", "../.claude/skills/entropy-check/notes", "entropy-content", ".claude/skills/entropy-check"),
    (".agents/skills/mutation-setup", "../../openspec/mutation-reference", "mutation-content", ".claude/skills/mutation-check"),
]:
    @case("%s keeps its destination and content" % _link)
    def _(t, link=_link, dest=_dest, content=_content):
        t.assertEqual(dest, os.readlink(root("referenced-retirements", link)))
        t.assertEqual(content, cat(root("referenced-retirements", link)))

    case("%s reports the referring symlink" % _cleanup)(lambda t, link=_link, cleanup=_cleanup: t.assertTrue(
        has(root("referenced.log"), "left %s in place: it is needed by symlink %s." % (cleanup, link))))


@case("unrelated retirements still complete")
def _(t):
    for f in [".codex/agents/doc-updater.toml", ".agents/skills/entropy-check", ".agents/skills/mutation-check"]:
        t.assertFalse(os.path.exists(root("referenced-retirements", f)), f)


# ── mirror transitions ────────────────────────────────────────────────────────
OLD_RULE, OLD_ENTROPY = "rules/openspec-commits.md", "skills/entropy-check"
MIRROR_WARNING = "left .agents/%s in place: it is needed by symlink .agents/%s." % (OLD_ENTROPY, OLD_RULE)


def mirror_install(t, transition):
    T = root("mirror-" + transition)
    mkdirs(p(T, ".claude/rules"), p(T, ".agents/rules"), p(T, ".claude", OLD_ENTROPY), p(T, ".agents", OLD_ENTROPY))
    git_init(T)
    write(p(T, ".claude", OLD_ENTROPY, "notes"), "claude-notes\n")
    write(p(T, ".agents", OLD_ENTROPY, "notes"), "agents-notes\n")
    if transition == "added":
        os.symlink("../%s/notes" % OLD_ENTROPY, p(T, ".claude", OLD_RULE))
    else:
        write(p(T, ".claude", OLD_RULE), "ordinary rule\n")
        os.symlink("../%s/notes" % OLD_ENTROPY, p(T, ".agents", OLD_RULE))
    t.assertEqual(0, install(T, log=root("mirror-%s.log" % transition))[0])


case("install with added mirror link succeeds")(lambda t: mirror_install(t, "added"))


@case("mirrored rule link and both references survive")
def _(t):
    T = root("mirror-added")
    t.assertEqual("../%s/notes" % OLD_ENTROPY, os.readlink(p(T, ".agents", OLD_RULE)))
    t.assertEqual("agents-notes", cat(p(T, ".agents", OLD_RULE)))
    t.assertEqual("claude-notes", cat(p(T, ".claude", OLD_RULE)))


case("added mirror link is reported as an entropy dependency")(
    lambda t: t.assertTrue(has(root("mirror-added.log"), MIRROR_WARNING)))
case("install with replaced mirror link succeeds")(lambda t: mirror_install(t, "replaced"))


@case("replaced mirror link no longer prevents entropy cleanup")
def _(t):
    T = root("mirror-replaced")
    try:
        t.assertFalse(os.path.exists(p(T, ".agents", OLD_ENTROPY)))
        t.assertFalse(os.path.lexists(p(T, ".agents", OLD_RULE)))
    finally:
        if has(root("mirror-replaced.log"), MIRROR_WARNING):  # l.229, reported by the next case
            S["carried"].append("replaced mirror link still reported as a dependency")


# ── mutation links, including a name that ends with a newline ─────────────────
MUTATION_LINK, MUTATION_DEPENDENCY = ".agents/skills/mutation-setup", ".claude/skills/mutation-check"
MUTATION_WARNING = "left %s in place: it is needed by symlink %s." % (MUTATION_DEPENDENCY, MUTATION_LINK)

for _kind in ["plain", "trailing-newline"]:
    _relay = "relay" + ("\n" if _kind == "trailing-newline" else "")

    @case("%s link install succeeds" % _kind)
    def _(t, kind=_kind, relay=_relay):
        T = root("mutation-" + kind)
        mkdirs(p(T, ".agents/skills"), p(T, MUTATION_DEPENDENCY), p(T, "openspec"))
        git_init(T)
        write(p(T, MUTATION_DEPENDENCY, "notes"), "mutation notes\n")
        os.symlink("../../openspec/" + relay, p(T, MUTATION_LINK))
        os.symlink("../%s/notes" % MUTATION_DEPENDENCY, p(T, "openspec", relay))
        t.assertEqual(0, install(T, log=root("mutation-%s.log" % kind))[0])

    @case("%s link keeps exact target and content" % _kind)
    def _(t, kind=_kind, relay=_relay):
        T = root("mutation-" + kind)
        t.assertEqual("../../openspec/" + relay + ".", os.readlink(p(T, MUTATION_LINK)) + ".")  # readlink -n && printf .
        t.assertEqual("../%s/notes" % MUTATION_DEPENDENCY, os.readlink(p(T, "openspec", relay)).rstrip("\n"))
        t.assertEqual("mutation notes", cat(p(T, MUTATION_LINK)))

    case("%s link is reported as a mutation dependency" % _kind)(
        lambda t, kind=_kind: t.assertTrue(has(root("mutation-%s.log" % kind), MUTATION_WARNING)))

# ── injected readlink and rm failures ─────────────────────────────────────────
for _i, _partial in enumerate(["", "relay"]):
    # The description names len(partial): 0 and 5.
    @case("readlink error stops cleanup with %d output bytes" % len(_partial))
    def _(t, partial=_partial, first=_i == 0):
        T = root("mutation-plain")
        if first:
            touch(p(T, ".claude/agents/doc-updater.md"))
        env = dict(os.environ, READLINK_PARTIAL=partial)
        rc, _ = install(T, env=env, path=S["fail_readlink_dir"] + ":" + os.environ.get("PATH", ""),
                        log=root("readlink-error.log"))
        t.assertNotEqual(0, rc)
        t.assertTrue(os.path.isfile(p(T, ".claude/agents/doc-updater.md")))
        t.assertEqual("mutation notes", cat(p(T, MUTATION_LINK)))
        t.assertTrue(has(root("readlink-error.log"), "injected readlink failure"))

# Leave one operand in place and fail while forwarding any other operands.
for _label, _first, _later in [
    ("agent", ".claude/agents/git-commit-writer.md", ".claude/agents/doc-updater.md"),
    ("rule", ".claude/rules/openspec-commits.md", ".agents/rules/openspec-commits.md"),
    ("entropy", ".claude/skills/entropy-check", ".agents/skills/entropy-check"),
    ("mutation", ".claude/skills/mutation-setup", ".claude/skills/mutation-check"),
]:
    @case("%s batch reports and returns the removal failure" % _label)
    def _(t, label=_label, first=_first, later=_later):
        T = root("failing-" + label)
        mkdirs(os.path.dirname(p(T, first)), os.path.dirname(p(T, later)))
        git_init(T)
        if "/skills/" in first:
            mkdirs(p(T, first), p(T, later))
            touch(p(T, first, "fixture"), p(T, later, "fixture"))
        else:
            touch(p(T, first), p(T, later))
        failed_path = os.path.realpath(T) + "/" + first
        env = dict(os.environ, LEGACY_TEST_FAIL_PATH=failed_path, LEGACY_TEST_REAL_RM=shutil.which("rm"))
        rc, _ = install(T, env=env, path=S["fail_rm_dir"] + ":" + os.environ.get("PATH", ""),
                        log=root("%s-failure.log" % label))
        t.assertEqual(1, rc)
        t.assertTrue(os.path.exists(p(T, first)))
        t.assertTrue(has(root("%s-failure.log" % label), "injected removal failure: " + failed_path))

    case("%s batch still removes a later ordinary path" % _label)(
        lambda t, label=_label, later=_later: t.assertFalse(os.path.exists(root("failing-" + label, later))))

# ── linked worktrees use a .git file and share the repository hooks path ──────
# Design D4: every git and installer call here ignores the developer's global and system git configuration, so a
# global init.templatedir hook cannot stop the baseline commit.
ISOLATED = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")


def worktree_setup(t):
    repo = S["wt_repo"] = S["box"].mkdtemp()
    target = S["wt_target"] = repo + "-linked"
    git_init(repo, env=ISOLATED)
    subprocess.run(["git", "-C", repo, "-c", "user.name=Installer Test", "-c", "user.email=installer-test@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "baseline"], env=ISOLATED, check=True)
    t.assertEqual(0, subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], env=ISOLATED, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL).returncode, "baseline commit exists")
    subprocess.run(["git", "-C", repo, "worktree", "add", "-q", "-b", "installer-test", target], env=ISOLATED, check=True)


@case("linked worktree accepted as repository root")
def _(t):
    worktree_setup(t)
    rc, _ = install(S["wt_target"], "python", env=ISOLATED, path=npx_path(), log=os.devnull)
    t.assertEqual(0, rc)


case("linked worktree receives Claude entrypoint")(
    lambda t: t.assertTrue(cmp(CLAUDE_ENTRYPOINT, p(S["wt_target"], ".claude/commands/opsx/commit.md"))))
case("linked worktree receives Antigravity entrypoint")(
    lambda t: t.assertTrue(cmp(ANTIGRAVITY_ENTRYPOINT, p(S["wt_target"], ".agents/workflows/opsx-commit.md"))))


@case("linked worktree profile hook uses Git hooks path")
def _(t):
    hooks = subprocess.run(["git", "-C", S["wt_target"], "rev-parse", "--git-path", "hooks"], env=ISOLATED,
                           stdout=subprocess.PIPE, text=True, check=True).stdout.rstrip("\n")
    t.assertTrue(cmp(p(ROOT, "template/python/hooks/pre-commit"), p(hooks, "pre-commit")))


@case("repository subdirectory rejected as install target")
def _(t):
    mkdirs(p(S["wt_target"], "nested"))
    t.assertNotEqual(0, install(p(S["wt_target"], "nested"), env=ISOLATED, log=os.devnull)[0])
    subprocess.run(["git", "-C", S["wt_repo"], "worktree", "remove", "--force", S["wt_target"]], env=ISOLATED,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ── GitHub copy agents: installed copies match their templates ────────────────
for _i, _agent in enumerate(["repo-pr-agent", "repo-issue-agent"]):
    @case("installer copies Claude %s" % _agent)
    def _(t, agent=_agent, first=_i == 0):
        if first:
            S["gh_t"] = S["box"].mkdtemp()
            git_init(S["gh_t"])
            install(S["gh_t"], log=os.devnull)
        t.assertTrue(cmp(p(TEMPLATE, ".claude/agents", agent + ".md"), p(S["gh_t"], ".claude/agents", agent + ".md")))

    case("installer copies Codex %s" % _agent)(lambda t, agent=_agent: t.assertTrue(
        cmp(p(TEMPLATE, ".codex/agents", agent + ".toml"), p(S["gh_t"], ".codex/agents", agent + ".toml"))))


# ── doc-writer: skill, roles and rule pointer (change add-reusable-doc-writer) ─
WRITER_SKILL = p(TEMPLATE, "skills/doc-writer/SKILL.md")
WRITER_CLAUDE = p(TEMPLATE, ".claude/agents/doc-writer-agent.md")
WRITER_CODEX = p(TEMPLATE, ".codex/agents/doc-writer-agent.toml")
WRITER_RULE = p(TEMPLATE, ".claude/rules/doc-writer.md")
WRITER_INSTALLED = [(WRITER_SKILL, ".claude/skills/doc-writer/SKILL.md"), (WRITER_SKILL, ".agents/skills/doc-writer/SKILL.md"),
                    (WRITER_CLAUDE, ".claude/agents/doc-writer-agent.md"), (WRITER_CODEX, ".codex/agents/doc-writer-agent.toml"),
                    (WRITER_RULE, ".claude/rules/doc-writer.md"), (WRITER_RULE, ".agents/rules/doc-writer.md")]
AGY_HEADER = b"---\ntrigger: always_on\n---\n\n"


def installed_as(src, rel, T):
    """Installed copy equals its source; an Antigravity rule is the source behind the always_on trigger header."""
    want = read(src)
    if rel.startswith(".agents/rules/") and want is not None:
        want = AGY_HEADER + want
    return want is not None and want == read(p(T, rel))


def frontmatter(path):
    """Top-level `key: value` pairs of a Markdown file's YAML frontmatter."""
    lines = (cat(path) or "").split("\n")
    if not lines or lines[0] != "---":
        return {}
    out = {}
    for line in lines[1:]:
        if line == "---":
            break
        if ":" in line and not line.startswith((" ", "\t")):
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def toml_strings(path):
    """Top-level `key = "value"` pairs of a flat TOML file (Python 3.9 has no tomllib)."""
    out = {}
    for line in (cat(path) or "").split("\n"):
        m = re.match(r'^([A-Za-z_]+)\s*=\s*"(.*)"\s*$', line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def writer_target():
    if "writer_t" not in S:
        S["writer_t"] = S["box"].mkdtemp()
        git_init(S["writer_t"])
        write(p(S["writer_t"], ".codex/config.toml"), "user-setting = true\n")
        write(p(S["writer_t"], ".claude/agents/custom-agent.md"), "keep-custom\n")
        S["writer_rc"] = install(S["writer_t"], log=root("writer-first.log"))[0]
    return S["writer_t"]


@case("doc-writer install succeeds")
def _(t):
    writer_target()
    t.assertEqual(0, S["writer_rc"])


for _src, _rel in WRITER_INSTALLED:
    case("doc-writer installs %s from its source" % _rel)(
        lambda t, src=_src, rel=_rel: t.assertTrue(installed_as(src, rel, writer_target()), rel))


@case("doc-writer skill requests native medium effort only on explicit invocation")
def _(t):
    fm = frontmatter(WRITER_SKILL)
    t.assertEqual("doc-writer", fm.get("name"))
    t.assertEqual("medium", fm.get("effort"))
    t.assertEqual("true", fm.get("disable-model-invocation"))


@case("Claude doc-writer-agent is Sonnet, medium, local document tools only")
def _(t):
    fm = frontmatter(WRITER_CLAUDE)
    t.assertEqual("doc-writer-agent", fm.get("name"))
    t.assertTrue(fm.get("description"))
    t.assertEqual("sonnet", fm.get("model"))
    t.assertEqual("medium", fm.get("effort"))
    t.assertEqual(["Edit", "Glob", "Grep", "Read", "Write"], sorted(x.strip() for x in fm.get("tools", "").split(",")))


@case("Codex doc-writer-agent is gpt-6.1-terra, medium, with developer instructions")
def _(t):
    kv = toml_strings(WRITER_CODEX)
    t.assertEqual("doc-writer-agent", kv.get("name"))
    t.assertTrue(kv.get("description"))
    t.assertEqual("gpt-6.1-terra", kv.get("model"))
    t.assertEqual("medium", kv.get("model_reasoning_effort"))
    t.assertTrue(has(WRITER_CODEX, "developer_instructions = '''"))


@case("doc-writer rule points only at files the install delivers")
def _(t):
    refs = re.findall(r"`([^`\s]+\.md)`", cat(WRITER_RULE) or "")
    t.assertTrue(refs)
    for ref in refs:
        t.assertTrue(os.path.isfile(p(writer_target(), ref)), ref)


@case("doc-writer reinstall keeps copies, other agents and user settings")
def _(t):
    T = writer_target()
    t.assertEqual(0, install(T, log=root("writer-second.log"))[0])
    for src, rel in WRITER_INSTALLED:
        t.assertTrue(installed_as(src, rel, T), rel)
    for agent in ["doc-updater-agent", "git-commit-writer-agent"]:
        t.assertTrue(cmp(p(TEMPLATE, ".claude/agents", agent + ".md"), p(T, ".claude/agents", agent + ".md")))
        t.assertTrue(cmp(p(TEMPLATE, ".codex/agents", agent + ".toml"), p(T, ".codex/agents", agent + ".toml")))
    t.assertEqual("keep-custom", cat(p(T, ".claude/agents/custom-agent.md")))
    t.assertEqual("user-setting = true", cat(p(T, ".codex/config.toml")))


class AgentsDirTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        S.clear()
        S["box"] = Sandbox()
        S["fake_npx_dir"] = os.path.dirname(fake_npx(S["box"].path("npx-bin")))
        S["fail_readlink_dir"] = os.path.dirname(fake_readlink(S["box"].path("readlink-failure")))
        S["fail_rm_dir"] = os.path.dirname(fake_rm(S["box"].path("remove-failure")))
        S["carried"] = []

    @classmethod
    def tearDownClass(cls):
        S["box"].close()


for _n, (_desc, _fn) in enumerate(CASES, 1):
    def _method(self, fn=_fn):
        # A check carried from the previous case must not stop this case's own setup.
        failed, S["carried"] = S["carried"], []
        try:
            fn(self)
        except self.failureException as e:
            failed.append(str(e))
        if failed:
            self.fail("\n".join(failed))
    _method.__doc__ = _desc
    _method.__name__ = "test_%03d" % _n
    setattr(AgentsDirTests, _method.__name__, _method)

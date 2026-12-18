"""Checks the GitHub entry skills and the installer's guidance retirement.

Cases run in the original order in one class and share its state (targets installed once and examined by several
cases, as the Bash file did). Checks the Bash file printed only on failure sit in the method of the case they precede
(design D2): before the case's own assertion when they came before it, or, registered with case.after, at the start of
the next case when they followed one.
"""
import fnmatch
import functools
import glob
import hashlib
import os
import re
import shutil
import stat
import subprocess
import tempfile
import types
import unittest

from repocases import ROOT, TEMPLATE, Cases, install, new_target, run

COMMON = TEMPLATE
ISSUE_SKILL = os.path.join(COMMON, "skills", "repo-issue")
PR_SKILL = os.path.join(COMMON, "skills", "repo-pr")
LEGACY = "scripts/github/check-identity.sh"
LEGACY_REV = "5348897"  # the only revision that shipped the retired script
MANAGED = ["docs/agent-protocol.md", "docs/openspec-workflow.md"]
GUIDANCE_PATHS = [
    ".claude/rules/github-handoff.md", ".agents/rules/github-handoff.md",
    ".claude/rules/repo-handoff.md", ".agents/rules/repo-handoff.md",
    "docs/github-handoff.md", "docs/diagrams/github-handoff.svg",
    "docs/repo-handoff.md", "docs/diagrams/repo-handoff.svg",
    "docs/repo-handoff/README.md", "docs/repo-handoff/diagrams/repo-handoff.svg",
]
IDENTITY_LINK = ".claude/agents/git-commit-writer.md"
RULES = sorted(os.path.basename(p) for p in glob.glob(os.path.join(COMMON, ".claude", "rules", "*.md")))
BASH = shutil.which("bash")
S = types.SimpleNamespace()
case = Cases()


# ── helpers ───────────────────────────────────────────────────────────────────
def p(*parts):
    return os.path.join(*parts)


def read(path):
    """The file's bytes, or None when it cannot be read."""
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data.encode() if isinstance(data, str) else data)


def cmp(a, b):
    """cmp -s: both readable and byte-identical."""
    x, y = read(a), read(b)
    return x is not None and x == y


def cmp_antigravity_rule(src, dst):
    """dst matches src with Antigravity's trigger: always_on YAML frontmatter prepended."""
    data = read(src)
    return data is not None and same_bytes(b"---\ntrigger: always_on\n---\n\n" + data, dst)


def same_bytes(data, path):
    """<producer> | cmp -s - <path>"""
    return data is not None and data == read(path)


def has(path, text):
    """grep -Fq: the file holds the fixed string."""
    data = read(path)
    return data is not None and text.encode() in data


def gone(path):
    """[[ ! -e && ! -L ]]"""
    return not os.path.lexists(path)


def sum1(path):
    data = read(path)
    return "" if data is None else hashlib.sha1(data).hexdigest()


def mode(path):
    """stat -L -c %a"""
    return "%o" % (os.stat(path).st_mode & 0o7777)


def samefile(a, b):
    """[[ a -ef b ]]"""
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def log_of(t):
    data = read(p(t, "..", "install.log"))
    return "" if data is None else data.decode("utf-8", "surrogateescape")


def log_lines(t, fixed):
    """log_of | grep -F fixed"""
    return [line for line in log_of(t).split("\n") if fixed in line]


def mkdirs(*paths):
    for d in paths:
        os.makedirs(d, exist_ok=True)


def chmod_x(path):
    os.chmod(path, os.stat(path).st_mode | 0o111)


def is_exec(path):
    """[[ -x ]]"""
    return os.path.isfile(path) and os.access(path, os.X_OK)


def physical(path, up=False):
    """$(cd -P -- path [&& cd -P ..] && printf '%q' "$PWD")"""
    script = 'cd -P -- "$1" %s&& printf %%q "$PWD"' % ("&& cd -P .. " if up else "")
    done = subprocess.run([BASH, "-c", script, "_", path], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL)
    return done.stdout.decode("utf-8", "surrogateescape").rstrip("\n")


def out_rc(argv, cwd):
    """$(cmd 2>&1; echo "rc=$?")"""
    done = subprocess.run(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return (done.stdout.decode("utf-8", "surrogateescape") + "rc=%d" % done.returncode).rstrip("\n")


def dir_equal(a, b, exclude=()):
    """diff -r [--exclude=name] a b: the same entries, and the same bytes in each file."""
    try:
        ea = sorted(n for n in os.listdir(a) if n not in exclude)
        eb = sorted(n for n in os.listdir(b) if n not in exclude)
    except OSError:
        return False
    if ea != eb:
        return False
    for n in ea:
        x, y = p(a, n), p(b, n)
        if os.path.isdir(x) and os.path.isdir(y):
            if not dir_equal(x, y, exclude):
                return False
        elif os.path.isdir(x) or os.path.isdir(y) or not cmp(x, y):
            return False
    return True


def copytree(src, dst):
    """cp -R src dst (dst absent): symbolic links inside are copied as links."""
    shutil.copytree(src, dst, symlinks=True)


@functools.lru_cache(maxsize=None)
def shipped_at(order, path):
    """The content of the newest or oldest version of a template source path on main, or None."""
    log = run(["git", "-C", ROOT, "log", *(["--reverse"] if order == "oldest" else []), "--format=%H", "main", "--", path])
    for c in log.out.split():
        if run(["git", "-C", ROOT, "cat-file", "-e", "%s:%s" % (c, path)]).rc == 0:
            return subprocess.run(["git", "-C", ROOT, "show", "%s:%s" % (c, path)], stdout=subprocess.PIPE).stdout
    return None


def put(path, order, src):
    """Write the shipped version of src to path (empty when none); true when a version was found."""
    data = shipped_at(order, src)
    write(path, data or b"")
    return data is not None


def target():
    return new_target(S.tmp)


def ok_install(t, target_dir, msg, env=None):
    t.assertEqual(0, install(target_dir, env), msg)


# ── 1.2 Retired identity script: not shipped, not required, not called ───────
@case("template no longer ships %s" % LEGACY)
def _(t):
    t.assertFalse(os.path.exists(p(COMMON, LEGACY)))


# ── 4.1 Managed delivery and legacy script retirement ────────────────────────
KEEP = ["scripts/github/local-helper.sh", "scripts/own.sh", "docs/diagrams/own.svg", "work-items/WI-20260101-keep/README.md",
        ".git/config"]


def keep_sum(T):
    """cat <files> 2>/dev/null | shasum"""
    return hashlib.sha1(b"".join(read(p(T, f)) or b"" for f in KEEP)).hexdigest()


def managed_setup():
    T = S.t41 = target()
    write(p(T, "scripts/github/local-helper.sh"), "own helper\n")
    write(p(T, "scripts/own.sh"), "own script\n")
    write(p(T, "docs/diagrams/own.svg"), "<svg/>\n")
    write(p(T, "work-items/WI-20260101-keep/README.md"), "record\n")
    run(["git", "-C", T, "config", "credential.helper", "store --file=/home/u/FAKE_SECRET_INSTALL_TEST"])
    S.keep_before = keep_sum(T)
    install(T)


for _i, _p in enumerate(GUIDANCE_PATHS):
    @case("fresh install omits %s" % _p)
    def _(t, path=_p, first=_i == 0):
        if first:
            managed_setup()
        t.assertTrue(gone(p(S.t41, path)))
for _name in ["repo-issue", "repo-pr", "change-design-review", "change-impl-review"]:
    for _provider in [".claude", ".agents"]:
        @case("fresh install delivers %s/skills/%s" % (_provider, _name))
        def _(t, name=_name, provider=_provider):
            t.assertTrue(cmp(p(COMMON, "skills", name, "SKILL.md"), p(S.t41, provider, "skills", name, "SKILL.md")))
for _name in ["repo-issue-agent", "repo-pr-agent"]:
    for _p in [".claude/agents/%s.md" % _name, ".codex/agents/%s.toml" % _name]:
        @case("fresh install delivers %s" % _p)
        def _(t, path=_p):
            t.assertTrue(cmp(p(COMMON, path), p(S.t41, path)))
for _f in MANAGED:
    @case("first install delivers %s" % _f)
    def _(t, f=_f):
        t.assertTrue(cmp(p(COMMON, f), p(S.t41, f)))


@case("fresh install does not deliver the retired script")
def _(t):
    t.assertFalse(os.path.exists(p(S.t41, LEGACY)))


for _i, _f in enumerate(MANAGED):
    @case("re-install refreshes edited %s" % _f)
    def _(t, f=_f, first=_i == 0):
        if first:
            for m in MANAGED:
                if os.path.isfile(p(S.t41, m)):
                    write(p(S.t41, m), "local edit\n")
            install(S.t41)
        t.assertTrue(cmp(p(COMMON, f), p(S.t41, f)))


@case("a further install is idempotent")
def _(t):
    def sums():
        return "\n".join(s for s in (sum1(p(S.t41, f)) for f in MANAGED) if s)
    before = sums()
    install(S.t41)
    t.assertEqual(before, sums())
    t.assertNotEqual("", before)


@case("unrelated scripts, diagrams, Work Items and credential config preserved")
def _(t):
    t.assertEqual(S.keep_before, keep_sum(S.t41))


@case("installer output carries no credential configuration")
def _(t):
    t.assertIsNone(re.search("FAKE_SECRET_INSTALL_TEST", log_of(S.t41)))


# The retired script is a managed artifact: remove it (a modified copy: tests/installer/test_retired_cleanup.py).
@case("unmodified legacy script is removed")
def _(t):
    T = S.tleg = target()
    write(p(T, LEGACY), S.identity_shipped)
    chmod_x(p(T, LEGACY))
    write(p(T, "scripts/github/local-helper.sh"), "own helper\n")
    install(T)
    t.assertFalse(os.path.exists(p(T, LEGACY)))


@case("neighbouring project script survives the removal")
def _(t):
    t.assertTrue(os.path.isfile(p(S.tleg, "scripts/github/local-helper.sh")))


@case("removal is reported")
def _(t):
    t.assertTrue(any(re.search("removed retired %s" % LEGACY, line) for line in log_of(S.tleg).split("\n")))


@case("both empty identity script parents are removed")
def _(t):
    T = target()
    write(p(T, LEGACY), S.identity_shipped)
    install(T)
    t.assertFalse(os.path.exists(p(T, "scripts/github")) or os.path.exists(p(T, "scripts")))


# 3.1 retired identity symlinks
for _link in ["scripts", "scripts/github", LEGACY]:
    @case("identity symlink at %s keeps its target" % _link)
    def _(t, link=_link):
        T = S.tid = target()
        S.outside = T + "/../identity-outside"
        mkdirs(os.path.dirname(p(T, link)), p(S.outside, "scripts/github"))
        write(p(S.outside, LEGACY), S.identity_shipped)
        os.symlink(p(S.outside, link), p(T, link))
        ok_install(t, T, "installer succeeds with identity symlink at %s" % link)
        t.assertEqual(p(S.outside, link), os.readlink(p(T, link)))

    @case("identity symlink at %s preserves destination bytes" % _link)
    def _(t):
        t.assertTrue(same_bytes(S.identity_shipped, p(S.outside, LEGACY)))

    @case("identity symlink at %s is reported" % _link)
    def _(t, link=_link):
        t.assertTrue(has(p(S.tid, "..", "install.log"), "left %s in place: %s is a symlink" % (LEGACY, link)))

# F-01 referenced identity cleanup paths
CASE_ALIAS = "scripts/github/CHECK-IDENTITY.SH"
CASE_ALIAS_SKIP = "identity case alias on a case-sensitive volume"
for _ref in [LEGACY, "scripts/github", CASE_ALIAS]:
    def _skip_alias(t, ref):
        if ref == CASE_ALIAS and S.alias_skipped:
            t.skipTest(CASE_ALIAS_SKIP)

    @case("symlink to %s keeps its exact destination" % _ref)
    def _(t, ref=_ref):
        T = S.tref = target()
        mkdirs(p(T, "scripts/github"), p(T, ".claude/agents"))
        write(p(T, LEGACY), S.identity_shipped)
        chmod_x(p(T, LEGACY))
        S.alias_skipped = ref == CASE_ALIAS and not samefile(p(T, LEGACY), p(T, CASE_ALIAS))
        _skip_alias(t, ref)
        os.symlink("../../" + ref, p(T, IDENTITY_LINK))
        ok_install(t, T, "installer succeeds with a symlink to %s" % ref)
        t.assertEqual("../../" + ref, os.readlink(p(T, IDENTITY_LINK)))

    if _ref != "scripts/github":
        _cleanup = LEGACY

        @case("symlink to %s keeps the shipped identity bytes" % _ref)
        def _(t, ref=_ref):
            _skip_alias(t, ref)
            t.assertTrue(same_bytes(S.identity_shipped, p(S.tref, IDENTITY_LINK)))
    else:
        _cleanup = _ref

        @case("referenced scripts/github directory survives")
        def _(t):
            T = S.tref
            t.assertTrue(os.path.isdir(p(T, IDENTITY_LINK)) and os.path.isdir(p(T, "scripts/github"))
                         and not os.path.islink(p(T, "scripts/github")))

        @case("ordinary identity script inside the referenced directory is removed")
        def _(t):
            t.assertTrue(gone(p(S.tref, LEGACY)))

    @case("warning identifies %s and %s for %s" % (_cleanup, IDENTITY_LINK, _ref))
    def _(t, ref=_ref, cleanup=_cleanup):
        _skip_alias(t, ref)
        t.assertTrue(has(p(S.tref, "..", "install.log"), "left %s in place: it is needed by symlink %s." % (cleanup, IDENTITY_LINK)))

# r03/F-03 hardlinked cleanup paths
HARDLINK_CLEANUP = [".claude/agents/doc-updater.md", ".agents/rules/openspec-commits.md", LEGACY, "openspec/.entropy-state"]


@case("installer succeeds with hardlinked cleanup paths")
def _(t):
    T = S.thl = target()
    mkdirs(p(T, ".claude/agents"), p(T, ".agents/rules"), p(T, "scripts/github"), p(T, "openspec"))
    write(p(T, ".claude/agents/local-note"), S.identity_shipped)
    os.symlink("local-note", p(T, IDENTITY_LINK))
    for path in HARDLINK_CLEANUP:
        os.link(p(T, ".claude/agents/local-note"), p(T, path))
    t.assertEqual(0, install(T))


for _path in HARDLINK_CLEANUP:
    @case("hardlinked cleanup path %s is removed" % _path)
    def _(t, path=_path):
        t.assertTrue(gone(p(S.thl, path)))


@case("symlink to the kept hardlink name keeps its exact destination")
def _(t):
    t.assertEqual("local-note", os.readlink(p(S.thl, IDENTITY_LINK)))


@case("symlink to the kept hardlink name keeps the shipped bytes")
def _(t):
    t.assertTrue(same_bytes(S.identity_shipped, p(S.thl, IDENTITY_LINK)))


@case("no dependency warning for distinct hardlink names")
def _(t):
    t.assertFalse(has(p(S.thl, "..", "install.log"), "it is needed by symlink"))


# r04/F-01 Unicode aliases of cleanup paths. Columns: locale, cleanup path, alias basename, optional same-parent
# hardlink role.
UNICODE_ALIAS_CASES = [
    ("C", LEGACY, "chec\u212a-identity.sh", ""),  # KELVIN SIGN
    ("C", LEGACY, "check-identity.ſh", ""),
    ("en_US.UTF-8", LEGACY, "check-identity.ſh", ""),
    ("C", ".claude/rules/openspec-commits.md", "openspec-commitſ.md", ""),
    ("C", ".agents/rules/openspec-commits.md", "openspec-commitſ.md", ""),
    ("C", "openspec/.entropy-state", ".entropy-ſtate", ""),
    ("C", LEGACY, "check-identity.ſh", "sibling"),
    ("C", LEGACY, "local-noteſ.sh", "referent"),
]
for _row in UNICODE_ALIAS_CASES:
    _loc, _cleanup, _alias, _role = _row
    _name = "r04/F-01 %s %s via %s%s" % (_loc, _cleanup, _alias, " (%s hardlink)" % _role if _role else "")
    _key = _name

    def _skip_row(t, key):
        if S.unicode_skip.get(key):
            t.skipTest(S.unicode_skip[key])

    @case("%s installer succeeds" % _name)
    def _(t, loc=_loc, cleanup=_cleanup, alias=_alias, role=_role, name=_name):
        S.unicode_skip[name] = None
        if loc != "C" and run(["locale", "charmap"], env=dict(os.environ, LC_ALL=loc)).out != "UTF-8":
            S.unicode_skip[name] = "%s (locale unavailable)" % name
            t.skipTest(S.unicode_skip[name])
        T = S.tuni = target()
        parent = cleanup.rsplit("/", 1)[0]
        S.fixture = S.unicode_payload if cleanup != LEGACY else S.identity_file
        mkdirs(p(T, parent), p(T, IDENTITY_LINK.rsplit("/", 1)[0]))
        shutil.copyfile(S.fixture, p(T, cleanup))
        referent = cleanup
        S.sibling = None
        if role:
            S.sibling = parent + "/local-notes.sh"
            os.link(p(T, cleanup), p(T, S.sibling))
            if role == "referent":
                referent = S.sibling
        if not samefile(p(T, referent), p(T, parent, alias)):
            S.unicode_skip[name] = "%s (alias unavailable on fixture volume)" % name
            t.skipTest(S.unicode_skip[name])
        S.destination = "../../%s/%s" % (parent, alias)
        os.symlink(S.destination, p(T, IDENTITY_LINK))
        t.assertEqual(0, install(T, dict(os.environ, LC_ALL=loc)))

    @case("%s keeps the exact link target" % _name)
    def _(t, key=_key):
        _skip_row(t, key)
        t.assertEqual(S.destination, os.readlink(p(S.tuni, IDENTITY_LINK)))

    @case("%s keeps the linked bytes" % _name)
    def _(t, key=_key):
        _skip_row(t, key)
        t.assertTrue(cmp(S.fixture, p(S.tuni, IDENTITY_LINK)))

    if _role == "referent":
        @case("%s removes the separate cleanup name" % _name)
        def _(t, key=_key, cleanup=_cleanup):
            _skip_row(t, key)
            t.assertTrue(gone(p(S.tuni, cleanup)))

        @case("%s has no dependency warning" % _name)
        def _(t, key=_key, cleanup=_cleanup):
            _skip_row(t, key)
            t.assertFalse(has(p(S.tuni, "..", "install.log"), "left %s in place: it is needed by symlink" % cleanup))
    else:
        @case("%s keeps the cleanup entry" % _name)
        def _(t, key=_key, cleanup=_cleanup):
            _skip_row(t, key)
            t.assertTrue(cmp(S.fixture, p(S.tuni, cleanup)))

        if _role == "sibling":
            @case("%s preserves the distinct hardlink" % _name)
            def _(t, key=_key, cleanup=_cleanup):
                _skip_row(t, key)
                t.assertTrue(samefile(p(S.tuni, cleanup), p(S.tuni, S.sibling)))

        @case("%s warning names %s and %s" % (_name, _cleanup, IDENTITY_LINK))
        def _(t, key=_key, cleanup=_cleanup):
            _skip_row(t, key)
            t.assertTrue(has(p(S.tuni, "..", "install.log"), "left %s in place: it is needed by symlink %s." % (cleanup, IDENTITY_LINK)))

for _skill in ["repo-issue", "repo-pr"]:
    @case("%s and its cases reach both skill directories" % _skill)
    def _(t, skill=_skill):
        T = target()
        install(T)
        src = p(COMMON, "shared-scripts", "resolve-repo")
        t.assertTrue(dir_equal(p(COMMON, "skills", skill), p(T, ".claude/skills", skill), ("resolve-repo",)))
        t.assertTrue(dir_equal(p(COMMON, "skills", skill), p(T, ".agents/skills", skill), ("resolve-repo",)))
        t.assertTrue(cmp(src, p(T, ".claude/skills", skill, "scripts/resolve-repo")))
        t.assertTrue(cmp(src, p(T, ".agents/skills", skill, "scripts/resolve-repo")))


# ── 4.2 This repository no longer carries the retired script ──────────────────
# (Installed copies matching their sources: tests/installer/test_installed_sync.py.)
@case("repository no longer carries the retired script")
def _(t):
    t.assertFalse(os.path.exists(p(ROOT, LEGACY)))


# ── simplify-post-format-and-trailers: SPT-3 installer never writes the override file ──
@case("first install creates no docs/agent-trailers.md")
def _(t):
    S.ot = target()
    install(S.ot)
    t.assertFalse(os.path.exists(p(S.ot, "docs/agent-trailers.md")))


@case("reinstall leaves an existing override unchanged")
def _(t):
    write(p(S.ot, "docs/agent-trailers.md"),
          "# Trailers\n\n```text\nCo-Authored-By: {tool}\nAI-Assisted-By: {model}\nTeam: platform\n```\n")
    before = sum1(p(S.ot, "docs/agent-trailers.md"))
    install(S.ot)
    t.assertEqual(before, sum1(p(S.ot, "docs/agent-trailers.md")))


# ── neutralize-repo-skills 1.1 (a): entries install under the new names ──────
def front_name(path):
    """The name: value in the frontmatter (awk '/^---$/{c++; next} c==1 && /^name:/ ...')."""
    data = read(path)
    if data is None:
        return ""
    c = 0
    for line in data.decode("utf-8", "surrogateescape").split("\n"):
        if line == "---":
            c += 1
            continue
        if c == 1 and line.startswith("name:"):
            return re.sub(r"^name: *", "", line)
    return ""


for _i, _s in enumerate(["repo-issue", "repo-pr"]):
    for _j, _root in enumerate([".claude/skills", ".agents/skills"]):
        @case("%s/%s installed with name %s" % (_root, _s, _s))
        def _(t, s=_s, root=_root, first=_i == 0 and _j == 0):
            if first:
                S.nt = target()
                install(S.nt)
            f = p(S.nt, root, s, "SKILL.md")
            t.assertTrue(os.path.isfile(f))
            t.assertEqual(s, front_name(f))
for _a in ["repo-issue-agent", "repo-pr-agent"]:
    @case(".claude/agents/%s.md named %s" % (_a, _a))
    def _(t, a=_a):
        t.assertEqual(a, front_name(p(S.nt, ".claude/agents", a + ".md")))

    @case(".codex/agents/%s.toml named %s" % (_a, _a))
    def _(t, a=_a):
        data = read(p(S.nt, ".codex/agents", a + ".toml")) or b""
        t.assertTrue(any(line.startswith('name = "%s"' % a) for line in data.decode().split("\n")))


@case("installed instruction and workflow links resolve")
def _(t):
    """Validate links from the installed root instructions and shared workflow."""
    NT, chain_bad = S.nt, []
    for f in ["AGENTS.md", "docs/agent-protocol.md", "docs/openspec-workflow.md"]:
        if not os.path.isfile(p(NT, f)):
            chain_bad.append("%s(missing)" % f)
            continue
        lines = read(p(NT, f)).decode("utf-8", "surrogateescape").split("\n")
        for line in lines:
            for m in re.finditer(r"\]\([^)]+\)", line):
                link = m.group(0)[2:-1].split(" ", 1)[0]
                if not link or link.startswith(("http", "#", "mailto:")):
                    continue
                link = link.split("#", 1)[0]
                if not os.path.exists("%s/%s/%s" % (NT, os.path.dirname(f) or ".", link)):
                    chain_bad.append("%s→%s" % (f, link))
            for m in re.finditer(r"`(docs|work-items)/[^` ]+\.(md|svg)`", line):
                link = m.group(0).replace("`", "")
                if not os.path.exists("%s/%s" % (NT, link)):
                    chain_bad.append("%s→%s" % (f, link))
        entries = {m.group(0).replace("`", "") for line in lines
                   for m in re.finditer(r"`((github|repo)-(issue|pr)(-agent)?|change-(design|impl)-review)`", line)}
        for e in sorted(entries):
            if not (os.path.isdir(p(NT, ".claude/skills", e)) or os.path.isfile(p(NT, ".claude/agents", e + ".md"))):
                chain_bad.append("%s→%s" % (f, e))
    t.assertEqual([], chain_bad)


# ── neutralize-repo-skills 1.2 (b): every caller names an installed entry ────
ENTRY_RE = re.compile(r"(^|[^A-Za-z0-9_/-])(github|repo)-(issue|pr)(-agent)?([^A-Za-z0-9_-]|$)")


def entry_names(path):
    """grep -oE "$ENTRY_RE" | grep -oE '(github|repo)-(issue|pr)(-agent)?' | sort -u"""
    names = set()
    for line in read(path).decode("utf-8", "surrogateescape").split("\n"):
        for m in ENTRY_RE.finditer(line):
            names.update(x.group(0) for x in re.finditer(r"(github|repo)-(issue|pr)(-agent)?", m.group(0)))
    return sorted(names)


@case("every Issue/PR entry a caller names is installed")
def _(t):
    NT, callers_bad = S.nt, []

    def installed_entry(e):
        return os.path.isfile(p(NT, ".claude/skills", e, "SKILL.md")) or os.path.isfile(p(NT, ".claude/agents", e + ".md"))
    for top in [".claude/skills", ".agents/skills", ".claude/agents", ".codex/agents"]:
        for d, _, files in os.walk(p(NT, top)):
            for n in files:
                f = p(d, n)
                if stat.S_ISREG(os.lstat(f).st_mode) and any(fnmatch.fnmatchcase(n, g) for g in ("*.md", "*.toml", "*.yaml")):
                    callers_bad += ["%s→%s" % (os.path.relpath(f, NT), e) for e in entry_names(f) if not installed_entry(e)]
    callers_bad += ["roles.example.yaml→%s" % e for e in entry_names(p(COMMON, "skills/agent-handoff/roles.example.yaml"))
                    if not installed_entry(e)]
    t.assertEqual([], callers_bad)


# ── neutralize-repo-skills 2.1: single-file retirement ──
SRC_AGENT_PR = "template/common/.claude/agents/github-pr-agent.md"
SRC_AGENT_IS = "template/common/.claude/agents/github-issue-agent.md"
SRC_CODEX_PR = "template/common/.codex/agents/github-pr-agent.toml"
SRC_CODEX_IS = "template/common/.codex/agents/github-issue-agent.toml"
SRC_RULE = "template/common/.claude/rules/github-handoff.md"
SRC_GUIDE = "template/common/docs/github-handoff.md"
SRC_SVG = "template/common/docs/diagrams/github-handoff.svg"


# retire-repo-handoff-guidance: historical copies
def historical_setup(t):
    TG = S.tg = target()
    missing = []
    for path in GUIDANCE_PATHS:
        src = "template/common/" + re.sub(r"^\.agents/", ".claude/", path)
        version = "newest" if path.startswith("docs/repo-handoff/") else "oldest"
        if not put(p(TG, path), version, src):
            missing.append("historical fixture exists for %s" % path)
    write(p(TG, "docs/repo-handoff/team.md"), "team note\n")
    write(p(S.tmp, "team.md"), "team note\n")
    t.assertEqual([], missing)
    ok_install(t, TG, "install over historical guidance succeeds")


for _i, _path in enumerate(GUIDANCE_PATHS):
    @case("upgrade removes shipped %s" % _path)
    def _(t, path=_path, first=_i == 0):
        if first:
            historical_setup(t)
        t.assertFalse(os.path.exists(p(S.tg, path)))

    @case.after
    def _(t, path=_path):
        """原 l.356"""
        t.assertTrue(log_lines(S.tg, "removed retired %s" % path), "upgrade reports removal of %s" % path)


@case.after
def _(t):
    """原 l.358"""
    t.assertTrue(cmp(p(S.tmp, "team.md"), p(S.tg, "docs/repo-handoff/team.md")), "sibling of retired guide is preserved")


# retire-repo-handoff-guidance: local copies and repeat install
def local_copies_setup():
    TG = S.tg = target()
    tmp = S.tmp
    put(p(TG, ".claude/rules/repo-handoff.md"), "newest", "template/common/.claude/rules/repo-handoff.md")
    mkdirs(p(TG, ".agents/rules"), p(TG, "docs/diagrams"), p(tmp, "guidance-outside/diagrams"))
    write(p(tmp, "agents-repo-rule"), "custom Antigravity repo rule\n")
    write(p(tmp, "agents-github-rule"), "custom Antigravity GitHub rule\n")
    write(p(tmp, "claude-github-rule"), "custom Claude GitHub rule\n")
    shutil.copyfile(p(tmp, "agents-repo-rule"), p(TG, ".agents/rules/repo-handoff.md"))
    shutil.copyfile(p(tmp, "agents-github-rule"), p(TG, ".agents/rules/github-handoff.md"))
    shutil.copyfile(p(tmp, "claude-github-rule"), p(TG, ".claude/rules/github-handoff.md"))
    put(p(TG, "docs/repo-handoff.md"), "newest", "template/common/docs/repo-handoff.md")
    chmod_x(p(TG, "docs/repo-handoff.md"))
    put(p(tmp, "guidance-outside/README.md"), "newest", "template/common/docs/repo-handoff/README.md")
    put(p(tmp, "guidance-outside/diagrams/repo-handoff.svg"), "newest", "template/common/docs/repo-handoff/diagrams/repo-handoff.svg")
    put(p(tmp, "old-guidance.svg"), "newest", "template/common/docs/diagrams/github-handoff.svg")
    os.symlink(p(tmp, "guidance-outside"), p(TG, "docs/repo-handoff"))
    os.symlink(p(tmp, "old-guidance.svg"), p(TG, "docs/diagrams/github-handoff.svg"))
    write(p(tmp, "AGENTS.md"), "Read docs/agent-protocol.md and [old guide](docs/repo-handoff/).\n")
    write(p(tmp, "AGENTS.override.md"), "Read docs/agent-protocol.md and [old guide](docs/repo-handoff/README.md#intro).\n")


LOCAL_PATHS = [".agents/rules/repo-handoff.md", ".agents/rules/github-handoff.md", ".claude/rules/github-handoff.md",
               "docs/repo-handoff.md"]
for _r, _root in enumerate(["AGENTS.md", "AGENTS.override.md"]):
    for _i, _path in enumerate(LOCAL_PATHS):
        @case("custom or changed %s is removed on %s install" % (_path, _root))
        def _(t, path=_path, root=_root, first=_i == 0, setup=_r == 0 and _i == 0):
            if setup:
                local_copies_setup()
            if first:
                shutil.copyfile(p(S.tmp, root), p(S.tg, root))
                ok_install(t, S.tg, "install preserves local guidance")
                t.assertFalse(os.path.exists(p(S.tg, ".claude/rules/repo-handoff.md")),
                              "shipped Claude rule beside custom Antigravity rule is removed")
            t.assertFalse(os.path.exists(p(S.tg, path)))

    @case.after
    def _(t):
        """原 l.387–394"""
        TG = S.tg
        t.assertTrue(os.path.islink(p(TG, "docs/repo-handoff")) and os.path.islink(p(TG, "docs/diagrams/github-handoff.svg"))
                     and same_bytes(shipped_at("newest", "template/common/docs/repo-handoff/README.md"),
                                    p(TG, "docs/repo-handoff/README.md"))
                     and same_bytes(shipped_at("newest", "template/common/docs/repo-handoff/diagrams/repo-handoff.svg"),
                                    p(TG, "docs/repo-handoff/diagrams/repo-handoff.svg"))
                     and same_bytes(shipped_at("newest", "template/common/docs/diagrams/github-handoff.svg"),
                                    p(TG, "docs/diagrams/github-handoff.svg")),
                     "symlinks and guidance reached through them are preserved")
        for path in ["docs/diagrams/github-handoff.svg", "docs/repo-handoff/README.md",
                     "docs/repo-handoff/diagrams/repo-handoff.svg"]:
            t.assertTrue([line for line in log_lines(TG, "left %s in place" % path) if "guidance is retired" in line],
                         "linked %s is reported as retired" % path)

    @case.after
    def _(t, root=_root):
        """原 l.395–396"""
        t.assertTrue(cmp(p(S.tmp, "AGENTS.md"), p(S.tg, "AGENTS.md")) and cmp(p(S.tmp, root), p(S.tg, root)),
                     "root instructions are preserved byte for byte")

    @case("only the stale reference from the active %s is reported" % _root)
    def _(t, root=_root):
        expected_ref = "docs/repo-handoff/README.md" if root == "AGENTS.override.md" else "docs/repo-handoff/"
        t.assertEqual("⚠️  %s still references retired handoff guidance: %s" % (root, expected_ref),
                      "\n".join(log_lines(S.tg, "still references retired handoff guidance:")))


@case("backup filename in active override does not trigger retirement warning")
def _(t):
    TG = S.tg
    write(p(S.tmp, "AGENTS.override.md"), "Read docs/agent-protocol.md and [backup](docs/repo-handoff/README.md.bak).\n"
          "See [copy](docs/repo-handoff/README.md:copy) as well.\n"
          'See [literal filename](docs/repo-handoff/README.md. "backup") too.\n')
    shutil.copyfile(p(S.tmp, "AGENTS.override.md"), p(TG, "AGENTS.override.md"))
    write(p(TG, "docs/repo-handoff/README.md.bak"), "local backup\n")
    write(p(TG, "docs/repo-handoff/README.md:copy"), "local copy\n")
    write(p(TG, "docs/repo-handoff/README.md."), "local backup with a trailing dot\n")
    ok_install(t, TG, "install with active override linking a backup succeeds")
    t.assertEqual([], log_lines(TG, "still references retired handoff guidance:"))


@case.after
def _(t):
    """原 l.413–414"""
    t.assertTrue(cmp(p(S.tmp, "AGENTS.md"), p(S.tg, "AGENTS.md"))
                 and cmp(p(S.tmp, "AGENTS.override.md"), p(S.tg, "AGENTS.override.md")),
                 "instructions with backup pointer are preserved byte for byte")


for _root in ["AGENTS.md", "AGENTS.override.md"]:
    for _i, _sentence in enumerate(["Read docs/repo-handoff/README.md.", "請先看 @docs/repo-handoff/README.md。"]):
        @case("prose reference in %s is reported for %s" % (_root, _sentence))
        def _(t, root=_root, sentence=_sentence, first=_i == 0):
            if first:
                S.tg = target()
                if root == "AGENTS.override.md":
                    write(p(S.tg, "AGENTS.md"), "[inactive](docs/github-handoff.md)\n")
            write(p(S.tg, root), sentence + "\n")
            ok_install(t, S.tg, "install succeeds for prose in %s" % root)
            reference = ("@" if "@docs/" in sentence else "") + "docs/repo-handoff/README.md"
            t.assertEqual("⚠️  %s still references retired handoff guidance: %s" % (root, reference),
                          "\n".join(log_lines(S.tg, "still references retired handoff guidance:")))

        @case.after
        def _(t, root=_root, sentence=_sentence):
            """原 l.428"""
            t.assertTrue(same_bytes((sentence + "\n").encode(), p(S.tg, root)), "%s prose is preserved byte for byte" % root)


def linked_claude_setup():
    TG = S.tg = target()
    linked = p(S.tmp, "linked-claude-rules")
    mkdirs(p(TG, ".claude"), p(TG, ".agents/rules"))
    put(p(linked, "repo-handoff.md"), "newest", "template/common/.claude/rules/repo-handoff.md")
    write(p(linked, "tdd-enforcement.md"), "stale\n")
    write(p(linked, "team.md"), "local\n")
    os.chmod(p(linked, "team.md"), 0o644)
    os.chmod(linked, 0o700)
    os.chmod(p(TG, ".agents/rules"), 0o700)
    os.symlink(linked, p(TG, ".claude/rules"))


for _k, _pass in enumerate(["first", "second"]):
    @case("%s install preserves symlink and original and custom rules" % _pass)
    def _(t, pss=_pass, setup=_k == 0):
        if setup:
            linked_claude_setup()
        TG = S.tg
        ok_install(t, TG, "%s install succeeds with linked Claude rules" % pss)
        t.assertTrue(os.path.islink(p(TG, ".claude/rules")) and not os.path.exists(p(TG, ".agents/rules/repo-handoff.md"))
                     and same_bytes(shipped_at("newest", "template/common/.claude/rules/repo-handoff.md"),
                                    p(TG, ".claude/rules/repo-handoff.md"))
                     and same_bytes(b"local\n", p(TG, ".claude/rules/team.md")))

    @case.after
    def _(t, pss=_pass):
        """原 l.447–448"""
        t.assertTrue([line for line in log_lines(S.tg, "left .claude/rules/repo-handoff.md in place")
                      if ".claude/rules is a symlink" in line], "%s install reports Claude rules symlink ancestor" % pss)

    for _provider in [".claude", ".agents"]:
        @case("%s install preserves mode 0700 for %s/rules" % (_pass, _provider))
        def _(t, provider=_provider):
            t.assertEqual("700", mode(p(S.tg, provider, "rules")))
        for _rule in RULES:
            @case("%s linked install delivers %s/rules/%s" % (_pass, _provider, _rule))
            def _(t, provider=_provider, rule=_rule):
                check = cmp_antigravity_rule if provider == ".agents" else cmp
                t.assertTrue(check(p(COMMON, ".claude/rules", rule), p(S.tg, provider, "rules", rule)))


def log_reports(t, kept, pattern):
    """log_of | grep -F "left <kept> in place" | grep -qE pattern"""
    return any(re.search(pattern, line) for line in log_lines(t, "left %s in place" % kept))


for _lp in [".claude", ".agents"]:
    _real = ".agents" if _lp == ".claude" else ".claude"
    for _k, _pass in enumerate(["first", "second"]):
        for _i, _rule in enumerate(["github-handoff.md", "repo-handoff.md"]):
            @case("%s install preserves %s shared through %s" % (_pass, _rule, _lp))
            def _(t, lp=_lp, real=_real, pss=_pass, rule=_rule, setup=_k == 0 and _i == 0, first=_i == 0):
                if setup:
                    TG = S.tg = target()
                    mkdirs(p(TG, real, "rules"), p(TG, lp))
                    for r in ["github-handoff.md", "repo-handoff.md"]:
                        put(p(TG, real, "rules", r), "newest", "template/common/.claude/rules/" + r)
                    write(p(TG, real, "rules/team.md"), "shared custom rule\n")
                    write(p(TG, real, "rules/tdd-enforcement.md"), "stale\n")
                    os.symlink("../%s/rules" % real, p(TG, lp, "rules"))
                TG = S.tg
                if first:
                    ok_install(t, TG, "%s install succeeds when %s links to %s rules" % (pss, lp, real))
                    t.assertEqual("../%s/rules" % real, os.readlink(p(TG, lp, "rules")), "%s install preserves %s rules link" % (pss, lp))
                    t.assertTrue(same_bytes(b"shared custom rule\n", p(TG, real, "rules/team.md")),
                                 "%s install preserves the shared custom rule" % pss)
                t.assertTrue(same_bytes(shipped_at("newest", "template/common/.claude/rules/" + rule), p(TG, real, "rules", rule)))

            @case.after
            def _(t, lp=_lp, pss=_pass, rule=_rule):
                """原 l.482–485"""
                for provider in [".claude", ".agents"]:
                    t.assertTrue(log_reports(S.tg, "%s/rules/%s" % (provider, rule), "%s/rules is a symlink|needed by symlink %s/rules" % (lp, lp)),
                                 "%s install reports %s/rules/%s with the shared symlink" % (pss, provider, rule))

        @case.after
        def _(t, pss=_pass):
            """原 l.487–490"""
            for rule in RULES:
                t.assertTrue(cmp(p(COMMON, ".claude/rules", rule), p(S.tg, ".claude/rules", rule))
                             and cmp(p(COMMON, ".claude/rules", rule), p(S.tg, ".agents/rules", rule)),
                             "%s install delivers %s through the shared directory" % (pss, rule))

for _provider in [".claude", ".agents"]:
    @case("installer reports the blocked %s/rules destination" % _provider)
    def _(t, provider=_provider):
        TG = S.tg = target()
        restricted = S.restricted = TG + "/../read-only-rules"
        mkdirs(p(TG, provider), restricted)
        write(p(restricted, "team.md"), "local\n")
        os.symlink(restricted, p(TG, provider, "rules"))
        os.chmod(restricted, 0o500)
        if os.access(restricted, os.W_OK):
            ok_install(t, TG, "install succeeds when permitted to update %s/rules" % provider)
            t.skipTest("permitted to update %s/rules: running with permission to write any file" % provider)
        t.assertNotEqual(0, install(TG), "install fails when %s/rules is not writable" % provider)
        t.assertIn("%s/rules" % provider, log_of(TG))

    @case("install preserves mode 0500, symlink and custom rule for %s/rules" % _provider)
    def _(t, provider=_provider):
        try:
            t.assertTrue(mode(S.restricted) == "500" and os.path.islink(p(S.tg, provider, "rules"))
                         and same_bytes(b"local\n", p(S.restricted, "team.md")))
        finally:
            os.chmod(S.restricted, os.stat(S.restricted).st_mode | stat.S_IWUSR)

for _lp in [".claude", ".agents"]:
    _real = ".agents" if _lp == ".claude" else ".claude"
    for _k, _pass in enumerate(["first", "second"]):
        for _i, _rule in enumerate(["github-handoff.md", "repo-handoff.md"]):
            _alias_path, _original = "%s/rules/%s" % (_lp, _rule), "%s/rules/%s" % (_real, _rule)

            @case("%s install preserves %s and its shipped target" % (_pass, _alias_path))
            def _(t, lp=_lp, real=_real, pss=_pass, rule=_rule, alias_path=_alias_path, original=_original,
                  setup=_k == 0 and _i == 0, first=_i == 0):
                if setup:
                    TG = S.tg = target()
                    mkdirs(p(TG, lp, "rules"))
                    for r in ["github-handoff.md", "repo-handoff.md"]:
                        put(p(TG, real, "rules", r), "newest", "template/common/.claude/rules/" + r)
                        os.symlink("../../%s/rules/%s" % (real, r), p(TG, lp, "rules", r))
                if first:
                    ok_install(t, S.tg, "%s install succeeds with retired rules linked from %s" % (pss, lp))
                t.assertEqual("../../" + original, os.readlink(p(S.tg, alias_path)))
                t.assertTrue(same_bytes(shipped_at("newest", "template/common/.claude/rules/" + rule), p(S.tg, alias_path)))

            @case.after
            def _(t, pss=_pass, alias_path=_alias_path, original=_original):
                """原 l.535–538"""
                for kept in [alias_path, original]:
                    t.assertTrue(log_reports(S.tg, kept, "%s is a symlink|needed by symlink %s" % (alias_path, alias_path)),
                                 "%s install reports %s with its protecting link" % (pss, kept))

LINKED_GUIDANCE = [("docs/repo-handoff/README.md", "docs/repo-handoff.md"),
                   ("docs/repo-handoff/diagrams/repo-handoff.svg", "docs/diagrams/repo-handoff.svg")]
for _k, _pass in enumerate(["first", "second"]):
    for _i, (_alias_path, _original) in enumerate(LINKED_GUIDANCE):
        @case("%s install preserves linked %s and its target" % (_pass, _alias_path))
        def _(t, pss=_pass, alias_path=_alias_path, original=_original, setup=_k == 0 and _i == 0, first=_i == 0):
            if setup:
                TG = S.tg = target()
                put(p(TG, "docs/repo-handoff.md"), "newest", "template/common/docs/repo-handoff.md")
                put(p(TG, "docs/diagrams/repo-handoff.svg"), "newest", "template/common/docs/diagrams/repo-handoff.svg")
                put(p(TG, "docs/github-handoff.md"), "newest", "template/common/docs/github-handoff.md")
                write(p(TG, "docs/diagrams/github-handoff.svg"), "local diagram\n")
                mkdirs(p(TG, "docs/repo-handoff/diagrams"))
                os.symlink("../repo-handoff.md", p(TG, "docs/repo-handoff/README.md"))
                os.symlink("../../diagrams/repo-handoff.svg", p(TG, "docs/repo-handoff/diagrams/repo-handoff.svg"))
            TG = S.tg
            if first:
                ok_install(t, TG, "%s install succeeds with linked guidance" % pss)
            t.assertTrue(os.path.islink(p(TG, alias_path)) and samefile(p(TG, alias_path), p(TG, original))
                         and same_bytes(shipped_at("newest", "template/common/" + original), p(TG, alias_path)))

        @case.after
        def _(t, pss=_pass, alias_path=_alias_path, original=_original):
            """原 l.558–561"""
            for kept in [alias_path, original]:
                t.assertTrue(log_reports(S.tg, kept, "%s is a symlink|needed by symlink %s" % (alias_path, alias_path)),
                             "%s install reports %s with its protecting link" % (pss, kept))

    @case.after
    def _(t, pss=_pass):
        """原 l.566–567"""
        t.assertTrue(not os.path.exists(p(S.tg, "docs/github-handoff.md"))
                     and not os.path.exists(p(S.tg, "docs/diagrams/github-handoff.svg")),
                     "%s install retires the unrelated original and the custom diagram" % pss)

for _layout in ["plain", "linked"]:
    @case("install preserves mode 0500 and content in the %s team subtree" % _layout)
    def _(t, layout=_layout):
        TG = S.tg = target()
        mkdirs(p(TG, ".claude/rules/team"), p(TG, ".agents"))
        rules = S.rules = p(TG, ".agents/rules")
        if layout == "linked":
            rules = S.rules = TG + "/../linked-agents-rules"
            os.symlink(rules, p(TG, ".agents/rules"))
        mkdirs(p(rules, "team"))
        write(p(TG, ".claude/rules/team/source.md"), "source rule\n")
        write(p(rules, "team/private.md"), "private rule\n")
        os.chmod(p(TG, ".claude/rules"), 0o750)
        os.chmod(rules, 0o700)
        os.chmod(p(rules, "team"), 0o500)
        if os.access(p(rules, "team"), os.W_OK):
            ok_install(t, TG, "install succeeds when permitted to mirror the %s subtree" % layout)
        else:
            t.assertNotEqual(0, install(TG), "install fails when the %s team subtree is not writable" % layout)
            t.assertTrue("Antigravity rules could not be mirrored" in log_of(TG) and ".agents/rules/team" in log_of(TG)
                         and not os.path.exists(p(rules, "team/source.md")),
                         "installer reports and leaves the blocked %s team subtree unwritten" % layout)
        t.assertEqual("500", mode(p(rules, "team")))
        t.assertTrue(same_bytes(b"private rule\n", p(rules, "team/private.md")))

    for _k, _pass in enumerate(["first", "second"]):
        @case("%s install syncs the %s team subtree and preserves all modes" % (_pass, _layout))
        def _(t, layout=_layout, pss=_pass, first=_k == 0):
            TG, rules = S.tg, S.rules
            if first:
                os.chmod(p(rules, "team"), 0o750)
            ok_install(t, TG, "%s writable install succeeds with %s nested rules" % (pss, layout))
            t.assertEqual("750:750:700", "%s:%s:%s" % (mode(p(rules, "team")), mode(p(TG, ".claude/rules")), mode(rules)))
            t.assertTrue(cmp_antigravity_rule(p(TG, ".claude/rules/team/source.md"), p(rules, "team/source.md"))
                         and same_bytes(b"private rule\n", p(rules, "team/private.md")))

    if _layout == "linked":
        @case.after
        def _(t):
            """原 l.610–612"""
            t.assertTrue(os.path.islink(p(S.tg, ".agents/rules")), "install preserves the Antigravity rules link")

MIRROR_LAYOUTS = {
    "source-root": (".agents/rules/team", "../../.claude/rules"),
    "source-sibling": (".agents/rules/team", "../../.claude/rules/another"),
    "top-overlap": (".agents/rules", "../.claude/rules/another"),
    "external": (".agents/rules/team", None),
    "corresponding": (".agents/rules/team", "../../.claude/rules/team"),
}
for _layout, (_link, _target) in MIRROR_LAYOUTS.items():
    def _mirror_setup(layout, link, link_target):
        TG = S.tg = target()
        mkdirs(p(TG, ".claude/rules/team"), p(TG, ".claude/rules/another"), p(TG, ".agents"))
        for rule in RULES:
            shutil.copyfile(p(COMMON, ".claude/rules", rule), p(TG, ".claude/rules", rule))
        write(p(TG, ".claude/rules/team/work-items.md"), "custom team rule\n")
        write(p(TG, ".claude/rules/another/work-items.md"), "custom sibling rule\n")
        copytree(p(TG, ".claude/rules"), TG + "/../source-before")
        if layout == "external":
            link_target = TG + "/../external-team"
            os.mkdir(link_target)
        S.link_target = link_target
        mkdirs(os.path.dirname(p(TG, link)))
        os.symlink(link_target, p(TG, link))
        S.resolved_rules = physical(p(TG, link))
        S.source_rules = physical(p(TG, ".claude/rules"))

    for _k, _pass in enumerate(["first", "second"]):
        if _layout in ("external", "corresponding"):
            _desc = "%s install mirrors writable %s layout" % (_pass, _layout)
        else:
            _desc = "%s install reports destination and source for %s mirror overlap" % (_pass, _layout)

        @case(_desc)
        def _(t, layout=_layout, link=_link, link_target=_target, pss=_pass, setup=_k == 0):
            if setup:
                _mirror_setup(layout, link, link_target)
            TG = S.tg
            if layout in ("external", "corresponding"):
                t.assertEqual(0, install(TG))
                team_cmp = cmp if layout == "corresponding" else cmp_antigravity_rule
                t.assertTrue(team_cmp(p(TG, ".claude/rules/team/work-items.md"), p(TG, link, "work-items.md"))
                             and cmp_antigravity_rule(p(COMMON, ".claude/rules/work-items.md"), p(TG, ".agents/rules/work-items.md")))
            else:
                t.assertNotEqual(0, install(TG), "%s install rejects %s mirror overlap" % (pss, layout))
                t.assertTrue([line for line in log_lines(TG, link) if "%s and overlaps source rules tree %s." % (
                    S.resolved_rules, S.source_rules) in line])

        @case("%s install preserves %s symlink and complete source rules tree" % (_pass, _layout))
        def _(t, link=_link):
            t.assertEqual(S.link_target, os.readlink(p(S.tg, link)))
            t.assertTrue(dir_equal(S.tg + "/../source-before", p(S.tg, ".claude/rules")))

CASE_ALIAS_RULES_SKIP = "case-alias fixture on a case-sensitive volume"
for _layout in ["case-alias", "trailing-newline", "prefix-external"]:
    def _nested_setup(t, layout):
        TG = S.tg = target()
        src = S.src = p(TG, ".claude/rules")
        mkdirs(p(TG, ".claude"), p(TG, ".agents/rules/team"))
        S.nested_skip = False
        if layout == "case-alias":
            os.mkdir(src)
            if not samefile(src, p(TG, ".claude/RULES")):
                S.nested_skip = True
                t.skipTest(CASE_ALIAS_RULES_SKIP)
            S.link_target = "../../../.claude/RULES/another"
        else:
            source_target = TG + "/../external rules"
            if layout == "trailing-newline":
                source_target += "\n"
                S.link_target = source_target + "/another"
            else:
                S.link_target = source_target + " mirror"
                os.mkdir(S.link_target)
            os.mkdir(source_target)
            os.symlink(source_target, src)
        mkdirs(p(src, "team/level2"), p(src, "another"))
        for rule in RULES:
            shutil.copyfile(p(COMMON, ".claude/rules", rule), p(src, rule))
        write(p(src, "team/level2/sample.md"), "source team rule\n")
        write(p(src, "another/sample.md"), "source sibling rule\n")
        copytree(src + "/", TG + "/../source-before")
        link = ".agents/rules/team/level2"
        os.symlink(S.link_target, p(TG, link))
        S.resolved_rules = physical(p(TG, link))
        S.overlap_root = physical(p(TG, link), up=True)

    def _nested_skip(t):
        if S.nested_skip:
            t.skipTest(CASE_ALIAS_RULES_SKIP)

    for _k, _pass in enumerate(["first", "second"]):
        if _layout == "prefix-external":
            _desc = "%s install mirrors independent path with the same prefix" % _pass
        else:
            _desc = "%s install reports destination and source for %s mirror overlap" % (_pass, _layout)

        @case(_desc)
        def _(t, layout=_layout, pss=_pass, setup=_k == 0):
            if setup:
                _nested_setup(t, layout)
            _nested_skip(t)
            TG, link = S.tg, ".agents/rules/team/level2"
            if layout == "prefix-external":
                t.assertEqual(0, install(TG))
                t.assertTrue(cmp_antigravity_rule(p(S.src, "team/level2/sample.md"), p(TG, link, "sample.md")))
            else:
                t.assertNotEqual(0, install(TG), "%s install rejects %s mirror overlap" % (pss, layout))
                t.assertTrue([line for line in log_lines(TG, link) if "%s and overlaps source rules tree %s." % (
                    S.resolved_rules, S.overlap_root) in line])

        @case("%s install preserves %s symlink and complete source rules tree" % (_pass, _layout))
        def _(t):
            _nested_skip(t)
            t.assertEqual(S.link_target, os.readlink(p(S.tg, ".agents/rules/team/level2")))
            t.assertTrue(dir_equal(S.tg + "/../source-before", S.src + "/"))


@case("dangling symlink is preserved and unavailable rules are reported for both providers")
def _(t):
    TG = target()
    mkdirs(p(TG, ".claude"))
    os.symlink(p(S.tmp, "missing-rules"), p(TG, ".claude/rules"))
    t.assertNotEqual(0, install(TG), "dangling Claude rules symlink prevents a successful install")
    t.assertTrue(os.path.islink(p(TG, ".claude/rules"))
                 and [line for line in log_lines(TG, "Claude Code") if "Antigravity" in line]
                 and "work-items.md" in log_of(TG))


T21_PATHS = [".claude/agents/github-pr-agent.md", ".claude/agents/github-issue-agent.md", ".codex/agents/github-pr-agent.toml",
             ".codex/agents/github-issue-agent.toml", ".claude/rules/github-handoff.md", ".agents/rules/github-handoff.md",
             "docs/github-handoff.md", "docs/diagrams/github-handoff.svg"]


@case("fresh install prints no removal or keep message")
def _(t):
    S.t21 = target()
    install(S.t21)
    t.assertEqual([], [line for line in log_of(S.t21).split("\n")
                       if re.search(r"removed retired .*github-|left .*github-.* in place", line)])


for _i, _path in enumerate(T21_PATHS):
    @case("unmodified %s is removed" % _path)
    def _(t, path=_path, first=_i == 0):
        if first:
            # All retired single files, exactly as the newest version shipped them.
            T21 = S.t21
            put(p(T21, ".claude/agents/github-pr-agent.md"), "newest", SRC_AGENT_PR)
            put(p(T21, ".claude/agents/github-issue-agent.md"), "newest", SRC_AGENT_IS)
            put(p(T21, ".codex/agents/github-pr-agent.toml"), "newest", SRC_CODEX_PR)
            put(p(T21, ".codex/agents/github-issue-agent.toml"), "oldest", SRC_CODEX_IS)  # an earlier shipped version
            put(p(T21, ".claude/rules/github-handoff.md"), "newest", SRC_RULE)
            put(p(T21, ".agents/rules/github-handoff.md"), "newest", SRC_RULE)
            put(p(T21, "docs/github-handoff.md"), "oldest", SRC_GUIDE)
            put(p(T21, "docs/diagrams/github-handoff.svg"), "newest", SRC_SVG)
            install(T21)
        t.assertFalse(os.path.exists(p(S.t21, path)))

    @case("removal of %s is reported" % _path)
    def _(t, path=_path):
        t.assertIn("removed retired %s" % path, log_of(S.t21))


@case("a removal names the replacement")
def _(t):
    t.assertTrue([line for line in log_lines(S.t21, "removed retired .codex/agents/github-issue-agent.toml")
                  if "repo-issue-agent.toml" in line])


@case("the repo-* names are installed beside the removal")
def _(t):
    t.assertTrue(os.path.isfile(p(S.t21, ".claude/agents/repo-pr-agent.md")))


@case("a second run removes nothing more")
def _(t):
    install(S.t21)
    t.assertNotIn("removed retired", log_of(S.t21))


# ── neutralize-repo-skills 4.1 / 4.2: the tool references hold the commands ──
def sized(path):
    """[[ -s ]]"""
    return os.path.exists(path) and os.path.getsize(path) > 0


@case("both repo-issue tool references are installed")
def _(t):
    S.it = target()
    install(S.it)
    t.assertTrue(sized(p(S.it, ".claude/skills/repo-issue/references/tool-gh.md"))
                 and sized(p(S.it, ".claude/skills/repo-issue/references/tool-github-mcp.md")))


@case("both repo-pr tool references are installed")
def _(t):
    t.assertTrue(sized(p(S.it, ".claude/skills/repo-pr/references/tool-gh.md"))
                 and sized(p(S.it, ".claude/skills/repo-pr/references/tool-github-mcp.md")))


# ── neutralize-repo-skills 3.5: the resolver ships byte-identical in both skills ──
RI = p(COMMON, "shared-scripts", "resolve-repo")
COPIES = [".claude/skills/repo-issue", ".claude/skills/repo-pr", ".agents/skills/repo-issue", ".agents/skills/repo-pr"]
for _i, _c in enumerate(COPIES):
    @case("%s/scripts/resolve-repo is installed executable and matches source" % _c)
    def _(t, c=_c, first=_i == 0):
        if first:
            S.rt = target()
            run(["git", "-C", S.rt, "remote", "add", "origin", "https://github.com/acme/widgets.git"])
            install(S.rt)
            S.want_out = out_rc(["bash", RI], S.rt)
        f = p(S.rt, c, "scripts/resolve-repo")
        t.assertTrue(is_exec(f) and cmp(RI, f))

    @case("%s copy gives the template's result" % _c)
    def _(t, c=_c):
        t.assertEqual(S.want_out, out_rc([p(S.rt, c, "scripts/resolve-repo")], S.rt))


# ── neutralize-repo-skills 2.4: this repository's installed locations hold no earlier names ──
@case("no earlier-name file under .claude/, .agents/, .codex/agents/ or docs/")
def _(t):
    left_old = []
    for top in [".claude", ".agents", ".codex/agents", "docs"]:
        for d, dirs, files in os.walk(p(ROOT, top)):
            for n in dirs + files:
                if any(fnmatch.fnmatchcase(n, g) for g in ("github-issue*", "github-pr*", "github-handoff*")):
                    left_old.append(os.path.relpath(p(d, n), ROOT))
    t.assertEqual([], sorted(left_old))


# RRI-3.1 single-source resolve-repo distribution
RES_SRC = RI


def _rri_skip(t):
    if not is_exec(RES_SRC):
        t.skipTest("shared-scripts/resolve-repo is not executable")


for _i, _c in enumerate(COPIES):
    @case("fresh install: %s/scripts/resolve-repo is executable and matches source" % _c)
    def _(t, c=_c, first=_i == 0):
        _rri_skip(t)
        if first:
            S.rt31 = target()
            run(["git", "-C", S.rt31, "remote", "add", "origin", "https://github.com/acme/widgets.git"])
            install(S.rt31)
            S.want_r31 = out_rc([RES_SRC], S.rt31)
        f = p(S.rt31, c, "scripts/resolve-repo")
        t.assertTrue(is_exec(f) and cmp(RES_SRC, f))
for _i, _c in enumerate(COPIES):
    @case("upgrade+reinstall: %s/scripts/resolve-repo is executable and matches source" % _c)
    def _(t, c=_c, first=_i == 0):
        _rri_skip(t)
        if first:  # upgrade from older installed copies, then repeat install
            for cc in COPIES:
                f = p(S.rt31, cc, "scripts/resolve-repo")
                write(f, "#!/usr/bin/env bash\necho old\n")
                os.chmod(f, os.stat(f).st_mode & ~0o111)
            install(S.rt31)
            install(S.rt31)
        f = p(S.rt31, c, "scripts/resolve-repo")
        t.assertTrue(is_exec(f) and cmp(RES_SRC, f))


@case("standalone copied repo-issue skill resolves test repo independently")
def _(t):
    _rri_skip(t)
    alone = p(S.tmp, "standalone-skill")
    shutil.rmtree(alone, ignore_errors=True)
    os.makedirs(alone)
    copytree(p(S.rt31, ".agents/skills/repo-issue"), p(alone, "repo-issue"))
    t.assertEqual(S.want_r31, out_rc([p(alone, "repo-issue/scripts/resolve-repo")], S.rt31))


# RRP-2.2 relative link integrity, examples, docs, and cross-skill parity
def check_md_links(root):
    """The relative links and anchors in every .md file under root that do not resolve."""
    md_files = []
    for dirpath, _, filenames in os.walk(root):
        for fn in sorted(filenames):
            if fn.endswith(".md"):
                md_files.append(os.path.join(dirpath, fn))
    errors = []
    link_re = re.compile(r'\[[^\]]+\]\(([^)]+)\)')
    heading_re = re.compile(r'^#{1,6}\s+(.*)$', re.MULTILINE)

    def slugify(h):
        s = h.strip().lower()
        s = re.sub(r'[^\w\s-]', '', s)
        s = re.sub(r'\s+', '-', s)
        return s
    for f in md_files:
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        text_nofence = re.sub(r'```[\s\S]*?```', '', text)  # strip fenced code blocks
        for m in link_re.finditer(text_nofence):
            target_ = m.group(1).strip()
            if target_.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path_part, _, frag = target_.partition("#")
            resolved = os.path.normpath(os.path.join(os.path.dirname(f), path_part))
            if not os.path.isfile(resolved):
                errors.append(f"{os.path.relpath(f, root)} -> missing {target_}")
            elif frag:
                with open(resolved, encoding="utf-8") as fh:
                    slugs = {slugify(h) for h in heading_re.findall(fh.read())}
                if frag not in slugs:
                    errors.append(f"{os.path.relpath(f, root)} -> missing anchor #{frag} in {path_part}")
    return errors


PR_FILES = ["SKILL.md", "references/create.md", "references/update.md", "references/reply.md", "references/close.md",
            "references/closing-eligibility.md", "references/approval-records.md", "references/examples.md",
            "references/tool-gh.md", "references/tool-github-mcp.md", "references/tool-gitlab.md", "scripts/trailer"]
for _i, _p in enumerate([".claude/skills/repo-pr", ".agents/skills/repo-pr"]):
    @case("all relative links and anchors in installed %s resolve" % _p)
    def _(t, path=_p, first=_i == 0):
        if first:
            S.rt_rrp = target()
            install(S.rt_rrp)
        t.assertEqual([], check_md_links(p(S.rt_rrp, path)))
    for _f in PR_FILES:
        @case("installed %s/%s matches template" % (_p, _f))
        def _(t, path=_p, f=_f):
            t.assertTrue(cmp(p(PR_SKILL, f), p(S.rt_rrp, path, f)))

    @case("installed %s/scripts/resolve-repo matches shared source" % _p)
    def _(t, path=_p):
        f = p(S.rt_rrp, path, "scripts/resolve-repo")
        t.assertTrue(is_exec(f) and cmp(p(COMMON, "shared-scripts/resolve-repo"), f))


@case("installed Claude repo-pr-agent.md matches template")
def _(t):
    t.assertTrue(cmp(p(COMMON, ".claude/agents/repo-pr-agent.md"), p(S.rt_rrp, ".claude/agents/repo-pr-agent.md")))


@case("installed Codex repo-pr-agent.toml matches template")
def _(t):
    t.assertTrue(cmp(p(COMMON, ".codex/agents/repo-pr-agent.toml"), p(S.rt_rrp, ".codex/agents/repo-pr-agent.toml")))


class RepoHandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        S.__dict__.clear()
        S.tmp = tempfile.mkdtemp()
        S.identity_file = p(S.tmp, "identity-shipped")
        S.identity_shipped = subprocess.run(["git", "-C", ROOT, "show", "%s:template/common/%s" % (LEGACY_REV, LEGACY)],
                                            stdout=subprocess.PIPE, check=True).stdout
        write(S.identity_file, S.identity_shipped)
        S.unicode_payload = p(S.tmp, "unicode-payload")
        write(S.unicode_payload, "retired fixture\n")
        S.unicode_skip = {}

    @classmethod
    def tearDownClass(cls):
        for d, dirs, _ in os.walk(S.tmp):  # restore permissions a case left, so the tree can be removed
            for n in dirs:
                if not os.path.islink(p(d, n)):
                    os.chmod(p(d, n), 0o700)
        shutil.rmtree(S.tmp, ignore_errors=True)


case.install(RepoHandoffTests)

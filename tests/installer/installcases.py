"""Helpers shared by two or more tests/installer test files."""
import hashlib
import os
import shutil
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
INSTALLER = os.path.join(ROOT, "scripts", "skills", "install.sh")
TEMPLATE = os.path.join(ROOT, "template", "common")


class Sandbox:
    """A temporary root for one test class; root is its physical path (as `pwd -P` gives). close() removes it."""

    def __init__(self):
        self.root = os.path.realpath(tempfile.mkdtemp())

    def close(self):
        for d, dirs, _ in os.walk(self.root):  # restore modes a case left, so the tree can be removed
            for n in dirs:
                if not os.path.islink(os.path.join(d, n)):
                    os.chmod(os.path.join(d, n), 0o700)
        shutil.rmtree(self.root, ignore_errors=True)

    def path(self, *parts):
        return os.path.join(self.root, *parts)

    def mkdtemp(self, prefix="tmp."):
        return tempfile.mkdtemp(prefix=prefix, dir=self.root)

    def new_target(self, user=False):
        """<root>/t.XXXXXX/repo, `git init -q -b main`; with user, a repository-local user.name and user.email too."""
        repo = os.path.join(self.mkdtemp("t."), "repo")
        if user:
            os.makedirs(repo)
        subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
        if user:
            subprocess.run(["git", "-C", repo, "config", "--local", "user.name", "probe"], check=True)
            subprocess.run(["git", "-C", repo, "config", "--local", "user.email", "probe@example.com"], check=True)
        return repo

    def new_plain_target(self):
        """<root>/target.XXXXXX itself, `git init -q` without -b."""
        target = self.mkdtemp("target.")
        subprocess.run(["git", "-C", target, "init", "-q"], check=True)
        return os.path.realpath(target)


def install(target, *profiles, env=None, path=None, log=None, cwd=None, bash="bash"):
    """bash install.sh --target <target> [profiles...]; returns (rc, stdout+stderr), also written to log
    (default <target>/../install.log). bash is looked up on the run's PATH, as a PATH prefix in the shell does."""
    run_env = dict(os.environ if env is None else env)
    if path is not None:
        run_env["PATH"] = path
    done = subprocess.run([bash, INSTALLER, "--target", target, *profiles], cwd=cwd, env=run_env,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    with open(log or os.path.join(target, "..", "install.log"), "wb") as f:
        f.write(done.stdout)
    return done.returncode, done.stdout.decode("utf-8", "surrogateescape")


def log_of(target):
    try:
        with open(os.path.join(target, "..", "install.log"), encoding="utf-8", errors="surrogateescape") as f:
            return f.read()
    except OSError:
        return ""


def _script(directory, name, text):
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, name)
    with open(path, "w") as f:
        f.write(text)
    os.chmod(path, 0o755)
    return path


def fake_npx(directory, record=False):
    """npx that exits 0; with record, it writes its cwd and argv to $NPX_CWD_LOG and $NPX_ARGS_LOG and exits
    with $NPX_EXIT_CODE."""
    if not record:
        return _script(directory, "npx", "#!/usr/bin/env bash\nexit 0\n")
    return _script(directory, "npx", '#!/usr/bin/env bash\nprintf "%s\\n" "$PWD" > "${NPX_CWD_LOG:?}"\n'
                   'printf "%s\\n" "$*" > "${NPX_ARGS_LOG:?}"\nexit "${NPX_EXIT_CODE:-0}"\n')


def fake_readlink(directory):
    """readlink that prints $READLINK_PARTIAL, reports an injected failure and exits 67."""
    return _script(directory, "readlink", "#!/usr/bin/env bash\nprintf '%s' \"$READLINK_PARTIAL\"\n"
                   "printf 'injected readlink failure\\n' >&2\nexit 67\n")


def fake_rm(directory):
    """rm that leaves $LEGACY_TEST_FAIL_PATH in place and fails, forwarding any other operands to $LEGACY_TEST_REAL_RM."""
    return _script(directory, "rm", """#!/usr/bin/env bash
status=0
args=()
for arg in "$@"; do
  if [[ "$arg" == "$LEGACY_TEST_FAIL_PATH" ]]; then
    printf 'injected removal failure: %s\\n' "$arg" >&2
    status=1
  else
    args+=("$arg")
  fi
done
"$LEGACY_TEST_REAL_RM" "${args[@]}" || status=$?
exit "$status"
""")


def restricted_bin(directory, names):
    """A directory holding links to the named commands only."""
    os.makedirs(directory, exist_ok=True)
    for name in names:
        os.symlink(shutil.which(name), os.path.join(directory, name))
    return directory


def sha_of(path):
    """The SHA-1 of the file, or "" when it cannot be read (as shasum ... 2>/dev/null | awk gives)."""
    try:
        with open(path, "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()
    except OSError:
        return ""

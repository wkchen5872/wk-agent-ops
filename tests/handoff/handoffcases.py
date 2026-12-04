"""Fixtures and subprocess helpers shared by the handoff tests."""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "scripts" / "handoff"
SKILL = ROOT / "template" / "common" / "skills" / "agent-handoff"
WRITE = SKILL / "scripts" / "handoff-write"
FAKES = Path(__file__).resolve().with_name("fakes")
sys.path.insert(0, str(RUNTIME))

from handoff_runtime import kvfile


def entry(cmd):
    return RUNTIME / f"handoff-{cmd}"


def read(path):
    try:
        with Path(path).open(encoding="utf-8", newline="") as stream:
            return stream.read()
    except OSError:
        return ""


def bre(pattern: str) -> str:
    r"""Translate the suite's grep BRE syntax, including \| and \(...\)."""
    out, i = [], 0
    while i < len(pattern):
        char = pattern[i]
        if char == "\\" and i + 1 < len(pattern):
            following = pattern[i + 1]
            out.append(following if following in "|()" else re.escape(following))
            i += 2
            continue
        if char == "[":
            end = pattern.index("]", i + 2 if pattern[i + 1:i + 2] in ("]", "^") else i + 1)
            out.append(pattern[i:end + 1])
            i = end + 1
            continue
        at_start = i == 0 or pattern[:i].endswith((r"\|", r"\("))
        at_end = i == len(pattern) - 1 or pattern[i + 1:].startswith((r"\|", r"\)"))
        if char == "^" and at_start or char == "$" and at_end or char in ".*":
            out.append(char)
        else:
            out.append(re.escape(char))
        i += 1
    return "".join(out)


def grep(text: str, pattern: str, *, fixed=False, extended=False, line=False,
         ignore_case=False, invert=False, only=False) -> list[str]:
    """Return selected lines or, for -o, the nonempty matches on those lines."""
    expression = re.escape(pattern) if fixed else pattern if extended else bre(pattern)
    regex = re.compile(expression, re.IGNORECASE if ignore_case else 0)
    match = regex.fullmatch if line else regex.search
    selected = [item for item in text.split("\n") if bool(match(item)) != invert]
    if only:
        if invert:
            return []
        if line:
            return [item for item in selected if item]
        return [m.group() for item in selected for m in regex.finditer(item) if m.group()]
    return selected


def jq_c(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def jq_r(value):
    return value if isinstance(value, str) else jq_c(value)


class Sandbox:
    """A temporary test workspace, with its own HOME, PATH and fake CLI state."""

    def __init__(self):
        self._temp = tempfile.TemporaryDirectory(prefix="wk-handoff.")
        self.tmp = Path(self._temp.name).resolve()
        self.home = self.tmp / "home-test"
        self.gitshim = self.tmp / "gitshim"
        self.pyshim = self.tmp / "pyshim"
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith(("GIT_", "FAKE_", "HANDOFF_", "CHIRP_", "HERDR_", "HC_", "XDG_"))
                    and key not in ("BASH_ENV", "ENV", "CLAUDE_PROJECT_DIR", "PI_CODING_AGENT",
                                    "PI_PROVIDER", "PI_MODEL", "PI_REASONING_LEVEL", "PI_SESSION_ID")}
        path = self.env.get("PATH", os.defpath)
        self.path = f"{self.tmp / 'python-bin'}{os.pathsep}{path}"
        self.env.update(HOME=str(self.home), PATH=self.path)
        self.hook_home(self.home)
        self._executable(self.tmp / "python-bin" / "python3",
                         f'#!/bin/sh\nexec {shlex.quote(sys.executable)} "$@"\n')
        git = shlex.quote(shutil.which("git", path=path) or "git")
        self._executable(self.gitshim / "git", GIT_SHIM.replace("@REAL_GIT@", git))
        self._executable(self.pyshim / "python3", PY_SHIM)

    def close(self):
        self._temp.cleanup()

    @staticmethod
    def _executable(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        path.chmod(0o755)

    def run(self, argv, *, cwd=None, env=None, stdin=None, stderr=None, check=False):
        """Use DEVNULL unless a payload is given. Strip stdout's trailing newlines as Bash does."""
        environment = self.env.copy()
        for key, value in (env or {}).items():
            if value is None:
                environment.pop(key, None)
            else:
                environment[key] = str(value)
        input_args = {"stdin": subprocess.DEVNULL} if stdin is None else {"input": stdin.encode("utf-8")}
        result = subprocess.run([str(arg) for arg in argv], cwd=cwd, env=environment,
                                stdout=subprocess.PIPE, stderr=stderr, **input_args)
        result.stdout = result.stdout.decode("utf-8")
        if result.stderr is not None:
            result.stderr = result.stderr.decode("utf-8")
        if check:
            result.check_returncode()
        # Command substitution drops trailing LF without normalizing CR or CRLF.
        result.stdout = result.stdout.rstrip("\n")
        return result

    def run_entry(self, cmd, cwd, args=(), env=None, **options):
        defaults = {"PATH": self.fake_path}
        return self.run([entry(cmd), *args], cwd=cwd, env={**defaults, **(env or {})}, **options)

    def run_write(self, cwd, args, env=None, **options):
        return self.run([WRITE, *args], cwd=cwd, env=env, **options)

    def git(self, directory, *args):
        return self.run(["git", "-C", directory, *args], stderr=subprocess.STDOUT, check=True).stdout

    @property
    def fake_path(self):
        return f"{FAKES}{os.pathsep}{self.env['PATH']}"

    @property
    def state(self):
        return Path(self.env["FAKE_XIRP_DIR"])

    @staticmethod
    def hook_home(directory):
        directory = Path(directory)
        hook = {"type": "command", "command": 'bash "~/.config/wk-workflow/handoff/handoff-route"'}
        payload = json.dumps({"hooks": {"Stop": [{"matcher": "", "hooks": [hook]}]}}, indent=2) + "\n"
        for target in (directory / ".claude" / "settings.json", directory / ".codex" / "hooks.json"):
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(payload, encoding="utf-8")

    def new_repo(self, directory):
        directory = Path(directory)
        self.run(["git", "init", "-q", "-b", "main", directory], stderr=subprocess.STDOUT, check=True)
        self.git(directory, "config", "user.email", "test@example.com")
        self.git(directory, "config", "user.name", "Handoff Test")
        self.git(directory, "config", "commit.gpgsign", "false")
        (directory / ".gitignore").write_text("/.agent-handoff/\n", encoding="utf-8")
        (directory / "README.md").write_text("seed\n", encoding="utf-8")
        self.git(directory, "add", ".gitignore", "README.md")
        self.git(directory, "commit", "-qm", "seed")

    def add_change(self, directory):
        change = Path(directory) / "openspec" / "changes" / "add-export"
        change.mkdir(parents=True, exist_ok=True)
        (change / "proposal.md").write_text("p\n", encoding="utf-8")
        self.git(directory, "add", "openspec")
        self.git(directory, "commit", "-qm", "change")

    def new_loop(self, directory, mode="shared", trig="ask", max_rounds=3):
        self.new_repo(directory)
        self.add_change(directory)
        self.git(directory, "switch", "-q", "-c", "feature/add-export")
        loop = Path(directory) / ".agent-handoff" / "add-export" / "loop.yaml"
        loop.parent.mkdir(parents=True)
        loop.write_text(LOOP.format(directory=directory, mode=mode, trig=trig, max_rounds=max_rounds),
                        encoding="utf-8")

    def new_project(self, directory):
        self.new_repo(directory)
        self.add_change(directory)
        self.git(directory, "branch", "feature/add-export")
        handoff = Path(directory) / ".agent-handoff"
        handoff.mkdir()
        shutil.copy(SKILL / "roles.example.yaml", handoff / "roles.yaml")

    def fresh_state(self, name):
        state = self.tmp / f"state-{name}"
        if state.exists():
            shutil.rmtree(state)
        for host in ("herdr", "happ", "hc"):
            (state / host).mkdir(parents=True)
        self.env["FAKE_XIRP_DIR"] = str(state)
        return state

    def use_project(self, directory):
        common = self.git(directory, "rev-parse", "--path-format=absolute", "--git-common-dir")
        self.env["FAKE_PROJECT_PATH"] = str(Path(common).parent)

    def route_in(self, directory, *args, env=None, **options):
        env = dict(env or {})
        sid = env.get("T_SID", self.env.get("T_SID", "chirp-1"))
        defaults = {"HANDOFF_NOTIFY": FAKES / "notify.py", "HANDOFF_CREATE_WAIT": "2",
                    "HANDOFF_ROUTE_WAIT": "1", "CHIRP_SESSION_ID": sid}
        return self.run_entry("route", directory, args, {**defaults, **env}, **options)

    def hw(self, directory, *args, env=None):
        return self.run_write(directory, ("--change", "add-export", *args), env, stderr=subprocess.STDOUT)

    def commit_in(self, directory, message):
        (Path(directory) / "work.txt").write_text(message + "\n", encoding="utf-8")
        self.git(directory, "add", "work.txt")
        self.git(directory, "commit", "-qm", message)

    def msgs(self):
        return read(self.state / "messages").rstrip("\n")

    def notes(self):
        return read(self.state / "notified").rstrip("\n")

    def created(self):
        path = self.state / "count"
        return read(path).rstrip("\n") if path.is_file() else "0"

    def jl(self):
        return read(self.state / "handoff.jsonl").rstrip("\n")

    def kinds(self):
        return " ".join(jq_r(json.loads(row).get("kind")) for row in self.jl().splitlines() if row.strip())

    def last_notice_line(self):
        return read(self.state / "handoff.jsonl").removesuffix("\n").rsplit("\n", 1)[-1]

    def jt(self, predicate):
        """Evaluate the translated jq predicate on the last notification."""
        try:
            event = json.loads(self.last_notice_line())
        except json.JSONDecodeError:
            return False
        return bool(predicate(event))

    def ncount(self):
        return read(self.state / "notified").count("\n")

    @staticmethod
    def routed(directory, record):
        marker = read(Path(directory) / ".agent-handoff" / "add-export" / ".routed")
        return bool(marker and record in marker.removesuffix("\n").split("\n"))

    @staticmethod
    def lset(path, key, value):
        kvfile.write_key(str(path), key, str(value))

    @staticmethod
    def mode_of(path):
        return f"{Path(path).stat().st_mode & 0o7777:o}"

    def _report(self, directory, info):
        (Path(directory) / "r.md").write_text("r\n", encoding="utf-8")
        info.mkdir(parents=True, exist_ok=True)
        with (info / "exclude").open("a", encoding="utf-8") as stream:
            stream.write("/r.md\n")

    def rpt(self, directory):
        self._report(directory, Path(directory) / ".git" / "info")

    def wrpt(self, directory):
        common = self.git(directory, "rev-parse", "--path-format=absolute", "--git-common-dir")
        self._report(directory, Path(common) / "info")

    def one_record(self, directory, state, *args):
        self.new_loop(directory)
        self.use_project(directory)
        self.fresh_state(state)
        self.rpt(directory)
        return self.hw(directory, *args)

    def _pf_env(self, env):
        flags = {**self.env, **(env or {})}
        return {"PATH": flags.get("PF_PATH") or self.fake_path,
                "HANDOFF_NOTIFY": flags.get("PF_NOTIFY", FAKES / "notify.py")}

    def start_in(self, directory, *args, env=None, **options):
        defaults = {"PATH": self._pf_env(env)["PATH"], "HANDOFF_CREATE_WAIT": "2"}
        return self.run_entry("start", directory, args, {**defaults, **(env or {})}, **options)

    def finish_in(self, directory, *args, env=None, **options):
        defaults = {"PATH": self._pf_env(env)["PATH"], "HANDOFF_CREATE_WAIT": "2"}
        return self.run_entry("finish", directory, args, {**defaults, **(env or {})}, **options)

    def role_in(self, directory, *args, env=None, **options):
        defaults = {"PATH": self._pf_env(env)["PATH"], "HANDOFF_NOTIFY": FAKES / "notify.py",
                    "HANDOFF_CREATE_WAIT": "2"}
        return self.run_entry("role", directory, args, {**defaults, **(env or {})}, **options)

    def deleted(self):
        return read(self.state / "deleted").rstrip("\n")

    def pf(self, directory, path, *sections, env=None, **options):
        code = ("import sys; sys.path.insert(0, sys.argv[1]); from handoff_runtime import checks; "
                "sys.exit(checks.preflight(sys.argv[2], sys.argv[3:]))")
        return self.run(["python3", "-I", "-B", "-c", code, RUNTIME, path, *sections], cwd=directory,
                        env={**self._pf_env(env), **(env or {})}, **options)

    def doctor_in(self, directory, *args, env=None, **options):
        return self.run_entry("doctor", directory, args, {**self._pf_env(env), **(env or {})}, **options)

    def path_without(self, name):
        bindir = self.tmp / f"bin-without-{name}"
        if bindir.exists():
            shutil.rmtree(bindir)
        shutil.copytree(FAKES, bindir)
        (bindir / name).unlink(missing_ok=True)
        (bindir / "jq").symlink_to(shutil.which("jq", path=self.path))
        return f"{bindir}:/usr/bin:/bin"

    def nopy_path(self):
        bindir = self.tmp / "bin-nopython"
        if not bindir.exists():
            shutil.copytree(FAKES, bindir)
            commands = ("bash sh env git jq awk sed grep head tail cat cut tr sort uniq wc mkdir rmdir rm mv cp ln "
                        "ls dirname basename date mktemp sleep touch chmod find readlink uname tee paste xargs "
                        "install diff comm id")
            for command in commands.split():
                executable = shutil.which(command, path=self.path)
                if executable and os.path.isabs(executable):
                    (bindir / command).symlink_to(executable)
        return str(bindir)

    def py_unusable(self, condition):
        state = self.tmp / f"fakepy-{condition}"
        if state.exists():
            shutil.rmtree(state)
        state.mkdir()
        self.env["FAKE_PY_DIR"] = str(state)
        if condition == "exit-nonzero":
            (state / "probe-rc").write_text("3\n", encoding="utf-8")
        elif condition == "3.8":
            (state / "version").write_text("3.8.18\n", encoding="utf-8")
        path = self.nopy_path()
        self.py_path = path if condition == "missing" else f"{self.pyshim}{os.pathsep}{path}"
        return self.py_path

    def py_only_probed(self, condition):
        if condition == "missing":
            return True
        calls = read(Path(self.env["FAKE_PY_DIR"]) / "calls").splitlines()
        return sum(bool(call) for call in calls) == 1 and sum(call.startswith("probe ") for call in calls) == 1

    def hs(self):
        return self.state / "herdr"

    def herdr_calls(self):
        return read(self.hs() / "calls").rstrip("\n")

    def herdr_prompts(self):
        return read(self.hs() / "prompts").rstrip("\n")

    def _host_roles(self, directory, host, lines):
        roles = Path(directory) / ".agent-handoff" / "roles.yaml"
        template = roles if roles.is_file() else SKILL / "roles.example.yaml"
        roles.write_text("\n".join((f"host: {host}", *lines, read(template))), encoding="utf-8")

    def herdr_project(self, directory, *lines):
        self.new_project(directory)
        self.use_project(directory)
        self._host_roles(directory, "herdr", lines)

    def ha(self):
        return self.state / "happ"

    def hc(self):
        return self.state / "hc"

    def happ_do(self, command):
        calls = (json.loads(line) for line in read(self.ha() / "calls").splitlines() if line.strip())
        return "\n".join(jq_c(call) for call in calls if call[:2] == ["do", command])

    @staticmethod
    def happ_opt(call_json, option):
        values = []
        for line in call_json.splitlines():
            if not line.strip():
                continue
            call = json.loads(line)
            value = next((value for key, value in zip(call, call[1:]) if key == f"--{option}"), None)
            if value is not None and value is not False:
                values.append(jq_r(value))
        return "\n".join(values).rstrip("\n")

    def hc_sends(self):
        return read(self.hc() / "sends").rstrip("\n")

    def happ_project(self, directory, *lines):
        self.new_project(directory)
        self.use_project(directory)
        self._host_roles(directory, "herdr-app", lines)

    def happ_loop(self, directory, state):
        self.happ_project(directory)
        self.fresh_state(state)
        self.start_in(directory, "add-export", stderr=subprocess.STDOUT, check=True)
        worktree = Path(f"{directory}-add-export")
        self.wrpt(worktree)
        self.commit_in(worktree, "impl")
        self.hw(worktree, "--role", "implement", "--status", "done", "--head", "HEAD").check_returncode()
        self.route_in(worktree)
        return worktree, worktree / ".agent-handoff" / "add-export" / "loop.yaml"

    def hclean(self, directory, *args, env=None, **options):
        return self.run_entry("cleanup", directory, args, env, **options)

    def design_project(self, directory, *lines):
        directory = Path(directory)
        self.new_repo(directory)
        self.git(directory, "switch", "-q", "-c", "feature/add-export")
        self.add_change(directory)
        shutil.copytree(SKILL / "scripts", directory / ".agents" / "skills" / "agent-handoff" / "scripts")
        self.git(directory, "add", ".agents")
        self.git(directory, "commit", "-qm", "skill")
        (directory / ".agent-handoff").mkdir()
        self._host_roles(directory, "herdr-app", lines)
        self.use_project(directory)

    def author_term(self, terminal, program, cwd):
        data = {"address": terminal, "state": "live", "argv": [program], "turn": 1, "cwd": str(cwd)}
        (self.hc() / f"term-{terminal}").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def dstart(self, directory, *args, env=None, **options):
        flags = {**self.env, **(env or {})}
        defaults = {"HANDOFF_NOTIFY": FAKES / "notify.py", "HANDOFF_CREATE_WAIT": "2",
                    "HC_TERMINAL_ID": flags.get("AUTHOR", "tA"), "CHIRP_SESSION_ID": flags.get("T_CHIRP", "")}
        return self.run_entry("start", directory, ("add-export", "--design", *args),
                              {**defaults, **(env or {})}, **options)


LOOP = r"""change: add-export
max_rounds: {max_rounds}
implementer:
  session: impl-1
  worktree: {directory}
reviewer:
  session:
  worktree:
finish:
  session:
  worktree:
  trigger: {trig}
review_template:
  worktree: {mode}
  harness: codex
  model: gpt-6.1-sol
  effort: high
  name: "codex - review - {{change}}"
  prompt: "$change-impl-review {{change}} commit {{head}} round {{round}} reports .agent-handoff/{{change}}/reviews/ previous {{report}} {{author}}"
finish_template:
  worktree: shared
  harness: codex
  model: gpt-5.6-terra
  effort: medium
  name: "codex - finish - {{change}}"
  prompt: "$openspec-commit {{change}}"
"""


GIT_SHIM = r"""#!/usr/bin/env bash
if [[ -n "${FAKE_GIT_MOVE_TO:-}" && "$1" == -C && " $* " == *" worktree add "* ]]; then @REAL_GIT@ -C "$2" update-ref refs/heads/feature/add-export "$FAKE_GIT_MOVE_TO"; fi
exec @REAL_GIT@ "$@"
"""


PY_SHIM = r"""#!/usr/bin/env bash
D="${FAKE_PY_DIR:?}"
sleep "$(cat "$D/delay" 2>/dev/null || echo 0)"
c=0; for ((i = 1; i <= $#; i++)); do [[ "${!i}" == -c ]] && { c=$i; break; }; done
if (( c && $# == c + 1 )); then
  printf 'probe %s\n' "$*" >> "$D/calls"; cat "$D/version" 2>/dev/null; exit "$(cat "$D/probe-rc" 2>/dev/null || echo 0)"
fi
printf 'run %s\n' "$*" >> "$D/calls"; exit "$(cat "$D/run-rc" 2>/dev/null || echo 0)"
"""

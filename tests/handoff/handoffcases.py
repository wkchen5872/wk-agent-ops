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
AGENT = ROOT / "scripts" / "agent"
SKILL = ROOT / "template" / "common" / "skills" / "agent-handoff"
WRITE = RUNTIME / "handoff-write"
# How prompts and messages name the writer: the runtime entry, shell-quoted.
WRITE_ARG = shlex.quote(str(WRITE))
FAKES = Path(__file__).resolve().with_name("fakes")
# PYTHONPATH entry whose sitecustomize fails the next os.link once, as HANDOFF_TEST_LINK says.
LINK_FAULT = Path(__file__).resolve().with_name("linkfault")
sys.path[:0] = [str(RUNTIME), str(AGENT)]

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


def role_hosts(text, host):
    """A roles file with `host: <host>` as the first key of every section (the first value of a key is read)."""
    return re.sub(r"(?m)^[^\s#][^:\n]*:[ \t]*\n", lambda m: f"{m.group()}  host: {host}\n", text)


PI_FIELDS = "  harness: pi\n  provider: openai-codex\n  billing: subscription\n  model: gpt-6.2-sol\n  effort: high\n"


def design_with_verify(directory, *, pi_verifier=True):
    """design-review-flow with a third stage verify (role verifier) after review, design_review on Pi, and verifier on
    Pi (pi_verifier) or Codex: both later stages work in the author's checkout."""
    directory = Path(directory)
    roles = directory / ".agent-handoff/roles.yaml"
    text = re.sub(r"(?m)^(design_review:\n(?:  host: .*\n)?(?:  worktree: .*\n)?)(  (?:harness|model|effort): .*\n)+",
                  lambda m: m.group(1) + PI_FIELDS, read(roles), count=1)
    verifier = PI_FIELDS if pi_verifier else "  harness: codex\n  model: gpt-6.2-sol\n  effort: high\n"
    roles.write_text(text + "verifier:\n  host: herdr-app\n%s  name: verify\n" % verifier, encoding="utf-8")
    flows = directory / ".agent-handoff/workflows.yaml"
    text = read(flows)
    start = text.index("\ndesign-review-flow:\n")
    end = text.find("\n\n", start + 1)
    block = text[start:end if end != -1 else len(text)]
    new = block.replace("    role: design_review\n    failure: implement\n    blocked: starter\n    next: end\n",
                        "    role: design_review\n    failure: implement\n    blocked: starter\n    next: verify\n")
    assert new != block
    new += '\n  verify:\n    role: verifier\n    failure: implement\n    blocked: starter\n    next: end\n    prompt: "verify"'
    flows.write_text(text.replace(block, new, 1), encoding="utf-8")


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
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith(("GIT_", "FAKE_", "HANDOFF_", "CHIRP_", "HERDR_", "HC_", "XDG_"))
                    and key not in ("BASH_ENV", "ENV", "CLAUDE_PROJECT_DIR", "PI_CODING_AGENT",
                                    "PI_PROVIDER", "PI_MODEL", "PI_REASONING_LEVEL", "PI_SESSION_ID")}
        self.env["HANDOFF_ENTER_WAIT"] = "0"
        path = self.env.get("PATH", os.defpath)
        self.path = f"{self.tmp / 'python-bin'}{os.pathsep}{path}"
        self.env.update(HOME=str(self.home), PATH=self.path)
        self.hook_home(self.home)
        self._executable(self.tmp / "python-bin" / "python3",
                         f'#!/bin/sh\nexec {shlex.quote(sys.executable)} "$@"\n')
        git = shlex.quote(shutil.which("git", path=path) or "git")
        self._executable(self.gitshim / "git", GIT_SHIM.replace("@REAL_GIT@", git))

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

    def _template(self, name):
        """The seed repo ("seed") or the seed repo with the add-export change ("change"), built once per Sandbox."""
        template = self.tmp / "templates" / name
        if not template.is_dir():
            if name == "change":
                self._copy("seed", template)
                self.add_change(template)
            else:
                self.run(["git", "init", "-q", "-b", "main", template], stderr=subprocess.STDOUT, check=True)
                with (template / ".git" / "config").open("a", encoding="utf-8") as stream:
                    stream.write("[user]\n\temail = test@example.com\n\tname = Handoff Test\n"
                                 "[commit]\n\tgpgsign = false\n")
                (template / ".gitignore").write_text("/.agent-handoff/\n", encoding="utf-8")
                (template / "README.md").write_text("seed\n", encoding="utf-8")
                self.git(template, "add", ".gitignore", "README.md")
                self.git(template, "commit", "-qm", "seed")
        return template

    def _copy(self, name, directory):
        shutil.copytree(self._template(name), directory, symlinks=True, dirs_exist_ok=True)

    def new_repo(self, directory):
        self._copy("seed", directory)

    def add_change(self, directory):
        change = Path(directory) / "openspec" / "changes" / "add-export"
        change.mkdir(parents=True, exist_ok=True)
        (change / "proposal.md").write_text("p\n", encoding="utf-8")
        self.git(directory, "add", "openspec")
        self.git(directory, "commit", "-qm", "change")

    def new_loop(self, directory, mode="shared", trig="ask", max_rounds=3):
        self._copy("change", directory)
        self.git(directory, "switch", "-q", "-c", "feature/add-export")
        loop = Path(directory) / ".agent-handoff" / "add-export" / "loop.yaml"
        loop.parent.mkdir(parents=True)
        # trig: auto is the coding-auto-flow workflow, ask the coding-review-flow one.
        auto = trig == "auto"
        loop.write_text(LOOP.format(directory=directory, mode=mode, max_rounds=max_rounds,
                                    workflow="coding-auto-flow" if auto else "coding-review-flow",
                                    review_next="finish" if auto else "end",
                                    finish_stage=FINISH_STAGE if auto else "", finish_session=FINISH_SESSION if auto else "",
                                    finish_template=FINISH_TEMPLATE if auto else ""), encoding="utf-8")

    def new_project(self, directory, host="xirp"):
        """A project whose roles.yaml is the example, each role on host (None: no host anywhere)."""
        self._copy("change", directory)
        self.git(directory, "branch", "feature/add-export")
        handoff = Path(directory) / ".agent-handoff"
        handoff.mkdir()
        text = read(SKILL / "roles.example.yaml")
        (handoff / "roles.yaml").write_text(role_hosts(text, host) if host else text, encoding="utf-8")
        self.seed_workflows(directory)

    @staticmethod
    def seed_workflows(directory):
        """The project's workflows.yaml, a copy of the example as the installer makes it, when missing."""
        path = Path(directory) / ".agent-handoff" / "workflows.yaml"
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(read(SKILL / "workflows.example.yaml"), encoding="utf-8")

    @staticmethod
    def stage_set(project, stage, key, value, tasks=False):
        """Set key on the stage of every workflow in the project's workflows.yaml (copied from the example when
        missing), right after the stage's role line; workflows whose implement role is starter are left as they are,
        and so is a worktree of a task workflow (task_default refuses one) unless tasks."""
        path = Path(project) / ".agent-handoff" / "workflows.yaml"
        text = read(path) if path.is_file() else read(SKILL / "workflows.example.yaml")
        blocks = re.split(r"(?m)^(?=\S[^\n]*:\n)", text)

        def edit(block):
            # The stage's own lines lose any earlier value of key; the new one follows its role line.
            m = re.search(r"(?m)^  %s:\n(?:    [^\n]*\n)*" % stage, block)
            if m is None:
                return block
            lines = re.sub(r"(?m)^    %s: [^\n]*\n" % key, "", m.group())
            lines = re.sub(r"(?m)^(    role: [^\n]*\n)", r"\g<1>    %s: %s\n" % (key, value.replace("\\", "\\\\")),
                           lines, count=1)
            return block[:m.start()] + lines + block[m.end():]
        skip = ("    role: starter\n",) + (() if tasks or key != "worktree" else ("    role: task_",))
        text = "".join(block if any(m in block for m in skip) else edit(block) for block in blocks)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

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
        """handoff-write for add-export; a call that sets no --note gets one, as every record needs a note."""
        note = () if "--note" in args else ("--note", "test round")
        return self.run_write(directory, ("--change", "add-export", *args, *note), env, stderr=subprocess.STDOUT)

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
        return self.run_entry("set", directory, args, {**defaults, **(env or {})}, **options)

    def deleted(self):
        return read(self.state / "deleted").rstrip("\n")

    def pf(self, directory, path, *sections, env=None, **options):
        # roles.yaml is checked as handoff-doctor checks it: staged by the default workflow, prompts composed.
        code = ("import os, sys, tempfile; sys.path[:0] = [sys.argv[1], sys.argv[2]]; "
                "from handoff_runtime import checks, kvfile, workflows; path = sys.argv[3]\n"
                "if os.path.basename(path) == 'roles.yaml' and os.path.isfile(path):\n"
                "    kv = kvfile.load(path); scratch = tempfile.mkstemp()[1]\n"
                "    workflows.stage_roles(kv, workflows.select(os.path.dirname(os.path.dirname(path)), '', kv), scratch)\n"
                "    sys.exit(checks.preflight(scratch, sys.argv[4:], path))\n"
                "sys.exit(checks.preflight(path, sys.argv[4:]))")
        return self.run(["python3", "-I", "-B", "-c", code, RUNTIME, AGENT, path, *sections], cwd=directory,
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
        return f"{bindir}:{self.tmp / 'python-bin'}:/usr/bin:/bin"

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

    def hs(self):
        return self.state / "herdr"

    def herdr_calls(self):
        return read(self.hs() / "calls").rstrip("\n")

    def herdr_prompts(self):
        return read(self.hs() / "prompts").rstrip("\n")

    def _host_roles(self, directory, host, lines):
        roles = Path(directory) / ".agent-handoff" / "roles.yaml"
        template = roles if roles.is_file() else SKILL / "roles.example.yaml"
        roles.write_text("\n".join((*lines, role_hosts(read(template), host))), encoding="utf-8")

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
        (directory / ".agent-handoff").mkdir()
        self._host_roles(directory, "herdr-app", lines)
        self.seed_workflows(directory)
        self.use_project(directory)

    def author_term(self, terminal, program, cwd):
        data = {"address": terminal, "state": "live", "argv": [program], "turn": 1, "cwd": str(cwd)}
        (self.hc() / f"term-{terminal}").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def dstart(self, directory, *args, env=None, change="add-export", **options):
        flags = {**self.env, **(env or {})}
        defaults = {"HANDOFF_NOTIFY": FAKES / "notify.py", "HANDOFF_CREATE_WAIT": "2",
                    "HC_TERMINAL_ID": flags.get("AUTHOR", "tA"), "CHIRP_SESSION_ID": flags.get("T_CHIRP", "")}
        return self.run_entry("start", directory, (change, "--workflow", "design-review-flow", *args),
                              {**defaults, **(env or {})}, **options)


LOOP = r"""change: add-export
workflow: {workflow}
start: implement
stage_implement:
  next: review
  max_round: {max_rounds}
stage_review:
  next: {review_next}
  failure: implement
{finish_stage}session_implement:
  session: impl-1
  worktree: {directory}
session_review:
  session:
  worktree:
{finish_session}template_implement:
  host: xirp
  prompt: "implement {{change}} round {{round}} at {{head}} report {{report}}"
template_review:
  host: xirp
  worktree: {mode}
  harness: codex
  model: gpt-6.1-sol
  effort: high
  name: "codex - review - {{change}}"
  prompt: "$change-impl-review {{change}} commit {{head}} round {{round}} reports .agent-handoff/{{change}}/reviews/ previous {{report}} {{author}}"
{finish_template}"""
# The finish stage of a coding-auto-flow loop (LOOP's trig auto).
FINISH_STAGE = "stage_finish:\n  next: end\n"
FINISH_SESSION = "session_finish:\n  session:\n  worktree:\n"
FINISH_TEMPLATE = r"""template_finish:
  host: xirp
  worktree: shared
  harness: codex
  model: gpt-5.6-terra
  effort: medium
  name: "codex - finish - {change}"
  prompt: "$openspec-commit {change}"
"""


GIT_SHIM = r"""#!/usr/bin/env bash
if [[ -n "${FAKE_GIT_REFUSE_REMOVE:-}" && -e "$FAKE_GIT_REFUSE_REMOVE.refuse" && " $* " == *" worktree remove $FAKE_GIT_REFUSE_REMOVE"* ]]; then rm -f "$FAKE_GIT_REFUSE_REMOVE.refuse"; echo "fatal: refused" >&2; exit 1; fi
if [[ -n "${FAKE_GIT_LIST_FAIL:-}" && -e "$FAKE_GIT_LIST_FAIL" && " $* " == *" worktree list "* ]]; then rm -f "$FAKE_GIT_LIST_FAIL"; exit 1; fi
if [[ -n "${FAKE_GIT_MOVE_TO:-}" && "$1" == -C && " $* " == *" worktree add "* ]]; then @REAL_GIT@ -C "$2" update-ref refs/heads/feature/add-export "$FAKE_GIT_MOVE_TO"; fi
exec @REAL_GIT@ "$@"
"""

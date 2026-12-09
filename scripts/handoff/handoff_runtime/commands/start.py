"""handoff-start: start a handoff loop for one OpenSpec change, or a task loop (--name), or open one role alone.

The workflow comes from <main worktree>/.agent-handoff/workflows.yaml (refused when missing), and the roles its stages
name from roles.yaml. Both are read into a scratch file with one section per stage, so overrides never touch them.
The handoff-doctor checks run first for every stage's role; any failure opens nothing.
"""
from __future__ import annotations

import dataclasses
import os
import shutil
import sys
import tempfile
from typing import Dict, List, Optional

from agent_runtime import AgentError, git, proc
from agent_runtime import start as agent_start

from .. import HandoffError, change_from_arg, checks, is_id, kvfile, launch, workflows, worktree
from ..harness import HARNESSES, OVERRIDE_FORMAT, Harness, parse_override, shared_worktree_error
from ..hosts import HOSTS, current, herdr
from ..hosts.delivery import Status
from ..kvfile import KV
from ..model import (HOST_NAMES, RoleTemplate, moved_settings_check, no_host_error, role_prompt_check, session_sec,
                     template_sec, top_host_check)
from ..notify import notify
from ..prompts import apply_override, message, render
from . import design

HELP = """Start a handoff loop for one OpenSpec change, a task loop, or open one role alone.
Usage: handoff-start <branch> [--worktree new|here] [--workflow <name>] [--set <stage>=<override>]...
                     [--session <stage>=<id>]... [--host <host>]
       handoff-start --name <loop-name> --prompt <text> [--workflow <name>] [--set <stage>=<override>]...
                     [--session <stage>=<id>]... [--host <host>]
       handoff-start [<branch>] --role <role> [--prompt <text>] [--host <host>]
  <branch>                    feature/<change-id>, or the change id alone; no other branch prefix
  --worktree new|here         the loop's start worktree, where the start stage and every stage without
                              worktree: new work. new (default): ../<repo>-<change-id>;
                              here: the current checkout, which must be on feature/<change-id>
  --set <stage>=<override>    override the role of that stage of the workflow for this loop (repeatable)
                              <override>: %s
  --session <stage>=<id>      reuse an existing session (Xirp ID, herdr pane or Herdr app terminal) for that stage;
                              not the start stage, whose session this command opens (repeatable)
  --workflow <name>           the workflow of this loop (default: the default of workflows.yaml, or its
                              task_default with --name). A workflow whose start stage has role starter (example:
                              design-review-flow) starts a design review loop: the session running this command, in a
                              clean checkout on feature/<change-id> with the change committed, is the author; the other
                              stages open from their roles in that checkout (--worktree and --set on the start stage
                              are refused)
  --host xirp|herdr|herdr-app open every role of this run on that host. Without it a role opens on the workflow's
                              host, else its own host in roles.yaml, else the host of the session running this
                              command; with none of them (a plain terminal) nothing starts. The session running this
                              command stays the starter.
  --role <role>               open the roles.yaml section <role> alone, with no loop: its tool, model and effort on its
                              host, through agent-start. With <branch> (any branch agent-start resolves; a missing one
                              is created) it works in that branch's worktree, else in the current directory. The first
                              message is the role's instructions followed by --prompt. A role with profile is refused.
  --name <loop-name>          start a task loop: a loop with no OpenSpec change, in the current checkout (clean, on
                              whatever branch it is on; no branch or worktree is created). Each round commits there.
                              The kebab-case name stands in for the change id in the other commands. Its workflow may
                              have no stage with worktree: new and no start stage with role starter; every stage runs.
                              Do not switch the checkout to another branch while the loop runs: that is not detected.
  --prompt <text>             with --role: the task for this one use; with --name: the task of the loop, saved in
                              .agent-handoff/<loop-name>/task.md
Role templates: <main worktree>/.agent-handoff/roles.yaml (not tracked by Git).
Workflows: <main worktree>/.agent-handoff/workflows.yaml (not tracked by Git), created from the agent-handoff skill's
workflows.example.yaml by the project installer; without it no loop starts. Each stage's prompt, then its role's
instructions, then the handoff-write command for the stage's record make up every round's message.
The handoff-doctor checks run first for every stage's role; any failure opens nothing.
""" % OVERRIDE_FORMAT
FIRST_REPORT = "（無）"
# handoff-start's own options: a --role or --prompt value that is exactly one of them is read as a missing value.
OPTIONS = ("--workflow", "--set", "--session", "--worktree", "--role", "--prompt", "--name", "--host", "-h", "--help")
# Removed options and what replaces them (design D11).
OLD_OPTIONS = {"--impl": "--set <stage>=<override>", "--review": "--set <stage>=<override>",
               "--reviewer-session": "--session <stage>=<session>"}
# Template keys copied into loop.yaml, in order; provider and billing only when set.
TEMPLATE_KEYS = ("worktree", "harness", "model", "effort", "name", "prompt", "profile", "provider", "billing")


def _start_stage(loop_dir: str) -> str:
    return worktree.load_loop(loop_dir).value("start")


def _pending(loop_dir: str) -> bool:
    return worktree.load_loop(loop_dir).value(session_sec(_start_stage(loop_dir)) + ".pending_prompt") == "true"


def _unconfirmed(change: str, loop_dir: str, stage: str, session: str, wt: str, head: str) -> None:
    """The host did not confirm the start stage's first prompt. It is not sent again (the host's message names the
    file holding it); one attention notice says so (codex-herdr-app-r01/F-04)."""
    notify({"change": change, "round": "1", "commit": head[:7], "agent": "", "session_id": "", "cwd": wt, "stage": stage},
           "attention", "到該 Session 確認是否收到；沒收到就把 %s/%s-unconfirmed.txt 的內容貼給它，再刪掉該檔案。" % (loop_dir, stage),
           "無法確認交給 %s 的第一則 prompt 是否送達（Session %s），未重送。" % (stage, session))


def _copy_template(src: KV, sec: str, loop: str, dest: str, worktree_default: bool = True) -> None:
    """Copy one role template from the roles file into loop.yaml under dest; a stage other than the start stage
    (worktree_default) gets worktree: shared when it sets none."""
    for k in TEMPLATE_KEYS:
        v = src.get(sec + "." + k)
        if v is None or (k in ("provider", "billing") and v == ""):
            continue
        if k == "worktree" and v == "":
            v = "shared"
        kvfile.write_key(loop, "%s.%s" % (dest, k), '"%s"' % v)
    if worktree_default and kvfile.load(loop).get(dest + ".worktree") is None:
        kvfile.write_key(loop, dest + ".worktree", "shared")


def session_native(roles: KV, sec: str, stage: str, sid: str) -> str:
    """Check that a session given with --session for a stage exists; the native session it runs, when its host reports
    one. The host reads the stage's role from a loop file, and loop.yaml does not exist yet."""
    t = RoleTemplate.from_kv(roles, sec)
    rdir = tempfile.mkdtemp()
    try:
        with open(worktree.loop_yaml(rdir), "w", encoding="utf-8") as f:
            f.write("%s:\n  host: %s\n  harness: %s\n%s:\n  herdr_session: %s\n"
                    % (template_sec(stage), t.host, t.harness, session_sec(stage), herdr.session_choice(roles)))
        host = HOSTS.get(t.host)
        found = host is not None and host.exists(rdir, stage, sid)
        native = worktree.load_loop(rdir).value(session_sec(stage) + ".native_session")
    finally:
        shutil.rmtree(rdir, ignore_errors=True)
    if not found:
        raise HandoffError("the %s stage's %s session '%s' was not found" % (stage, t.host, sid))
    return native


def _branch_in_use(main: str, branch: str) -> str:
    """The worktrees that have branch checked out, one per line."""
    try:
        return "\n".join(git.branch_worktrees(main, branch))
    except AgentError as e:
        raise HandoffError(str(e))


def _rerun(change: str, loop_dir: str) -> str:
    """The command that resumes the loop's waiting start stage role."""
    if worktree.load_loop(loop_dir).value("phase") == "task":
        return "handoff-start --name %s --prompt <any text; task.md is kept>" % change
    return "handoff-start " + change


def _resume(change: str, loop_dir: str) -> int:
    """A start stage role that stopped at a dialog when this loop started: send the prompt to the same pane."""
    loop, stage = worktree.loop_yaml(loop_dir), _start_stage(loop_dir)
    wt = kvfile.load(loop).value(session_sec(stage) + ".worktree")
    dv = launch.open_role(loop_dir, stage, wt, git.head(wt), "1", FIRST_REPORT)
    if dv.status is Status.UNCONFIRMED:
        sid = kvfile.load(loop).value(session_sec(stage) + ".session")
        _unconfirmed(change, loop_dir, stage, sid, wt, git.head(wt))
        print("%s prompt not confirmed for %s (not sent again)\n  %s: %s\n  worktree: %s" % (stage, change, stage, sid, wt))
        return 0
    if dv.status is not Status.CONFIRMED:
        raise HandoffError("the %s role still waits; answer the dialog, then run %s again" % (stage, _rerun(change, loop_dir)))
    kvfile.write_key(loop, session_sec(stage) + ".session", dv.session)
    print("%s prompt sent for %s\n  %s: %s\n  worktree: %s" % (stage, change, stage, dv.session, wt))
    return 0


def _waiting_task(name: str, main: str) -> Optional[str]:
    """The task loop of that name whose start stage role waits at a dialog, when this checkout holds it; else None."""
    d, top = worktree.find_any_loop(name, main), git.toplevel()
    if (d is not None and top is not None and worktree.load_loop(d).value("phase") == "task" and _pending(d)
            and os.path.realpath(os.path.dirname(os.path.dirname(d))) == os.path.realpath(top)):
        return d
    return None


def _waiting(change: str, main: str, task: bool) -> Optional[str]:
    """The loop whose start stage role waits at a dialog, which a rerun resumes from its recorded host; else None."""
    if task:
        return _waiting_task(change, main)
    d = worktree.find_loop_dir(change, main)
    if d is None or worktree.load_loop(d).value("phase") in ("design", "task") or not _pending(d):
        return None
    return d


def _create_worktree(main: str, change: str, mode: str) -> str:
    branch = "feature/" + change
    if mode == "here":
        wt = git.toplevel()
        if wt is None:
            raise HandoffError("not inside a Git worktree")
        current = proc.run(["git", "-C", wt, "branch", "--show-current"]).stdout.rstrip("\n")
        if current != branch:
            raise HandoffError("--worktree here needs a checkout on %s; %s is on %s" % (branch, wt, current))
        return wt
    in_use = _branch_in_use(main, branch)
    if in_use:
        raise HandoffError("%s is already checked out in %s (use --worktree here there, or free it)" % (branch, in_use))
    wt = "%s/%s-%s" % (os.path.dirname(main), os.path.basename(main), change)
    if os.path.exists(wt):
        raise HandoffError(wt + " already exists")
    r = git.worktree_add(main, wt, branch)
    sys.stdout.write(r.stdout)
    sys.stdout.flush()
    sys.stderr.write(r.stderr)
    if r.returncode != 0:
        raise HandoffError("cannot create worktree " + wt)
    return wt


def stage_lines(wf: workflows.Workflow) -> str:
    """The workflow's start, then the loop.yaml sections of its stages (design D10): next, failure, max_round and
    blocked, when set; then the workflow's end."""
    out = "start: %s\n" % wf.start
    for name, st in wf.stages.items():
        out += "stage_%s:\n" % name + "".join("  %s: %s\n" % (k, getattr(st, k))
                                               for k in ("next", "failure", "max_round", "blocked") if getattr(st, k))
    return out + ("workflow_end: %s\n" % wf.end if wf.end else "")


def starter_lines() -> str:
    """The starter sections: the host session running this command, when its host reports a supported agent in it
    (add-handoff-blocked-routing D1). A plain shell, or no host session, is no starter."""
    here = current()
    if here is None:
        return ""
    host, session = here
    hs = herdr.session_choice(KV("")) if host == "herdr" else ""
    agent = HOSTS[host].agent_of(session, hs)
    if agent not in HARNESSES:
        return ""
    return ("starter:\n  session: %s\n" % session + ("  herdr_session: %s\n" % hs if hs else "")
            + "starter_template:\n  host: %s\n  harness: %s\n" % (host, agent))


def _task_checkout(name: str, main: str) -> str:
    """The checkout a task loop works in (add-handoff-task-loop D2): this Git worktree, clean, with no loop of that name
    in any worktree of the repository."""
    wt = git.toplevel()
    if wt is None:
        raise HandoffError("not inside a Git worktree")
    if not git.clean(wt):
        raise HandoffError("%s has uncommitted changes; commit or clean them before starting a task loop" % wt)
    d = worktree.find_any_loop(name, main)
    if d is not None:
        raise HandoffError("a loop named %s already exists: %s (clean it up with handoff-cleanup %s first)" % (name, d, name))
    return wt


def _start(change: str, mode: str, main: str, scratch: str, tfile: str, wf: workflows.Workflow,
           sessions: Dict[str, str], task: Optional[str] = None) -> int:
    """Start a loop for a change, or with task (its text) a task loop in the current checkout (add-handoff-task-loop).
    sessions: the sessions given with --session, by stage."""
    d = worktree.find_any_loop(change, main)
    if task is not None:
        # The task loop's start role waits at a dialog: the same command, in the loop's own checkout, sends it its first
        # prompt; from any other checkout the name is in use (codex-handoff-task-loop-impl-r02/F-03).
        waiting = _waiting_task(change, main)
        if waiting is not None:
            return _resume(change, waiting)
        here = _task_checkout(change, main)
        mode = "here"  # the checkout in use is checked, never feature/<name> (codex-handoff-task-loop-impl-r01/F-04)
    elif d is not None and worktree.load_loop(d).value("phase") in ("design", "task"):
        kind = worktree.load_loop(d).value("phase")
        raise HandoffError("the %s loop of %s is not cleaned up (%s); run handoff-cleanup %s first" % (kind, change, d, change))
    first, others = wf.start, [s for s in wf.stages if s != wf.start]
    if not checks.preflight_or_refuse("handoff-start", tfile, [first] + others):
        return 1
    branch = "feature/" + change
    if task is None and proc.run(["git", "-C", main, "show-ref", "--verify", "--quiet",
                                  "refs/heads/" + branch]).returncode != 0:
        raise HandoffError("branch %s does not exist (run opsx-branch %s first)" % (branch, change))
    # The start stage works on the branch, so the change must be there (planning is usually committed on it).
    if task is None and proc.run(["git", "-C", main, "cat-file", "-e",
                                  "%s:openspec/changes/%s" % (branch, change)]).returncode != 0:
        raise HandoffError("no active OpenSpec change '%s' on %s (commit its artifacts on that branch first)" % (change, branch))
    roles = kvfile.load(scratch)
    natives = {st: session_native(roles, st, st, sid) for st, sid in sessions.items()}

    # What the harnesses require of the worktrees, before any worktree or session (design decisions 1, 2 and 8).
    impl = RoleTemplate.from_kv(roles, first)
    h = HARNESSES.get(impl.harness) or Harness()
    why = shared_worktree_error(roles, [first] + others) or (h.branch_error(main, branch) if mode == "new" else None)
    if why:
        raise HandoffError(why)

    d = worktree.find_loop_dir(change, main)
    if task is None and d is not None and _pending(d):
        return _resume(change, d)

    wt = here if task is not None else _create_worktree(main, change, mode)
    d = worktree.change_dir(wt, change)
    loop = worktree.loop_yaml(d)
    if os.path.exists(loop):
        raise HandoffError("a loop already exists: " + loop)
    # A file the harness creates there is the loop's (handoff-cleanup removes it); its messages carry this command's name.
    try:
        owned = h.prepare_worktree(impl, wt)
    except HandoffError as e:
        for line in str(e).split("\n"):
            print("handoff-start: " + line, file=sys.stderr)
        return 1

    try:
        os.makedirs(d, exist_ok=True)
        kind = "phase: task\nbase: %s\n" % git.head(wt) if task is not None else ""
        with open(loop, "w", encoding="utf-8") as f:
            f.write("change: %s\n%sworkflow: %s\n" % (change, kind, wf.name) + stage_lines(wf) + starter_lines()
                    + "%s:\n  session:\n  worktree: %s\n" % (session_sec(first), wt)
                    + "".join("%s:\n  session: %s\n  worktree:\n" % (session_sec(st), sessions.get(st, "")) for st in others))
        if task is not None:
            with open(d + "/task.md", "w", encoding="utf-8", newline="") as f:
                f.write(task)
    except OSError:
        raise HandoffError("cannot write " + loop)
    if owned:
        kvfile.write_key(loop, session_sec(first) + ".pi_settings", owned)
    for st, native in natives.items():
        # A reused herdr session is known by the native session it ran when checked; a later different one is not it.
        if native:
            kvfile.write_key(loop, session_sec(st) + ".native_session", native)
        # A task loop's cleanup leaves a session it did not open alone.
        if task is not None:
            kvfile.write_key(loop, session_sec(st) + ".adopted", "true")
    for st in [first] + others:
        _copy_template(roles, st, loop, template_sec(st), st != first)
        host = RoleTemplate.from_kv(roles, st).host
        kvfile.write_key(loop, template_sec(st) + ".host", host)
        if host == "herdr":
            kvfile.write_key(loop, session_sec(st) + ".herdr_session", herdr.session_choice(roles))

    why = h.worktree_error(impl, wt, main)
    if why:
        raise HandoffError(why + "; the %s role was not opened" % first)
    head = git.head(wt)
    name = render(impl.name, change, head, "1", FIRST_REPORT)
    prompt = message(impl.prompt, first, False, change, head, "1", FIRST_REPORT, "", impl.harness, impl.model)
    dv = launch.open_host(d, first, wt, name, prompt, impl)
    sid = dv.session
    if dv.status is Status.UNCONFIRMED:
        sid = kvfile.load(loop).value(session_sec(first) + ".session")
        _unconfirmed(change, d, first, sid, wt, head)
    elif dv.status is not Status.CONFIRMED:
        if _pending(d):
            raise HandoffError("the %s role's pane is kept; fix the cause above (for a dialog, answer it there), "
                               "then run %s again" % (first, _rerun(change, d)))
        raise HandoffError("could not open the %s session" % first)
    kvfile.write_key(loop, session_sec(first) + ".session", sid)
    given = ", ".join("%s %s" % kv for kv in sessions.items())
    print(("Task loop" if task is not None else "Loop") + " started for %s\n  %s: %s (%s)\n  worktree: %s\n  loop:     %s\n"
          "  sessions: %s\n  workflow: %s" % (change, first, name, sid, wt, loop,
                                              given or "later stages open on their first handoff", wf.name))
    return 0


def _stage_values(given: List[str], option: str, wf: workflows.Workflow) -> Dict[str, str]:
    """The <stage>=<value> pairs of a repeated option, each naming a stage of the workflow."""
    out: Dict[str, str] = {}
    for v in given:
        stage, sep, value = v.partition("=")
        if not sep or not value:
            raise HandoffError("%s needs <stage>=<value>, got '%s'" % (option, v))
        if stage not in wf.stages:
            raise HandoffError("%s %s: '%s' is not a stage of the workflow %s (its stages: %s)"
                               % (option, v, stage, wf.name, ", ".join(wf.stages)))
        if stage in out:
            raise HandoffError("%s names the stage %s twice" % (option, stage))
        out[stage] = value
    return out


def start_role(branch: str, role: str, prompt: str, host: str = "") -> int:
    """handoff-start [<branch>] --role <role> [--prompt <text>] [--host <host>]: one agent from the role's template
    through agent-start, with no loop (agent-handoff-role-start). Its host is --host, else the role's, else the
    session's. Every refusal comes before agent-start creates a worktree or session."""
    main_wt = git.main_worktree()
    if main_wt is None:
        raise HandoffError("not inside a Git repository")
    path = main_wt + "/.agent-handoff/roles.yaml"
    if not os.path.isfile(path):
        raise HandoffError("role templates not found: %s (run the wk-agent-ops installer, or copy roles.example.yaml "
                           "there)" % path)
    kv = kvfile.load(path)
    top_host_check(kv)
    if not kv.section(role):
        raise HandoffError("role '%s' is not defined in %s; defined roles: %s"
                           % (role, path, ", ".join(k for k in kv.keys() if kv.section(k)) or "(none)"))
    role_prompt_check(kv, role)
    t = RoleTemplate.from_kv(kv, role)
    missing = [k for k in ("harness", "model", "effort") if not getattr(t, k)]
    if missing:
        raise HandoffError("%s template is missing: %s" % (role, " ".join(missing)))
    h = HARNESSES.get(t.harness)
    if h is None:
        raise HandoffError("%s template harness must be one of %s, got '%s'" % (role, ", ".join(HARNESSES), t.harness))
    if t.profile:
        raise HandoffError("%s sets profile, which is not supported when a role is started alone (--role); remove it "
                           "or open the role in a loop" % role)
    here = current()
    host = host or t.host or (here[0] if here else "")
    if not host:
        raise HandoffError(no_host_error(role))
    h.check_template(dataclasses.replace(t, host=host), role)
    model = h.alone_model(t, role)
    text = " ".join(x for x in (t.instructions, prompt.strip()) if x)
    if not text:
        raise HandoffError("nothing to send to %s: add --prompt <text>, or instructions to the role in roles.yaml" % role)
    args = ([branch, "--worktree"] if branch else []) + ["--agent", t.harness, "--model", model, "--effort", t.effort,
                                                         "--host", host, "--prompt=" + text]
    return agent_start.main(args)


def main(args: List[str]) -> int:
    change, mode, workflow, host = "", "new", "", ""
    given: List[str] = []
    sets: List[str] = []
    session_args: List[str] = []
    role = prompt = name = None
    i = 0
    while i < len(args):
        a, v = args[i], args[i + 1] if i + 1 < len(args) else ""
        if a in ("-h", "--help"):
            sys.stdout.write(HELP)
            return 0
        if a == "--design":
            raise HandoffError("--design was removed; start a design review loop with --workflow design-review-flow")
        if a in OLD_OPTIONS:
            raise HandoffError("%s was removed; use %s instead" % (a, OLD_OPTIONS[a]))
        if a in ("--role", "--prompt", "--name"):
            # The next argument is the value as written, unless it is blank or exactly one of OPTIONS.
            if i + 1 >= len(args) or not v.strip() or v in OPTIONS:
                raise HandoffError("%s needs a value" % a + {"--role": " (a role name)", "--prompt": " (the task text)",
                                                             "--name": " (the loop name)"}[a])
            if a == "--role":
                role = v
            elif a == "--name":
                name = v
                given.append(a)
            else:
                prompt = v
            i += 2
            continue
        if a == "--finish":
            raise HandoffError("--finish was removed; choose the workflow instead: --workflow coding-auto-flow finishes "
                               "after a passing review, --workflow coding-review-flow (the example's default) does not")
        if a == "--host":
            if v not in HOST_NAMES:
                raise HandoffError("--host must be one of %s, got '%s'" % (", ".join(HOST_NAMES), v))
            host = v
            i += 2
            continue
        if a in ("--worktree", "--workflow", "--set", "--session"):
            if a == "--worktree":
                mode = v
            elif a == "--workflow":
                workflow = v
            elif a == "--set":
                sets.append(v)
            else:
                session_args.append(v)
            given.append(a)
            i += 2
            continue
        if a.startswith("-"):
            raise HandoffError("unknown option: " + a)
        if change:
            raise HandoffError("only one change id is allowed")
        change = a
        i += 1
    if prompt is not None and role is None and name is None:
        raise HandoffError("--prompt needs --role or --name (a change loop's prompts come from its workflow)")
    if role is not None:
        if given:
            raise HandoffError("--role cannot be combined with %s: --role opens one role without a loop" % given[0])
        return start_role(change, role, prompt or "", host)
    if name is not None:
        # A task loop (add-handoff-task-loop D1): the name stands in for the change id.
        if prompt is None:
            raise HandoffError("--name needs --prompt (the task of the loop)")
        if change:
            raise HandoffError("--name cannot be combined with a branch: a task loop works on the current checkout")
        if "--worktree" in given:
            raise HandoffError("--name cannot be combined with --worktree: a task loop works in the current checkout")
        if not is_id(name):
            raise HandoffError("the loop name must be kebab-case, got '%s'" % name)
        if name == "archive":
            raise HandoffError("the loop name archive is reserved: .agent-handoff/archive/ holds the cleaned-up loops")
        change = name
    if not change:
        sys.stderr.write(HELP)
        return 1
    change = change_from_arg(change)
    if not is_id(change):
        raise HandoffError("change must be a kebab-case id")
    if mode not in ("new", "here"):
        raise HandoffError("--worktree must be new or here")
    if "--workflow" in given and not workflow:
        raise HandoffError("--workflow needs a workflow name")
    main_wt = git.main_worktree()
    if main_wt is None:
        raise HandoffError("not inside a Git repository")
    roles = main_wt + "/.agent-handoff/roles.yaml"
    fd, scratch = tempfile.mkstemp()
    os.close(fd)
    try:
        tfile = roles
        has_roles = os.path.isfile(roles)
        if has_roles:
            moved_settings_check(kvfile.load(roles))
        wf = workflows.select(main_wt, workflow, kvfile.load(roles) if has_roles else None, name is not None)
        overrides = _stage_values(sets, "--set", wf)
        sessions = _stage_values(session_args, "--session", wf)
        for st, ov in overrides.items():
            if parse_override(ov) is None:
                raise HandoffError("override must be %s, got '%s'" % (OVERRIDE_FORMAT, ov))
        if wf.start in sessions:
            raise HandoffError("--session %s=%s: the start stage's session is opened by this command"
                               % (wf.start, sessions[wf.start]))
        # The start stage's role decides the kind of loop (design D9).
        if wf.design:
            refused = (["--worktree"] if "--worktree" in given else []) + (["--set %s=..." % wf.start]
                                                                          if wf.start in overrides else [])
            if refused:
                raise HandoffError("the workflow %s starts a design loop, whose start stage is the author's; it does not "
                                   "take %s" % (wf.name, ", ".join(refused)))
        # A loop waiting at a dialog resumes on the host and pane loop.yaml recorded, before this run decides or checks
        # any host (codex-handoff-host-from-session-r02/F-01).
        waiting = None if wf.design else _waiting(change, main_wt, name is not None)
        if waiting is not None:
            return _resume(change, waiting)
        if has_roles:
            workflows.stage_roles(kvfile.load(roles), wf, scratch, host)
            tfile = scratch
            for st, ov in overrides.items():
                apply_override(scratch, workflows.scratch_sec(wf, st), ov)
        if wf.design:
            return design.start_design(change, main_wt, scratch, tfile, sessions, has_roles, wf)
        return _start(change, mode, main_wt, scratch, tfile, wf, sessions, prompt if name is not None else None)
    finally:
        os.remove(scratch)

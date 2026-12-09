"""handoff-start: start an implement–review–finish loop for one OpenSpec change, or a task loop (--name).

The workflow comes from <main worktree>/.agent-handoff/workflows.yaml (refused when missing), and the roles its stages
name from roles.yaml. Both are read into a scratch file with one section per stage, so overrides never touch them.
The handoff-doctor checks run first for all three stages; any failure opens nothing.
"""
from __future__ import annotations

import dataclasses
import os
import shutil
import sys
import tempfile
from typing import List, Optional

from agent_runtime import AgentError, git, proc
from agent_runtime import start as agent_start

from .. import HandoffError, change_from_arg, checks, is_id, kvfile, launch, workflows, worktree
from ..harness import HARNESSES, OVERRIDE_FORMAT, Harness, parse_override, shared_worktree_error
from ..hosts import HOSTS, current, herdr
from ..hosts.delivery import Status
from ..kvfile import KV
from ..model import HOST_NAMES, Role, RoleTemplate, moved_settings_check, no_host_error, role_prompt_check, top_host_check
from ..notify import notify
from ..prompts import apply_override, message, render
from . import design

HELP = """Start an implement–review–finish loop for one OpenSpec change, a task loop, or open one role alone.
Usage: handoff-start <branch> [--worktree new|here] [--impl <override>]
                     [--review <override>] [--workflow <name>] [--reviewer-session <id>] [--host <host>]
       handoff-start <branch> --workflow design-review-flow [--review <override>] [--reviewer-session <id>]
                     [--host <host>]
       handoff-start --name <loop-name> --prompt <text> [--workflow <name>] [--impl <override>]
                     [--review <override>] [--reviewer-session <id>] [--host <host>]
       handoff-start [<branch>] --role <role> [--prompt <text>] [--host <host>]
  <branch>                    feature/<change-id>, or the change id alone; no other branch prefix
  --worktree new|here         new (default): open the implementer in ../<repo>-<change-id>;
                              here: use the current checkout, which must be on feature/<change-id>
  --impl <override>           override the implement template for this loop
  --review <override>         override the review template for this loop
                              <override>: %s
  --workflow <name>           the workflow of this loop (default: the default of workflows.yaml, or its
                              task_default with --name). A workflow whose
                              implement role is starter (example: design-review-flow) starts a design review loop:
                              the session running this command, in a clean checkout on feature/<change-id> with the
                              change committed, is the author; the reviewer opens from the review stage's role in
                              that checkout (--review overrides it; --impl and --worktree are refused)
  --reviewer-session <id>     reuse an existing session (Xirp ID, herdr pane or Herdr app terminal) as the reviewer
  --host xirp|herdr|herdr-app open every role of this run on that host. Without it a role opens on the workflow's
                              host, else its own host in roles.yaml, else the host of the session running this
                              command; with none of them (a plain terminal) nothing starts. The session running this
                              command stays the starter.
  --role <role>               open the roles.yaml section <role> alone, with no loop: its tool, model and effort on its
                              host, through agent-start. With <branch> (any branch agent-start resolves; a missing one
                              is created) it works in that branch's worktree, else in the current directory. The first
                              message is the role's instructions followed by --prompt. A role with profile is refused.
  --name <loop-name>          start a task loop: an implement–review loop with no OpenSpec change, in the current
                              checkout (clean, on whatever branch it is on; no branch or worktree is created). Each
                              round commits there. The kebab-case name stands in for the change id in the other
                              commands. Its workflow's review must lead to end, with no worktree: new and an implement
                              role other than starter; a finish stage is not used. Do not switch the checkout to
                              another branch while the loop runs: that is not detected.
  --prompt <text>             with --role: the task for this one use; with --name: the task of the loop, saved in
                              .agent-handoff/<loop-name>/task.md
Role templates: <main worktree>/.agent-handoff/roles.yaml (not tracked by Git).
Workflows: <main worktree>/.agent-handoff/workflows.yaml (not tracked by Git), created from the agent-handoff skill's
workflows.example.yaml by the project installer; without it no loop starts. Each stage's prompt, then its role's
instructions, then the handoff-write command for the stage's record make up every round's message.
The handoff-doctor checks run first for all three roles; any failure opens nothing.
""" % OVERRIDE_FORMAT
FIRST_REPORT = "（無）"
# handoff-start's own options: a --role or --prompt value that is exactly one of them is read as a missing value.
OPTIONS = ("--workflow", "--impl", "--review", "--worktree", "--reviewer-session", "--role", "--prompt", "--name",
           "--host", "-h", "--help")
# Template keys copied into loop.yaml, in order; provider and billing only when set.
TEMPLATE_KEYS = ("worktree", "harness", "model", "effort", "name", "prompt", "profile", "provider", "billing")


def _pending(loop_dir: str) -> bool:
    return worktree.load_loop(loop_dir).value("implementer.pending_prompt") == "true"


def _unconfirmed(change: str, loop_dir: str, session: str, wt: str, head: str) -> None:
    """The host did not confirm the implementer's first prompt. It is not sent again (the host's message names the
    file holding it); one attention notice says so (codex-herdr-app-r01/F-04)."""
    notify({"change": change, "round": "1", "commit": head[:7], "agent": "", "session_id": "", "cwd": wt}, "attention", "",
           "到該 Session 確認是否收到；沒收到就把 %s/implementer-unconfirmed.txt 的內容貼給它，再刪掉該檔案。" % loop_dir,
           "無法確認交給 implementer 的第一則 prompt 是否送達（Session %s），未重送。" % session)


def _copy_template(src: KV, sec: str, loop: str, dest: str = "") -> None:
    """Copy one role template from the roles file into loop.yaml under dest (default <sec>_template)."""
    dest = dest or sec + "_template"
    for k in TEMPLATE_KEYS:
        v = src.get(sec + "." + k)
        if v is None or (k in ("provider", "billing") and v == ""):
            continue
        if k == "worktree" and v == "":
            v = "shared"
        kvfile.write_key(loop, "%s.%s" % (dest, k), '"%s"' % v)
    if dest != "implement_template" and kvfile.load(loop).get(dest + ".worktree") is None:
        kvfile.write_key(loop, dest + ".worktree", "shared")


def _reviewer_native(roles: KV, reviewer: str) -> str:
    """Check that the reviewer session exists; the native session it runs, when its host reports one. The host reads
    the review role from a loop file, and loop.yaml does not exist yet."""
    t = RoleTemplate.from_kv(roles, "review")
    rdir = tempfile.mkdtemp()
    try:
        with open(worktree.loop_yaml(rdir), "w", encoding="utf-8") as f:
            f.write("review_template:\n  host: %s\n  harness: %s\nreviewer:\n  herdr_session: %s\n"
                    % (t.host, t.harness, herdr.session_choice(roles)))
        host = HOSTS.get(t.host)
        found = host is not None and host.exists(rdir, "reviewer", reviewer)
        native = worktree.load_loop(rdir).value("reviewer.native_session")
    finally:
        shutil.rmtree(rdir, ignore_errors=True)
    if not found:
        raise HandoffError("the review role's %s session '%s' was not found" % (t.host, reviewer))
    return native


def _branch_in_use(main: str, branch: str) -> str:
    """The worktrees that have branch checked out, one per line."""
    try:
        return "\n".join(git.branch_worktrees(main, branch))
    except AgentError as e:
        raise HandoffError(str(e))


def _rerun(change: str, loop_dir: str) -> str:
    """The command that resumes the loop's waiting implementer."""
    if worktree.load_loop(loop_dir).value("phase") == "task":
        return "handoff-start --name %s --prompt <any text; task.md is kept>" % change
    return "handoff-start " + change


def _resume(change: str, loop_dir: str) -> int:
    """An implementer that stopped at a dialog when this loop started: send the prompt to the same pane."""
    loop = worktree.loop_yaml(loop_dir)
    wt = kvfile.load(loop).value("implementer.worktree")
    dv = launch.open_role(loop_dir, "implement_template", wt, git.head(wt), "1", FIRST_REPORT)
    if dv.status is Status.UNCONFIRMED:
        sid = kvfile.load(loop).value("implementer.session")
        _unconfirmed(change, loop_dir, sid, wt, git.head(wt))
        print("Implement prompt not confirmed for %s (not sent again)\n  implementer: %s\n  worktree:    %s" % (change, sid, wt))
        return 0
    if dv.status is not Status.CONFIRMED:
        raise HandoffError("the implementer still waits; answer the dialog, then run %s again" % _rerun(change, loop_dir))
    kvfile.write_key(loop, "implementer.session", dv.session)
    print("Implement prompt sent for %s\n  implementer: %s\n  worktree:    %s" % (change, dv.session, wt))
    return 0


def _waiting_task(name: str, main: str) -> Optional[str]:
    """The task loop of that name whose implementer waits at a dialog, when this checkout holds it; else None."""
    d, top = worktree.find_any_loop(name, main), git.toplevel()
    if (d is not None and top is not None and worktree.load_loop(d).value("phase") == "task" and _pending(d)
            and os.path.realpath(os.path.dirname(os.path.dirname(d))) == os.path.realpath(top)):
        return d
    return None


def _waiting(change: str, main: str, task: bool) -> Optional[str]:
    """The loop whose implementer waits at a dialog, which a rerun resumes from its recorded host; else None."""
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
    """The loop.yaml sections of the workflow's stages (design D4): next, failure, max_round and blocked, when set; then
    the workflow's end."""
    out = ""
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


def _start(change: str, mode: str, main: str, scratch: str, tfile: str, wf: workflows.Workflow, reviewer: str,
           task: Optional[str] = None) -> int:
    """Start a loop for a change, or with task (its text) a task loop in the current checkout (add-handoff-task-loop)."""
    d = worktree.find_any_loop(change, main)
    if task is not None:
        # The task loop's implementer waits at a dialog: the same command, in the loop's own checkout, sends it its first
        # prompt; from any other checkout the name is in use (codex-handoff-task-loop-impl-r02/F-03).
        waiting = _waiting_task(change, main)
        if waiting is not None:
            return _resume(change, waiting)
        here = _task_checkout(change, main)
        mode = "here"  # the checkout in use is checked, never feature/<name> (codex-handoff-task-loop-impl-r01/F-04)
    elif d is not None and worktree.load_loop(d).value("phase") in ("design", "task"):
        kind = worktree.load_loop(d).value("phase")
        raise HandoffError("the %s loop of %s is not cleaned up (%s); run handoff-cleanup %s first" % (kind, change, d, change))
    if not checks.preflight_or_refuse("handoff-start", tfile, list(wf.stages)):
        return 1
    branch = "feature/" + change
    if task is None and proc.run(["git", "-C", main, "show-ref", "--verify", "--quiet",
                                  "refs/heads/" + branch]).returncode != 0:
        raise HandoffError("branch %s does not exist (run opsx-branch %s first)" % (branch, change))
    # The implementer works on the branch, so the change must be there (planning is usually committed on it).
    if task is None and proc.run(["git", "-C", main, "cat-file", "-e",
                                  "%s:openspec/changes/%s" % (branch, change)]).returncode != 0:
        raise HandoffError("no active OpenSpec change '%s' on %s (commit its artifacts on that branch first)" % (change, branch))
    roles = kvfile.load(scratch)
    reviewer_native = _reviewer_native(roles, reviewer) if reviewer else ""

    # What the harnesses require of the worktrees, before any worktree or session (design decisions 1, 2 and 8).
    impl = RoleTemplate.from_kv(roles, "implement")
    h = HARNESSES.get(impl.harness) or Harness()
    why = shared_worktree_error(roles, "") or (h.branch_error(main, branch) if mode == "new" else None)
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
            f.write("change: %s\n%sworkflow: %s\n" % (change, kind, wf.name) + stage_lines(wf)
                    + starter_lines()
                    + "implementer:\n  session:\n  worktree: %s\n" % wt
                    + "reviewer:\n  session: %s\n  worktree:\n" % reviewer
                    + ("finish:\n  session:\n  worktree:\n" if task is None else ""))
        if task is not None:
            with open(d + "/task.md", "w", encoding="utf-8", newline="") as f:
                f.write(task)
    except OSError:
        raise HandoffError("cannot write " + loop)
    if owned:
        kvfile.write_key(loop, "implementer.pi_settings", owned)
    # A reused herdr reviewer is known by the native session it ran when checked; a later different one is not it.
    if reviewer_native:
        kvfile.write_key(loop, "reviewer.native_session", reviewer_native)
    # A task loop's cleanup leaves a reviewer it did not open alone.
    if reviewer and task is not None:
        kvfile.write_key(loop, "reviewer.adopted", "true")
    # A workflow without a finish stage has no finish template (move-design-review-to-workflow D2).
    in_loop = [r for r in Role if r.value in wf.stages]
    for r in in_loop:
        _copy_template(roles, r.value, loop)
    for r in in_loop:
        host = RoleTemplate.from_kv(roles, r.value).host
        kvfile.write_key(loop, r.template_section + ".host", host)
        if host == "herdr":
            kvfile.write_key(loop, r.loop_key + ".herdr_session", herdr.session_choice(roles))

    why = h.worktree_error(impl, wt, main)
    if why:
        raise HandoffError(why + "; the implementer was not opened")
    head = git.head(wt)
    name = render(impl.name, change, head, "1", FIRST_REPORT)
    prompt = message(impl.prompt, "implement", change, head, "1", FIRST_REPORT, "", impl.harness, impl.model)
    dv = launch.open_host(d, "implementer", wt, name, prompt, impl)
    sid = dv.session
    if dv.status is Status.UNCONFIRMED:
        sid = kvfile.load(loop).value("implementer.session")
        _unconfirmed(change, d, sid, wt, head)
    elif dv.status is not Status.CONFIRMED:
        if _pending(d):
            raise HandoffError("the implementer's pane is kept; fix the cause above (for a dialog, answer it there), "
                               "then run %s again" % _rerun(change, d))
        raise HandoffError("could not open the implementer session")
    kvfile.write_key(loop, "implementer.session", sid)
    print(("Task loop" if task is not None else "Loop") + " started for %s\n  implementer: %s (%s)\n  worktree:    %s\n  loop:        %s\n  reviewer:    %s\n"
          "  workflow:    %s" % (change, name, sid, wt, loop, reviewer or "opened by the hook on the first handoff",
                                 wf.name))
    return 0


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
    change, mode, impl_ov, review_ov, workflow, reviewer, host = "", "new", "", "", "", "", ""
    given: List[str] = []
    role = prompt = name = None
    i = 0
    while i < len(args):
        a, v = args[i], args[i + 1] if i + 1 < len(args) else ""
        if a in ("-h", "--help"):
            sys.stdout.write(HELP)
            return 0
        if a == "--design":
            raise HandoffError("--design was removed; start a design review loop with --workflow design-review-flow")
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
        if a in ("--worktree", "--impl", "--review", "--workflow", "--reviewer-session"):
            if a == "--worktree":
                mode = v
            elif a == "--impl":
                impl_ov = v
            elif a == "--review":
                review_ov = v
            elif a == "--workflow":
                workflow = v
            else:
                reviewer = v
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
    for ov in (impl_ov, review_ov):
        if ov and parse_override(ov) is None:
            raise HandoffError("override must be %s, got '%s'" % (OVERRIDE_FORMAT, ov))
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
        # The implement role decides the kind of loop (move-design-review-to-workflow D1, D5).
        refused = [a for a in given if a in ("--worktree", "--impl")]
        if wf.design and refused:
            raise HandoffError("the workflow %s starts a design loop, which does not take %s (only --review and "
                               "--reviewer-session)" % (wf.name, ", ".join(refused)))
        review_sec = wf.stages["review"].role if wf.design else "review"
        # A loop waiting at a dialog resumes on the host and pane loop.yaml recorded, before this run decides or checks
        # any host (codex-handoff-host-from-session-r02/F-01).
        waiting = None if wf.design else _waiting(change, main_wt, name is not None)
        if waiting is not None:
            return _resume(change, waiting)
        if has_roles:
            workflows.stage_roles(kvfile.load(roles), wf, scratch, host)
            tfile = scratch
            if impl_ov:
                apply_override(scratch, "implement", impl_ov)
            if review_ov:
                apply_override(scratch, review_sec, review_ov)
        if wf.design:
            return design.start_design(change, main_wt, scratch, tfile, reviewer, has_roles, wf)
        return _start(change, mode, main_wt, scratch, tfile, wf, reviewer, prompt if name is not None else None)
    finally:
        os.remove(scratch)

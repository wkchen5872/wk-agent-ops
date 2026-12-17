"""handoff-route: the Stop hook of the agent handoff loop (Claude Code, Codex and Antigravity; Pi through pi/wk-handoff.ts).

Reads the newest unprocessed handoff record in each loop of the stopping agent's worktree and routes it: route.decide
picks the next step, which goes to the next agent through its host or to the user, then the user is told what happened.
Never writes to GitHub, never pushes. The shim runs this in the background in hook mode and always exits 0 (design D2).

Each record ends in one outcome (design decision 5):
  delivered  the next step was taken: progress notice, marked processed (.routed);
  stop       the loop waits for the user: one attention notice, marked processed;
  retry      sending or opening failed: one attention notice (.notified), left unprocessed so that a later hook run
             or `handoff-route --foreground` tries again.
"""
from __future__ import annotations

import contextlib
import glob
import io
import os
import shutil
import sys
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple

from agent_runtime import git, proc

from .. import HandoffError, cp, harness, kvfile, launch, os_error_text, route, worktree
from ..hosts import HOSTS, xirp
from ..hosts.delivery import Status
from ..jsonvalues import field, json_values, raw_field, raw_text
from ..model import Loop, Record, RoleTemplate, session_sec, template_sec
from ..notify import log, notify
from ..route import Facts, Step


@dataclass
class Outcome:
    action: str = ""
    outcome: str = "stop"
    kind: str = "attention"  # next, failure or end once delivered (design D8)
    next: str = ""
    detail: str = ""


def captured(fn: Callable, *args) -> Tuple[object, str]:
    """fn's result and everything it printed on stdout and stderr, without trailing newlines."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        result = fn(*args)
    return result, buf.getvalue().rstrip("\n")


@dataclass(frozen=True)
class Stop:
    session_id: str = ""
    conversation_id: str = ""
    model_name: str = ""


def _lines(path: str) -> List[str]:
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            return f.read().split("\n")
    except OSError:
        return []


def _append(path: str, line: str) -> None:
    try:
        with open(path, "a", encoding="utf-8", errors="surrogateescape") as f:
            f.write(line + "\n")
    except OSError:
        pass


def _last(text: str) -> str:
    return text.rsplit("\n", 1)[-1]


def retry_next(root: str) -> str:
    # The installed hook is not on PATH, so the retry line names its full path.
    return "原因排除後在 %s 執行：python3 ~/.config/wk-workflow/handoff/handoff-route --foreground" % root


def _host(loop_path: str, stage: str) -> str:
    return RoleTemplate.from_kv(kvfile.load(loop_path), template_sec(stage)).host


def host_missing(loop_path: str, stage: str) -> bool:
    """The command of the stage's host is not installed. Only a step that opens or messages a session needs it."""
    return shutil.which(_host(loop_path, stage)) is None


def unconfirmed(o: Outcome, who: str, session: str, message: str) -> None:
    """The host may have delivered the text but did not confirm it. Sending again could start the same work twice, so
    the loop stops for the user."""
    o.action, o.outcome = "%s:send-unconfirmed:%s" % (who, session), "stop"
    o.detail = "無法確認%s交給 %s 的訊息是否送達（Session %s），未重送，迴圈已停住。" % ("（%s）" % message if message else "", who, session)
    o.next = "到該 Session 確認是否收到；沒收到就把檔案裡的訊息貼給它，再刪掉該檔案。刪除前不會再傳訊給這個角色。"


def prev_report(d: str) -> Optional[str]:
    """The absolute path of the report named by the newest record of a gate stage (one that sets failure) that has one,
    in whichever loop worktree it was written; None when no such record has a report (design D5)."""
    gates = {s for s, st in Loop.from_kv(worktree.load_loop(d)).stages.items() if st.failure}
    best, bn = None, -1
    for x in worktree.loop_dirs(d):
        for f in sorted(glob.glob(glob.escape(x) + "/[0-9][0-9]-*.yaml")):
            m = worktree.RECORD.fullmatch(os.path.basename(f))
            if m is None or m.group(2) not in gates:
                continue
            report = kvfile.load(f).value("report")
            if report and int(m.group(1)) > bn:
                best, bn = "%s/%s" % (f.rsplit("/.agent-handoff/", 1)[0], report), int(m.group(1))
    return best


def prev_text(d: str) -> str:
    """What a stage is told about the previous report: its absolute path, or that it is unavailable and why (take the
    round as a first round and say so), or nothing before any gate recorded one."""
    p = prev_report(d)
    if p is None:
        return ""
    if os.path.isfile(p) and os.access(p, os.R_OK):
        return p
    return "無法取得（%s %s；把這一輪當成首輪審查，並在報告中註明）" % (p, "無法讀取" if os.path.exists(p) else "已不存在")


def _git(*args: str) -> bool:
    """git <args> with its stderr dropped and its stdout passed on."""
    r = proc.run(["git"] + list(args))
    print(r.stdout, end="")
    return r.returncode == 0


def no_stage_prompt(loop_path: str, stage: str, round: str) -> Optional[Outcome]:
    """loop.yaml holds no prompt for the stage (design D5): no task is sent, and the loop stops for the user; None when
    the prompt is there."""
    if kvfile.load(loop_path).value(template_sec(stage) + ".prompt"):
        return None
    o = Outcome("user:no-stage-prompt")
    o.detail = "loop.yaml 沒有 %s 階段的 prompt，第 %s 輪未交給 %s 階段，迴圈已停住。" % (stage, round, stage)
    o.next = "依 workflows.yaml 的 %s 階段 prompt 手動交代這一輪，或清理後以新的 runtime 重新啟動迴圈。" % stage
    return o


def _stopped(action: str, detail: str, nxt: str) -> Outcome:
    return Outcome(action, detail=detail, next=nxt)


def prepare_worktree(d: str, root: str, loop: Loop, stage: str, head: str,
                     check_head: bool = True) -> Tuple[str, Optional[Outcome]]:
    """The worktree the stage works in, ready for the round (design D6), or the stop that says why it is not: a stage
    with worktree: new gets <start worktree>-<stage>, made the first time; the branch follows the work there from
    whichever worktree git reports holding it; and the worktree must be clean and its HEAD the record's head (unless
    not check_head: handoff-set gives a replaced role's work to the new one as it is). Nothing is retried; a branch the
    receiving worktree refuses goes back to the worktree that held it."""
    wt = worktree.stage_worktree(loop, stage)
    again = "排除原因後，請寫這張交件單的階段再寫一張新的交件單。"
    if not os.path.isdir(wt):
        if not (loop.stages[stage].worktree == "new" and _git("-C", root, "worktree", "add", "-q", "--detach", wt, head)):
            return wt, _stopped("user:worktree-failed", "無法建立 %s 階段的 worktree %s，未交給 %s。" % (stage, wt, stage), again)
    if loop.sessions[stage].worktree != wt and not worktree.loop_set(d, session_sec(stage) + ".worktree", wt):
        return wt, _stopped("user:worktree-failed", "無法把 %s 階段的 worktree %s 記入 loop.yaml，未交給 %s。"
                            % (stage, wt, stage), again)
    copy_dir = worktree.change_dir(wt, loop.change)
    # A stage worktree of its own holds a copy of loop.yaml (the Pi trigger trusts nothing else, and its records are
    # numbered with the loop's); one an earlier attempt could not write is written now.
    if not os.path.isfile(worktree.loop_yaml(copy_dir)):
        try:
            os.makedirs(copy_dir, exist_ok=True)
            cp(worktree.loop_yaml(d), worktree.loop_yaml(copy_dir))
        except OSError as e:
            print(os_error_text("cp", e), file=sys.stderr)
            return wt, _stopped("user:worktree-failed", "無法把 loop.yaml 複製到 %s 階段的 worktree %s，未交給 %s。"
                                % (stage, wt, stage), again)
    branch = "feature/" + loop.change
    # The receiving worktree must be clean when it is not the record's own (checked by the route already).
    if check_head and os.path.realpath(wt) != os.path.realpath(root) and not git.clean(wt):
        return wt, _stopped("user:branch-unclean", "%s 有未提交的變更，未交給 %s。" % (wt, stage), "提交或清掉變更後，" + again)
    # A change loop's branch must be found in a worktree before any hand-over; design and task loops work in one
    # checkout and never move it (design D6).
    holder = None
    if loop.phase not in ("design", "task"):
        try:
            holder = worktree.branch_holder(root, branch)
        except HandoffError as e:
            holder, why = None, str(e)
        else:
            why = "沒有任何 worktree 取出 %s" % branch
        if holder is None:
            return wt, _stopped("user:branch-unknown", "無法確認哪個 worktree 持有 %s（%s），未交給 %s。" % (branch, why, stage),
                                "確認分支所在後，" + again)
    if holder is not None and os.path.realpath(holder) != os.path.realpath(wt):
        for x in (holder, wt):
            if not git.clean(x):
                return wt, _stopped("user:branch-unclean", "%s 有未提交的變更，%s 未移到 %s，未交給 %s。" % (x, branch, wt, stage),
                                    "提交或清掉變更後，" + again)
        if not _git("-C", holder, "checkout", "-q", "--detach"):
            return wt, _stopped("user:branch-move-failed", "無法讓 %s 離開 %s，未交給 %s。" % (holder, branch, stage), again)
        if not _git("-C", wt, "checkout", "-q", branch):
            back = _git("-C", holder, "checkout", "-q", branch)
            return wt, _stopped("user:branch-move-failed", "無法在 %s 取出 %s，未交給 %s；%s" % (
                wt, branch, stage, "分支已回到 %s。" % holder if back else "%s 也無法取回分支，目前沒有 worktree 持有它，請手動取出。" % holder),
                again)
    now = git.head(wt)
    if check_head and now != head:
        return wt, _stopped("user:stage-head-moved", "%s 階段的 worktree %s 在 %s，不是交件單的 %s，未交給 %s。"
                            % (stage, wt, now[:7] or "unknown", head[:7], stage), "把它移回交件單的 commit 後，" + again)
    return wt, None


def hand_over(d: str, root: str, stage: str, r: Record, rec: str, check_head: bool = True) -> Optional[Outcome]:
    """Hand the record's round to the stage (design D5), however it was reached: prepare its worktree, then open its
    role when it has no session (or its last opening still waits for its first prompt), else message the open one.
    None when the stage's host is not installed."""
    loop_path = worktree.loop_yaml(d)
    if host_missing(loop_path, stage):
        return None
    rnd = str(worktree.stage_counts(d).get(stage, 0) + 1)  # the round the stage will write (design D3)
    stop = no_stage_prompt(loop_path, stage, rnd)
    if stop is not None:
        return stop
    kv = kvfile.load(loop_path)
    wt, stop = prepare_worktree(d, root, Loop.from_kv(kv), stage, r.head, check_head)
    if stop is not None:
        return stop
    prev = prev_text(d)
    kind = "failure" if r.status == "failure" else "next"
    o = Outcome(outcome="retry", next=retry_next(root))
    kv = kvfile.load(loop_path)
    sess = kv.value(session_sec(stage) + ".session")
    if not sess or kv.value(session_sec(stage) + ".pending_prompt") == "true":
        dv, out = captured(launch.open_role, d, stage, wt, r.head, rnd, prev, rec)
        if dv.status is Status.CONFIRMED:
            if worktree.loop_set(d, session_sec(stage) + ".session", dv.session):
                o.action, o.outcome, o.kind = "%s:opened:%s" % (stage, dv.session), "delivered", kind
                o.next = "已開啟 %s 的 Session，交付第 %s 輪。" % (stage, rnd)
            else:
                # The role has the round: stop rather than retry, or a retry would open a second one.
                o.action, o.outcome = "%s:opened-unrecorded:%s" % (stage, dv.session), "stop"
                o.detail = "已開啟 %s 的 Session %s 並送出第 %s 輪，但無法把它記入 loop.yaml；未重送，迴圈已停住。" % (stage, dv.session, rnd)
                o.next = "在 %s 的 %s 下寫入 session: %s，之後的輪次才會交給它。" % (loop_path, session_sec(stage), dv.session)
        elif dv.status is Status.UNCONFIRMED:
            unconfirmed(o, stage, kvfile.load(loop_path).value(session_sec(stage) + ".session"), _last(out))
        else:
            o.action = "%s:open-failed" % stage
            o.detail = "無法開啟 %s 的 Session（%s），第 %s 輪未交給 %s，迴圈已停住。" % (stage, _last(out), rnd, stage)
        return o
    text = launch.stage_text(d, stage, r.head, rnd, prev, rec)
    dv, out = captured(launch.message, d, stage, sess, text)
    if dv.status is Status.CONFIRMED:
        o.action, o.outcome, o.kind = "%s:messaged:%s" % (stage, sess), "delivered", kind
        o.next = "已把第 %s 輪交給 %s。" % (rnd, stage)
    elif dv.status is Status.UNCONFIRMED:
        unconfirmed(o, stage, sess, _last(out))
    else:
        o.action = "%s:send-failed:%s" % (stage, sess)
        o.detail = "無法把第 %s 輪交給 %s（Session %s%s），迴圈已停住。" % (rnd, stage, sess, "；" + _last(out) if out else "")
    return o


def _model(sess_json: str) -> str:
    """jq -r '.model // "unknown"' of the session JSON, or unknown when jq fails."""
    values, ok = json_values(sess_json)
    out = []
    for v in values:
        m, good = field(v, "model")
        if not good:
            ok = False
            continue
        out.append(raw_text("unknown" if m is None or m is False else m))
    return "\n".join(out + ([] if ok else ["unknown"])).rstrip("\n")


def agent_label(sess_json: str) -> str:
    """"<tool> / <model> / <effort>" from what Xirp reports, leaving out what it does not report."""
    values, _ = json_values(sess_json)
    agents = []
    for v in values:
        a, ok = field(v, "currentAgent")
        a = "" if a is None or a is False else a
        if ok and isinstance(a, str):
            agents.append(a)
    tool = harness.xirp_label("\n".join(agents).rstrip("\n"))
    out = []
    for v in values:
        m, ok1 = field(v, "model")
        e, ok2 = field(v, "agentLaunchOptions", "options", "effort")
        if ok2 and (e is None or e is False):
            e, ok2 = field(v, "agentLaunchOptions", "options", "reasoning_effort")
        if not (ok1 and ok2):
            continue
        parts = [tool, "" if m is None or m is False else m, "" if e is None or e is False else e]
        out.append(" / ".join(p for p in parts if isinstance(p, str) and p != ""))
    return "\n".join(out).rstrip("\n")


def _starter_target(dec: route.Decision, o: Outcome, r: Record, loop: Loop) -> str:
    """Who besides the user hears of this outcome (add-handoff-blocked-routing D3): the workflow's end for completion
    (a design pass counts, move-design-review-to-workflow D6), the stage's blocked for any other stop or retry, nobody
    for a handoff delivered to the next role."""
    if dec.step is Step.END or (dec.step is Step.STOP and dec.action == "user:design-pass"):
        return loop.end
    if o.outcome == "delivered":
        return ""
    st = loop.stages.get(r.role)
    return st.blocked if st else ""


def _to_starter(d: str, base: str, loop: Loop, r: Record, root: str, o: Outcome) -> None:
    """One report to the loop's starter, at most once per record (.starter is written first); the result is logged and
    nothing else depends on it."""
    s = loop.starter
    if s is None or base in _lines(d + "/.starter"):
        return
    _append(d + "/.starter", base)
    report = "報告：%s。" % os.path.join(root, r.report) if r.report else ""
    text = ("[handoff] %s 第 %s 輪（commit %s）：%s%s%s迴圈目錄：%s。這是你啟動的交接迴圈送來的報告。"
            % (loop.change, r.round, r.head[:7], o.detail + " " if o.detail else "",
               "下一步：%s " % o.next if o.next else "", report, d))
    try:
        dv = HOSTS[s.host].report(s.session, s.harness, text, s.herdr_session)
        result = "messaged:%s" % s.session if dv.status is Status.CONFIRMED else "not-messaged:%s:%s" % (s.session, dv.reason)
    except Exception as e:  # a report never changes the routing outcome
        result = "not-messaged:%s:%s" % (s.session, type(e).__name__)
    log(d, "%s starter:%s" % (base, result))


def route_dir(d: str, root: str, manual: bool, stop: Stop) -> None:
    loop_path = worktree.loop_yaml(d)
    rec = worktree.newest_in(d)
    if rec is None:
        return
    base = os.path.basename(rec)
    if base in _lines(d + "/.routed"):
        return
    loop_kv = kvfile.load(loop_path)
    loop, r = Loop.from_kv(loop_kv), Record.from_kv(kvfile.load(rec))
    env = os.environ.get
    herdr, happ = env("HERDR_ENV", "") == "1", env("HC_TERMINAL_ID", "")
    pane = env("HERDR_PANE_ID", "")
    template = loop.templates.get(r.role)
    # A manual run or retry may come from someone other than the author.
    attributed = not manual and base not in _lines(d + "/.notified")
    if attributed and template is not None:
        h = harness.HARNESSES.get(template.harness)
        if h and h.waits_until_idle:
            session = loop.sessions[r.role]
            stopping = pane if template.host == "herdr" and herdr else happ if template.host == "herdr-app" else ""
            if not stopping or stopping != session.session:
                return
            if session.native_session and stop.conversation_id != session.native_session:
                return

    change = loop.change
    dec = route.decide(base, r, loop, Facts(root, git.head(root), git.clean(root), harness.record_check(loop_path, rec),
                                            worktree.stage_counts(d)))
    if dec.step is Step.HAND_OVER:
        o = hand_over(d, root, dec.target, r, rec)
    elif dec.step is Step.END:
        o = Outcome(dec.action, "delivered", "end", next=dec.next)
    else:
        o = Outcome(dec.action, next=dec.next, detail=dec.detail)
    # A record whose next session's host is not installed is left alone, as if the hook were not installed.
    if o is None:
        return

    # One Xirp query serves the routing log and the agent label. Inside a herdr pane CHIRP_SESSION_ID is inherited from
    # the shell that started herdr, never this agent's (design D7).
    xsid = "" if herdr or happ else env("CHIRP_SESSION_ID", "")
    sess_json = (xirp.session_json(xsid) if attributed else "") or "{}"
    model = _model(sess_json)
    if template and template.host.startswith("herdr"):
        model = template.model + "(template)"
    # A Pi record names its own agent (written by handoff-write from the Pi runtime).
    label = harness.record_label(rec)
    if label is not None:
        rk = kvfile.load(rec)
        model = "%s/%s" % (rk.value("agent.provider"), rk.value("agent.model"))
    if attributed and stop.model_name:
        model = stop.model_name
    native = (stop.session_id or stop.conversation_id) if attributed else ""
    # The stopping session's identifiers, each in its own namespace: Xirp's, herdr's pane or the Herdr app's terminal,
    # and the native session ID from the hook input (codex-herdr-r03/F-01; herdr-app design D9).
    pane = pane or "unknown"
    who = "session=" + (xsid or "unknown")
    if herdr:
        who = "session=herdr:%s native=%s" % (pane, native or "unknown")
    elif happ:
        who = "session=herdr-app:%s native=%s" % (happ, native or "unknown")
    if not attributed:
        # The stopping session stays unknown; whoever ran this is named separately, in its own namespace.
        trig = "herdr:" + pane if herdr else "herdr-app:" + happ if happ else "xirp:" + xsid if xsid else ""
        who = "session=unknown" + (" trigger=" + trig if trig else "")
    log(d, "%s action=%s %s model=%s" % (base, o.action, who, model))
    # Other records do not say who wrote them; the notice names an agent only for an attributed stop.
    agent_json, sid = (sess_json, native) if attributed else ("{}", "")
    if label is None:
        label = agent_label(agent_json)
    ctx = {"change": change, "round": r.round, "commit": r.head[:7], "agent": label, "session_id": sid, "cwd": root,
           "stage": r.role, "target": dec.target if dec.step is Step.HAND_OVER else ""}
    if o.outcome == "retry":
        if base in _lines(d + "/.notified"):
            return
        _append(d + "/.notified", base)
    notify(ctx, o.kind, o.next, o.detail)
    if _starter_target(dec, o, r, loop) == "starter":
        _to_starter(d, base, loop, r, root, o)
    if o.outcome != "retry":
        _append(d + "/.routed", base)


def run(cwd: str, manual: bool, stop: Stop) -> None:
    """Route every loop of the worktree that holds cwd. manual: a --foreground run, whose notices name no agent."""
    root = git.toplevel(cwd)
    if root is None:
        return
    for d in sorted(glob.glob(glob.escape(root) + "/.agent-handoff/*/")):
        d = d.rstrip("/")
        if os.path.isfile(worktree.loop_yaml(d)):
            route_dir(d, root, manual, stop)


def _still_working(payload: object) -> bool:
    """The stop is a pause, and another one follows: Antigravity is not fully idle, or Claude Code still runs a
    background subagent or workflow, whose end wakes it. A shell or monitor may run for the whole session."""
    if not isinstance(payload, dict):
        return False
    if "fullyIdle" in payload and payload["fullyIdle"] is not True:
        return True
    tasks = payload.get("background_tasks")
    return isinstance(tasks, list) and any(
        isinstance(t, dict) and t.get("type") in ("subagent", "workflow") for t in tasks)


def main(args: List[str]) -> int:
    """handoff-route [--foreground]: read the Stop payload on stdin; fall back to project env for cwd.

    A --foreground run is a person's: it reads no stdin and routes the directory it is run in.
    """
    if args[:1] == ["--foreground"]:
        run(os.getcwd(), True, Stop())
        return 0
    payload = sys.stdin.buffer.read().decode("utf-8", "surrogateescape")
    values, _ = json_values(payload)
    if any(_still_working(v) for v in values):
        return 0
    cwd = raw_field(payload, "cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    run(cwd, False,
        Stop(raw_field(payload, "session_id"), raw_field(payload, "conversationId"), raw_field(payload, "modelName")))
    return 0

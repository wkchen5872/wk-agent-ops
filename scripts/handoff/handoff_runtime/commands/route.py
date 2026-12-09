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

import glob
import os
import shutil
import sys
from dataclasses import dataclass
from typing import List, Optional

from agent_runtime import git, proc

from .. import HandoffError, cp, harness, kvfile, launch, os_error_text, route, worktree
from ..hosts import HOSTS, xirp
from ..hosts.delivery import Status
from ..jsonvalues import field, json_values, raw_field, raw_text
from ..model import Loop, Record, Role, RoleTemplate, legacy_delivery_check, loop_key_of
from ..notify import log, notify
from ..prompts import handoff_write
from ..route import Facts, Step
from .finish import captured, finish_check, open_finish


@dataclass
class Outcome:
    action: str = ""
    outcome: str = "stop"
    kind: str = "attention"
    verdict: str = ""
    next: str = ""
    detail: str = ""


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


def _host(loop_path: str, role: str) -> str:
    return RoleTemplate.from_kv(kvfile.load(loop_path), Role.of_key(role).template_section).host


def host_missing(loop_path: str, role: str) -> bool:
    """The command of the role's host is not installed. Only a step that opens or messages a session needs it."""
    return shutil.which(_host(loop_path, role)) is None


def unconfirmed(o: Outcome, who: str, session: str, message: str) -> None:
    """The host may have delivered the text but did not confirm it. Sending again could start the same work twice, so
    the loop stops for the user."""
    o.action, o.outcome = "%s:send-unconfirmed:%s" % (who, session), "stop"
    o.detail = "無法確認%s交給 %s 的訊息是否送達（Session %s），未重送，迴圈已停住。" % ("（%s）" % message if message else "", who, session)
    o.next = "到該 Session 確認是否收到；沒收到就把檔案裡的訊息貼給它，再刪掉該檔案。刪除前不會再傳訊給這個角色。"


def prev_report(d: str) -> Optional[str]:
    """The absolute path of the report named by the newest review record of the loop that has one, in whichever loop
    worktree it was written; None when no review record has a report."""
    best, bn = None, -1
    for x in worktree.loop_dirs(d):
        for f in sorted(glob.glob(glob.escape(x) + "/[0-9][0-9]-review.yaml")):
            report = kvfile.load(f).value("report")
            if report and int(os.path.basename(f)[:2]) > bn:
                best, bn = "%s/%s" % (f.rsplit("/.agent-handoff/", 1)[0], report), int(os.path.basename(f)[:2])
    return best


def prev_text(d: str) -> str:
    """What a reviewer is told about the previous round's report: its absolute path, or that it is unavailable and why
    (review the round as a first round and say so), or nothing before the first review."""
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


def _write(path: str, key: str, value: str) -> bool:
    try:
        kvfile.write_key(path, key, value)
    except OSError:
        return False
    return True


def _review_text(phase: str, change: str, round: str, head: str, wt: str, prev: str) -> str:
    """What the open reviewer is asked for a round: an implementation review, or a design review in a design loop."""
    if phase == "design":
        text = ("[agent-handoff] {c} 第 {r} 輪：這是交接迴圈第 {r} 輪的設計審查，請以 change-design-review 審查 commit {h}（worktree {w}）。"
                "報告存到 {w}/.agent-handoff/{c}/reviews/，完成後依 agent-handoff Skill 以 {hw} --change {c} --role review "
                "記錄結果：結論 pass 用 --status done，changes-required 用 --status failure，"
                "blocked 用 --status blocked；--report 指向該報告，--note 用一句話說明結論；作者由 handoff hook 通知，你不要自己傳訊。")
    elif phase == "task":
        text = ("[agent-handoff] {c} 第 {r} 輪：這是交接迴圈第 {r} 輪的審查，請依 {w}/.agent-handoff/{c}/task.md 的任務審查 "
                "commit {h}（worktree {w}）。報告存到 {w}/.agent-handoff/{c}/reviews/，完成後依 agent-handoff Skill 以 {hw} "
                "--change {c} --role review 記錄結果：結論 pass 用 --status done，changes-required 用 --status failure，"
                "blocked 用 --status blocked；--report 指向該報告，--note 用一句話說明結論；實作者由 handoff hook 通知，你不要自己傳訊。")
    else:
        text = ("[agent-handoff] {c} 第 {r} 輪：這是交接迴圈第 {r} 輪的實作審查，請以 change-impl-review 審查 commit {h}（worktree {w}）。"
                "報告存到 {w}/.agent-handoff/{c}/reviews/，完成後依 agent-handoff Skill 以 {hw} --change {c} --role review "
                "記錄結果：結論 pass 用 --status done，changes-required 用 --status failure，"
                "blocked 用 --status blocked；--report 指向該報告，--note 用一句話說明結論；實作者由 handoff hook 通知，你不要自己傳訊。")
    text = text.format(c=change, r=round, h=head, w=wt, hw=handoff_write())
    return text + ("上一輪報告：%s。" % prev if prev else "")


def _repair_text(phase: str, change: str, round: str, head: str, root: str, report: str) -> str:
    """What the implementer, or a design loop's author, is told after changes-required. The author never had a role
    prompt, so the design text gives both handoff-write commands in full. A task loop's text names its task file."""
    if phase == "task":
        return ("[agent-handoff] %s 第 %s 輪審查結果為 changes-required。受審 commit：%s。報告：%s/%s。任務：%s/.agent-handoff/%s/task.md。"
                "請依報告修正，本機 commit（不要 push，也不要切換分支），再執行：%s --change %s --role implement --status done "
                "--head HEAD --note \"<這一輪修正了什麼>\"。" % (change, round, head, root, report, root, change, handoff_write(), change))
    if phase != "design":
        return ("[agent-handoff] %s 第 %s 輪審查結果為 changes-required。受審 commit：%s。報告：%s/%s。請依報告修正，測試通過後本機 "
                "commit，再寫 implement 交件單。" % (change, round, head, root, report))
    hw = "%s --change %s --role implement" % (handoff_write(), change)
    return ("[agent-handoff] %s 第 %s 輪設計審查結果為 changes-required。受審 commit：%s。報告：%s/%s。請依報告修正 planning artifacts，"
            "本機 commit（不要 push），再執行：%s --status done --head HEAD --note \"<這一輪修正了什麼>\"。"
            "需要使用者決定時改執行：%s --status blocked --head HEAD "
            '--note "<需要使用者決定的事>"。' % (change, round, head, root, report, hw, hw))


def to_reviewer(d: str, root: str, change: str, head: str, round: str) -> Optional[Outcome]:
    """Open the reviewer with the round, or message the open one; None when its host is not installed."""
    loop_path = worktree.loop_yaml(d)
    if host_missing(loop_path, "reviewer"):
        return None
    prev = prev_text(d)
    o = Outcome(outcome="retry", next=retry_next(root))
    kv = kvfile.load(loop_path)
    sess, wt = kv.value("reviewer.session"), kv.value("reviewer.worktree")
    mode = kv.get("review_template.worktree")
    mode = "shared" if mode is None else mode
    # A reviewer whose pane waits for its first prompt (it stopped at a dialog) is opened again: only the prompt is sent.
    if not sess or kv.value("reviewer.pending_prompt") == "true":
        if mode == "new":
            wt = root + "-review"
            # A retry finds the worktree made by an earlier attempt: move it only when it is clean.
            if os.path.isdir(wt) and not git.clean(wt):
                o.action, o.outcome = "user:review-worktree-unclean", "stop"
                o.detail = "審查 worktree %s 有未提交的變更，未移到新的 commit，也未開啟審查者。" % wt
                o.next = "清理審查 worktree 後，請實作者寫新的交件單。"
                return o
            moved = (_git("-C", wt, "checkout", "-q", "--detach", head) if os.path.isdir(wt)
                     else _git("-C", root, "worktree", "add", "-q", "--detach", wt, head))
            if not moved:
                o.action, o.detail = "user:review-worktree-failed", "無法建立審查 worktree %s，第 %s 輪未交給審查者，迴圈已停住。" % (wt, round)
                return o
            if not _write(loop_path, "reviewer.worktree", wt):
                o.action, o.detail = "reviewer:open-failed", "無法把審查 worktree 記入 loop.yaml，第 %s 輪未交給審查者，迴圈已停住。" % round
                return o
            # The reviewer's own loop.yaml must list its worktree (the Pi trigger trusts nothing else).
            copy_dir = worktree.change_dir(wt, change)
            try:
                os.makedirs(copy_dir, exist_ok=True)
            except OSError as e:
                print(os_error_text("mkdir", e), file=sys.stderr)
                copy_dir = None
            if copy_dir is not None:
                try:
                    cp(loop_path, worktree.loop_yaml(copy_dir))
                except OSError as e:
                    print(os_error_text("cp", e), file=sys.stderr)
                    copy_dir = None
            if copy_dir is None:
                o.action = "reviewer:open-failed"
                o.detail = "無法把 loop.yaml 複製到審查 worktree %s，第 %s 輪未交給審查者，迴圈已停住。" % (wt, round)
                return o
        else:
            wt = root
            if not _write(loop_path, "reviewer.worktree", wt):
                o.action, o.detail = "reviewer:open-failed", "無法把審查 worktree 記入 loop.yaml，第 %s 輪未交給審查者，迴圈已停住。" % round
                return o
        dv, out = captured(launch.open_role, d, "review_template", wt, head, round, prev)
        if dv.status is Status.CONFIRMED:
            sid = dv.session
            if worktree.loop_set(d, "reviewer.session", sid):
                o.action, o.outcome, o.kind = "reviewer:opened:" + sid, "delivered", "implement"
                o.next = "已開啟審查者的 Session，請其審查第 %s 輪。" % round
            else:
                # The reviewer has the round: stop rather than retry, or a retry would open a second one.
                o.action, o.outcome = "reviewer:opened-unrecorded:" + sid, "stop"
                o.detail = "已開啟審查者的 Session %s 並送出第 %s 輪，但無法把它記入 loop.yaml；未重送，迴圈已停住。" % (sid, round)
                o.next = "在 %s 的 reviewer 下寫入 session: %s，之後的輪次才會交給它。" % (loop_path, sid)
        elif dv.status is Status.UNCONFIRMED:
            unconfirmed(o, "reviewer", kvfile.load(loop_path).value("reviewer.session"), _last(out))
        else:
            o.action = "reviewer:open-failed"
            o.detail = "無法開啟審查 Session（%s），第 %s 輪未交給審查者，迴圈已停住。" % (_last(out), round)
        return o
    wt = wt or root
    if wt != root:
        if not git.clean(wt):
            o.action, o.outcome = "user:review-worktree-unclean", "stop"
            o.detail = "審查 worktree %s 有未提交的變更，未移到新的 commit。" % wt
            o.next = "清理審查 worktree 後，請實作者寫新的交件單。"
            return o
        if not _git("-C", wt, "checkout", "-q", "--detach", head):
            o.action = "user:review-move-failed"
            o.detail = "無法把審查 worktree %s 移到 %s，第 %s 輪未交給審查者，迴圈已停住。" % (wt, head[:7], round)
            return o
    text = _review_text(kv.value("phase"), change, round, head, wt, prev)
    dv, out = captured(launch.message, d, "reviewer", sess, text)
    if dv.status is Status.CONFIRMED:
        o.action, o.outcome, o.kind = "reviewer:messaged:" + sess, "delivered", "implement"
        o.next = "已請審查者審查第 %s 輪。" % round
    elif dv.status is Status.UNCONFIRMED:
        unconfirmed(o, "reviewer", sess, _last(out))
    else:
        o.action = "reviewer:send-failed:" + sess
        o.detail = "無法把第 %s 輪交給審查者（Session %s%s），迴圈已停住。" % (round, sess, "；" + _last(out) if out else "")
    return o


def to_implementer(d: str, root: str, change: str, head: str, round: str, report: str) -> Optional[Outcome]:
    """Message the implementer the review report; None when its host is not installed."""
    loop_path = worktree.loop_yaml(d)
    if host_missing(loop_path, "implementer"):
        return None
    o = Outcome()
    kv = kvfile.load(loop_path)
    sess = kv.value("implementer.session")
    text = _repair_text(kv.value("phase"), change, round, head, root, report)
    # Replaced by handoff-set, or its pane still waits for the first prompt (it stopped at a dialog): the new implementer
    # opens with its template's prompt for the next round, followed by the repair message, which names the report
    # even when a custom stage prompt does not.
    if not sess or kv.value("implementer.pending_prompt") == "true":
        nxt = str(int(round) + 1) if round.isdigit() else round
        dv, out = captured(launch.open_role, d, "implement_template", kv.value("implementer.worktree") or root, head, nxt,
                           "%s/%s" % (root, report), text)
        if dv.status is Status.CONFIRMED:
            if worktree.loop_set(d, "implementer.session", dv.session):
                o.action, o.outcome, o.kind, o.verdict = ("implementer:opened:" + dv.session, "delivered", "review",
                                                          "changes-required")
                o.next = "已開啟新的實作者 Session，請其修正第 %s 輪。" % nxt
            else:
                o.action = "implementer:opened-unrecorded:" + dv.session
                o.detail = "已開啟實作者的 Session %s 並送出第 %s 輪，但無法把它記入 loop.yaml；未重送，迴圈已停住。" % (dv.session, nxt)
                o.next = "在 %s 的 implementer 下寫入 session: %s，之後的輪次才會交給它。" % (loop_path, dv.session)
        elif dv.status is Status.UNCONFIRMED:
            unconfirmed(o, "implementer", kvfile.load(loop_path).value("implementer.session"), _last(out))
        else:
            o.action, o.outcome = "implementer:open-failed", "retry"
            o.detail = "無法開啟實作者的 Session（%s），第 %s 輪的審查報告未交給實作者，迴圈已停住。" % (_last(out), round)
            o.next = retry_next(root)
        return o
    dv, out = captured(launch.message, d, "implementer", sess, text)
    if dv.status is Status.CONFIRMED:
        o.action, o.outcome, o.kind, o.verdict = "implementer:messaged:" + sess, "delivered", "review", "changes-required"
        o.next = "已把第 %s 輪的審查報告交給實作者修正。" % round
    elif dv.status is Status.UNCONFIRMED:
        unconfirmed(o, "implementer", sess, _last(out))
    else:
        o.action, o.outcome = "implementer:send-failed:" + sess, "retry"
        o.detail = "無法把第 %s 輪的審查報告交給實作者（Session %s%s），迴圈已停住。" % (round, sess, "；" + _last(out) if out else "")
        o.next = retry_next(root)
    return o


def to_finish(d: str, root: str, loop: Loop, round: str) -> Optional[Outcome]:
    """Open the finish session after a passing review (trigger auto); None when its host is not installed."""
    o, change = Outcome(), loop.change
    impl_dir = worktree.change_dir(loop.roles[Role.IMPLEMENT].worktree, change)
    why = ""
    try:
        legacy_delivery_check(worktree.load_loop(impl_dir))
    except HandoffError as e:
        o.action, why = "user:finish-refused", str(e)
    if not o.action:
        if host_missing(worktree.loop_yaml(d), "finish"):
            return None
        ok, why = finish_check(impl_dir)
        if not ok:
            o.action = "user:finish-refused"
        else:
            rc, why = captured(open_finish, impl_dir)
            if rc == 0:
                o.action, o.outcome, o.kind, o.verdict = "finish:opened:" + why, "delivered", "review", "pass"
                o.next = "已自動開啟收尾 Session。"
            else:
                o.action, o.outcome = "finish:open-failed", "retry"
                o.detail = "第 %s 輪審查通過，但無法開啟收尾 Session：%s" % (round, _last(why))
                o.next = retry_next(root)
    if o.action == "user:finish-refused":
        o.detail = "第 %s 輪審查通過，但無法自動收尾：%s" % (round, why)
        o.next = "處理後執行：handoff-finish " + change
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
    if dec.step is Step.FINISH_DONE or (dec.step is Step.STOP and dec.action in ("user:pass-end", "user:design-pass")):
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
    frm = loop_key_of(r.role)
    role = Role.of_key(frm) if frm else None
    template = loop.templates[role] if role else None
    # A manual run or retry may come from someone other than the author.
    attributed = not manual and base not in _lines(d + "/.notified")
    if attributed and role is not None and template is not None:
        h = harness.HARNESSES.get(template.harness)
        if h and h.waits_until_idle:
            session = loop.roles[role]
            stopping = pane if template.host == "herdr" and herdr else happ if template.host == "herdr-app" else ""
            if not stopping or stopping != session.session:
                return
            if session.native_session and stop.conversation_id != session.native_session:
                return

    change = loop.change
    dec = route.decide(base, r, loop, Facts(root, git.head(root), git.clean(root), harness.record_check(loop_path, rec)))
    if dec.step is Step.TO_REVIEWER:
        o = to_reviewer(d, root, change, r.head, r.round)
    elif dec.step is Step.TO_IMPLEMENTER:
        o = to_implementer(d, root, change, r.head, r.round, r.report)
    elif dec.step is Step.OPEN_FINISH:
        o = to_finish(d, root, loop, r.round)
    elif dec.step is Step.FINISH_DONE:
        o = Outcome(dec.action, "delivered", "finish", next=dec.next)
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
    ctx = {"change": change, "round": r.round, "commit": r.head[:7], "agent": label, "session_id": sid, "cwd": root}
    if o.outcome == "retry":
        if base in _lines(d + "/.notified"):
            return
        _append(d + "/.notified", base)
    notify(ctx, o.kind, o.verdict, o.next, o.detail)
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


def main(args: List[str]) -> int:
    """handoff-route [--foreground]: read the Stop payload on stdin; fall back to project env for cwd.

    A --foreground run is a person's: it reads no stdin and routes the directory it is run in.
    """
    if args[:1] == ["--foreground"]:
        run(os.getcwd(), True, Stop())
        return 0
    payload = sys.stdin.buffer.read().decode("utf-8", "surrogateescape")
    values, _ = json_values(payload)
    if any(isinstance(v, dict) and "fullyIdle" in v and v["fullyIdle"] is not True for v in values):
        return 0
    cwd = raw_field(payload, "cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    run(cwd, False,
        Stop(raw_field(payload, "session_id"), raw_field(payload, "conversationId"), raw_field(payload, "modelName")))
    return 0

"""The routing decision (design D9): from a record, its loop.yaml and repository facts collected beforehand, the next
step of the loop. A pure function: commands/route.py collects the facts and carries the step out."""
from __future__ import annotations

import enum
import re
from dataclasses import dataclass
from typing import Optional

from .model import Loop, Record, Role


class Step(enum.Enum):
    STOP = "stop"  # the loop waits for the user
    TO_REVIEWER = "to-reviewer"
    TO_IMPLEMENTER = "to-implementer"
    OPEN_FINISH = "open-finish"
    FINISH_DONE = "finish-done"


@dataclass(frozen=True)
class Facts:
    root: str  # the stopping agent's worktree
    head: str  # its HEAD, "" when git cannot say
    clean: bool
    mismatch: Optional[str]  # how the record differs from the Pi template it answers to; None when it matches


@dataclass(frozen=True)
class Decision:
    step: Step
    action: str = ""  # STOP and FINISH_DONE: the routing log's action
    detail: str = ""
    next: str = ""


# An integer constant as bash arithmetic reads one: blanks around it, an optional sign, then hex, octal or decimal.
_INTEGER = re.compile(r"[ \t\n]*(?:([+-]?)(?:0[xX]([0-9a-fA-F]+)|(0[0-7]*)|([1-9][0-9]*)))?[ \t\n]*")


def _number(text: str) -> Optional[int]:
    """A value as bash arithmetic reads a count: blank is 0, 0x is hex and a leading 0 octal; anything else is an error
    (None). Names and expressions, which bash would evaluate, are errors too."""
    m = _INTEGER.fullmatch(text)
    if m is None:
        return None
    sign, hexa, octal, decimal = m.groups()
    if len(hexa or octal or decimal or "") > 18:  # past any round count; int() would refuse it on Python 3.11+ only
        return None
    n = int(hexa, 16) if hexa else int(octal, 8) if octal else int(decimal) if decimal else 0
    return -n if sign == "-" else n


def _at_limit(round: str, max_round: str) -> Optional[bool]:
    """(( round >= max )); None when either is not an integer constant."""
    r, m = _number(round), _number(max_round)
    return None if r is None or m is None else r >= m


def decide(base: str, record: Record, loop: Loop, facts: Facts) -> Decision:
    """The next step for record base (NN-<role>.yaml) of the loop, in the order the bash route checked."""
    r, change = record, loop.change
    if facts.head != r.head:
        return Decision(Step.STOP, "user:unclean-head",
                        "%s：worktree 的 HEAD %s 與交件單的 head %s 不同，未交接。" % (base, facts.head, r.head),
                        "把 worktree 移回交件單的 commit，或請 Agent 寫新的交件單。")
    if (r.role, r.status) != ("finish", "blocked") and not facts.clean:
        return Decision(Step.STOP, "user:unclean-worktree", "%s：%s 有未提交的變更，未交接。" % (base, facts.root),
                        "提交或清掉變更後，請 Agent 寫新的交件單。")
    if facts.mismatch is not None:
        return Decision(Step.STOP, "user:pi-mismatch", "%s：Pi 角色與 %s 範本不符（%s），未交接。" % (base, r.role, facts.mismatch),
                        "修正角色設定或 Session 的模型後，請 Agent 寫新的交件單。")
    if r.role == "finish":
        if r.status == "blocked":
            return Decision(Step.STOP, "user:finish-blocked", "收尾停下（%s）：%s" % (base, r.note),
                            "尚未封存：排除原因並讓工作區乾淨後執行 handoff-finish %s。已封存：手動補完剩餘步驟，確認各工作區乾淨後執行 "
                            "handoff-cleanup %s --abandon。" % (change, change))
        return Decision(Step.FINISH_DONE, "user:finish-" + r.status, "", "收尾結束（status %s），迴圈完成。" % r.status)
    if r.status == "blocked" or r.verdict == "blocked":
        return Decision(Step.STOP, "user:blocked", "%s 為 blocked：%s" % (base, r.note), "處理後請 Agent 寫新的交件單。")
    if r.role == "implement":
        limit = loop.stages["review"].max_round
        if limit and _number(r.round) is not None and _number(limit) is not None and _number(r.round) > _number(limit):
            return Decision(Step.STOP, "user:round-limit",
                            "已達審查 %s 輪上限，第 %s 輪實作未交給審查者。" % (limit, r.round),
                            "決定是否繼續：執行 handoff-set %s review --max-round <n> 提高上限，迴圈會接著交給審查者；或結束迴圈。"
                            % change)
        return Decision(Step.TO_REVIEWER)
    if r.verdict == "changes-required":
        # The implement stage runs round + 1: past max_round when round >= max_round.
        max_round = loop.stages["implement"].max_round
        key = "stage_implement.max_round" if loop.workflow else "max_rounds"
        limit = _at_limit(r.round, max_round)
        if limit is None and _number(max_round) is None:
            return Decision(Step.STOP, "user:invalid-max-rounds",
                            "loop.yaml 的 %s「%s」不是整數，無法判斷第 %s 輪是否已達上限；不再自動退回。" % (key, max_round, r.round),
                            "把 %s 改成整數後，請實作者修正，或結束迴圈。" % key)
        if limit is None:
            return Decision(Step.STOP, "user:invalid-round",
                            "%s 的 round「%s」不是整數，無法判斷是否已達 %s 輪上限；不再自動退回。" % (base, r.round, max_round),
                            "請 Agent 寫新的交件單。")
        if not limit:
            return Decision(Step.TO_IMPLEMENTER)
        # A loop started before workflows (or a design loop started before design-review-flow) has no
        # handoff-set --max-round: the key is edited by hand.
        resume = ("執行 handoff-set %s implement --max-round <n> 提高上限，迴圈會接著退回實作者；" % change if loop.workflow
                  else "提高 %s 後請實作者修正，" % key)
        return Decision(Step.STOP, "user:round-limit",
                        "已達 %s 輪上限，第 %s 輪審查仍為 changes-required；不再自動退回。" % (max_round, r.round),
                        "決定是否繼續：%s或結束迴圈。" % resume)
    if r.verdict == "pass":
        if loop.phase == "design":
            return Decision(Step.STOP, "user:design-pass",
                            "第 %s 輪設計審查通過（commit %s）。實作需要你的指示。" % (r.round, r.head[:7]),
                            "handoff-cleanup %s --yes，再在 %s 執行 handoff-start %s --worktree here"
                            % (change, loop.roles[Role.IMPLEMENT].worktree, change))
        if loop.stages["review"].next == "finish":
            return Decision(Step.OPEN_FINISH)
        # Without a finish stage handoff-finish refuses the loop, so only the cleanup is named.
        nxt = ("要收尾請執行：handoff-finish %s；不收尾時執行：handoff-cleanup %s --yes" % (change, change)
               if "finish" in loop.stages else "要清理請執行：handoff-cleanup %s --yes" % change)
        return Decision(Step.STOP, "user:pass-end", "第 %s 輪審查通過（commit %s），迴圈完成。" % (r.round, r.head[:7]), nxt)
    return Decision(Step.STOP, "user:unknown-record", "無法判讀交件單 %s。" % base, "請 Agent 依 agent-handoff Skill 寫新的交件單。")


def complete(record: Record, loop: Loop) -> bool:
    """An implementation loop is complete when its newest record reaches end (agent-handoff-workflows): a passing review
    whose review stage goes to end while no finish session is open, or a finish/done record."""
    if (record.role, record.status) == ("finish", "done"):
        return True
    return ((record.role, record.status, record.verdict) == ("review", "done", "pass")
            and loop.stages["review"].next == "end" and not loop.roles[Role.FINISH].session)

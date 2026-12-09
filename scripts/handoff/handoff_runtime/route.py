"""The routing decision (generalize-handoff-stages D4): from a record, its loop.yaml and repository facts collected
beforehand, the next step of the loop. A pure function: commands/route.py collects the facts and carries the step out.
No stage name decides anything: the record's stage's next and failure do."""
from __future__ import annotations

import enum
import re
from dataclasses import dataclass
from typing import Dict, Optional

from .model import Loop, Record


class Step(enum.Enum):
    STOP = "stop"  # the loop waits for the user
    HAND_OVER = "hand-over"  # the round goes to the target stage
    END = "end"  # the loop is complete


@dataclass(frozen=True)
class Facts:
    root: str  # the stopping agent's worktree
    head: str  # its HEAD, "" when git cannot say
    clean: bool
    mismatch: Optional[str]  # how the record differs from the Pi template it answers to; None when it matches
    counts: Optional[Dict[str, int]] = None  # the records each stage has written in the loop (worktree.stage_counts)


@dataclass(frozen=True)
class Decision:
    step: Step
    action: str = ""  # STOP and END: the routing log's action
    detail: str = ""
    next: str = ""
    target: str = ""  # HAND_OVER: the stage handed the round; a round-limit STOP: the stage at its limit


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


def decide(base: str, record: Record, loop: Loop, facts: Facts) -> Decision:
    """The next step for record base (NN-<stage>.yaml) of the loop (design D4)."""
    r, change = record, loop.change
    if not loop.start:
        return Decision(Step.STOP, "user:old-loop",
                        "%s：這個迴圈由舊版 runtime 啟動（loop.yaml 沒有 start），新版無法繼續，未交接。" % base,
                        "執行 handoff-cleanup %s --abandon 清理後，以 handoff-start 重新啟動迴圈。" % change)
    if facts.head != r.head:
        return Decision(Step.STOP, "user:unclean-head",
                        "%s：worktree 的 HEAD %s 與交件單的 head %s 不同，未交接。" % (base, facts.head, r.head),
                        "把 worktree 移回交件單的 commit，或請 Agent 寫新的交件單。")
    if r.status != "blocked" and not facts.clean:
        return Decision(Step.STOP, "user:unclean-worktree", "%s：%s 有未提交的變更，未交接。" % (base, facts.root),
                        "提交或清掉變更後，請 Agent 寫新的交件單。")
    if facts.mismatch is not None:
        return Decision(Step.STOP, "user:pi-mismatch", "%s：Pi 角色與 %s 範本不符（%s），未交接。" % (base, r.role, facts.mismatch),
                        "修正角色設定或 Session 的模型後，請 Agent 寫新的交件單。")
    st = loop.stages.get(r.role)
    target = "" if st is None else st.failure if r.status == "failure" else st.next if r.status == "done" else None
    if r.status == "blocked" and st is not None:
        return Decision(Step.STOP, "user:blocked", "%s 為 blocked：%s" % (base, r.note), "處理後請 Agent 寫新的交件單。")
    if not target or (target != "end" and target not in loop.stages):
        return Decision(Step.STOP, "user:unknown-record", "無法判讀交件單 %s（這個迴圈的階段：%s）。" % (base, ", ".join(loop.stages)),
                        "請 Agent 依 agent-handoff Skill 寫新的交件單。")
    if target == "end":
        if loop.phase == "design":
            return Decision(Step.STOP, "user:design-pass",
                            "第 %s 輪設計審查通過（commit %s）。實作需要你的指示。" % (r.round, r.head[:7]),
                            "handoff-cleanup %s --yes，再在 %s 執行 handoff-start %s --worktree here"
                            % (change, loop.start_worktree, change))
        return Decision(Step.END, "end", "", "%s 第 %s 輪完成（commit %s），迴圈完成。要清理請執行：handoff-cleanup %s --yes"
                        % (r.role, r.round, r.head[:7], change))
    limit = loop.stages[target].max_round
    if limit:
        n, written = _number(limit), (facts.counts or {}).get(target, 0)
        if n is None:
            key = "stage_%s.max_round" % target
            return Decision(Step.STOP, "user:invalid-max-rounds",
                            "loop.yaml 的 %s「%s」不是整數，無法判斷 %s 是否已達上限；未交接。" % (key, limit, target),
                            "把 %s 改成整數後，請 Agent 寫新的交件單，或結束迴圈。" % key, target)
        if written >= n:
            return Decision(Step.STOP, "user:round-limit",
                            "%s 已寫 %d 張交件單，達到 %s 輪上限；%s 未交給 %s。" % (target, written, limit, base, target),
                            "決定是否繼續：執行 handoff-set %s %s --max-round <n> 提高上限，迴圈會接著交給 %s；或結束迴圈。"
                            % (change, target, target), target)
    return Decision(Step.HAND_OVER, target=target)


def complete(record: Record, loop: Loop) -> bool:
    """A loop is complete when its newest record is done and its stage's next is end (agent-handoff-workflows)."""
    st = loop.stages.get(record.role)
    return record.status == "done" and st is not None and st.next == "end"

"""Role names and messages from their templates: placeholders, the record line, the launch line, and switching a
template to another tool."""
from __future__ import annotations

import os
import shlex
from typing import Optional

from . import kvfile
from .harness import HARNESSES, parse_override

def handoff_write() -> str:
    """The writer of the running runtime, shell-quoted (design D3): the handoff-write entry beside handoff_runtime,
    ~/.config/wk-workflow/handoff/handoff-write when installed, scripts/handoff/handoff-write in the repository."""
    return shlex.quote(os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/handoff-write")


def author(harness: str, model: str) -> str:
    """Tells a role the tool and template model it was launched with, and that its GitHub replies and reports end
    with the trailer its skill defines. The template model is launch information only."""
    h = HARNESSES.get(harness)
    return ("這個角色啟動時的工具是 %s、範本 model 是 %s（啟動資訊，以寫入當下所知的 model 為準）。"
            "GitHub 回覆與報告的結尾，依所用 skill 的 trailer 規則寫署名。" % (h.tool if h else harness, model))


def render(text: str, change: str, head: str, round: str, report: str,
           harness: Optional[str] = None, model: Optional[str] = None, record: str = "") -> str:
    """The template with its placeholders filled; {author} only when harness and model are given. record: the
    absolute path of the record handed over, "" when the loop starts (design D3)."""
    if harness is not None and model is not None:
        text = text.replace("{author}", author(harness, model))
    text = text.replace("{change}", change).replace("{head}", head).replace("{round}", round)
    text = text.replace("{handoff_write}", handoff_write())
    # The paths go in last, so placeholder-like text inside a file name stays as written.
    return text.replace("{record}", record).replace("{report}", report)


def record_line(stage: str, change: str, head: str) -> str:
    """The text the runtime ends every message of a stage with (design D2): the writer command for the stage's record,
    with only the status, the note and a review's report left to fill in, and that the hook takes the next step. A
    review's --head is the commit handed over, so its record names the reviewed version even if the checkout moves."""
    w = "%s --change %s --role %s" % (handoff_write(), change, stage)
    if stage == "review":
        cmd = '%s --status <done|failure|blocked> --head %s --report <報告路徑> --note "<一句話說明結論>"' % (w, head)
        how = "：結論 pass 用 done，changes-required 用 failure，blocked 用 blocked；--report 指向這一輪的報告。"
    elif stage == "finish":
        cmd = '%s --status <done|blocked> --head HEAD --note "<一句話說明結果>"' % w
        how = "：完成用 done，中斷用 blocked。"
    else:
        cmd = '%s --status done --head HEAD --note "<這一輪做了什麼>"' % w
        how = "；無法完成或需要使用者決定時改用 --status blocked。"
    return "結束這一輪時執行 `%s` 寫交件單%s下一步由 handoff hook 處理，不要自己傳訊給其他角色。" % (cmd, how)


def message(text: str, stage: str, change: str, head: str, round: str, report: str, record: str,
            harness: str = "", model: str = "") -> str:
    """A stage's message for one round (design D1): its recorded prompt (the stage's prompt and the role's
    instructions) with the placeholders filled, then the record line. A stage held by a role (its template has a
    model) also gets the launch line; the starter of a design loop gets none."""
    role = bool(model)
    body = render(text if role else text.replace("{author}", ""), change, head, round, report,
                  harness if role else None, model if role else None, record)
    return body + " " + record_line(stage, change, head) + (author(harness, model) if role else "")


def retool(old: str, new: str, text: str) -> str:
    """A session name that starts with "<old> - " follows the new tool (design D4: prompts are never rewritten)."""
    return new + " - " + text[len(old) + 3:] if text.startswith(old + " - ") else text


def compose(stage_prompt: str, instructions: str) -> str:
    """A stage's recorded prompt (design D1): the stage's prompt, then the role's instructions, joined with one space."""
    return stage_prompt + " " + instructions if instructions else stage_prompt


def apply_override(path: str, sec: str, override: str) -> None:
    """Set a role's harness, model, effort, provider and billing from an override the caller checked; when the
    harness changes, the template's name follows it (retool). Raises OSError when the file cannot be written."""
    o = parse_override(override)
    kv = kvfile.load(path)
    old = kv.value(sec + ".harness")
    for k, v in (("harness", o.harness), ("model", o.model), ("effort", o.effort), ("provider", o.provider),
                 ("billing", o.billing)):
        kvfile.write_key(path, sec + "." + k, '"%s"' % v if v or k not in ("provider", "billing") else "")
    if not old or old == o.harness:
        return
    v = kv.get(sec + ".name")
    if v is not None:
        kvfile.write_key(path, sec + ".name", '"%s"' % retool(old, o.harness, v))

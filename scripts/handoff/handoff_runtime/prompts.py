"""Role names and prompts from their templates: placeholders, the launch line, and switching a template to another tool."""
from __future__ import annotations

import os
import re
import shlex
from typing import Optional

from . import kvfile
from .harness import HARNESSES, parse_override

# Skills the bundled role templates call inside a prompt, after its leading call. Only these are switched there, so
# literal paths and variables such as /tmp or $branch stay as written.
EMBEDDED_SKILLS = ("git-commit-writer",)

# The task each stage gives its role for one round when the workflow stage sets no prompt (design D1), written for
# Claude Code and switched to the role's tool by compose. design_review is the design loop's reviewer.
STAGE_PROMPTS = {
    "implement": "/openspec-apply-change {change}。這是第 {round} 輪；若有審查報告，先讀 {report}。測試通過後用 "
                 "/git-commit-writer 提交，傳入 subject（第一輪 subject=feat({change}): <摘要>，修正輪 "
                 "subject=fix({change}): address <review-id>），不要 push。最後執行 {handoff_write} --change {change} "
                 "--role implement --status done --head HEAD --note \"<這一輪做了什麼>\"；無法完成時改用 --status blocked "
                 "並以 --note 說明。若必須改動 design.md 已核准的決策才能完成，不要自行修改設計，改用 --status blocked 並以 --note "
                 "說明需要使用者決定的事項。{author}",
    "review": "/change-impl-review {change}：這是交接迴圈第 {round} 輪的實作審查，受審版本為 commit {head}。報告存到 "
              ".agent-handoff/{change}/reviews/；若有上一輪報告，先讀 {report}。結束時依 agent-handoff Skill 以 "
              "{handoff_write} --change {change} --role review 記錄結果：結論 pass 用 --status done，changes-required 用 --status failure，blocked 用 --status blocked；--report 指向該報告，--note 用一句話說明結論。實作者由 handoff hook "
              "通知，你不要自己傳訊。{author}",
    "finish": "/openspec-commit {change}。封存時若有待同步的 delta spec，直接同步主規格後封存，不需詢問。未完成的 task "
              "若都列在最新一份通過的審查報告的「尚待最後驗收」，照常封存並讓它們保持未勾選，在交件單的 note 註明，"
              "不需詢問；有其他未完成的 task 時停下來回報。完成或中斷時依 agent-handoff Skill 以 {handoff_write} "
              "--change {change} --role finish 記錄結果（--status done 或 blocked，--note 用一句話說明結果）。{author}",
    "design_review": "/change-design-review {change}：這是交接迴圈第 {round} 輪的設計審查，受審版本為 commit {head}。"
                     "報告存到 .agent-handoff/{change}/reviews/；若有上一輪報告，先讀 {report}。結束時依 agent-handoff "
                     "Skill 以 {handoff_write} --change {change} --role review 記錄結果：結論 pass 用 --status done，changes-required 用 --status failure，blocked 用 --status blocked；--report 指向該報告，--note 用一句話說明結論。"
                     "作者由 handoff hook 通知，你不要自己傳訊。{author}",
    # A task loop's stages (add-handoff-task-loop D5): the task is in task.md, and no OpenSpec skill is called.
    "task_implement": "這是交接迴圈 {change} 第 {round} 輪的實作；此迴圈不屬於任何 OpenSpec change。任務寫在 "
                      ".agent-handoff/{change}/task.md；若有審查報告，先讀 {report}。完成後用 /git-commit-writer "
                      "提交，不要 push，也不要切換分支。最後執行 {handoff_write} --change {change} --role implement "
                      "--status done --head HEAD --note \"<這一輪做了什麼>\"；無法完成時改用 --status blocked 並以 --note 說明。"
                      "{author}",
    "task_review": "這是交接迴圈 {change} 第 {round} 輪的審查；此迴圈不屬於任何 OpenSpec change。依 "
                   ".agent-handoff/{change}/task.md 的任務審查 commit {head}：受審的是 .agent-handoff/{change}/loop.yaml "
                   "的 base 之後到 {head} 的 commit。報告存到 .agent-handoff/{change}/reviews/；若有上一輪報告，先讀 "
                   "{report}。結束時依 agent-handoff Skill 以 {handoff_write} --change {change} --role review "
                   "記錄結果：結論 pass 用 --status done，changes-required 用 --status failure，blocked 用 --status blocked；--report 指向該報告，--note 用一句話說明結論。實作者由 handoff hook 通知，你不要自己傳訊。"
                   "{author}",
}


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
           harness: Optional[str] = None, model: Optional[str] = None) -> str:
    """The template with its placeholders filled; {author} only when harness and model are given."""
    if harness is not None and model is not None:
        text = text.replace("{author}", author(harness, model))
    text = text.replace("{change}", change).replace("{head}", head).replace("{round}", round)
    text = text.replace("{handoff_write}", handoff_write())
    # The report path goes in last, so placeholder-like text inside a file name stays as written.
    return text.replace("{report}", report)


def skill_prefix(text: str) -> str:
    """The longest skill prefix the text starts with (/skill: before /), whichever harness it was written for."""
    best = ""
    for h in HARNESSES.values():
        if text.startswith(h.skill_prefix) and len(h.skill_prefix) > len(best):
            best = h.skill_prefix
    return best


def _skill(harness: str, skill: str) -> Optional[str]:
    h = HARNESSES.get(harness)
    return h.skill(skill) if h else None


def retool(old: str, new: str, kind: str, text: str) -> str:
    """A session name that starts with "<old> - ", and the skill calls in a prompt, follow the new harness: the call
    the prompt starts with (its first word after the prefix is only lowercase letters, digits and hyphens), and every later space-separated word that is exactly a call to one of EMBEDDED_SKILLS."""
    if kind == "name":
        return new + " - " + text[len(old) + 3:] if text.startswith(old + " - ") else text
    best = skill_prefix(text)
    skill = text[len(best):] if best else ""
    # Only a plain skill name counts as a call: a leading word such as /tmp/r.md stays as written.
    if re.fullmatch(r"[a-z0-9-]+", skill.split(" ", 1)[0]):
        text = _skill(new, skill) or text
    first, *rest = text.split(" ")
    words = [first]
    for word in rest:
        best = skill_prefix(word)
        if best and word[len(best):] in EMBEDDED_SKILLS:
            word = _skill(new, word[len(best):]) or ""
        words.append(word)
    return " ".join(words)


def compose(stage: str, stage_prompt: str, harness: str, instructions: str) -> str:
    """A stage's first prompt (design D2, D3): the stage's own prompt, else its built-in one, with its skill calls
    switched to the role's tool; then the role's instructions, joined with one space."""
    text = retool("", harness, "prompt", stage_prompt or STAGE_PROMPTS[stage])
    return text + " " + instructions if instructions else text


def apply_override(path: str, sec: str, override: str) -> None:
    """Set a role's harness, model, effort, provider and billing from an override the caller checked; when the
    harness changes, the template's name and prompt follow it (retool). Raises OSError when the file cannot be written."""
    o = parse_override(override)
    kv = kvfile.load(path)
    old = kv.value(sec + ".harness")
    for k, v in (("harness", o.harness), ("model", o.model), ("effort", o.effort), ("provider", o.provider),
                 ("billing", o.billing)):
        kvfile.write_key(path, sec + "." + k, '"%s"' % v if v or k not in ("provider", "billing") else "")
    if not old or old == o.harness:
        return
    for k in ("name", "prompt"):
        v = kv.get(sec + "." + k)
        if v is not None:
            kvfile.write_key(path, sec + "." + k, '"%s"' % retool(old, o.harness, k, v))

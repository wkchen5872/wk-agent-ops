---
type: Reference
title: Agent Handoff Skill（handoff-write）參考
description: 說明迴圈中的 Agent 如何透過 agent-handoff Skill 與 handoff-write 寫入交件單與處理特殊規則。
tags: [skills, handoff, agent-handoff]
generated: { by: Antigravity/Gemini 4 Hydrogen, at: 2026-12-02T14:09:00+08:00 }
sources:
  - id: handoff-skill
    resource: /template/common/skills/agent-handoff/SKILL.md
    title: Agent Handoff Skill
---

# `agent-handoff` Skill 參考

`agent-handoff` 是安裝至各專案（`.claude/skills/agent-handoff/`、`.agents/skills/agent-handoff/`）的 Skill，專責讓迴圈中各階段的 Agent 在回合結束時寫入標準化的交件單。Skill 只說明規則，不附腳本；寫入交件單的 `handoff-write` 由本機 handoff Runtime（`scripts/handoff/install.sh`）安裝在 `~/.config/wk-workflow/handoff/`。

> [!TIP]
> 本頁只說明 **`agent-handoff` Skill（`handoff-write`）本身**。
> 安裝、CLI 指令（`handoff-start`、`handoff-set` `--worktree new` / `--replace` / `--max-round`、`handoff-finish`、`handoff-cleanup`）、`roles.yaml` 設定與三宿主（Xirp、Herdr TUI、Herdr app）完整操作手冊，請參閱 **[Agent Handoff 交接迴圈指南](../agent-handoff/README.md)**。

---

## 1. 寫入交件單（`handoff-write`）

迴圈中的 Agent 完成工作（或受阻停下）後，會呼叫 Runtime 的 `handoff-write` 產出交件單：[^handoff-skill]

```bash
~/.config/wk-workflow/handoff/handoff-write \
  --change <change-id> \
  --role <stage> \
  --status done|failure|blocked \
  --head <commit> \
  --note "<一句話說明這一輪>" \
  [--report <report-path>]
```

- `--role`：你在迴圈 workflow 中所屬的階段名稱（例如 `implement`、`review`、`deployment`、`log`）。
- `--status`：`done` 做完、往該階段的 `next` 走；`failure` 做完但不通過，只有 workflow 中設了 `failure` 去向的階段可以交，工作退回 `failure` 指定的階段（沒設的階段交 `failure` 會被拒絕）；`blocked` 做不下去，迴圈停下通知你。審查的結論對應：`pass` → `done`、`changes-required` → `failure`、`blocked` → `blocked`；審查報告本身仍寫原本的結論。
- `--note` 必填，去掉空白後不能是空的。
- `--report` 任何角色都可以附，`failure` 時必填；必須是這個 worktree 內的檔案，以 `..` 離開或指向 worktree 外的符號連結都會被拒絕。交件單存相對於 worktree 根目錄的路徑。
- `--verdict` 已移除，帶它呼叫會被拒絕，訊息寫明改用哪個 `--status`。被拒絕時不寫任何檔案。

升級前寫下、帶 `verdict` 的交件單仍照固定對應讀取（任一為 `blocked` 讀成 `blocked`，`changes-required` 讀成 `failure`，`pass` 讀成 `done`，其他值無法判讀），檔案不會改寫。

角色的 prompt 以 `{handoff_write}` 帶入這個指令的絕對路徑。機器上沒有 `~/.config/wk-workflow/handoff/handoff-write` 時，代表 handoff Runtime 尚未安裝：Agent 不寫交件單，並回報這件事。

任務迴圈（`handoff-start --name <loop-name>`）沒有 OpenSpec Change，`--change` 填迴圈名稱，交件單照樣寫入；任務文字在 `.agent-handoff/<loop-name>/task.md`，見 [任務迴圈](../agent-handoff/README.md#7-handoff-start---name-loop-name---prompt-text--任務迴圈)。

產生的紀錄存放於 `.agent-handoff/<change-id>/<NN>-<stage>.yaml`，例如：

```yaml
change: add-export
round: 1
role: review
status: failure
head: a1b2c3d4e5f6…
report: .agent-handoff/add-export/reviews/codex-add-export-r01.md
note: 時區邊界沒有處理
at: 2026-11-20T14:05:00+08:00
```

`handoff-cleanup` 歸檔時，會一併複製每一張交件單附的 `report`：放在迴圈目錄內的報告隨迴圈目錄歸檔；迴圈目錄以外（或經符號連結指到別處）的報告，以內容放在歸檔的 `worktree/<該檔在 worktree 中的實際路徑>`，不會蓋掉 `task.md` 等迴圈檔案。

---

## 2. 特殊規則與邊界

- **有待最後驗收的 task 時**：需要人工或真實環境驗收的 task，`change-impl-review` 會在通過的報告列為「尚待最後驗收」。收尾時照常封存，這些 task 保持未勾選並記在收尾交件單的 `note`；合併後由使用者驗收，再到封存的 `tasks.md` 補勾並提交。預設的收尾指令已寫明這一點，收尾者不會為此停下來詢問；其他未完成的 task 仍會讓收尾停下。
- **貼文署名**：`handoff-author` 已退役；發出 Issue 或 PR 貼文的 agent 以自己的工具與當下已知的模型呼叫對應 Skill 的 `scripts/trailer`，將輸出原樣接在貼文結尾（模型仍未知時只留工具署名並回報省略模型行，見 [署名腳本用法](git-commit-writer.md#產生署名-trailer)）。
- **Pi 角色的 `agent` 區塊**：在 Pi Session 中，`handoff-write` 會從 Pi 執行環境（`PI_PROVIDER`、`PI_MODEL`、`PI_REASONING_LEVEL`、`PI_SESSION_ID`）與 `pi auth check` 自動加上 `agent` 區塊，不能用參數指定；交件單必須由角色 Session 自己寫，不要交給 subagent。

---

## 相關文件

- [Agent Handoff 交接迴圈指南](../agent-handoff/README.md)（安裝、指令、Host 總覽）
- [架構與運作原理](../agent-handoff/architecture.md)
- [目錄結構、`roles.yaml` 與 `workflows.yaml` 設定](../agent-handoff/configure.md)
- [Session Hosts 與疑難排解](../agent-handoff/hosts.md)

[^handoff-skill]: [Agent Handoff Skill 來源](../../template/common/skills/agent-handoff/SKILL.md)。

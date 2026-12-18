---
type: Playbook
title: Doc Writer
description: Delegate ordinary drafting and revision to a reusable project Writer, with scoped effort and main-agent review.
tags: [skills, documentation, agents]
timestamp: 2026-12-18T00:00:00+08:00
---

# doc-writer

在高推理強度的主對話裡直接說「寫一份指南」「接著改成給新手看」，主 Agent 會把撰稿交給
專案 Writer，並在同一個對話裡沿用同一位 Writer。你不用切換模型，也不用切回。主 Agent
負責決定要交付什麼、交辦範圍與最後驗收；Writer 負責讀來源、寫目標檔並簡短回報。

## 1. 安裝與入口

用 [wk-agent-ops 安裝腳本](../../scripts/skills/install.sh) 對專案重跑 common profile。
安裝內容如下，路由規則寫在受管的 `docs/agent-protocol.md` §7，原生規則只是指向它的短入口。

| 工具 | Writer | 模型與 effort | 路由從哪裡載入 |
| --- | --- | --- | --- |
| Claude Code | `doc-writer-agent`（`.claude/agents/`） | Sonnet、medium | `.claude/rules/doc-writer.md` → protocol §7 |
| Codex | `doc-writer-agent`（`.codex/agents/`） | `gpt-6.1-terra`、medium | `AGENTS.md` → protocol §7 |
| Antigravity | 原生子代理加上 Writer 指示 | 有 Hydrogen 級別時優先，否則 flash；effort 可單獨選時才選 medium | `.agents/rules/doc-writer.md` → protocol §7 |

Writer 的執行規則在已安裝的 `doc-writer` Skill 的 Part B。Claude Code 角色只開放
Read、Glob、Grep、Edit、Write；Codex 與 Antigravity 無法逐項限制工具時，靠角色指示
禁止 commit、push、對外發布、再派工與改權限，並由主 Agent 回讀實際差異。

Antigravity 只載入帶 `trigger` frontmatter 的 `.agents/rules/*.md`。installer 鏡像規則時會在
`.agents/rules/doc-writer.md` 開頭加上 `trigger: always_on`，本文與 Claude Code 的來源相同；手動複製
的規則沒有這段 frontmatter 就不會生效。Antigravity 的自然語言路由、子代理派工、tier 選擇與接續尚未實機
驗證，目前只確認安裝產物；Codex 的實機路由也尚未驗證。

## 2. 什麼會交給 Writer

| 你的要求 | 由誰處理 |
| --- | --- |
| 「幫我寫一份部署指南」「把這份改寫給新手」 | Writer |
| 「你直接寫，不要派工」 | 主 Agent 直接寫，套用同一份 Part B 規則 |
| 修正錯字、改一個連結 | 主 Agent 直接改 |
| 依已提交的 change、branch 或 range 同步文件 | [`doc-updater`](doc-updater.md) |
| OpenSpec 的 proposal、spec、design、tasks | OpenSpec 流程 |
| Issue、PR、審查報告、交件單、commit 訊息 | 各自的 Skill |

專用流程保留自己的範圍與核准檢查，不會再轉派給 Writer。Writer 也不會再派工。

## 3. 範例

**首次撰稿**（Claude Code，主對話 high effort）：

```text
幫我在 docs/guides/deploy.md 寫一份給新進工程師的部署指南，
來源是 scripts/deploy/README.md 和 docs/architecture.md。
```

主 Agent 送給 `doc-writer-agent` 的交辦大致如下，不會先把來源全文貼過去：

```text
You are the Writer for this assignment. Follow the installed doc-writer skill, Part B. Do not delegate.
Goal and reader: a deploy guide new engineers can follow end to end.
Sources: scripts/deploy/README.md, docs/architecture.md
Destination: docs/guides/deploy.md
Known decisions and limits: production deploys need a second approver; do not document the staging shortcut.
Acceptance: every command matches scripts/deploy/README.md; links resolve.
```

Writer 回報改了哪些路徑、摘要、做過與沒做的檢查和待確認處。主 Agent 再看實際 diff，
核對指令、數字與限制，瑣碎錯誤自己修，實質改稿交回同一位 Writer。

**接續改稿**（同一主對話）：「把剛才那份改成條列步驟，加上回退方式。」主 Agent 用宿主的
續談功能把新工作送給同一位 Writer，不再新開。

**只要文字**：「給我一段 PR 說明的草稿，不要寫檔。」交辦的目的地寫 `reply only`，Writer
只回傳文字，不建立或修改任何檔案。

**明示呼叫**：Claude Code 輸入 `/doc-writer`，或在 Codex 用 `$doc-writer`。仍依同樣分流；
差別在於 Claude Code 會套用 Skill 的暫時 medium（見第 5 節）。

## 4. 接續同一位 Writer

主 Agent 只考慮這個對話自己啟動、或宿主交回的 Writer，不掃描其他對話，也不把 Writer ID
寫進專案。每次接續前確認同一工具、專案、工作樹，來源與權限仍相容；顯示名稱不算身分。

| 工具 | 接續前提 |
| --- | --- |
| Claude Code | `SendMessage` 工具可用且獲准，主 Agent 持有該子代理的 ID |
| Codex | 宿主提供依 ID 傳訊的 `send_input`（必要時先 `resume_agent`） |
| Antigravity | 只有工具明確提供同一子代理的接續入口時才接續，否則每次單次派工 |

| 情況 | 處理 |
| --- | --- |
| 沒有可用 Writer，或宿主只支援單次子代理 | 在目前工作樹新開一位，使用目前的來源 |
| 宿主確認只是舊 Writer 已取消、不存在、無法恢復或 ID 不符，且工作未送達 | 新開一位 |
| 事前只停用了續談，前一件已結束，且允許新派工 | 新開一位，不轉交舊對話，也不改用其他工具重送 |
| 續談因權限或政策被拒、拒絕原因不明、工作本身受限，或你取消了工作 | 停止並回報，不改派、主 Agent 也不自己補寫 |
| Writer 仍在寫、逾時或投遞結果不明 | 等待並查看宿主結果與目標檔現況；仍無法確認就回報阻塞，不啟動第二個寫入者 |
| 沒有具名 Writer 角色 | 改用同供應商的一般子代理加上 Writer 指示 |
| 完全沒有子代理 | 主 Agent 在原授權內直接寫 |

## 5. 推理強度

自然語言派工不會在主對話啟用 Skill，所以主 Agent 的驗收維持原本的 effort，不論是同一輪
前景等待或下一輪背景回報。Writer 的 medium 來自角色設定。

在 Claude Code 明示呼叫 `/doc-writer` 時，Skill frontmatter 的 `effort: medium` 會影響
這一輪剩下的工作（同輪驗收也可能以 medium 進行），模型不變，下一輪一般請求恢復 Session
原設定，不需手動切回。優先順序：環境或管理設定的 effort 覆寫 > Skill frontmatter >
Session 設定（見 [Claude Code model 設定](https://code.claude.com/docs/en/model-config#adjust-effort-level)）。混合任務建議先完成需要高推理的判斷，再進入寫作。

限制：

- 宿主忽略欄位或強制其他等級時，照常寫作與接續，不改使用者設定、不為降檔重試。
- Codex 由角色的 `model_reasoning_effort` 決定，不假設 Skill 會改變主對話設定。
- Antigravity 的模型 tier 不等於已驗證的 medium。
- 讀過 SKILL.md、模型自述或輸出文字都不算 effort 生效的證據；驗收方法見
  [doc-writer 驗收案例](../../tests/acceptance/doc-writer.md)。

[Skill 範本](../../template/common/skills/doc-writer/SKILL.md) ·
[Claude Code agent 範本](../../template/common/.claude/agents/doc-writer-agent.md) ·
[Codex agent 範本](../../template/common/.codex/agents/doc-writer-agent.toml) ·
[路由規則](../../template/common/docs/agent-protocol.md)

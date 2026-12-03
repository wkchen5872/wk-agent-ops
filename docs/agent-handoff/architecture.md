---
type: Architecture
title: Agent Handoff Loop 架構與運作原理
description: 交接迴圈三軸架構、Stop hook 派送流程與 Telegram 通知整合。
tags: [handoff, architecture, workflow, notify]
generated: { by: Claude Code/Claude Opus 5.5, at: 2026-12-03T16:30:19+08:00 }
---

# Agent Handoff Loop 架構與運作原理

本文件說明交接迴圈（Agent handoff loop）的運作架構、Stop hook 派送邏輯與 Telegram 通知機制。維護者若須擴充新的 AI 工具（Harness），請見 [scripts/handoff/README.md](../../scripts/handoff/README.md)。

---

## 1. 核心架構：三軸設計

交接迴圈將運作拆分為三個獨立維度，彼此解耦：指令從 bash shim、Python runtime 經 harness 與 host 轉到 agent，再由 Stop hook 回流的完整路徑見 [Runtime 分層圖（SVG）](diagrams/agent-handoff-runtime.svg)。

```text
┌───────────────────┐     ┌───────────────────┐     ┌───────────────────┐
│   Session Host    │  ×  │     Harness       │  ×  │       Model       │
│  (開在哪裡/誰管理) │     │  (跑哪個 AI CLI)   │     │   (使用什麼模型)   │
├───────────────────┤     ├───────────────────┤     ├───────────────────┤
│ • xirp (預設)      │     │ • claude          │     │ • opus / sonnet   │
│ • herdr (TUI)     │     │ • codex           │     │ • gpt-6.1-sol     │
│ • herdr-app (桌面) │     │ • pi              │     │ • provider/model  │
│                   │     │ • agy             │     │ • Gemini           │
└───────────────────┘     └───────────────────┘     └───────────────────┘
```

- **單機範圍**：交件單（`.agent-handoff/`）與 Stop hook 僅存在於本機。預設不執行 `git push`、不開 PR、不寫 GitHub。跨人協作一律透過 GitHub PR（`repo-pr`、`change-impl-review`）。
- **零模型開銷的派送**：Stop hook（`handoff-route`）由 bash shim 讀入 hook 輸入後轉到背景，再以 Python 3.9 標準函式庫執行，不呼叫任何 LLM、不輪詢，只在 Agent 回合結束停下時觸發。
- **Antigravity 派送**：首次派送等到交件者完全閒置。宿主辨識條件見 [Session Hosts](hosts.md#antigravity-的-stop-hook)。

---

## 2. Stop Hook 派送流程

當實作者、審查者或收尾角色完成一輪並透過 `agent-handoff` 寫入交件單後，AI 工具的 Stop hook 會自動執行 `handoff-route`：

```text
Agent 寫入交件單 (NN-<role>.yaml) 並停下
        │
        ▼
Stop hook 觸發 handoff-route
        │
        ├─ 檢查 worktree 是否乾淨且位於交件單指定的 head
        │     └─ 不符 → 停止並發 Telegram 通知你處理
        │
        ▼
依最新交件單決定下一步：
```

| 最新交件單狀態 | Hook 自動執行的動作 |
|---|---|
| `implement` / `done` | **第 1 輪**：開啟審查者 Session（`review.worktree: new` 時先開獨立 worktree）。<br>**第 2 輪起**：更新審查 worktree 至新 commit，並傳訊給審查者。<br>**設計迴圈**：審查者一律在作者 checkout，訊息要求以 `change-design-review` 做設計審查。 |
| `review` / `done` / `changes-required` | 將輪次、受審 commit 與報告絕對路徑傳給實作者；若已達 `max_rounds`（預設 3）則停止並通知你。<br>**設計迴圈**：傳給作者，另附 `implement`/`done` 與 `blocked --note` 兩行完整的 `handoff-write` 指令。 |
| `review` / `done` / `pass` | `finish.trigger: ask`（預設）：通知你執行 `handoff-finish`。<br>`finish.trigger: auto`：直接開啟收尾 Session。<br>**設計迴圈（`phase: design`）**：只通知你，附上 `handoff-cleanup` 與 `--worktree here` 指令。 |
| 任一角色 `blocked` | 停止迴圈，發通知請你介入處理。 |
| `finish`（`done` 或 `blocked`） | 停止迴圈並通知你結果（可執行 `handoff-cleanup` 或依停點恢復）。 |

### 審查者的交接細節

- 每輪審查報告存放在該 worktree 的 `.agent-handoff/<change-id>/reviews/`（已設為 Git 忽略，清理時會一併歸檔），不讀取也不發布到 PR。
- 第 2 輪起（或透過 `handoff-role --replace` 更換審查者時），hook 會將上一輪報告的絕對路徑 `{report}` 傳給審查者，使其能逐項重驗 Finding ID。若上一輪報告已不存在，會告知審查者視同首輪重新審查。

### 三種派送結果

每筆交件單處理後會記錄於 `.agent-handoff/<change-id>/routing.log`，並產生以下三種結果之一：

| 結果 | 說明 | 通知 | 標記已處理（`.routed`） |
|---|---|---|---|
| **Delivered**（已送達） | 成功開啟或通知下一個角色 | 進度通知（若開關開啟） | 是 |
| **Stops for you**（停下等你） | `blocked`、達輪數上限、`finish` 結束、`pass` + `ask`、worktree 不乾淨、記錄無法讀取、Pi 角色與範本不符，或審查者已開啟但 `loop.yaml` 寫入失敗（`opened-unrecorded`） | 一則「需要你處理」通知 | 是 |
| **Retry**（待重試） | 宿主訊息未送達、無法開啟下一個 Session、審查 worktree 建立／移動失敗 | 一則「需要你處理」通知（記於 `.notified`） | **否** |

- **重試方式**：下次同一 worktree 觸發 hook 時會自動重試，或在該 worktree 手動執行 `handoff-route --foreground` 立即重試。同一筆待重試記錄只會發一次注意通知，直到成功送達後才會發進度通知。
- **重試時重用 worktree**：只有當失敗嘗試所建立的 review／finish worktree 保持乾淨、位於 `feature/<change-id>` 且屬於本迴圈時才會重用；手動建立的同名目錄不會被接管。

### `blocked` 後如何繼續

- **`implement` 或 `review` blocked**：排除原因後，讓實作者在乾淨且已 commit 的 `HEAD` 重新寫入一筆 `implement/done` 交件單，hook 便會接手送給審查者（計入 `max_rounds`）。
  - *補充*：排在最後的人工／真實環境驗收項目不阻擋審查 pass（`change-impl-review` 會列出供使用者最後驗收）；但若後續任務相依於某個人工步驟，須先完成該步驟並將證據記於 Work Item，再請實作者勾選任務並 commit 交件。
- **`finish` blocked**：請參閱 [Hosts 與恢復手冊](hosts.md#handoff-finish-受阻恢復) 的步驟對照表。

---

## 3. Telegram 通知整合

若本機已安裝 [Telegram 通知系統](../notify/telegram.md)，每筆交件單最多發送一則進度通知與一則注意通知：

| 通知類型 | 觸發時機 | 設定開關（`~/.config/ai-notify/config`） |
|---|---|---|
| ✅ 實作完成 | `implement` 交件單已送達審查者 | `NOTIFY_HANDOFF_IMPLEMENT` |
| 🔁 審查退回／🟢 審查通過 | `changes-required` 送回實作者，或 `pass` 且 `finish.trigger: auto` 開啟收尾 | `NOTIFY_HANDOFF_REVIEW` |
| 📦 收尾完成 | `finish/done` 交件單 | `NOTIFY_HANDOFF_FINISH` |
| 🔴 需要你處理 | 迴圈停下等你介入，或發生 Retry | **無開關**（啟用 Telegram 時必定發送） |

- 開關未設定時預設為開啟，可用 `python3 scripts/notify/telegram/setup.py update types` 調整（關閉開關不影響實際派送邏輯）。
- 當 `finish.trigger: ask` 時，審查通過會發送「🔴 需要你處理」提醒你執行 `handoff-finish <change-id>`（即使關閉審查通知仍會收到）。
- 通知標題會顯示該 Session 的 `Agent Handoff (<tool> / <model> / <effort>)`（手動 `--foreground` 重試則不顯示 Agent 名稱；Pi 角色則從交件單的 `agent` 區塊讀取資訊）。

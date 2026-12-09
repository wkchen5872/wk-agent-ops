---
type: Architecture
title: Agent Handoff Loop 架構與運作原理
description: 交接迴圈三軸架構、Stop hook 派送流程與 Telegram 通知整合。
tags: [handoff, architecture, workflow, notify]
generated: { by: Codex/GPT-6, at: 2026-12-03T22:53:32+08:00 }
sources:
  - id: handoff-notify
    resource: /scripts/handoff/handoff_runtime/notify.py
    title: Handoff 通知派送實作
---

# Agent Handoff Loop 架構與運作原理

本文件說明交接迴圈（Agent handoff loop）的運作架構、Stop hook 派送邏輯與 Telegram 通知機制。維護者若須擴充新的 AI 工具（Harness），請見 [scripts/handoff/README.md](../../scripts/handoff/README.md)。

---

## 1. 核心架構：三軸設計

交接迴圈將運作拆分為三個獨立維度，彼此解耦：指令從 Python 入口、runtime 經 harness 與 host 轉到 agent，再由 Stop hook 回流的完整路徑見 [Runtime 分層圖（SVG）](diagrams/agent-handoff-runtime.svg)。

```text
┌───────────────────┐     ┌───────────────────┐     ┌───────────────────┐
│   Session Host    │  ×  │     Harness       │  ×  │       Model       │
│  (開在哪裡/誰管理) │     │  (跑哪個 AI CLI)   │     │   (使用什麼模型)   │
├───────────────────┤     ├───────────────────┤     ├───────────────────┤
│ • xirp            │     │ • claude          │     │ • opus / sonnet   │
│ • herdr (TUI)     │     │ • codex           │     │ • gpt-6.2-sol     │
│ • herdr-app (桌面) │     │ • pi              │     │ • provider/model  │
│                   │     │ • agy             │     │ • Gemini           │
└───────────────────┘     └───────────────────┘     └───────────────────┘
```

角色的 Session Host 沒有預設值：`handoff-start` 依序取 `--host`、workflow 的 `host`、角色的 `host`、執行指令的 Session 所在的宿主，都沒有時停下並提示 `--host`。順序見 [Session hosts](README.md#session-hosts工作階段宿主)。

- **角色與階段**：`roles.yaml` 的角色決定工具、模型、effort 與固定職責（`instructions`）；workflow 的階段決定每一輪做什麼（`prompt`，必填）與交給誰。workflow 只來自主 worktree 的 `.agent-handoff/workflows.yaml`：檔案不存在、或有階段沒寫 `prompt` 時，`handoff-start` 拒絕啟動、`handoff-doctor` 印出 `fail`；專案安裝程式在檔案不存在時從範例建立它。`handoff-start` 把階段的 `prompt` 與角色的 `instructions` 組成一份 prompt 記進 `loop.yaml`，之後各輪都送這份紀錄，再接 runtime 產生的交件單指令與啟動資訊。`handoff-start --role` 只用角色本身，經 `agent-start` 的啟動器開一個 Agent，不經過迴圈。
- **單機範圍**：交件單（`.agent-handoff/`）與 Stop hook 僅存在於本機。預設不執行 `git push`、不開 PR、不寫 GitHub。跨人協作一律透過 GitHub PR（`repo-pr`、`change-impl-review`）。
- **零模型開銷的派送**：Stop hook（`handoff-route`）由 Python 入口讀完 hook 輸入，再將輸入交給背景子行程派送，不呼叫任何 LLM、不輪詢，只在 Agent 回合結束停下時觸發。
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
| `implement` / `done` | **第 1 輪**：開啟審查者 Session（review 階段設 `worktree: new` 時先開獨立 worktree）。<br>輪次超過 review 階段的 `max_round`（有設定時）則停止並通知你，通知列出提高上限的 `handoff-set … review --max-round` 指令。<br>**第 2 輪起**：更新審查 worktree 至新 commit，並傳訊給審查者。<br>**設計迴圈**：審查者一律在作者 checkout，訊息要求以 `change-design-review` 做設計審查。 |
| `review` / `failure`（審查結論 `changes-required`） | 傳給實作者實作階段的訊息（輪次為下一輪，`{head}`、`{report}`、`{record}` 是受審 commit、報告與審查交件單的路徑）；下一輪超過 implement 階段的 `max_round`（範例 workflow 為 3）則停止並通知你，通知列出提高上限的 `handoff-set … implement --max-round` 指令。實作者已由 `handoff-set --replace` 換掉、沒有 Session 時，從實作範本開啟新的實作者並交給它下一輪。<br>**設計迴圈**：傳給作者實作階段的 `prompt`，接寫 `implement` 交件單的指令。 |
| `review` / `done`（審查結論 `pass`） | review 階段 `next: end`（`coding-review-flow`，預設）：迴圈完成，通知你並附上 `handoff-finish` 與 `handoff-cleanup` 指令。<br>`next: finish`（`coding-auto-flow`）：直接開啟收尾 Session。<br>**設計迴圈（`phase: design`）**：只通知你，附上 `handoff-cleanup` 與 `--worktree here` 指令。 |
| 任一角色 `blocked` | 停止迴圈，發通知請你介入處理。 |
| `finish`（`done` 或 `blocked`） | 停止迴圈並通知你結果（可執行 `handoff-cleanup` 或依停點恢復）。 |

### 審查者的交接細節

- 每輪審查報告存放在該 worktree 的 `.agent-handoff/<change-id>/reviews/`（已設為 Git 忽略，清理時會一併歸檔），不讀取也不發布到 PR。
- 第 2 輪起（或透過 `handoff-set --replace` 更換審查者時），hook 會將上一輪報告（最新一張附了 `report` 的審查交件單）的絕對路徑 `{report}` 傳給審查者，使其能逐項重驗 Finding ID。若上一輪報告已不存在，會告知審查者視同首輪重新審查。

### 三種派送結果

每筆交件單處理後會記錄於 `.agent-handoff/<change-id>/routing.log`，並產生以下三種結果之一：

| 結果 | 說明 | 通知 | 標記已處理（`.routed`） |
|---|---|---|---|
| **Delivered**（已送達） | 成功開啟或通知下一個角色，或收到 `finish/done` | 進度通知（若開關開啟） | 是 |
| **Stops for you**（停下等你） | `blocked`、達輪數上限、設計審查通過、實作審查 `pass` 且 review 階段 `next: end`、worktree 不乾淨、記錄無法讀取、Pi 角色與範本不符，或審查者已開啟但 `loop.yaml` 寫入失敗（`opened-unrecorded`） | 一則「需要你處理」通知 | 是 |
| **Retry**（待重試） | 宿主訊息未送達、無法開啟下一個 Session、審查 worktree 建立／移動失敗 | 一則「需要你處理」通知（記於 `.notified`） | **否** |

Stops for you 與 Retry 依該交件單所屬階段的 `blocked`，迴圈完成（審查通過到 `end`、`finish/done`）依 workflow 的 `end`；值為 `starter` 且迴圈有 starter 時，通知你之後再傳一則報告給 starter，每份交件單一次（`.starter`），結果另記一行 `routing.log`，不影響上表。見 [starter 報告](README.md#starter-報告)。

- **重試方式**：下次同一 worktree 觸發 hook 時會自動重試。也可以在該 worktree 執行 `python3 ~/.config/wk-workflow/handoff/handoff-route --foreground` 立即重試。同一筆待重試記錄最多嘗試發送一次注意通知，成功送達後才發進度通知。
- **重試時重用 worktree**：只有當失敗嘗試所建立的 review／finish worktree 保持乾淨、位於 `feature/<change-id>` 且屬於本迴圈時才會重用；手動建立的同名目錄不會被接管。

### `blocked` 後如何繼續

- **`implement` 或 `review` blocked**：排除原因後，讓實作者在乾淨且已 commit 的 `HEAD` 重新寫入一筆 `implement/done` 交件單，hook 便會接手送給審查者（計入輪數上限）。
  - *補充*：排在最後的人工／真實環境驗收項目不阻擋審查 pass（`change-impl-review` 會列出供使用者最後驗收）；但若後續任務相依於某個人工步驟，須先完成該步驟並將證據記於 Work Item，再請實作者勾選任務並 commit 交件。
- **`finish` blocked**：請參閱 [Hosts 與恢復手冊](hosts.md#2-handoff-finish-受阻恢復) 的步驟對照表。

---

## 3. Telegram 通知整合

Handoff 以 runtime 的 Python 執行 `~/.config/ai-notify/hooks/telegram-notify.py handoff`，從 stdin 傳入 JSON 事件。若設定 `HANDOFF_NOTIFY`，則以同樣方式執行指定的 Python 程式。舊版只有 `telegram-notify.sh` 的機器須先依 [Telegram 通知系統](../notify/telegram.md)升級。通知程式缺少或執行失敗時，交接仍會繼續依派送結果處理。[^handoff-notify]

`handoff-doctor` 以 `ok notify` 表示通知程式檔案存在，缺少時顯示 `warn notify`。要確認 Telegram 實際收得到訊息，請依[通知測試步驟](../notify/telegram.md#執行測試)操作。

每筆交件單最多嘗試發送一則進度通知與一則注意通知。

| 通知類型 | 觸發時機 | 設定開關（`~/.config/ai-notify/config`） |
|---|---|---|
| ✅ 實作完成 | `implement` 交件單已送達審查者 | `NOTIFY_HANDOFF_IMPLEMENT` |
| 🔁 審查退回／🟢 審查通過 | `review`／`failure` 送回實作者，或 `review`／`done` 且 review 階段 `next: finish` 開啟收尾 | `NOTIFY_HANDOFF_REVIEW` |
| 📦 收尾完成 | `finish/done` 交件單 | `NOTIFY_HANDOFF_FINISH` |
| 🔴 需要你處理 | 迴圈停下等你介入，或發生 Retry | **無獨立開關**，沿用 Telegram 啟用狀態與憑證設定 |

- 開關未設定時預設為開啟，可用 `python3 scripts/notify/telegram/setup.py update types` 調整（關閉開關不影響實際派送邏輯）。
- review 階段 `next: end` 時，審查通過會發送「🔴 需要你處理」，說明迴圈完成並附上 `handoff-finish <change-id>` 與 `handoff-cleanup <change-id> --yes`（即使關閉審查通知仍會收到）。
- 通知標題會在有角色資訊時加上 Agent 標籤。手動 `--foreground` 重試省略 Session 資訊。Pi 的 Agent 標籤來自交件單的 `agent` 區塊，手動重試時仍可顯示。

[^handoff-notify]: [Handoff 通知派送實作](../../scripts/handoff/handoff_runtime/notify.py)

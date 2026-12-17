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
- **Claude Code 派送**：停下時仍有背景 subagent 或 workflow 在執行，交件單就留到下一次停下再派送，避免下一階段與它們同時修改 worktree。背景指令與 monitor 不會擋下派送。
- **Antigravity 派送**：首次派送等到交件者完全閒置。宿主辨識條件見 [Session Hosts](hosts.md#antigravity-的-stop-hook)。

---

## 2. Stop Hook 派送流程

當實作者、審查者或收尾角色完成一輪並透過 `agent-handoff` 寫入交件單後，AI 工具的 Stop hook 會自動執行 `handoff-route`：

```text
Agent 寫入交件單 (NN-<stage>.yaml) 並停下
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

路由只看交件單的階段在 `loop.yaml` 記錄的 `next` 與 `failure`，不看階段名稱：

| 最新交件單 | Hook 自動執行的動作 |
|---|---|
| `done` | 交給該階段的 `next`。`next` 是 `end` 時迴圈完成，不開任何 Session，發「迴圈完成」通知（附 `handoff-cleanup`）；**設計迴圈**改發「需要你處理」，附上 `handoff-cleanup` 與 `--worktree here` 指令。 |
| `failure`（只有設了 `failure` 的關卡階段，例如 `review`） | 退回該階段的 `failure`，訊息帶最新的關卡報告（`{report}`）。 |
| `blocked`（任何階段） | 停止迴圈，發通知請你介入處理。 |
| 階段不在迴圈中、狀態無法判讀，或 `loop.yaml` 沒有 `start`（舊版啟動） | 停下通知你；舊版迴圈的通知指出 `handoff-cleanup <change-id> --abandon`。 |

交給某個階段之前：它設了 `max_round` 且已寫滿那麼多張交件單時停下，通知列出 `handoff-set <change-id> <階段> --max-round <n>`（範例 `implement` 上限 3：第三次審查退回時停下，與先前相同）。交付的步驟對每個階段相同：準備它的 worktree（沒設 `worktree` 的在起始 worktree，`worktree: new` 的在 `<起始 worktree>-<階段>`，第一次交給它時建立）；分支不在那裡時先確認兩邊乾淨，讓原 worktree 停在同一個 commit、改由接手的 worktree 取出分支（取出失敗時原 worktree 取回分支）；接手 worktree 的 `HEAD` 必須等於交件單的 `head`；接著沒有 Session（或上次開啟停在對話框）就開啟角色，否則傳訊給已開的 Session。任一步做不到就停下通知你，不重試；排除原因後，請寫那張交件單的階段再寫一張新的交件單。`routing.log` 的動作以階段名稱開頭，例如 `log:opened:<session>`、`review:messaged:<session>`。

### 審查者的交接細節

- 每輪審查報告存放在該 worktree 的 `.agent-handoff/<change-id>/reviews/`（已設為 Git 忽略，清理時會一併歸檔），不讀取也不發布到 PR。
- 第 2 輪起（或透過 `handoff-set --replace` 更換審查者時），hook 會將上一輪報告（關卡階段寫的交件單中最新一張附了 `report` 的）的絕對路徑 `{report}` 傳給審查者，使其能逐項重驗 Finding ID。若上一輪報告已不存在，會告知審查者視同首輪重新審查。

### 三種派送結果

每筆交件單處理後會記錄於 `.agent-handoff/<change-id>/routing.log`，並產生以下三種結果之一：

| 結果 | 說明 | 通知 | 標記已處理（`.routed`） |
|---|---|---|---|
| **Delivered**（已送達） | 成功開啟或通知下一個階段，或迴圈走到 `end` | 進度通知（若開關開啟） | 是 |
| **Stops for you**（停下等你） | `blocked`、達輪數上限、設計審查通過、worktree 不乾淨或不在交件單的 commit、分支搬不過去、階段的 worktree 建立失敗、記錄無法讀取、Pi 角色與範本不符、送達無法確認，或角色已開啟但 `loop.yaml` 寫入失敗（`opened-unrecorded`） | 一則「需要你處理」通知 | 是 |
| **Retry**（待重試） | 宿主訊息未送達、無法開啟下一個 Session | 一則「需要你處理」通知（記於 `.notified`） | **否** |

Stops for you 與 Retry 依該交件單所屬階段的 `blocked`，迴圈完成（`done` 且 `next` 為 `end`）依 workflow 的 `end`；值為 `starter` 且迴圈有 starter 時，通知你之後再傳一則報告給 starter，每份交件單一次（`.starter`），結果另記一行 `routing.log`，不影響上表。見 [starter 報告](README.md#starter-報告)。

- **重試方式**：下次同一 worktree 觸發 hook 時會自動重試。也可以在該 worktree 執行 `python3 ~/.config/wk-workflow/handoff/handoff-route --foreground` 立即重試。同一筆待重試記錄最多嘗試發送一次注意通知，成功送達後才發進度通知。
- **重試時重用 worktree**：失敗嘗試已建立的階段 worktree 會沿用；它不乾淨時停下等你，不在裡面開啟角色。

### `blocked` 後如何繼續

- **任何階段 blocked**：沒有重送指令。到那個 Session 請它繼續，由它寫新的交件單（計入該階段的輪數），hook 便照常交接；Session 不在時用 `handoff-set <change-id> <階段> <override> --replace` 換人接手，新角色收到該階段的訊息，`{record}` 是那張 blocked 交件單。設計迴圈不能換人，改以 `handoff-cleanup <change-id> --abandon --yes` 放棄後重新啟動。
  - *補充*：排在最後的人工／真實環境驗收項目不阻擋審查 pass（`change-impl-review` 會列出供使用者最後驗收）；但若後續任務相依於某個人工步驟，須先完成該步驟並將證據記於 Work Item，再請實作者勾選任務並 commit 交件。
- **收尾階段 blocked**：依 [階段停下後怎麼繼續](hosts.md#2-階段停下後怎麼繼續) 的收尾停點對照表處理。

---

## 3. Telegram 通知整合

Handoff 以 runtime 的 Python 執行 `~/.config/ai-notify/hooks/telegram-notify.py handoff`，從 stdin 傳入 JSON 事件。若設定 `HANDOFF_NOTIFY`，則以同樣方式執行指定的 Python 程式。舊版只有 `telegram-notify.sh` 的機器須先依 [Telegram 通知系統](../notify/telegram.md)升級。通知程式缺少或執行失敗時，交接仍會繼續依派送結果處理。[^handoff-notify]

`handoff-doctor` 以 `ok notify` 表示通知程式檔案存在，缺少時顯示 `warn notify`。要確認 Telegram 實際收得到訊息，請依[通知測試步驟](../notify/telegram.md#執行測試)操作。

每筆交件單最多嘗試發送一則進度通知與一則注意通知。

| 通知類型 | 觸發時機 | 設定開關（`~/.config/ai-notify/config`） |
|---|---|---|
| ➡️ 交給下一階段（`handoff:next`） | `done` 交件單已送達該階段的 `next` | `NOTIFY_HANDOFF_NEXT` |
| 🔁 退回（`handoff:failure`） | `failure` 交件單已送回該階段的 `failure` | `NOTIFY_HANDOFF_FAILURE` |
| 🟢 迴圈完成（`handoff:end`） | `done` 交件單的階段 `next` 為 `end`（設計迴圈除外） | `NOTIFY_HANDOFF_END` |
| 🔴 需要你處理（`handoff:attention`） | 迴圈停下等你介入、發生 Retry，或設計迴圈走到 `end` | **無獨立開關**，沿用 Telegram 啟用狀態與憑證設定 |

- 開關未設定時預設為開啟，可用 `python3 scripts/notify/telegram/setup.py update types` 調整（關閉開關不影響實際派送邏輯）。
- 通知寫出寫交件單的階段與接手的階段（事件的 `stage`、`target`，範本的 `{stage}`、`{target}`）；「迴圈完成」與「需要你處理」沒有接手階段。開關不分階段。
- 通知標題會在有角色資訊時加上 Agent 標籤。手動 `--foreground` 重試省略 Session 資訊。Pi 的 Agent 標籤來自交件單的 `agent` 區塊，手動重試時仍可顯示。

[^handoff-notify]: [Handoff 通知派送實作](../../scripts/handoff/handoff_runtime/notify.py)

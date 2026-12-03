---
type: Architecture
title: 通知系統架構與整合原理
description: AI CLI 通知系統的目錄結構、Hook 事件資料流、各工具實測邊界與 30 秒延遲授權狀態機。
tags: [notifications, hooks, architecture, codex, antigravity, pi, telegram]
generated: { by: Codex/gpt-6.2-sol, at: "2026-12-03T15:21:57+08:00" }
sources:
  - id: codex-hooks
    resource: https://developers.openai.com/codex/hooks
    title: OpenAI Codex Hooks
  - id: antigravity-hooks
    resource: https://antigravity.google/docs/hooks
    title: Google Antigravity Hooks
  - id: antigravity-statusline
    resource: https://antigravity.google/docs/cli/statusline
    title: Google Antigravity Status Line
  - id: codex-app-server
    resource: https://learn.chatgpt.com/docs/app-server
    title: OpenAI Codex App Server
---

# 通知系統架構與整合原理

本文件說明 AI CLI 通知系統的整體架構、Hook 資料流、各 Provider 的實作規則與實測邊界，以及 30 秒延遲授權機制。日常安裝與開關操作請參閱 [Telegram 通知設定與操作手冊](telegram.md)。

**設計原則**：Repo 內僅存放腳本與範本，所有本機狀態（設定檔、部署後的 Hook、CLI 設定註冊）皆僅於執行 `setup.py install` 或 `setup.py update` 時建立。

---

## 1. 架構圖與目錄結構

![AI CLI 通知架構與延遲授權流程](diagrams/notify-architecture.svg)
*圖 1：AI CLI 通知系統整體架構與 30 秒延遲授權狀態機（[SVG 原稿](diagrams/notify-architecture.svg)）。*

<details>
<summary>展開查看 Repo 原始碼與本機部署目錄對照</summary>

```text
# Repo 原始碼
scripts/notify/
├── notify_runtime/    # Python 安裝流程、宿主註冊、備份與部署，以及 hook 本體與 Codex 檢查器
├── codex/             # wait.py（檢查器入口）, requirements.txt
├── pi/                # ai-notify.ts（Pi 全域 Extension 原始碼）
├── telegram/          # setup.py, hook.py（hook 入口）, forwarder.sh, events.tsv, templates/*.md
└── README.md          # 維護者 Provider 擴充指南

# 本機部署狀態（由 setup.py install / update 建立）
~/.config/ai-notify/
├── config             # 權限 600 的 key=value 設定檔
├── backups/           # 寫入前的宿主設定備份，保留最近 10 次
├── hooks/             # telegram-notify.py, notify_runtime/, telegram-notify.sh（過渡期轉呼叫）,
│                      # codex-wait.py, events.tsv, templates/
├── templates/         # 使用者自訂覆寫範本（永不被腳本修改）
├── lib/               # 舊版 Bash hook 的函式庫；新部署不再寫入，uninstall 時移除
├── runtime/codex-wait/# 選用的獨立 Python venv（僅在啟用 Codex 檢查時建立）
└── state/             # codex-*.{lock,json,model.json}, *.pending[.lock/], deliveries.log
```

</details>

---

## 2. Hook 生命週期與事件資料流

```text
AI CLI 觸發事件（Stop / Notification / PermissionRequest / statusLine / Pi extension / sessionEnd）
        │
        ▼
python3 ~/.config/ai-notify/hooks/telegram-notify.py <event-type> [tool-name]
  (透過 stdin 傳入 JSON payload；只用 Python 標準函式庫，不需要 jq)
        │
        ├─ 載入 ~/.config/ai-notify/config（設定檔為 chmod 600）
        ├─ 解析 TOOL_NAME（$2 參數）、PROJECT_DIR（cwd / workspace）與 SESSION_LABEL
        ├─ 依 Provider 處理特殊前置（Antigravity statusLine 狀態、啟動 Codex 檢查器 codex-wait.py 等）
        ├─ 查表 events.tsv 分類：completion / authorization / user_input / failure / handoff:*
        ├─ 套用分類開關（新鍵環境變數 → 舊鍵環境變數 → 新鍵設定檔 → 舊鍵設定檔 → 預設值）
        ├─ 若為授權事件：寫入等待標記並啟動背景延遲檢查（見 §4）
        ├─ 回傳各宿主中立的控制回應（如 {} 或 {"decision":"stop"}），絕不阻擋 CLI
        ├─ 渲染範本（使用者覆寫 → 內建）並執行 Markdown 跳脫
        └─ curl --silent --max-time 4 --config - Telegram API || true（憑證走 stdin，不出現在 ps）
```

### 事件與工具名稱對照

| 宿主 | 傳入 `$1`（事件鍵） | 傳入 `$2`（工具名稱） | 觸發來源 |
|---|---|---|---|
| **Claude Code** | `stop` / `notification` | `"Claude Code"` | `~/.claude/settings.json` |
| **Codex** | `codex-stop` / `codex-permission` / `PreToolUse` / `PostToolUse` | `"Codex"` | `~/.codex/hooks.json`[^codex-hooks] |
| **Antigravity CLI** | `antigravity-stop` / `antigravity-statusline` | `"Antigravity CLI"` | `~/.gemini/config/hooks.json` 與 `statusLine`[^antigravity-hooks][^antigravity-statusline] |
| **Pi** | `pi-stop` / `pi-question` | `"Pi"` | 全域 Extension `ai-notify.ts` |
| **Copilot CLI** | `sessionEnd` / `userPromptSubmitted` | `"Copilot CLI"` | `.github/hooks/hooks.json` |

---

## 3. 各工具整合細節與實測邊界

### Claude Code
- **`AskUserQuestion` 複合型態**：Claude Code 提出結構化問題時，`notification_type` 仍標註為 `permission_prompt`。Hook 會向後解析 `transcript_path` 尾端未取得 `tool_result` 的 `tool_use`；若工具為 `AskUserQuestion`，會改轉譯為 `notification:question`（等待回應）並**立即通知**，不進入 30 秒延遲。
- **原生 6 秒緩衝**：Claude Code 在終端機等待輸入或核准約 6 秒後才觸發 `Notification` hook。
- **靜默過濾**：`auth_*`、`quota_auto_resume_*` 等純資訊事件在 `events.tsv` 分類為 `none`，不發通知。

### Codex CLI 與按需檢查器（`codex-wait.py`）
- **Daemon 連線限制**：終端機啟動的 Codex Session 預設**不會載入在 daemon 中**（`thread/read` 回報 `notLoaded`）。[^codex-app-server]
- **雙軌判斷**：
  - 若該 Session 已載入 daemon（如桌面 App 開啟），`codex-wait.py` 透過 `codex app-server proxy` 每秒唯讀輪詢 `waitingOnApproval`／`waitingOnUserInput` 旗標，超過延遲秒數才通知。
  - 若 daemon 連不上或回報 `notLoaded`，檢查器會在延遲到期後讀取 Session 紀錄（`rollout-*-<session_id>.jsonl`）。由於紀錄在「提出請求」與「取得結果」之間沒有已核准標記，若仍無結果或無法讀取，一律改送 **`authorization-unconfirmed`**（「🟡 Approval Status Unknown」），誠實標明無法確認。
- **非同步提問**：`request_user_input_async` 不會拉起 daemon 旗標，改由 `PostToolUse` 驗證 `accepted=true` 後直接通知「等待回應」。
- **過期狀態清理**：每次啟動檢查器時，自動清除超過 7 天且鎖已釋放的 `codex-*`、`claude-*.pending` 與 `antigravity-*.pending` 狀態檔。

### Antigravity CLI
- **狀態列授權偵測**：Antigravity 缺乏原生授權 Hook，改由 `statusLine` 監聽 `tool_confirmation_pending: true`。核准或拒絕後該欄位會直接省略（從不送 `false`），且按 `Esc` 取消不會觸發 `Stop`；因此僅能以「狀態列再次更新且無該欄位」或 `Stop` 作為解除證據。
- **結束原因**：僅於 `fullyIdle: true` 時處理 `terminationReason`；`NO_TOOL_CALL`（與舊值 `model_stop`）為工作完成、`USER_CANCELED` 靜默不通知、其餘為異常停止（回傳 `{"decision":"stop"}`）。

### Pi CLI（全域 Extension）
- **結算才通知（`agent_settled`）**：Pi 在 `agent_end` 後仍可能重試或壓縮 Context，因此嚴格於 `agent_settled` 時才發送 `pi-stop:completed` 或 `pi-stop:error`（`aborted` 靜默）。
- **僅限互動主 Session**：驗證 `ctx.mode === 'tui'` 且無 `PI_SUBAGENT_PARENT_SESSION`，靜默忽略批次模式與 Subagent。
- **擁有標記保護**：`ai-notify.ts` 首行帶有 `// managed by wk-agent-ops ai-notify`；若與使用者自訂檔案或 symlink 衝突會自動退避不覆寫。細節見 [Pi Hooks](/docs/hooks/pi-hooks.md)。

### Agent Handoff（交接迴圈）
- `scripts/handoff/handoff-route` 傳入結構化 `handoff` 事件（`implement`、`review`、`finish`、`attention`）。其中 `attention`（「需要你處理」）為安全保護錨點，**不可關閉**。
- **選擇通知 hook**：`HANDOFF_NOTIFY` 有值時用它指定的 hook；否則已安裝 `~/.config/ai-notify/hooks/telegram-notify.py` 就以執行 handoff runtime 的同一個 Python 執行 `telegram-notify.py handoff`，不讀標記；沒有 `.py` 時才看 `telegram-notify.sh`：檔案內有 `# ai-notify-capability: handoff-events` 標記就以 `bash telegram-notify.sh handoff` 送事件，沒有標記的舊版只把 `attention` 改走 generic Notification、進度不送。兩者都沒有就不送。`handoff-doctor` 在選中無標記的舊 `.sh` 時印出 `warn notify`，提示重跑 notify installer（`/notify-setup`）。
- **過渡期轉呼叫**：部署的 `telegram-notify.sh` 只剩轉呼叫，保留上述標記，以 `exec python3 telegram-notify.py "$@"` 原樣傳遞參數、stdin、輸出與 exit code，供仍執行 `bash ~/.config/ai-notify/hooks/telegram-notify.sh handoff` 的舊版 handoff runtime 使用。後續 change 才移除這個轉呼叫。

---

## 4. 30 秒延遲授權狀態機

| 宿主 | 觸發起點 | 等待識別與解除條件 |
|---|---|---|
| **Claude Code** | `Notification`（`permission_prompt`） | 以未配對的 `tool_use.id` 為身分；延遲前出現 `tool_result` 或 `Stop` 即靜默清除 |
| **Antigravity** | `statusLine` 回報 `tool_confirmation_pending=true` | 無請求識別碼；欄位消失或 `Stop` 即清除 |
| **Codex** | `PermissionRequest` 啟動 `codex-wait.py` | daemon `waitingOnApproval` 持續超過延遲，或 Session 紀錄無結果（送 `unconfirmed`） |

- **無識別碼合併與重新武裝**：Antigravity 或找不到 `tool_use.id` 的等待會合併同段重複訊號；已通知的等待在解除證據到達時立即重設，否則須間隔 `NOTIFY_AUTHORIZATION_REARM_SECONDS`（預設 `600` 秒）後才重新武裝。
- **目錄鎖保護**：`claude-<session>.pending` 與 `antigravity-<session>.pending` 透過 `<marker>.lock` 記錄擁有者 PID，確保背景檢查只清除屬於自己的等待。

---

[^codex-hooks]: [OpenAI Codex Hooks](https://developers.openai.com/codex/hooks)
[^antigravity-hooks]: [Google Antigravity Hooks](https://antigravity.google/docs/hooks)
[^antigravity-statusline]: [Google Antigravity Status Line](https://antigravity.google/docs/cli/statusline)
[^codex-app-server]: [OpenAI Codex App Server](https://learn.chatgpt.com/docs/app-server)

---
type: Architecture
title: 通知系統架構與整合原理
description: Python Hook 的部署結構、事件資料流，以及各宿主的授權與等待回應檢查。
tags: [notifications, hooks, architecture, codex, antigravity, pi, telegram]
generated: { by: Codex/GPT-6, at: "2026-12-03T22:52:26+08:00" }
sources:
  - id: claude-hooks
    resource: https://code.claude.com/docs/en/hooks
    title: Claude Code Hooks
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
  - id: notify-deploy
    resource: /scripts/notify/notify_runtime/deploy.py
    title: 通知 Hook 部署與 Codex 檢查器環境
  - id: notify-hook
    resource: /scripts/notify/notify_runtime/hook.py
    title: Python 通知 Hook 事件處理
  - id: codex-checker
    resource: /scripts/notify/notify_runtime/codex_wait.py
    title: Codex 按需等待檢查
  - id: auth-wait
    resource: /scripts/notify/notify_runtime/authwait.py
    title: Claude Code 與 Antigravity 授權等待
---

# 通知系統架構與整合原理

本文件說明 AI CLI 通知的部署結構、Hook 資料流，以及各宿主如何判斷等待。安裝與開關操作見 [Telegram 通知設定與操作手冊](telegram.md)。

安裝器 `setup.py` 部署 Python Hook、共用模組、事件表與範本，通過 `--self-check` 後才註冊宿主指令。Hook 執行時建立等待狀態與選用的發送紀錄。[^notify-deploy][^notify-hook]

---

## 1. 架構圖與目錄結構

![AI CLI 通知架構與延遲授權流程](diagrams/notify-architecture.svg)
*圖 1｜宿主事件、等待檢查與 Telegram 派送（[SVG 原稿](diagrams/notify-architecture.svg)）。*

<details>
<summary>展開查看 Repo 原始碼與本機部署目錄對照</summary>

```text
# Repo 原始碼
scripts/notify/
├── notify_runtime/    # Python 安裝流程、宿主註冊、備份與部署，以及 hook 本體與 Codex 檢查器
├── codex/             # wait.py（檢查器入口）, requirements.txt
├── pi/                # ai-notify.ts（Pi 全域 Extension 原始碼）
├── telegram/          # setup.py, hook.py（hook 入口）, events.tsv, templates/*.md
└── README.md          # 維護者 Provider 擴充指南
tests/notify/           # Python 離線測試套件，入口為 test_all.py

# 本機部署狀態（由 setup.py install / update 建立）
~/.config/ai-notify/
├── config             # 權限 600 的 key=value 設定檔
├── backups/           # 寫入前的宿主設定備份，保留最近 10 次
├── hooks/             # telegram-notify.py、notify_runtime/、events.tsv、templates/
│                      # codex-wait.py、codex-wait-requirements.txt
├── templates/         # 使用者自訂覆寫範本（永不被腳本修改）
├── lib/               # 舊版 Bash hook 的函式庫；不再部署，沒有設定使用舊 hook 時由 setup 移除
├── runtime/codex-wait/ # 選用的獨立 Python venv（授權或等待回應分類啟用時嘗試建立）
└── state/             # Codex 的 lock、狀態／請求／模型 JSON，等待標記與選用的 deliveries.log
```

</details>

---

## 2. Hook 生命週期與事件資料流

```text
宿主事件或 Agent Handoff 交件事件
        │
        ▼
python3 ~/.config/ai-notify/hooks/telegram-notify.py <event-type> [tool-name]
  (stdin 接收 JSON payload；Python 模組使用標準函式庫，讀設定時呼叫 Bash)
        │
        ├─ 載入 ~/.config/ai-notify/config（設定檔為 chmod 600）
        ├─ Codex 授權／同步問題：檢查對應開關，交給 codex-wait.py；需要通知時再呼叫 Hook
        ├─ 其他事件：先處理等待解除與事件子類型，再查 events.tsv、檢查開關與 Telegram 設定
        │   ├─ Claude Code／Antigravity 授權：以同一 Python Hook 的 --auth-check 複查等待（見 §4）
        │   └─ 其餘允許的事件：直接進入範本渲染與派送
        └─ 事件處理完畢後輸出宿主所需的控制回應
```

分類開關依序取有效的環境新鍵、環境舊鍵、設定檔新鍵、設定檔舊鍵與預設值。需要派送時，Hook 用使用者覆寫或內建範本渲染，對代入值做 Markdown 跳脫，再以 `curl --silent --max-time 4 --config -` 發送；憑證經 stdin 傳入。一般事件以 exit 0 結束。Codex 控制事件輸出 `{}`，Antigravity Stop 輸出 `{"decision":"stop"}`，Antigravity 狀態列印出 `agent_state` 或預設文字 `antigravity`。[^notify-hook]

### 事件與工具名稱對照

| 宿主 | 傳入 `$1`（事件鍵） | 傳入 `$2`（工具名稱） | 觸發來源 |
|---|---|---|---|
| **Claude Code** | `stop` / `claude-stop-failure` / `notification` | `"Claude Code"` | `~/.claude/settings.json` |
| **Codex** | `codex-stop` / `codex-permission` / `codex-question` / `codex-async-question` | `"Codex"` | `~/.codex/hooks.json` 的 `Stop` / `PermissionRequest` / `PreToolUse` / `PostToolUse`[^codex-hooks] |
| **Antigravity CLI** | `antigravity-stop` / `antigravity-statusline` | `"Antigravity CLI"` | `~/.gemini/config/hooks.json` 與 `statusLine`[^antigravity-hooks][^antigravity-statusline] |
| **Pi** | `pi-stop` / `pi-question` | `"Pi"` | 全域 Extension `ai-notify.ts` |
| **Copilot CLI** | `sessionEnd` / `userPromptSubmitted` | `"Copilot CLI"` | `.github/hooks/hooks.json` |
| **Agent Handoff** | `handoff` | 省略，使用 payload 的 `agent` 渲染交件範本 | `handoff-route` |

---

## 3. 各工具整合細節

### Claude Code
- **背景 agent 執行中不報完成**：`Stop` 的 `background_tasks` 含 `subagent` 或 `workflow` 時不發送。它們結束會喚醒 Claude Code，再觸發一次 `Stop`。`shell` 與 `monitor` 可能整個 Session 都在執行（例如 dev server），所以不會擋下通知。[^claude-hooks][^notify-hook]
- **API 錯誤停止**：這一輪因 API 錯誤結束時，宿主觸發 `StopFailure` 而不是 `Stop`。Hook 依 `error` 類型發送異常停止通知，只帶 `events.tsv` 的固定標籤，不帶錯誤原文；未列出的類型顯示 `API error`。[^claude-hooks]
- **`AskUserQuestion` 複合型態**：Claude Code 提出結構化問題時，`notification_type` 仍標註為 `permission_prompt`。Hook 會向後解析 `transcript_path` 尾端未取得 `tool_result` 的 `tool_use`；若工具為 `AskUserQuestion`，會改轉譯為 `notification:question`（等待回應）並**立即通知**，不進入 30 秒延遲。
- **靜默過濾**：未在 `events.tsv` 列出具體規則的通知子類型（例如 `auth_*`、`quota_auto_resume_*`）套用 `notification:*` 的 `none` 分類。

### Codex CLI 與按需檢查器（`codex-wait.py`）
- **啟動條件**：授權事件或同步問題 Hook 會在 Telegram 與相應分類開啟，且專用 venv 與檢查器入口可用時，啟動按需檢查。[^notify-hook]
- **Daemon 可觀察時**：檢查器透過 `codex app-server proxy` 輪詢目前 turn。第一次看見 `waitingOnUserInput` 即通知；`waitingOnApproval` 持續達延遲門檻才通知。[^codex-app-server][^codex-checker]
- **Daemon 無法回答該筆授權請求時**：檢查器在延遲到期後比對 Session 紀錄中該請求對應的工具呼叫。若仍未取得結果或紀錄不可讀，可能發送一次 **`authorization-unconfirmed`**（「🟡 Approval Status Unknown」）。該筆呼叫已有結果時靜默，後續呼叫由各自的授權請求判斷。同步問題需要 daemon 的等待旗標。[^codex-checker]
- **非同步提問**：`request_user_input_async` 不會拉起 daemon 旗標，改由 `PostToolUse` 驗證 `accepted=true` 後直接通知「等待回應」。
- **過期狀態清理**：每次啟動檢查器時，自動清除超過 7 天且鎖已釋放的 `codex-*`、`claude-*.pending` 與 `antigravity-*.pending` 狀態檔。

### Antigravity CLI
- **狀態列授權偵測**：Hook 收到 `tool_confirmation_pending: true` 時記錄等待。後續狀態列更新若無此欄位或值不是布林 `true`，就清除標記；`Stop` 也會清除。如果取消後宿主沒有送出任一訊號，標記會持續存在。[^notify-hook]
- **結束原因**：僅於 `fullyIdle: true` 時依 `terminationReason` 決定通知；`NO_TOOL_CALL`（與舊值 `model_stop`）為工作完成、`USER_CANCELED` 靜默、其餘為異常停止。Stop 的控制回應與通知分類各自處理。[^notify-hook]

### Pi CLI（全域 Extension）
- **結算才通知（`agent_settled`）**：Pi 在 `agent_end` 後仍可能重試或壓縮 Context，因此嚴格於 `agent_settled` 時才發送 `pi-stop:completed` 或 `pi-stop:error`（`aborted` 靜默）。
- **僅限互動主 Session**：驗證 `ctx.mode === 'tui'` 且無 `PI_SUBAGENT_PARENT_SESSION`，靜默忽略批次模式與 Subagent。
- **擁有標記保護**：`ai-notify.ts` 首行帶有 `// managed by wk-agent-ops ai-notify`；若與使用者自訂檔案或 symlink 衝突會自動退避不覆寫。細節見 [Pi Hooks](/docs/hooks/pi-hooks.md)。

### Agent Handoff（交接迴圈）
- `scripts/handoff/handoff-route` 傳入結構化 `handoff` 事件（`next`、`failure`、`end`、`attention`）。`attention`（「需要你處理」）略過分類開關，仍須啟用 Telegram 並設定憑證。[^notify-hook]
- **選擇通知 hook**：`HANDOFF_NOTIFY` 有值時用它指定的 hook，否則用 `~/.config/ai-notify/hooks/telegram-notify.py`；一律以執行 handoff runtime 的同一個 Python 執行 `<hook> handoff`。不執行 shell hook：只剩舊的 `telegram-notify.sh` 時不送通知、路由照常，`handoff-doctor` 印出「沒有 notifier」的 `warn notify`（指向 `/notify-setup`）。

---

## 4. 授權等待檢查（預設 30 秒）

| 宿主 | 觸發起點 | 等待識別與解除條件 |
|---|---|---|
| **Claude Code** | `Notification`（`permission_prompt`） | 比對等待標記及 Session 紀錄。取得 `tool_result` 或收到 `Stop`／`StopFailure` 時靜默，紀錄不可讀時發送狀態未確認通知。[^auth-wait] |
| **Antigravity** | `statusLine` 回報 `tool_confirmation_pending=true` | 等待標記持續到期即通知。收到 `Stop` 或狀態列更新顯示等待解除時清除標記。[^notify-hook][^auth-wait] |
| **Codex** | `PermissionRequest` 啟動 `codex-wait.py` | Daemon 的 `waitingOnApproval` 持續達門檻即通知。若改查 Session 紀錄，依該筆呼叫的結果判斷是否發送狀態未確認通知。[^codex-checker] |

- **無識別碼合併與重新武裝**：Antigravity 或找不到 `tool_use.id` 的等待會合併同段重複訊號；已通知的等待在解除證據到達時立即重設，否則須間隔 `NOTIFY_AUTHORIZATION_REARM_SECONDS`（預設 `600` 秒）後才重新武裝。
- **目錄鎖保護**：`claude-<session>.pending` 與 `antigravity-<session>.pending` 搭配 `<marker>.lock/` 記錄鎖的擁有者 PID。背景檢查以等待標記比對是否仍是原先的等待。Codex 檢查器另以 Session 鎖與 JSON 狀態檔追蹤等待。[^notify-hook][^codex-checker]

---

[^claude-hooks]: [Claude Code Hooks](https://code.claude.com/docs/en/hooks)
[^codex-hooks]: [OpenAI Codex Hooks](https://developers.openai.com/codex/hooks)
[^antigravity-hooks]: [Google Antigravity Hooks](https://antigravity.google/docs/hooks)
[^antigravity-statusline]: [Google Antigravity Status Line](https://antigravity.google/docs/cli/statusline)
[^codex-app-server]: [OpenAI Codex App Server](https://learn.chatgpt.com/docs/app-server)
[^notify-deploy]: [通知 Hook 部署與 Codex 檢查器環境](../../scripts/notify/notify_runtime/deploy.py)
[^notify-hook]: [Python 通知 Hook 事件處理](../../scripts/notify/notify_runtime/hook.py)
[^codex-checker]: [Codex 按需等待檢查](../../scripts/notify/notify_runtime/codex_wait.py)
[^auth-wait]: [Claude Code 與 Antigravity 授權等待](../../scripts/notify/notify_runtime/authwait.py)

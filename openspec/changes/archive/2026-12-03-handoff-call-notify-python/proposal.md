# Proposal

## Why

`port-notify-hook-to-python` 讓通知 hook 改成 Python：主程式部署為 `~/.config/ai-notify/hooks/telegram-notify.py`，`telegram-notify.sh` 只剩過渡期的轉呼叫。但 handoff runtime（`scripts/handoff/handoff_runtime/notify.py`）仍寫死呼叫 `bash ~/.config/ai-notify/hooks/telegram-notify.sh handoff`，並讀 `.sh` 檔裡的 `# ai-notify-capability: handoff-events` 判斷能力。只要 handoff 還走 `.sh`，第四個 change 就不能刪除轉呼叫。

這是 notify 移植為 Python 的第三個 change（共四個，見 Work Item D-004）。範圍依 Work Item D-008：這個 repo 只有使用者本人使用，只處理常見情境，失敗時回報清楚、由使用者人工處理；重點是 Python 重構正確與通知正常送達。

## What Changes

- handoff 送通知時，若 `telegram-notify.py` 已安裝，就以執行 handoff runtime 的同一個 Python 直譯器呼叫它（`<python> telegram-notify.py handoff`）並送出結構化 handoff 事件；不再經過 `.sh`、不讀 capability 標記。
- 沒有 `.py` 時，照現行規則處理 `telegram-notify.sh`：有 capability 標記就送 handoff 事件，沒有就只把 attention 改走舊的 generic Notification。這段保留給尚未升級到 Python 版 notify 的機器。
- `HANDOFF_NOTIFY` 覆寫照舊；指向 `.py` 檔時以 Python 執行，其他照現行 `.sh` 規則。
- 兩者都沒有時照舊什麼都不送。
- **升級提示**（Work Item D-004）：`handoff-doctor`（`handoff-start` 也會印出它的警告）在選中的通知 hook 是沒有 capability 標記的舊 `.sh` 時，印出 `warn notify`，說明進度通知會被略過、請重跑 notify installer（`/notify-setup`）。
- 通知失敗照舊不影響路由與 exit code。

支援的 AI CLI 工具：不變。handoff 迴圈的通知對 Claude Code、Codex、Antigravity、Pi 的 Stop hook 都走同一個 `handoff_runtime.notify`，宿主註冊的 `handoff-route` 指令不變。

驗收條件：

- 安裝 Python 版 notify 後，刪除 `telegram-notify.sh`，handoff 的進度與 attention 通知照常送達。
- 未設 `HANDOFF_NOTIFY` 且 `.py` 與 `.sh` 都在時，handoff 只執行 `.py`。
- 只有舊版 `.sh`（無 capability 標記）時，attention 仍走 generic 路徑、進度不送，與現行相同。
- 沒有通知 hook 時什麼都不送，路由與 exit code 不變。
- `HANDOFF_NOTIFY` 有值時，一律使用它指定的 hook。
- 只有舊 `.sh` 時，`handoff-doctor` 印出升級提示；選中 `.py` 時印出 `ok notify` 並列出 `.py` 路徑；`HANDOFF_NOTIFY` 有值時檢查它指定的 hook。
- 刪除 `.sh`、關閉 dry-run 後，真實的 handoff 路由經部署的 `.py` 實際發出 Telegram 請求（以假 curl 驗證）。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

- `agent-handoff-notifications`：「Notices reach the user during a mixed deployment」改為優先使用 Python 通知 hook，只有沒有 `.py` 時才依 `.sh` 的 capability 標記判斷；明定 `HANDOFF_NOTIFY` 優先；新增只有 `.py`、兩者並存、覆寫優先的情境；rollback 情境改寫為 `.py` 已不存在的狀態。
- `agent-handoff-doctor`：新增「選中的通知 hook 不支援 handoff 事件時提示升級」需求。

## Impact

- 程式：`scripts/handoff/handoff_runtime/notify.py`（`notifier()` 與 `notify()`）、`scripts/handoff/handoff_runtime/checks.py`（`check_notify()`）。
- 測試：`tests/handoff/unit/` 新增 `test_notify.py`；`tests/handoff/mixed.sh` 改用 Python 版 notify 的實際部署，並新增「只有 `.py`」「兩者並存」案例；`tests/handoff/doctor.sh` 新增舊 `.sh` 與 `.py` 兩種狀態的案例。
- 文件：`docs/notify/architecture.md` 的 Agent Handoff 段落。
- 前置：`port-notify-hook-to-python` 已合併到 main（`mixed.sh` 需要部署出 `telegram-notify.py`）。
- 不影響：notify 端的部署與宿主註冊、`telegram-notify.sh` 轉呼叫（第四個 change 才刪）、handoff 事件的 JSON 格式與通知內容。

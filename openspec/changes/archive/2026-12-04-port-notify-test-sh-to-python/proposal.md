# Proposal

## Why

notify 的程式已全部是 Python（`port-notify-installer-to-python`、`port-notify-hook-to-python`、`remove-notify-sh-forwarder`）。測試還剩 `scripts/notify/telegram/test.sh`：1,123 行 Bash，224 個案例，從外部執行 Python 的 hook 與安裝流程。它讓 notify 測試要用兩套方式執行（`tests/test_notify.sh` 與 `update` 選單第 7 項都得先跑 Python 套件再跑 `test.sh`）。

`remove-notify-sh-forwarder` 已把 `notify-test-harness` spec 的 41 個情境搬到 Python；Work Item `WI-20261203-notify-python-port` 的 D-012 決定剩下的群組先保留，之後另開 change 改寫成 Python 再刪除 `test.sh`。這就是那個 change。

範圍依同一 Work Item 的 D-008：這個 repo 只有使用者本人使用，只處理常見情境；重點是改寫後的測試與原本驗證相同的行為。

## What Changes

- 把 `test.sh` 剩下的 224 個案例改寫成 `scripts/notify/tests/` 下的 Python `unittest` 測試，**沿用相同的 fixture、輸入與斷言**，不新增、不刪減、不放寬。依主題分檔：範本與事件表、模型標籤、Claude 通知類型與 Antigravity 停止原因、re-arm 與送出紀錄、handoff 通知、Pi 事件、宿主註冊、安裝生命週期、argv 安全、Pi extension 安裝與行為。
- Pi extension 行為案例（`PI-EXT-*`）照舊以 Node 執行 `scripts/notify/pi/ai-notify.ts`；Node 不支援 TypeScript type stripping 時標為 skip 並寫明原因，不算通過（與 `test.sh` 現行的 “Skipped” 相同）。
- 建立對照表 `coverage.md`：`test.sh` 每個案例標籤對應到一個 Python 測試名稱；以腳本確認 224 個標籤都有對應、且都在 `-v` 輸出中實際執行。
- **只轉換既有測試，不新增測試**（使用者指示）。
- 刪除 `scripts/notify/telegram/test.sh`。`tests/test_notify.sh` 與 `setup.py update` 選單第 7 項只執行 Python 套件。
- 更新文件：`scripts/notify/README.md`、`docs/notify/telegram.md`、`docs/notify/architecture.md`、`docs/conventions.md` 中提到 `test.sh` 或測試需要 jq 的段落。

不變：notify 的程式、通知內容、宿主註冊、Pi extension；`tests/` 下其他測試。

支援的 AI CLI 工具不受影響（只改測試）：Claude Code、Codex、Antigravity CLI、Copilot CLI、Pi。

驗收條件：

- `scripts/notify/telegram/test.sh` 已刪除；repo 中沒有程式或文件仍要求執行它。
- `coverage.md` 列出 224 個原案例，每個都對應到一個在 `python3 -I -B -m unittest discover -s scripts/notify/tests -v` 輸出中實際執行並通過的 Python 測試（`PI-EXT-*` 在沒有合適 Node 時為 skip）。
- `bash tests/test_notify.sh` 與 `bash tests/run_all.sh` 通過。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

- `notify-test-harness`：「notify 測試套件」不再提及 `test.sh`；`tests/test_notify.sh` 只執行 Python 套件。

## Impact

- 測試：`scripts/notify/tests/` 新增數個測試檔與共用 helper；刪除 `scripts/notify/telegram/test.sh`；`tests/test_notify.sh`。
- 程式：`scripts/notify/notify_runtime/cli.py` 的選單第 7 項（`TEST_SCRIPT`）。
- 文件：上列四份。
- 相依：Node（只有 Pi extension 行為測試需要，沒有時 skip）。既有的 `test_jsonfile.py` 仍以 jq 產生預期值，不在本 change 範圍。

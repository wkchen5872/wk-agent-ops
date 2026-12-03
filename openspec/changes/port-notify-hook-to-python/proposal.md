# Proposal

## Why

`port-notify-installer-to-python` 已把安裝流程移到 Python，但每次事件都會執行的通知 hook 仍是 Bash：`telegram/hook.sh`（494 行）加上部署到 `~/.config/ai-notify/lib/` 的 `config.sh`、`template.sh`、`authorization.sh`。hook 有 jq 時用 jq 解析 payload 與 Claude Code 的 session 紀錄，沒有時退回 grep/sed，等於兩套解析器；沒有 jq 時，AskUserQuestion 的辨識、模型名稱與 Codex 等待檢查都會靜默失效。

這是 notify 移植為 Python 的第二個 change（共四個，見 Work Item D-004）。範圍依 Work Item D-008：這個 repo 只有使用者本人使用，只處理常見情境，失敗時回報清楚、由使用者人工處理；重點是 Python 重構正確與通知正常送達。

## What Changes

- 把 hook 的事件分類、類別開關、範本渲染、延遲授權確認、Claude Code session 紀錄讀取、模型名稱與 Telegram 送出移到 `notify_runtime`，只用 Python 3.9 標準函式庫，不再需要 jq。
- 新的 hook 入口：原始碼 `scripts/notify/telegram/hook.py`，部署為 `~/.config/ai-notify/hooks/telegram-notify.py`；package 部署到 `~/.config/ai-notify/hooks/notify_runtime/`。部署後先自我檢查，通過才換上轉呼叫與改寫宿主指令；不通過就回報錯誤並停止。
- 宿主的 hook 指令改為 `python3 "<hooks>/telegram-notify.py" <event> "<Tool>"`。一般註冊（install 等）把既有的 `bash "<hooks>/telegram-notify.sh" …` 項目原地改寫，保留其他欄位（例如 Codex 的自訂 `statusMessage`）；`fix-hooks` 照既有契約重建，Codex 名稱回到預設值。
- **過渡期**：部署的 `telegram-notify.sh` 改成轉呼叫 `telegram-notify.py` 的短腳本，保留 `# ai-notify-capability: handoff-events` 標記，讓舊版 handoff runtime 照常可用（Work Item D-003）。
- `pi/ai-notify.ts` 改以 `python3` 執行 `telegram-notify.py`。
- `codex/wait.py` 併入 package 成為 `notify_runtime.codex_wait`，部署的 `codex-wait.py` 只剩入口；config 讀取規則不變；送出通知改呼叫 `telegram-notify.py`。
- 刪除原始碼的 `telegram/hook.sh`、`lib/config.sh`、`lib/template.sh`、`lib/authorization.sh`。已部署的舊 Bash 函式庫保留到第四個 change 才移除。
- 不變：事件表 `events.tsv`、內建與使用者範本的格式與位置、config 檔格式、通知內容、延遲授權的狀態檔格式、Telegram 憑證從 stdin 傳給 curl。

支援的 AI CLI 工具（範圍不變）：Claude Code、Codex、Antigravity CLI、Copilot CLI、Pi；Gemini CLI 只做舊項目清理。

驗收條件：

- `scripts/notify/telegram/test.sh`、`python3 -m unittest discover -s scripts/notify/tests` 的 hook 相關案例，在移除 Bash hook 前先對 Bash 與 Python 兩種實作各跑一次並全部通過，斷言內容不改。
- 沒有 jq 時，Claude Code 的 AskUserQuestion 辨識、模型名稱與 Codex 等待檢查照常運作。
- install 之後，各宿主每個 owned 事件只有一筆 `python3 "<hooks>/telegram-notify.py"` 形式的項目，Codex 自訂名稱保留；fix-hooks 之後同樣一筆，Codex 名稱為預設值。
- 經由 `telegram-notify.sh` 呼叫（舊版 handoff）與直接呼叫 `.py` 的結果相同。
- `antigravity-statusline` 等事件的 hook 執行時間中位數不超過 Bash 版。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

- `telegram-notify-hook`：註冊指令改為 Python 形式（修改「Idempotent hook 註冊」的指令形式情境）；兩個以 `hook.sh` 命名的需求改為不寫死檔名；新增 hook 不需要 jq、舊指令改寫、自我檢查後才改寫宿主指令、轉呼叫腳本的需求。
- `notify-test-harness`：dry-run 與 `test.sh` 兩個需求改為以部署的通知 hook 為測試對象，不再指名 `hook.sh`；Purpose 在 task 5.2 一併改寫。

## Impact

- 程式：`scripts/notify/telegram/`、`scripts/notify/lib/`、`scripts/notify/codex/`、`scripts/notify/pi/ai-notify.ts`、`scripts/notify/notify_runtime/`（新增 hook 相關模組，修改 `hosts`、`deploy`、`config`）。
- 測試：`test.sh` 的 hook 呼叫改為可切換實作；`scripts/notify/tests/` 的 `test_authorization_wait.py`、`test_codex_wait.py`、`test_settings.py` 改呼叫新入口；`tests/handoff/mixed.sh` 與 `notify` 區段經由 `.sh` 轉呼叫驗證過渡期。
- 使用者：升級後 Codex 會把改寫後的 hook 視為新指令，需要在 Codex `/hooks` 重新信任；安裝輸出已有這項提醒。
- 文件：`docs/notify/`、`docs/hooks/*`、`docs/architecture.md`、`scripts/notify/README.md`。
- 依賴：hook 執行時需要 `python3`（3.9 以上）與 curl，不再需要 jq。
- 前置：`port-notify-installer-to-python`（已合併）。後續：`handoff-call-notify-python`、`remove-notify-sh-forwarder`。

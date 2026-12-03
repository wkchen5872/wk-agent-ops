# Proposal

## Why

`port-notify-installer-to-python` 把安裝流程移到 Python，但每次事件都會執行的通知 hook 仍是 Bash：`telegram/hook.sh`（494 行）加上部署到 `~/.config/ai-notify/lib/` 的 `config.sh`、`template.sh`、`authorization.sh`。hook 有 jq 時用 jq 解析 payload 與 Claude Code 的 session 紀錄，沒有時退回 grep/sed，等於兩套解析器；沒有 jq 時，AskUserQuestion 的辨識、模型名稱與 Codex 等待檢查都會靜默失效。Codex 等待檢查器 `codex/wait.py` 已是 Python，卻有自己的一份 config 讀取規則。

這是 notify 移植為 Python 的第二個 change（共四個，見 Work Item D-004）。它依賴第一個 change 的 `notify_runtime` package 與 `setup.py`，必須在第一個 change 合併後才實作。

## What Changes

- 把 hook 的事件分類、類別開關、範本渲染、延遲授權確認、Claude Code session 紀錄讀取、模型名稱與 Telegram 送出移到 `notify_runtime`，只用 Python 3.9 標準函式庫，不再需要 jq。
- 新的 hook 入口：原始碼 `scripts/notify/telegram/hook.py`，部署為固定的 `~/.config/ai-notify/hooks/telegram-notify.py`；package、`events.tsv` 與範本每次部署成一個新的 release 目錄，以 `hooks/current` symlink 一步切換。直譯器低於 3.9 時，入口只輸出各宿主需要的中立控制回應並以 0 結束。
- 宿主的 hook 指令改為 `python3 "<hooks>/telegram-notify.py" <event> "<Tool>"`。一般註冊（install 等）把既有的 `bash "<hooks>/telegram-notify.sh" …` 項目原地改寫，保留其他欄位（例如 Codex 的自訂 `statusMessage`），不重複新增；`fix-hooks` 照既有契約重建，Codex 名稱回到預設值。
- 部署時先建立並自我檢查新 release，通過後才切換，接著才換上轉呼叫、改寫宿主指令、安裝 Pi extension、移除舊檔案；失敗時所有在役檔案照常可用。任何會寫出新形式指令的操作（含獨立的 Copilot 註冊）都先確認 Python hook 可執行。
- **過渡期**：部署的 `telegram-notify.sh` 改成轉呼叫 `telegram-notify.py` 的短腳本，保留 `# ai-notify-capability: handoff-events` 標記。舊版 handoff runtime 與尚未改寫的宿主項目照常可用（Work Item D-003）。
- `pi/ai-notify.ts` 改以 `python3` 執行 `telegram-notify.py`。
- `codex/wait.py` 併入 package 成為 `notify_runtime.codex_wait`，部署的 `codex-wait.py` 只剩入口；config 讀取規則不變；送出通知改呼叫 `telegram-notify.py`。Codex venv 的健康檢查加上 Python 3.9 以上的條件。
- 刪除原始碼的 `telegram/hook.sh`、`lib/config.sh`、`lib/template.sh`、`lib/authorization.sh`。已部署的舊 Bash 函式庫與內建範本保留到第四個 change 才移除，讓升級前開始的授權等待照常送出。
- 不變：事件表 `events.tsv`、內建與使用者範本的格式與位置、config 檔格式、通知內容、延遲授權的狀態檔格式（升級時進行中的等待可以接續）、Telegram 憑證從 stdin 傳給 curl。

支援的 AI CLI 工具（範圍不變）：Claude Code、Codex、Antigravity CLI、Copilot CLI、Pi；Gemini CLI 只做舊項目清理。

驗收條件：

- `scripts/notify/telegram/test.sh`、`python3 -m unittest discover -s scripts/notify/tests` 的 hook 相關案例，在移除 Bash hook 前先對 Bash 與 Python 兩種實作各跑一次並全部通過，斷言內容不改。
- 沒有 jq 時，Claude Code 的 AskUserQuestion 辨識、模型名稱與 Codex 等待檢查照常運作。
- install 之後，各個未被跳過的宿主設定中，每個 owned 事件只有一筆 `python3 "<hooks>/telegram-notify.py"` 形式的項目，Codex 自訂名稱保留；fix-hooks 之後同樣一筆，Codex 名稱為預設值。
- 經由 `telegram-notify.sh` 呼叫（舊版 handoff、未改寫的宿主）與直接呼叫 `.py` 的結果相同。
- 由 Bash 版建立、尚未通知的授權等待，升級後由 Python 版照常通知或清除。
- `antigravity-statusline` 等事件的 hook 執行時間中位數不超過 Bash 版。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

- `telegram-notify-hook`：兩個以 `hook.sh` 命名的需求改為不寫死檔名；新增 hook 執行環境（Python 3.9、版本過舊時的中立回應、不需要 jq）、Python 形式的 hook 指令與既有項目的改寫、部署切換順序、uninstall 保留整套 Python hook、轉呼叫腳本、授權等待跨升級的需求。
- `notify-test-harness`：dry-run 與 `test.sh` 兩個需求改為以部署的通知 hook 為測試對象，不再指名 `hook.sh`；Purpose 在 task 5.2 一併改寫。

## Impact

- 程式：`scripts/notify/telegram/`、`scripts/notify/lib/`、`scripts/notify/codex/`、`scripts/notify/pi/ai-notify.ts`、`scripts/notify/notify_runtime/`（新增 hook 相關模組，修改 `hosts`、`deploy`、`config`）。
- 測試：`test.sh` 的 hook 呼叫改為可切換實作；`scripts/notify/tests/` 的 `test_authorization_wait.py`、`test_codex_wait.py`、`test_settings.py` 改呼叫新入口；`tests/handoff/mixed.sh` 與 `notify` 區段經由 `.sh` 轉呼叫驗證過渡期。
- 使用者：升級後 Codex 會把改寫後的 hook 視為新指令，需要在 Codex `/hooks` 重新信任；安裝輸出已有這項提醒。
- 文件：`docs/notify/`、`docs/hooks/*`、`docs/architecture.md`、`scripts/notify/README.md`。
- 依賴：hook 執行時需要 `python3`（3.9 以上）與 curl，不再需要 jq。
- 前置：`port-notify-installer-to-python` 合併並封存。後續：`handoff-call-notify-python`、`remove-notify-sh-forwarder`。

# Proposal

## Why

`scripts/notify` 的安裝流程是 Bash：`install.sh`、`update.sh`、`uninstall.sh` 加上 `lib/registry.sh`、`settings.sh`、`runtime.sh` 與 `config.sh` 的寫入函式，約 1,500 行。各宿主設定檔（Claude Code、Codex、Antigravity、Copilot）的 JSON 由十幾段 jq 程式修改，所以安裝必須先有 jq，而且規則分散在 jq 字串裡，難以閱讀與測試。

handoff runtime 已移植為 Python 3.9 標準函式庫（`port-handoff-runtime-to-python`），repo 決定往單一 Python 環境收斂。notify 的移植拆成四個依序進行的 change，這是第一個：先移植安裝流程。它不改寫入宿主的 hook 指令，是最容易驗證的一段。

## What Changes

- 新增 Python package `scripts/notify/notify_runtime/`（Python 3.9、只用標準函式庫），包含 config 讀寫、宿主註冊（Claude Code、Codex、Antigravity、Copilot、Pi、舊 Gemini 清理）、部署與 Codex 檢查器 runtime、設定選單與 Telegram 安裝精靈。
- 新入口 `scripts/notify/telegram/setup.py`，子指令為 `install`、`update [token|chat_id|types|notify_level|fix-hooks|copilot-hooks|status]`、`uninstall`。互動流程、提示文字、選單與輸出維持現狀。
- 安裝流程需要 Python 3.9 以上；版本不足時印出原因並以非零結束，不寫入任何檔案。
- 安裝流程不再需要 jq。宿主 JSON 改由 `json` 標準函式庫修改。
- 修改宿主設定檔前先驗證是嚴格 JSON 且結構符合預期，不符合就保留原檔、跳過該宿主並繼續處理其他宿主（原本 Claude Code 與 Copilot 的無效檔案會被改寫成 `{}`）。內容會改變時先備份到 `~/.config/ai-notify/backups/`，保留最近 10 次。流程結束時分開列出已完成與已跳過的宿主。uninstall 有宿主未能清除時保留部署的 hook，修好後重跑即可完成。
- 讀取 config 時照舊由 Bash 在 setup 的環境中載入，結果與原安裝流程相同；寫入時拒絕含換行或 NUL 的值。
- **BREAKING**（只影響開發者指令）：刪除 `telegram/install.sh`、`update.sh`、`uninstall.sh` 與 `lib/registry.sh`、`settings.sh`、`runtime.sh`；`lib/config.sh` 只保留 hook 使用的讀取函式。`/notify-setup`、`docs/notify/`、`scripts/notify/README.md` 改用新指令。
- 不變：寫入宿主的 hook 指令（仍為 `bash "<deployed>/telegram-notify.sh" <event> "<Tool>"`）、部署到 `~/.config/ai-notify/` 的檔案與 `hook.sh` 本身、config 檔格式、Telegram API 呼叫方式（curl 從 stdin 讀取憑證）。
- `docs/conventions.md` §8 從「handoff runtime」擴大為 repo 的 Python 規範，涵蓋 `notify_runtime`。

支援的 AI CLI 工具（註冊範圍不變）：Claude Code、Codex、Antigravity CLI、Copilot CLI（repo 內、選用）、Pi（extension 檔）；Gemini CLI 只做舊項目清理。

驗收條件：

- `scripts/notify/telegram/test.sh` 既有的 registry、安裝、更新、移除與 Pi 註冊斷言全部改呼叫 Python 實作後通過，斷言內容不改。
- `python3 -m unittest discover -s scripts/notify/tests` 通過。
- handoff 測試中依賴 notify 部署的 `mixed`、`pi` 區段通過。
- 在 `PATH` 上沒有 jq 時，install、update（含 fix-hooks、status）與 uninstall 照常運作，由 Python 測試以不含 jq 的 `PATH` 驗證。`test.sh` 本身仍以 jq 作為開發依賴。
- 宿主設定檔驗證、備份、部分成功回報與 uninstall 保留部署檔的測試，先在舊 Bash 實作上因目標行為失敗，再在 Python 實作上通過。
- 以低於 3.9 的直譯器執行 `setup.py` 時，印出需要 Python 3.9 以上的訊息並以非零結束，不寫入任何檔案。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

- `telegram-notify-hook`：config 讀寫、宿主註冊、安裝精靈與跨宿主生命週期的需求改為不寫死 Bash 檔案路徑，並納入驗證失敗時跳過宿主的情況；新增 config 讀取語意與寫入限制、Python 3.9 以上、不需要 jq、宿主設定檔驗證、備份、部分成功回報與 uninstall 保留部署檔的需求。

## Impact

- 程式：`scripts/notify/telegram/`、`scripts/notify/lib/`、新增 `scripts/notify/notify_runtime/`。`hook.sh`、`codex/wait.py`、`pi/ai-notify.ts` 與部署後的檔案不變。
- 測試：`scripts/notify/telegram/test.sh` 改變 registry 與安裝區段的呼叫方式；`scripts/notify/tests/test_settings.py` 改呼叫 `setup.py update`；`tests/handoff/mixed.sh`、`tests/handoff/pi.sh` 改用 Python 部署函式。
- 文件：`.claude/commands/notify-setup.md` 的來源 `template/common/.claude/commands/notify-setup.md`（依 repo 流程由 installer 安裝）、`docs/notify/`、`docs/hooks/*`、`docs/architecture.md`、`docs/conventions.md`、`scripts/notify/README.md`、`README.md`。
- 依賴：安裝流程不再需要 jq；需要 Python 3.9 以上與 curl。Hook 執行時對 jq 的選用依賴不變，留待 `port-notify-hook-to-python`。
- 後續：`port-notify-hook-to-python`、`handoff-call-notify-python`、`remove-notify-sh-forwarder`。

# Proposal

## Why

交接迴圈的 runtime 集中在 `scripts/handoff/lib/handoff.sh`，一個檔案 1633 行、約 160 個函式，接下來還要加新的支援功能。維護上的困難來自 bash 本身，而不是領域複雜度：

- 設定從不成為一個值。全檔 122 處 `kv_get`，函式之間傳「檔案路徑加 section 名稱」兩個字串，每讀一個欄位就重跑一次 awk。
- 位置參數過多，`ho_xirp_create` 有 9 個，`ho_harness_role_change_files` 有 8 個。
- 結果走三條管道：exit code 的 0/1/2 三態、全域變數 `HO_HOST_CODE`、以及 `_error` 函式把原因印在 stdout 而其他函式印在 stderr。
- host 分派散在五個 `case` 函式（open、message、exists、close、role_close），新增一個 host 要改五處，漏掉的分支要到執行時才出現 `unknown host`。
- worktree 位置規則藏在 harness hook 裡（`ho_harness_role_change_files` 計算角色在哪個 worktree、哪個 commit 開啟）。

Linux 相容性不是這次改寫的理由。現有 bash 版本在 Debian trixie 容器（bash 5.2、jq 1.7、git 2.47，一般使用者）跑完整測試為 611/611，與 macOS 相同。改寫的目的是讓新功能落在有型別的資料結構與明確的模組邊界上，而且只寫一次。

## What Changes

- 把 `scripts/handoff/lib/handoff.sh` 與 `handoff-start`、`handoff-role`、`handoff-finish`、`handoff-cleanup`、`handoff-doctor`、`handoff-route`、`handoff-pi-trust` 的邏輯移植為一個 Python package，只用標準函式庫，最低支援 Python 3.9。
- 七個入口檔保留原檔名與安裝位置，改為簡短的 bash shim，以 `python3 -I` 執行 package。Claude Code 與 Codex 的 Stop hook（`bash ".../handoff-route"`）、Pi trigger（`wk-handoff.ts` 以 `bash` 呼叫 `handoff-route` 與 `handoff-pi-trust`）與 `~/.local/bin` 的指令都不需要重新註冊。
- 對使用者可觀察的行為不變：指令參數、輸出文字、exit code、`roles.yaml`、`loop.yaml`、交件單、`routing.log`、`.routed` 與 Telegram 通知的格式都維持原樣。以舊版 runtime 開始的迴圈，升級後可由新版繼續。
- `handoff-doctor` 的 `base` 檢查新增 Python 3.9 以上。`python3` 不存在或版本過舊時印出 `fail base` 並以非零結束；`handoff-start`、`handoff-role`、`handoff-finish` 依既有規則拒絕執行。`handoff-route` 作為 Stop hook 在此情況下不交接並以 0 結束。
- `scripts/handoff/install.sh` 改為安裝 Python package，並移除舊版留下的 `lib/handoff.sh` 與 `lib/kv.sh`。安裝仍為冪等。
- runtime 不再使用 jq。jq 仍是 `handoff-write`（Pi 角色的認證檢查）與 installer 的依賴，`base` 檢查保留 jq。
- 不在此 Change 改動：`agent-handoff` Skill 的 `handoff-write` 與 `kv.sh`（會複製到每個目標專案，維持 bash）、Pi trigger `wk-handoff.ts`、測試用的假 CLI，以及任何新功能。

涉及的 Hook 與觸發點支援的 AI CLI 工具與現況相同：Claude Code 與 Codex 透過 Stop hook，Pi 透過 `wk-handoff.ts` trigger。

驗收條件：

- `bash tests/test_agent_handoff.sh` 全部通過，測試案例的斷言不放寬。原本直接呼叫 bash 內部函式的案例（`tests/handoff/harness.sh` 整段與 `tests/handoff/pi.sh` 的 5 處）改寫為等價的 Python 單元測試，案例數不減少。
- 同一套測試在 macOS 與 Debian trixie 容器（一般使用者）都通過。
- Python 與 bash 兩份 `key: value` 讀寫實作對同一組 fixture 得到相同結果。
- 合併時 repo 內不再有 `scripts/handoff/lib/handoff.sh`，runtime 程式碼不呼叫 jq。
- `python3` 缺少或低於 3.9 時，`handoff-doctor` 印出 `fail base` 並以非零結束，`handoff-route` 以 0 結束且不交接。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `agent-handoff-doctor`：`base` 檢查加入 Python 3.9 以上，並定義 Python 不可用時 doctor 的輸出。
- `agent-handoff-routing`：hook 在 Python 不可用時不做任何事、不把交件單標為已處理，並以成功狀態結束。

## Impact

- 程式碼：`scripts/handoff/`（新增 Python package，入口檔改為 shim，刪除 `lib/handoff.sh`）、`scripts/handoff/install.sh`。
- 測試：`tests/handoff/harness.sh` 與 `tests/handoff/pi.sh` 的白箱案例改為 Python 單元測試，由 `tests/test_agent_handoff.sh` 一併執行；其餘黑箱案例與假 CLI 不變。新增 Linux 容器內執行完整測試的腳本。
- 依賴：使用者機器需要 Python 3.9 以上的 `python3`。runtime 移除 jq 依賴；`handoff-write`、installer 與測試仍需要 jq，測試的假 CLI 需要 jq 1.7 以上。
- 文件：`scripts/handoff/README.md`（維護者擴充指南改寫為 Python 模組）、`docs/agent-handoff/README.md`（系統需求）、`docs/architecture.md`、`docs/conventions.md`（新增 Python 規範）、`AGENTS.md`（測試說明）。
- 升級：使用者重跑 `bash scripts/handoff/install.sh` 即可，專案 installer 不需改動。專案 installer 偵測舊版 runtime 的字串比對只針對舊版檔案，新版不會誤報。

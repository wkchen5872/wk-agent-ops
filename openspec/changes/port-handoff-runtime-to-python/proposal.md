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
- 七個入口檔保留原檔名與安裝位置，改為同一支 bash shim，以 `python3 -I -B` 執行 package。Claude Code 與 Codex 的 Stop hook（`bash ".../handoff-route"`）、Pi trigger（`wk-handoff.ts` 以 `bash` 呼叫 `handoff-route` 與 `handoff-pi-trust`）與 `~/.local/bin` 的指令都不需要重新註冊。
- 使用者可觀察的行為不變：指令參數、輸出文字、exit code、`roles.yaml`、`loop.yaml`、交件單、`routing.log`、`.routed` 與 Telegram 通知的格式都維持原樣。
- `handoff-doctor` 的 `base` 檢查新增 Python 3.9 以上。`python3` 不存在、無法執行或版本過舊時，doctor 印出 `fail base` 並以非零結束；`handoff-start`、`handoff-role`、`handoff-finish` 依既有規則拒絕執行。`handoff-route` 依既有規則「任何錯誤都以成功狀態結束」，不讀也不寫任何交接狀態，以 0 結束。
- `scripts/handoff/install.sh` 改為安裝 Python package，並移除舊版留下的 `lib/handoff.sh` 與 `lib/kv.sh`。安裝仍為冪等。
- runtime 不再使用 jq。jq 仍是 `handoff-write`（Pi 角色的認證檢查）與 installer 的依賴，`base` 檢查保留 jq。
- 升級條件與現行文件相同：在沒有進行中迴圈時重跑 `bash scripts/handoff/install.sh`。本 Change 不支援在迴圈進行中升級，也不承諾以 bash 版開始的迴圈由 Python 版接續。
- 不在此 Change 改動：`agent-handoff` Skill 的 `handoff-write` 與 `kv.sh`（會複製到每個目標專案，維持 bash）、Pi trigger `wk-handoff.ts`、測試用的假 CLI，以及任何新功能。

涉及的 Hook 與觸發點支援的 AI CLI 工具與現況相同：Claude Code 與 Codex 透過 Stop hook，Pi 透過 `wk-handoff.ts` trigger。

範圍外的已知缺口：現行 bash 版有兩個重送情況（設計審查 `codex-handoff-python-r01/F-04` 以假 Xirp 實測）。一是兩個 hook 同時處理同一張交件單時，訊息與 `.routed` 各寫兩次。二是送達成功後寫入 `.routed` 失敗，下一次執行會再送一次。本 Change 保留現行行為，不修正，驗收也不涵蓋，另案處理。

驗收條件：

- `bash tests/test_agent_handoff.sh` 全部通過，測試案例的斷言不放寬。直接呼叫 bash 內部函式的案例，以及依賴 `PATH` 上假 `mv`／`mkdir` 的故障注入案例，改寫為等價的 Python 測試；改寫前後的案例數相同，故障案例保留原本的復原斷言。
- 同一套測試在 macOS 與 Debian trixie 容器都通過。
- 從 repo 執行完整測試後，`git status --porcelain` 沒有新增檔案（不產生 `__pycache__`）。
- Python 與 bash 兩份 `key: value` 讀取實作對同一組 fixture 得到相同結果，fixture 包含舊版 writer 寫出的檔案。
- 合併時 repo 內不再有 `scripts/handoff/lib/handoff.sh`，runtime 程式碼不呼叫 jq。
- `python3` 缺少、無法執行或低於 3.9 時，`handoff-doctor` 印出 `fail base` 並以非零結束；`handoff-route` 在 hook、`--foreground` 與 `HANDOFF_ROUTE_WAIT=1` 三種模式下都以 0 結束，且不寫 `.routed`、`.notified`、`routing.log`。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `agent-handoff-doctor`：`base` 檢查加入 Python 3.9 以上，並定義 Python 不可用時 doctor 與 `handoff-start` 的輸出。

## Impact

- 程式碼：`scripts/handoff/`（新增 Python package 與 shim，入口檔改為指向 shim 的 symlink，刪除 `lib/handoff.sh`）、`scripts/handoff/install.sh`。
- 測試：`tests/handoff/harness.sh` 改寫為 Python 單元測試後刪除。`pi.sh`、`start.sh`、`install.sh` 中直接 source 舊 lib 的案例，`finish.sh`、`herdr.sh`、`pi.sh` 的故障注入案例，以及共用 helper `lset`、`pf`，改用 Python 實作。其餘黑箱案例與假 CLI 不變。新增在 Linux 容器內執行完整測試的腳本。
- 依賴：使用者機器需要 Python 3.9 以上的 `python3`。runtime 移除 jq 依賴；`handoff-write`、installer 與測試仍需要 jq，測試的假 CLI 需要 jq 1.7 以上。
- 文件：`scripts/handoff/README.md`（維護者擴充指南改寫為 Python 模組）、`docs/agent-handoff/README.md`（系統需求與升級說明）、`docs/agent-handoff/architecture.md`、`docs/architecture.md`、`docs/conventions.md`（新增 Python 規範）、`AGENTS.md`（測試說明）。
- 升級：使用者在沒有進行中迴圈時重跑 `bash scripts/handoff/install.sh`，專案 installer 不需改動。專案 installer 偵測舊版 runtime 的字串比對只針對舊版檔案，新版不會誤報。

# Tasks

範圍依 Work Item D-008：只處理常見情境，失敗時回報清楚、由使用者人工處理。方向依 D-009～D-011。

每個 task 依 `docs/agent-protocol.md` §4 與 design D3 執行：

- 行為變更（D1、D2）：測試先在現有程式上因目標行為失敗，記錄指令、案例名稱與失敗原因，再實作到通過。
- 搬移既有斷言（D3 補缺）：新測試在現有程式上應直接通過；每個新測試檔做一次因果檢查並記錄。

測試指令縮寫：

- `T-PY`：`python3 -I -B -m unittest discover -s scripts/notify/tests -v`
- `T-SH`：`bash scripts/notify/telegram/test.sh`
- `T-HO`：`bash tests/test_agent_handoff.sh unit`、`notify`、`mixed`、`doctor`、`pi`

## 1. 前置

- [x] 1.1 確認 `port-notify-hook-to-python` 與 `handoff-call-notify-python` 都已封存並合併到 main，把本分支 rebase 到 main。核對 design Context 與實際程式是否相符：`deploy_notify_files` 的步驟、`hosts._prefixes()`、`handoff_runtime/notify.py` 與 `checks.check_notify()`、`fakes/notify.sh` 的引用處。測試要求：`openspec validate remove-notify-sh-forwarder --strict` 通過且沒有「Archive would refuse」提示；`T-PY`、`T-SH`、`T-HO` 全部通過，記錄基準。

## 2. 移除執行路徑上的 `.sh`

- [x] 2.1 依 design D1 修改 `deploy_notify_files`，並讓四個 CLI 入口在註冊之後用同一條規則決定是否移除過渡檔案、印出提醒；刪除 `scripts/notify/telegram/forwarder.sh`。同一個 task 依 design D3 退役或改寫只服務過渡層的斷言（`T-PY`、`T-SH` 兩邊都要處理）。測試要求：
  - 先記錄 Red（依 design D1 的情境表）：
    - 從有轉呼叫與 `lib/` 的部署執行 install，且只安裝 Claude Code、其他宿主 `not_detected`，註冊後檢查範圍內的既有設定（含目前 repo 的 Copilot）都可讀且都沒有舊指令：兩者被移除，並印出其他 repo 的 Copilot 提醒；
    - 全新安裝：不會建立 `.sh` 與 `lib/`，也不印提醒；
    - install 時拒絕註冊 Copilot，目前 repo 仍有舊形式項目：保留兩者，輸出指出該檔案與 `update copilot-hooks`；
    - `update types`，目前 repo 仍有舊形式 Copilot：同上；
    - 只有舊 Bash 部署（全域宿主是舊指令，目前 repo 有舊 Copilot）時直接執行 `update copilot-hooks`：`.sh` 與 `lib/` 保留，舊全域指令仍能執行並送出 dry-run 通知，輸出指出 install 或 fix-hooks；
    - 接著再執行 install（含 Copilot）：過渡檔案被移除，並印出提醒；
    - 全域與 Pi 已是 Python 形式、只剩目前 repo 的舊 Copilot 時執行 `update copilot-hooks`：過渡檔案被移除；
    - 隔離 HOME 的 `.claude/settings.json` JSON 無效時執行 install：回報該檔案與處理方式，過渡檔案保留；同一個暫存 HOME 改為沒有該檔案、也沒有其他舊引用時正常清理。
  - 回歸（應直接通過，與上面的 Red 分開判定）：
    - 自我檢查失敗：回報錯誤，`.sh`、`lib/` 與宿主指令保留；
    - 單獨執行 `update copilot-hooks` 後，目前 repo 的 Copilot 是 Python 形式且可執行。
  - 完成後 `T-PY`、`T-SH` 全部通過，並列出退役與改寫的斷言。
- [x] 2.2 依 design D2 新增 `tests/handoff/fakes/notify.py`，所有引用 `fakes/notify.sh` 的地方改用新檔，再刪除 `notify.sh`。測試要求：`T-HO` 結果與 1.1 的基準相同（純替換，不是行為變更）。
- [x] 2.3 依 design D2 簡化 `handoff_runtime/notify.py` 與 `checks.check_notify()`，更新 `unit/test_notify.py`、`doctor.sh`、`mixed.sh`，刪除舊 fixture。測試要求：先記錄以下兩個案例的 Red：
  - 只剩無標記的舊 `.sh`、沒有 `.py`：不送通知（現行會走 generic 路徑）；
  - 只剩**有標記**且會記錄呼叫的 shell fixture、沒有 `.py`、未設 `HANDOFF_NOTIFY`：shell 沒有被執行，不送通知，路由照常（現行會執行它）；
  - doctor 在只剩舊 `.sh` 時印出「沒有 notifier」的警告（現行印的是升級提示）。
  
  `HANDOFF_NOTIFY` 覆寫優先，以及經 `.py` 的進度、attention 與送出邊界案例都列為回歸。完成後 `T-HO` 全部通過。

## 3. 測試改為 Python

- [x] 3.1 依 design D3 第 0 步新增 `tests/test_notify.sh`，`update` 選單第 7 項改跑 Python 套件。測試要求：
  - `bash tests/test_notify.sh` 回傳 0，輸出有具名案例；
  - 暫時放入一個必定失敗的測試，wrapper 以非 0 結束，`bash tests/run_all.sh` 的摘要把 notify 列為失敗；確認後移除；
  - 有一個測試確認選單第 7 項執行的是 Python 套件。
- [x] 3.2 依 design D3 建立 `openspec/changes/remove-notify-sh-forwarder/coverage.md`：`notify-test-harness` 的 41 個情境各自對應到 Python 測試（檔案與名稱），或標為缺口；`test.sh` 裡不屬於本 spec 情境、留在 `test.sh` 的群組列出。測試要求：表中每個「已涵蓋」項目以 `T-PY -k <名稱>` 執行時，`-v` 輸出出現預期的測試名稱，且 `Ran` 至少 1。
- [x] 3.3 依對照表補上缺口的 Python 測試（hook 層級的情境寫成資料驅動案例表）。測試要求：新測試在現有程式上直接通過，每個新測試檔做一次因果檢查並記錄；對照表不再有缺口。
- [x] 3.4 從 `test.sh` 刪除已搬到 Python 的案例，保留其餘群組；`tests/test_notify.sh` 與選單第 7 項改為依序執行 Python 套件與 `test.sh`（使用者決定保留 `test.sh`，取代原本刪除 `test.sh` 的做法）。測試要求：`T-PY`、`T-SH` 與 `bash tests/test_notify.sh` 通過；`test.sh` 失敗時 wrapper 以非 0 結束；選單第 7 項的測試確認兩者都會執行。

## 4. 文件與收尾

- [x] 4.1 依 design D4 更新文件與架構圖（含 `docs/notify/diagrams/notify-architecture.svg`）。測試要求：逐筆檢查 `rg -n 'telegram-notify\.sh|telegram/test\.sh|ai-notify-capability|forwarder' docs scripts tests AGENTS.md README.md` 的結果，不得有任何一筆仍在部署、執行或教人執行舊入口。以下引用允許保留，並在檢查紀錄中逐筆註明理由：
  - 辨識與改寫舊形式指令；
  - 清除過渡檔案與 uninstall；
  - 負向測試 fixture；
  - 說明 Copilot 舊形式遷移的文件。
  - 執行留下的 `test.sh`（其餘群組）的指令與說明。
- [x] 4.2 完整檢查。測試要求：`bash tests/run_all.sh` 全部通過，包含 `test_notify.sh`；`openspec validate remove-notify-sh-forwarder --strict` 通過。
- [x] 4.3 人工驗收（可重放）：以暫存 HOME，先依 `port-notify-hook-to-python` 的方式部署（有 `.sh` 與 `lib/`），再用本分支 install。確認以下各點：
  - 兩者都已移除，並印出 Copilot 提醒；
  - Claude Code Stop、Codex Stop、handoff attention 在 `TELEGRAM_DRY_RUN=true` 下各觸發一次，輸出與升級前相同。

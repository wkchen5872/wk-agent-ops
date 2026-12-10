## 1. Runtime：已不使用的設定與 `--config`

- [x] 1.1 測試先行：`roles.yaml` 有最上層 `host` 時，迴圈啟動與 `handoff-start --role` 都不拒絕，角色開在啟動 Session 的宿主；把 `test_rolestart_cases` 與 `test_hostorder_cases` 中驗收拒絕的斷言改成驗收新行為；保留 Red 輸出
- [x] 1.2 `model.py`：新增「已不使用的設定」表（第一列為最上層 `host`，每列註明加入的版本）與回傳 `warn` 訊息的函式；`moved_settings_check` 與 `commands/start.py` 的單一角色入口不再拒絕最上層 `host`
- [x] 1.3 測試先行：`handoff-doctor --config` 在 doctor delta 各情境的輸出與結束碼（範例檔 `ok config`、兩個階段缺 `prompt` 只報第一個、兩個檔案各一行、workflow 指到的角色缺 `model`、沒被指到的角色缺 `model` 不報、沒被指到的角色有 `prompt` 要報、兩個 Pi 階段共用 worktree 要報而後一階段 `worktree: new` 不報、`design_review.worktree` 的 `shared` 與 `new`、最上層 `host` 的 `warn config`）；每一例都斷言印出的 `config` 行，不只斷言結束碼；保留 Red 輸出
- [x] 1.4 `commands/doctor.py`：實作 `--config`（design D2）；一般的 `handoff-doctor` 也列出同樣的 `warn`
- [x] 1.5 測試先行：`handoff-doctor add-export --config` 與 `--config --host xirp` 的訊息指出 `--config`（後者不把它稱為 change id）；保留 Red 輸出。兩者非零結束、不印 `config` 行在修改前已成立，列為回歸斷言，不作為 Red

## 2. 安裝程式

- [x] 2.1 測試先行：三個範例檔每次覆寫到 `.agent-handoff/`，使用者的三個檔案不變；保留 Red 輸出。`WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED=1` 時主 worktree 不出現 `.agent-handoff/` 列為回歸（修改前已成立）
- [x] 2.2 `install.sh`：寫入範例檔（design D1）
- [x] 2.3 測試先行，design D4 表格的四種情況加上 drill 模式，每一例都斷言輸出的訊息與結束碼：有 `fail config` 時列出設定與範例檔並以 2 結束；只有 `warn` 時印出該行並以 0 結束；runtime 不支援時印「設定檔未檢查」且不出現設定名稱；檢查無法執行時原樣印出其輸出並以 2 結束；把 `tests/installer/test_handoff_workflows.py` 中驗收舊提醒的案例改成新行為；保留 Red 輸出。drill 模式不執行檢查、結束碼 0 列為回歸（修改前已成立）
- [x] 2.4 `install.sh`：依 design D4 執行 `handoff-doctor --config` 並轉述；移除三段自行比對與它們的測試
- [x] 2.5 回歸測試（修改前已成立，不作為 Red；在 2.2 與 2.4 之後仍須通過）：`tests/acceptance/drill-worktree` 在主 checkout 沒有 `roles.yaml` 與 `workflows.yaml` 時仍建立 worktree、主 checkout 不出現 `.agent-handoff/`；安裝程式以 1 結束時仍清理 worktree

## 3. 文件與驗證

- [x] 3.1 更新 `docs/agent-handoff/configure.md`、`scripts/handoff/README.md` 與 `README.md` 的安裝與升級說明；更新 `roles.example.yaml` 中「最上層 host 被拒絕」的註解；在 `docs/conventions.md` 記下移除設定的規則（先提醒一版再拒絕）
- [x] 3.2 執行 `bash scripts/skills/install.sh`，確認 `installed_sync` 通過
- [x] 3.3 執行 `bash tests/run_all.sh`

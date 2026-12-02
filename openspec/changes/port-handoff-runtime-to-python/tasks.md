# Tasks

開始前：本 Change 只改 `scripts/handoff/`、`tests/`、`docs/`、`AGENTS.md`，不涉及 `template/common/` 與已安裝的 agent 配置，不需要執行 `scripts/skills/install.sh`。`handoff-write`、`kv.sh`、`wk-handoff.ts` 與 `tests/handoff/fakes/` 不改。移植的程式依 design D1 到 D10；錯誤訊息、輸出文字與 exit code 逐字保留。每個入口移植完成時，`bash tests/test_agent_handoff.sh` 必須全部通過，不得放寬、跳過或刪除斷言；改寫為 Python 的白箱案例，在同一個 task 內記錄改寫前後的案例數。移植屬於保留行為的重構，沒有 Red；改寫的測試依 design「TDD 策略」做條件式因果檢查。

## 1. Python runtime 的基礎

- [ ] 1.1 在 `docs/conventions.md` 新增 Python 規範一節：3.9 下限與可用功能、只用標準函式庫、以 `python3 -I` 執行、錯誤以 `HandoffError` 回報、外部 CLI 只經 `proc.run`、design「模組與資料流」的依賴方向。建立 `scripts/handoff/handoff_runtime/` 骨架（`cli.py` 分派子指令並攔截 `HandoffError`、`proc.py`）、`tests/handoff/unit/`，以及 `tests/test_agent_handoff.sh` 的 `unit` 區段（加入 `SECTIONS` 與 `LAUNCH`，以 `python3 -I` 執行，runner 明確把 `scripts/handoff` 加進 `sys.path`）。新增 `tests/run_handoff_linux.sh`（design「平台與版本」）。更新 `AGENTS.md` 相關文件段落中 `tests/test_agent_handoff.sh` 的說明，加入 `unit` 區段與 `tests/handoff/unit/`。測試要求：`bash tests/test_agent_handoff.sh unit` 通過，至少包含兩個案例：`cli` 遇到未知子指令時印出錯誤並以 1 結束；在暫存目錄放一個會拋錯的 `json.py`，以 `python3 -I` 執行 runtime 時不會匯入它。`bash tests/test_agent_handoff.sh all` 與 `bash tests/run_handoff_linux.sh` 都全部通過。
- [ ] 1.2 實作 `handoff_runtime/kvfile.py`（design D5），並在 `tests/handoff/kv.sh` 新增兩份實作的對齊測試：同一組 fixture 分別以 `kv.sh` 的 `kv_get` 與 Python 讀取，結果相同；Python 寫出的檔案以 `kv_get` 讀回原值。fixture 涵蓋整行註解、空行、一對外層雙引號、沒有值的 section 行、新增鍵、新增 section、更新既有鍵後其他行的位置不變，以及帶反斜線的值。測試要求：`bash tests/test_agent_handoff.sh kv` 與 `unit` 通過；條件式因果檢查：暫時改掉一個 fixture 的預期值，確認對齊測試失敗後改回。
- [ ] 1.3 實作 `handoff_runtime/model.py`（`Role`、`RoleTemplate`、`Loop`、`Record`，design D4），以及 `harness.py`、`pi.py` 中不碰檔案系統與子程序的部分（harness 註冊表、argv、prompt 呼叫 skill 的寫法、工具名稱、Xirp 標籤與 effort 鍵、範本規則、override 解析，design D7）。範本驗證移植 `ho_template_check`、`ho_harness_template_check`、`ho_legacy_delivery_check`，錯誤訊息逐字相同。把 `tests/handoff/harness.sh` 中只呼叫上述純函式的案例改寫到 `tests/handoff/unit/`，預期值不變。測試要求：`bash tests/test_agent_handoff.sh unit` 與 `harness` 通過；記錄改寫的案例數與 `harness.sh` 中對應案例數相同；條件式因果檢查同 1.2。

## 2. 只讀入口：handoff-doctor 與 handoff-pi-trust

- [ ] 2.1 先寫案例（Red）。在 `tests/handoff/lib.sh` 新增兩個輔助：一個只連結必要指令、不含 `python3` 的 `PATH` 目錄，以及一個回報 3.8 的假 `python3`。在 `tests/handoff/doctor.sh` 依 `agent-handoff-doctor` 的情境新增案例：Python 可用時有一行 `ok base` 顯示版本；沒有 `python3` 時有一行 `fail base` 指出需要 Python 3.9 以上，且以非零結束；`python3` 為 3.8 時 `fail base` 顯示找到的版本與需求，且以非零結束。在 `tests/handoff/pi.sh` 新增案例：沒有可用 Python 時，對一個原本會被信任的 handoff worktree，`handoff-pi-trust` 以 1 結束。測試要求：`bash tests/test_agent_handoff.sh doctor` 與 `pi` 對現行 bash 入口在這些新案例上失敗；記錄指令、失敗的案例名稱、exit code，以及失敗原因是缺少 Python 檢查行或 exit code 不符，而不是輔助設定錯誤。
- [ ] 2.2 新增 `scripts/handoff/handoff-shim`（design D2、D3：找 runtime 目錄、Python 版本檢查、依名稱分派），把 `handoff-doctor` 改為指向它的 symlink。移植 doctor 與 preflight 的檢查到 `checks.py`，移植各 host 的環境檢查（Xirp project、herdr server 與 integration、Herdr app 與 herdr-core）到 `hosts/`，移植 Pi 的 verify、認證、billing、repo trust 到 `pi.py`。把 `tests/handoff/pi.sh` 中直接呼叫 `ho_pi_verify` 的案例改寫為 Python 元件測試（design「TDD 策略」）。更新 `docs/agent-handoff/README.md` 的系統需求，加入 Python 3.9 以上。測試要求：2.1 的 doctor 案例轉綠；`bash tests/test_agent_handoff.sh doctor`、`pi`、`unit` 與 `all` 全部通過；記錄 `ho_pi_verify` 案例改寫前後的數量；條件式因果檢查同 1.2。
- [ ] 2.3 移植 `handoff-pi-trust`（`ho_pi_trusts_worktree`）並改為指向 shim 的 symlink；Python 不可用時 shim 以 1 結束。測試要求：2.1 的 pi-trust 案例轉綠；`bash tests/test_agent_handoff.sh pi` 與 `all` 通過。

## 3. handoff-cleanup

- [ ] 3.1 移植 `handoff-cleanup`：各 host 的 close（Xirp 刪除 session；herdr 關閉 pane 與 workspace；Herdr app 關閉 space、tab 與 terminal，包含只關閉迴圈自己開的資源的判斷）、harness 的 owned_files 與 cleanup_files，以及 `worktree.py` 的 worktree 移除。改為指向 shim 的 symlink。測試要求：`bash tests/test_agent_handoff.sh cleanup`、`happ`、`herdr`、`pi` 與 `all` 全部通過。

## 4. handoff-finish

- [ ] 4.1 實作 `prompts.py`（移植 `ho_render`、`ho_author`、`ho_retool`、`ho_skill_prefix`、`ho_apply_override`）與 `worktree.placement`（design D8，移植 `ho_harness_role_change_files` 第 308 到 320 行與 `ho_finish_worktree` 的位置規則）。以 `tests/handoff/unit/` 的表格案例固定輸出：prompts 的預期字串取自現行 bash 對同一組範本的輸出；placement 涵蓋 shared 與 new 兩種模式，以及 review、finish、finish blocked 三種情況。測試要求：`bash tests/test_agent_handoff.sh unit` 通過；條件式因果檢查同 1.2。
- [ ] 4.2 先寫案例（Red）：在 `tests/handoff/finish.sh` 新增「沒有可用 Python 時 `handoff-finish` 印出 `fail base`、以非零結束，且不開啟 session、不改 `loop.yaml`」的案例（依既有需求 Loop commands refuse on a failed check）。測試要求：`bash tests/test_agent_handoff.sh finish` 對現行 bash 入口在新案例上失敗；記錄指令、案例名稱、exit code 與失敗原因。
- [ ] 4.3 移植 `handoff-finish`：finish 的檢查、重試、交件單、worktree 準備與開啟；三個 host 的 open、message、exists（design D6，message 回傳 `Delivery`）；與 host 無關的未確認送達模組；harness 的 prepare_worktree、ready、worktree_error。改為指向 shim 的 symlink。把 `tests/handoff/pi.sh` 中直接呼叫 `ho_pi_settings`、`ho_template_check`、`ho_open_role` 的案例改寫為 Python 元件或單元測試。測試要求：4.2 的案例轉綠；`bash tests/test_agent_handoff.sh finish`、`herdr`、`happ`、`pi`、`unit` 與 `all` 全部通過；記錄 `pi.sh` 白箱案例改寫前後的數量（5 處全部改寫，`pi.sh` 不再 source bash lib）；條件式因果檢查同 1.2。

## 5. handoff-start

- [ ] 5.1 先寫案例（Red）：在 `tests/handoff/start.sh` 依 `agent-handoff-doctor` 的情境 Start without a usable Python 新增案例：沒有可用 Python 時印出 `fail base`、以非零結束，不開啟 session、不建立 worktree、不寫 `loop.yaml`。測試要求：`bash tests/test_agent_handoff.sh start` 對現行 bash 入口在新案例上失敗；記錄指令、案例名稱、exit code 與失敗原因。
- [ ] 5.2 移植 `handoff-start`：Change 與 feature branch 的檢查、worktree 建立、`loop.yaml` 寫入、harness 的 shared_worktree_error 與 branch_error、開啟實作者、啟動通知。改為指向 shim 的 symlink。測試要求：5.1 的案例轉綠；`bash tests/test_agent_handoff.sh start`、`mixed`、`herdr`、`happ`、`pi`、`notify` 與 `all` 全部通過。

## 6. handoff-role

- [ ] 6.1 先寫案例（Red）：在 `tests/handoff/finish.sh`（`handoff-role` 的主要涵蓋區段）新增「沒有可用 Python 時 `handoff-role` 印出 `fail base`、以非零結束，不關閉舊 session、不改 `loop.yaml`」的案例。測試要求：`bash tests/test_agent_handoff.sh finish` 對現行 bash 入口在新案例上失敗；記錄指令、案例名稱、exit code 與失敗原因。
- [ ] 6.2 移植 `handoff-role`：角色置換的前置檢查、harness 的 role_change_files（位置規則改用 `worktree.placement`）、各 host 的 close_role（`herdr-app` 明確回報不支援，訊息與現在相同）、置換後的交接。改為指向 shim 的 symlink。測試要求：6.1 的案例轉綠；`bash tests/test_agent_handoff.sh finish`、`pi`、`herdr`、`route` 與 `all` 全部通過。

## 7. handoff-route

- [ ] 7.1 先寫案例（Red）：在 `tests/handoff/route.sh` 依 `agent-handoff-routing` 的兩個新情境新增案例：沒有可用 Python 時 agent 停下，hook 不送任何訊息、交件單不列入 `.routed`、以 0 結束；之後在 Python 可用時再次停下，hook 交接同一張交件單。測試要求：`bash tests/test_agent_handoff.sh route` 對現行 bash 入口在第一個新案例上失敗（現行 hook 會交接並標為已處理）；記錄指令、案例名稱、exit code 與失敗原因。
- [ ] 7.2 實作 `route.decide`（design D9）與表格單元測試。案例取自 `agent-handoff-routing` 的情境：HEAD 不符、工作區不乾淨（finish blocked 除外）、Pi 交件單不符、finish done 與 blocked、blocked 與 verdict blocked、implement 交給審查者、changes-required 未達與達到輪數上限、pass 搭配 ask 與 auto、無法判讀的交件單。測試要求：`bash tests/test_agent_handoff.sh unit` 通過；`route.py` 不匯入 `proc`、`git` 或任何 host（測試以檢查 `sys.modules` 驗證）；條件式因果檢查同 1.2。
- [ ] 7.3 移植 `handoff-route`：shim 在 hook 模式保留 `( ... ) & disown` 背景化並把 payload 從 stdin 交給 Python；Python 以 `json` 讀 `cwd` 與 `session_id`，執行 facts 收集、`decide`、經 host 交接、delivered、stop、retry 三種結果的通知與 `.routed`、`.notified`、`routing.log` 寫入。改為指向 shim 的 symlink。更新 `docs/agent-handoff/architecture.md` 第 31 行「純以 Shell + `jq` 實作」的描述。測試要求：7.1 的案例轉綠；`bash tests/test_agent_handoff.sh route`、`notify`、`mixed`、`finish`、`herdr`、`happ`、`pi` 與 `all` 全部通過。

## 8. 移除 bash runtime

- [ ] 8.1 先寫案例（Red）：在 `tests/handoff/hookinstall.sh`（runtime installer 的涵蓋區段）新增案例：安裝後的 runtime 目錄有 `handoff_runtime/` 而沒有 `lib/handoff.sh`、`lib/kv.sh`；從一個模擬的舊版安裝升級時，舊的 `lib/handoff.sh`、`lib/kv.sh` 與清空的 `lib/` 被移除，Claude Code 與 Codex 的 Stop hook 各只有一筆註冊；連續安裝兩次的結果相同。測試要求：`bash tests/test_agent_handoff.sh hookinstall` 對現行 installer 在新案例上失敗；記錄指令、案例名稱、exit code 與失敗原因。
- [ ] 8.2 修改 `scripts/handoff/install.sh`：安裝 `handoff_runtime/` 與七個入口（內容來自 shim），移除舊版的 `lib/` 檔案，不再安裝 `kv.sh` 到 runtime；runtime 本身不再需要 jq，installer 自己的 jq 檢查保留。測試要求：8.1 的案例轉綠；`bash tests/test_agent_handoff.sh hookinstall`、`install` 與 `all` 全部通過。
- [ ] 8.3 刪除 `scripts/handoff/lib/handoff.sh`；`tests/handoff/lib.sh` 移除 `LIB`；確認 `harness.sh` 的每個案例都已有對應的 Python 測試後刪除 `harness` 區段（從 `SECTIONS` 與 `LAUNCH` 移除）；「harness 名稱只出現在 harness 層」的結構檢查改為掃描 `handoff_runtime/`，排除 `harness.py` 與 `pi.py`。改寫 `scripts/handoff/README.md` 的維護者擴充指南（Host 與 Harness 註冊表、新增一個 harness 或 host 的步驟），更新 `docs/architecture.md` 第 79 行的目錄說明與第 85 行的區段數。測試要求：`bash tests/test_agent_handoff.sh all` 通過；條件式因果檢查：在 `handoff_runtime/` 的非 harness 模組暫時加入一行比對 `"pi"` 的程式，確認結構檢查失敗後移除；`rg -n '\bjq\b' scripts/handoff/handoff_runtime scripts/handoff/handoff-shim` 沒有結果；`rg -n 'lib/handoff\.sh|ho_[a-z_]+' scripts/handoff tests/handoff docs AGENTS.md` 只剩描述歷史或升級的說明，逐一列出。

## 9. 整體驗證

- [ ] 9.1 在三個環境執行完整測試：macOS 的 `bash tests/test_agent_handoff.sh all`；`bash tests/run_handoff_linux.sh`；macOS 上建立一個暫存目錄，把指向 `/usr/bin/python3`（3.9.6）的 `python3` symlink 放在 `PATH` 最前面再跑一次。再執行 `for t in tests/test_*.sh; do bash "$t" || echo "FAIL $t"; done` 與 `openspec validate port-handoff-runtime-to-python --strict`。測試要求：三個環境都是 0 失敗，案例總數不少於移植前的 611 加上本 Change 新增的案例；其餘測試腳本沒有 FAIL；validate 的 exit code 為 0。
- [ ] 9.2 真實 host 的驗收（假 CLI 無法涵蓋，改以人工步驟驗證）。實作前先在本 Change 的 Work Item 或 PR 記錄以下步驟與預期結果，完成後補上實際結果：在 macOS 以 `bash scripts/handoff/install.sh` 安裝到真實 HOME；在一個測試用 repo 執行 `handoff-doctor`，預期 base 有 Python 版本行且沒有 `fail`；以實際使用的 host（herdr 或 xirp）執行 `handoff-start` 開一個測試 Change，讓實作者寫一張 implement 交件單，預期 hook 開啟審查者且 `routing.log` 記錄一次交接；執行 `handoff-cleanup --abandon`，預期 session、worktree 依現行規則關閉與移除。測試要求：實際結果逐步記錄；任一步與預期不符時回到對應的 task 修正。

## Workflow follow-up

- 實作前需要人類審查並核准本 Change 的 design。
- 實作與審查通過後，以 `openspec-commit` 封存並同步規格，再依文件變更另行提交。
- 合併後，使用者在沒有進行中迴圈時重跑 `bash scripts/handoff/install.sh` 完成升級。

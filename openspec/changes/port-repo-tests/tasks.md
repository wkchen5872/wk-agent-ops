# Tasks

每個 task 依 `docs/agent-protocol.md` §4 與 design D8 執行：

- 搬過來的案例在現有程式上應直接通過；直接失敗就停下檢查，不可放寬斷言。
- 每個新的測試檔做一次因果檢查，記在 `coverage.md`。
- 只轉換既有案例，不新增測試。

測試指令縮寫：

- `T-ALL`：`python3 -I -B tests/repo/test_all.py`
- `T-ONE <name>`：`python3 -I -B tests/repo/test_all.py <name>`
- `T-DISC`：`python3 -I -B -m unittest discover -s tests/repo -v`
- `T-OLD <name>`：`bash tests/test_<name>.sh`（task 6.1 刪除前）

「同 2.1」的測試要求：該檔的每個基準案例依 design D2 有一個方法、docstring 為原描述；只在失敗時印出的檢查依 D2 歸屬；
`T-ONE <name>` 通過；做一次因果檢查；`coverage.md` 填好對應列，BRE 與非字面比較的改寫寫在備註。

## 1. 刪除措辭斷言與建立基準

- [x] 1.1 依 design D5 刪除 `tests/test_repo_handoff.sh` 的「installed skill, agent and protocol agree on progress comments」「... on fix reports」兩個案例，以及 `tests/test_template_copies.sh` l.35 的標記文字檢查（保留同案例的位元比對）。測試要求：`T-OLD repo_handoff` 印出 298 個 `ok`、`T-OLD template_copies` 印出 11 個 `ok`，皆 0 個 `FAIL`。
- [x] 1.2 依 design D8 逐檔執行 `T-OLD <name>`（6 個檔），完整輸出存成 `openspec/changes/port-repo-tests/baseline.txt`；建立 `coverage.md` 骨架：依檔案與輸出順序每列一個描述（`trailer` 列 18 個斷言名稱），方法 ID 欄先留空，另列 D5 刪除的項目與理由。測試要求：基準共 298 + 236 + 29 + 11 + 11 個 `ok` 與 `trailer` 的 1 個 `✓`；`openspec validate port-repo-tests --strict` 通過。
- [x] 1.3 依 design D3、D6 新增 `tests/repo/repocases.py` 與 `tests/repo/test_all.py`。測試要求：`python3 -I -B -c 'import sys; sys.path.insert(0, "tests/repo"); import repocases'` 成功；`T-ONE nosuch` exit 2 並列出可用名稱。

## 2. 小檔：trailer、template_copies、queue_next（40 個方法）

- [x] 2.1 `trailer`（18 個方法，依 D2 一個具名斷言一個）。測試要求：每個斷言名稱有一個方法、docstring 相符；`T-ONE trailer` 通過；做一次因果檢查；`coverage.md` 填好對應列。
- [x] 2.2 `template_copies`（11）。測試要求：同 2.1（docstring 為原 `ok` 描述）；awk 範圍擷取的語意（含標記行、去掉開頭空行、`$(...)` 去結尾換行）照原樣。
- [x] 2.3 `queue_next`（11），fixture 沿用 `tests/fixtures/queue-next/`。測試要求：同 2.1。

## 3. repo_pr_publication（29）

- [x] 3.1 依 design D4 改寫，`publish()`／`check_dest()` 改寫為 Python，l.22–109 的連續情境放同一類別。測試要求：同 2.1；`create.md` 的 `git commit` 指令仍從文件擷取並實際執行。

## 4. repo_resolver（236）

- [ ] 4.1 前半（原輸出第 1–118 個），含假 PATH、`res`／`expect`／`hc`、SSH 設定檔案例。測試要求：同 2.1；每次執行後的「狀態未變、沒有啟動假程式」檢查依 D2 歸屬。
- [ ] 4.2 後半（第 119–236 個），含 BASH_ENV／shopt／GLOBIGNORE、`probe_glob`、權限與換行檔名、安裝案例。測試要求：同 2.1；perl `alarm` 逾時與 root 下的 skip 條件照原樣。

## 5. repo_handoff（298）

- [ ] 5.1 前段（原輸出第 1–150 個）：4.1 安裝與冪等、identity 退役（r01–r04）、NRS-1 名稱與連結。測試要求：同 2.1；需要 repo 歷史的案例照原方式讀取。
- [ ] 5.2 後段（第 151–298 個）：舊指引退役與 AGENTS.md 指標、first/second pass 迴圈、T21、NRS-4、RT31、`resolve-repo` 安裝、連結與錨點。測試要求：同 2.1；依檔案系統與 locale 的 skip 條件照原樣。

## 6. 移除 Bash 測試與更新周邊

- [ ] 6.1 依 design D7 刪除 6 支 `tests/test_*.sh`，更新 `tests/run_all.sh` 的 `SLOW`。測試要求：`bash tests/run_all.sh` exit 0，摘要含 `ok ... repo/test_all.py`，不再列出被刪的檔。
- [ ] 6.2 更新文件：`AGENTS.md`、`docs/architecture.md`、`docs/conventions.md`、`docs/test-suite-performance.md`（只改現行指令）。測試要求：`git grep -n "test_repo_handoff\|test_repo_resolver\|test_repo_pr_publication\|test_queue_next\|test_trailer\|test_template_copies" -- ':!openspec/changes' ':!docs/test-suite-performance.md'` 無結果；`docs/test-suite-performance.md` 只剩歷史量測中的舊檔名；文件中的新指令照寫可執行。

## 7. 整體驗證

- [ ] 7.1 依 design D8 執行完整性檢查：`baseline.txt`、`coverage.md`、`T-DISC` 輸出逐筆對應。測試要求：每個基準案例（含 `trailer` 的 18 個斷言）對應到恰好一個方法、docstring 相符、結果 ok；`T-DISC` exit 0。
- [ ] 7.2 執行完整必要檢查。測試要求：`T-ALL` 與 `bash tests/run_all.sh` exit 0；`openspec validate port-repo-tests --strict` 通過。

## Workflow follow-up

- 依專案流程審查後，以 `openspec-commit` 封存並提交。
- 本 change 封存後，再實作 `port-openspec-commit-tests`。

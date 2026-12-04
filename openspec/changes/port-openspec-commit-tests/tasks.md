# Tasks

每個 task 依 `docs/agent-protocol.md` §4 與 design D6 執行：搬過來的案例在現有程式上應直接通過，失敗就停下檢查，
不可放寬斷言；每個新測試檔做一次因果檢查並記在 `coverage.md`；只轉換既有案例，不新增測試。

測試指令縮寫：

- `T-ALL`：`python3 -I -B tests/openspec-commit/test_all.py`
- `T-ONE <name>`：`python3 -I -B tests/openspec-commit/test_all.py <name>`
- `T-DISC`：`python3 -I -B -m unittest discover -s tests/openspec-commit -v`
- `T-OLD <name>`：`bash tests/test_<name>.sh`（task 4.1 刪除前）

「同 2.1」的測試要求：該檔每個基準案例依 design D2 有一個方法、docstring 為原描述；只在失敗時印出的檢查依 D2 歸屬；
`T-ONE <name>` 通過；做一次因果檢查；`coverage.md` 填好對應列。

## 1. 基準與共用工具

- [x] 1.1 逐檔執行 `T-OLD <name>`（4 個檔），輸出存成 `openspec/changes/port-openspec-commit-tests/baseline.txt`；建立 `coverage.md` 骨架。測試要求：3 個 `ok`、11 個 `PASS`、40 個 `PASS`、45 個 `✓`，0 個失敗；`openspec validate port-openspec-commit-tests --strict` 通過。
- [x] 1.2 依 design D3、D5 新增 `tests/openspec-commit/commitcases.py` 與 `test_all.py`。測試要求：`python3 -I -B -c 'import sys; sys.path.insert(0, "tests/openspec-commit"); import commitcases'` 成功；`T-ONE nosuch` exit 2 並列出可用名稱。

## 2. 安裝與封存（14）

- [x] 2.1 `openspec_commit`（3）。測試要求：每個基準案例有一個方法、docstring 為原描述；`T-ONE openspec_commit` 通過；做一次因果檢查；`coverage.md` 填好對應列。
- [x] 2.2 `archive_change`（11），對照組仍以真的 `openspec archive` 建立。測試要求：同 2.1。

## 3. 選擇與範圍解析（85）

- [x] 3.1 `select_change`（40），含 `assert_snapshot`、submodule、partial clone 與 git-lfs skip。測試要求：同 2.1；13 個 snapshot 與 5 個 fetch 檢查依 D2 歸屬並列在 `coverage.md`。
- [x] 3.2 `doc_range_resolver`（45），三段情境各一個類別，位元組比對依 D3。測試要求：同 2.1；l.286 的 5 個 `cmp` 與 l.309 的檢查各在其方法內。

## 4. 移除 Bash 測試與更新文件

- [x] 4.1 刪除 4 支 `tests/test_*.sh`；更新 `AGENTS.md`「相關文件」加入 `tests/openspec-commit/` 一行，`docs/test-suite-performance.md` 只改現行指令。測試要求：`git grep -n "test_openspec_commit\|test_archive_change\|test_select_change\|test_doc_range_resolver" -- ':!openspec/changes' ':!docs/test-suite-performance.md'` 無結果；`bash tests/run_all.sh` exit 0，摘要含 `ok ... openspec-commit/test_all.py`。

## 5. 整體驗證

- [ ] 5.1 完整性檢查：`baseline.txt`、`coverage.md`、`T-DISC` 輸出逐筆對應。測試要求：99 個基準案例各對應到恰好一個方法、docstring 相符、結果 ok（git-lfs 的 skip 與基準一致）；`T-DISC` exit 0。
- [ ] 5.2 完整必要檢查。測試要求：`T-ALL` 與 `bash tests/run_all.sh` exit 0；`openspec validate port-openspec-commit-tests --strict` 通過。

## Workflow follow-up

- 前置：`port-repo-tests` 已封存。
- 依專案流程審查後，以 `openspec-commit` 封存並提交。之後實作 `port-installer-tests`。

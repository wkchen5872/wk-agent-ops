# Tasks

每個 task 依 `docs/agent-protocol.md` §4 與 design D5 執行：搬過來的案例在現有程式上應直接通過，失敗就停下檢查，
不可放寬斷言；每個新測試檔做一次因果檢查並記在 `coverage.md`；只轉換既有案例，不新增測試。

測試指令縮寫：

- `T-ONE <section>`：`python3 -I -B tests/workflow/test_all.py <section>`
- `T-DISC`：`python3 -I -B -m unittest discover -s tests/workflow -v`
- `T-OLD [section]`：`bash tests/test_workflow.sh [section]`（task 3.1 刪除前）

「同 2.1」的測試要求：該區段每個基準案例依 design D2 有一個方法、docstring 為原描述；`T-ONE <section>` 通過；做一次因果檢查；
`coverage.md` 填好對應列。

## 1. 基準與共用工具

- [x] 1.1 執行 `T-OLD all`，輸出存成 `openspec/changes/port-workflow-tests/baseline.txt`；建立 `coverage.md` 骨架，標出退役清理相關的案例（l.322、343、348、357、380、390，以及部分涉及的 l.409、432）。測試要求：29 個 `ok`、0 個 `FAIL`；`openspec validate port-workflow-tests --strict` 通過。
- [x] 1.2 依 design D3、D1 新增 `tests/workflow/workflowcases.py` 與 `test_all.py`。測試要求：`python3 -I -B -c 'import sys; sys.path.insert(0, "tests/workflow"); import workflowcases'` 成功；`T-ONE nosuch` exit 2 並列出可用名稱。

## 2. 四個區段

- [x] 2.1 `test_branch.py`（opsx-branch 與 4 個 hook 輸入格式），依 design D4 不讀全域與系統 git 設定。測試要求：該區段每個基準案例有一個方法、docstring 為原描述；`T-ONE branch` 通過；做一次因果檢查；`coverage.md` 填好對應列。
- [x] 2.2 `test_installer.py`（含 `|| true` 的寬鬆判斷與 l.233 的三種空值）。測試要求：同 2.1。
- [x] 2.3 `test_retire.py`（fixture 沿用 `tests/fixtures/workflow-legacy/`）。測試要求：同 2.1。
- [x] 2.4 `test_completion.py`（`zsh -fc`）。測試要求：同 2.1。

## 3. 移除 Bash 測試與更新文件

- [x] 3.1 刪除 `tests/test_workflow.sh`；`AGENTS.md`「相關文件」新增 `tests/workflow/` 一行；`docs/test-suite-performance.md` 只改現行指令。測試要求：`git grep -n "test_workflow.sh" -- ':!openspec/changes' ':!docs/test-suite-performance.md'` 無結果；`bash tests/run_all.sh` exit 0，摘要含 `ok ... workflow/test_all.py`。

## 4. 整體驗證

- [x] 4.1 完整性檢查：`baseline.txt`、`coverage.md`、`T-DISC` 輸出逐筆對應。測試要求：29 個基準案例各對應到恰好一個方法、docstring 相符、結果 ok；`T-DISC` exit 0。
- [x] 4.2 完整必要檢查。測試要求：`python3 -I -B tests/workflow/test_all.py` 與 `bash tests/run_all.sh` exit 0；`openspec validate port-workflow-tests --strict` 通過。

## Workflow follow-up

- 前置：`port-installer-tests` 已封存。
- 依專案流程審查後，以 `openspec-commit` 封存並提交。
- 約 2027-03-04 移除 wt-*/pm-start 退役清理時，依 `coverage.md` 的標註刪除 `test_retire.py` 中對應的案例（保留 opsx-branch 部署的驗證）。

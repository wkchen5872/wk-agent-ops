# Tasks

每個 task 依 `docs/agent-protocol.md` §4 與 design D7 執行：搬過來的案例在現有程式上應直接通過，失敗就停下檢查，
不可放寬斷言；每個新測試檔做一次因果檢查並記在 `coverage.md`；只轉換既有案例，不新增測試。

測試指令縮寫：

- `T-ALL`：`python3 -I -B tests/installer/test_all.py`
- `T-ONE <name>`：`python3 -I -B tests/installer/test_all.py <name>`
- `T-DISC`：`python3 -I -B -m unittest discover -s tests/installer -v`
- `T-OLD <name>`：`bash tests/test_<name>.sh`（task 6.1 刪除前）

「同 2.1」的測試要求：該檔每個基準案例依 design D2 有一個方法、docstring 為原描述（動態值以 `{…}` 標出）；只在失敗時印出的
檢查依 D2 歸屬；`T-ONE <name>` 通過；做一次因果檢查；`coverage.md` 填好對應列，非字面比較的改寫寫在備註。

## 1. 基準與共用工具

- [x] 1.1 逐檔執行 `T-OLD <name>`（7 個檔），輸出存成 `openspec/changes/port-installer-tests/baseline.txt`；建立 `coverage.md` 骨架。測試要求：共 325 個 `ok`、0 個 `FAIL`；`openspec validate port-installer-tests --strict` 通過。
- [x] 1.2 依 design D3、D5 新增 `tests/installer/installcases.py` 與 `test_all.py`。測試要求：`python3 -I -B -c 'import sys; sys.path.insert(0, "tests/installer"); import installcases'` 成功且未留下暫存目錄；`T-ONE nosuch` exit 2 並列出可用名稱。

## 2. 小檔（32）

- [ ] 2.1 `installed_sync`（5）、`tdd_enforcement`（6）。測試要求：每個基準案例有一個方法、docstring 為原描述；`T-ONE <name>` 通過；做一次因果檢查；`coverage.md` 填好對應列。
- [ ] 2.2 `change_impl_review`（21），卡住偵測與權限還原依 D4。測試要求：同 2.1；目錄名相撞的兩個案例照原樣。

## 3. mutation_skills（59）

- [ ] 3.1 假 `npx`、受限 PATH 與 `assert_profile` 表格。測試要求：同 2.1；缺 `npx` 的案例在受限 PATH 下仍找得到 bash 與 rsync。

## 4. agents_dir（73）

- [ ] 4.1 含假 `readlink`／`rm`、換行結尾的 symlink、worktree 區塊；worktree 區塊依 design D4 不讀全域與系統 git 設定。測試要求：同 2.1；l.229 的只在失敗時印出的檢查依 D2 歸屬；在開發者全域 `init.templatedir` 含擋 commit 的 hook 的本機上，worktree 區塊的 baseline commit 仍成功（`setUpClass` 以 `git rev-parse HEAD` 確認）。

## 5. work_items（55）

- [ ] 5.1 含 `wi_view` 的忽略區塊處理、`GIT_CONFIG_GLOBAL` 隔離與 harness hygiene（D2）。測試要求：同 2.1。

## 6. retired_cleanup（106）與移除

- [ ] 6.1 `retired_cleanup`（106），`removed` 以表格建立方法，缺 repo 歷史時 skip。測試要求：同 2.1。
- [ ] 6.2 依 design D6 刪除 7 支 `tests/test_*.sh`，更新 `tests/run_all.sh` 的 `SLOW` 與文件。測試要求：`git grep -n "test_agents_dir\|test_installed_sync\|test_retired_cleanup\|test_tdd_enforcement\|test_mutation_skills\|test_change_impl_review\|test_work_items" -- ':!openspec/changes' ':!docs/test-suite-performance.md'` 無結果；`bash tests/run_all.sh` exit 0，摘要含 `ok ... installer/test_all.py`；文件中的新指令照寫可執行。

## 7. 整體驗證

- [ ] 7.1 完整性檢查：`baseline.txt`、`coverage.md`、`T-DISC` 輸出逐筆對應。測試要求：325 個基準案例各對應到恰好一個方法、docstring 相符（`{…}` 為萬用字元）、結果 ok；`T-DISC` exit 0。
- [ ] 7.2 完整必要檢查，並記錄 `T-ALL` 的總耗時。測試要求：`T-ALL` 與 `bash tests/run_all.sh` exit 0；`openspec validate port-installer-tests --strict` 通過；耗時寫進 `coverage.md`，供是否另開共用平行執行器的判斷。

## Workflow follow-up

- 前置：`port-openspec-commit-tests` 已封存。
- 依專案流程審查後，以 `openspec-commit` 封存並提交。之後實作 `port-workflow-tests`（可選）。

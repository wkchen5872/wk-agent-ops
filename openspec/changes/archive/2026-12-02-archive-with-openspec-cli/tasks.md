# Tasks

每個 task 的「測試要求」依 `docs/agent-protocol.md` §4 執行。

## 1. archive-change 腳本

- [x] 1.1 新增 `tests/test_archive_change.sh` 的同步案例（ADDED、MODIFIED、REMOVED 各一，與直接執行 `openspec archive -y` 的 `openspec/` 以 `diff -r` 比對），再新增 `template/common/skills/openspec-commit/scripts/archive-change` 依 design 決策 1 實作。測試要求：先執行測試取得 Red（腳本不存在），實作後 Green。
- [x] 1.2 補上沒有 delta spec、已同步、任務未完成、驗證失敗、ADDED 衝突與參數錯誤的案例。測試要求：每案先確認在缺少對應分支時失敗，再補實作；`bash tests/test_archive_change.sh` 通過。

## 2. Step 3 改用腳本

- [x] 2.1 在 `tests/test_openspec_commit.sh` 刪除 provider 封存路由的斷言，新增：Step 3 指向 `scripts/archive-change`、`SKILL.md` 不含 `openspec-archive-change`、`SKILL.md` 不超過 12810 bytes。改寫 `template/common/skills/openspec-commit/SKILL.md` 的 Step 3 並移除「Provider action routing」，`version` 遞增，`compatibility` 加上 `jq`；`references/examples.md` 的封存列改為腳本的同步結果。測試要求：先執行測試取得 Red，改寫後 `bash tests/test_openspec_commit.sh` 通過。
- [x] 2.2 執行 `bash scripts/skills/install.sh`，在暫存 repo 以已安裝的 `openspec-commit` 實際收尾一個帶 ADDED、MODIFIED、REMOVED 的 change。測試要求：自動化不可行（需要 agent 執行整個收尾）；在 Work Item 記錄步驟、輸出與主規格比對結果。

## 3. 文件

- [x] 3.1 更新 `docs/skills/openspec-commit.md` 與 `docs/workflow/diagrams/local-development-finish.svg` 的 Step 3 說明。測試要求：非行為變更；`bash tests/test_documentation_authoring.sh` 通過。

## 4. 整體檢查

- [x] 4.1 `openspec validate archive-with-openspec-cli --strict` 通過；執行專案的完整檢查（pre-commit gate）通過。結果：本 repo 沒有 pre-commit hook 或 CI，改跑全部 `tests/test_*.sh`；23 支中 21 支通過，`test_mutation_skills.sh` 與 `test_repo_handoff.sh` 在本 change 之前的 HEAD（`0bb58a3`）上以相同項目失敗（文件重整後的斷鏈與 README 斷言），不在本 change 範圍。

# Tasks

## 1. 退役 skill 目錄與 agent 存在就刪

- [ ] 1.1 在 `tests/test_repo_handoff.sh` 新增退役清理段落：一個目標放入 `github-issue`、`github-pr`、`change-review`（兩處 skill 目錄）與四個 `github-*-agent` 的已修改副本（改 `SKILL.md`、加未出貨檔案、改執行位），安裝一次後斷言全部不存在，輸出逐項含路徑與替代項目；再加一個未修改副本的目標。
  - 測試要求：先對現行 installer 執行，記錄 Red（已修改副本被保留，斷言失敗）的指令、失敗案例名稱與輸出摘要。
- [ ] 1.2 依 design D1、D2 改 `scripts/skills/install.sh`：skill 目錄與 agent 改走 `legacy_cleanup_allowed`，刪除時輸出 `ℹ️  removed retired <path> (<替代說明>)`。
  - 測試要求：1.1 轉為 Green；`bash tests/test_repo_handoff.sh` 其餘案例中與本節無關者維持通過。
- [ ] 1.3 補 symlink 與重跑案例：`.agents/skills/github-pr` 為指向 `.claude/skills/github-pr` 的連結時兩者保留並回報；第二次安裝不刪除也不輸出刪除訊息。刪除 NRS-2.2 與 NRS-2.1 中只驗證 skill／agent 內容比對的案例，以及 `tests/test_change_impl_review.sh` 的 5.2 段落。
  - 測試要求：`bash tests/test_repo_handoff.sh` 與 `bash tests/test_change_impl_review.sh` 全部通過。

## 2. 兩代 handoff 指南存在就刪

- [ ] 2.1 在 1.1 的段落加入 rule（`.claude/rules/`、`.agents/rules/` 的 `github-handoff.md`、`repo-handoff.md`）與六個 docs 指南／圖的已修改副本，斷言安裝後全部不存在並逐項回報；加入一個 Antigravity rule 為 symlink 的案例。
  - 測試要求：先對 1.2 之後的 installer 執行，記錄 Red。
- [ ] 2.2 rule 與 docs 指南改走 `legacy_cleanup_allowed`，維持在規則鏡像之後處理；保留根指示引用退役指南的回報。
  - 測試要求：2.1 轉為 Green；根指示引用退役指南的既有案例仍通過。
- [ ] 2.3 刪除 retire-repo-handoff-guidance 各節中只驗證內容比對的案例（historical copies、local copies、executable permissions and hash failures、Git object format）。
  - 測試要求：`bash tests/test_repo_handoff.sh` 全部通過。

## 3. check-identity 腳本存在就刪

- [ ] 3.1 在退役段落加入已修改的 `scripts/github/check-identity.sh`，斷言安裝後腳本不存在、已空的 `scripts/github` 與 `scripts` 一併移除；另一案例 `scripts/` 內有其他檔案時 `scripts` 保留。
  - 測試要求：先對現行 installer 執行，記錄 Red（已修改腳本被保留）。
- [ ] 3.2 依 design D3 改 installer：移除 `LEGACY_ID_BLOBS` 比對，腳本走 `legacy_cleanup_allowed` 後刪除並回報，空目錄清理沿用現行邏輯。
  - 測試要求：3.1 轉為 Green；test_repo_handoff.sh 中 3.1、F-01 等 identity 連結案例維持通過，其中只驗證內容比對的案例刪除。

## 4. acceptance-cases 與 commit-scoped 存在就刪

- [ ] 4.1 在 `tests/test_acceptance_bank.sh` 的退役段落改為：`openspec-commit`、`git-commit-writer` 兩處 skill 目錄的已修改 `references/acceptance-cases.md` 與已修改的 `git-commit-writer/scripts/commit-scoped`，安裝後全部不存在並逐項回報；`references` 內有其他檔案時目錄保留。
  - 測試要求：先對現行 installer 執行，記錄 Red。
- [ ] 4.2 改 installer：移除 `RETIRED_CASE_BLOBS` 與 commit-scoped 簽章比對，改走 `legacy_cleanup_allowed`，刪除後對空 `references` 執行 `rmdir`。
  - 測試要求：4.1 轉為 Green；刪除只驗證 blob 比對的舊案例；`bash tests/test_acceptance_bank.sh` 全部通過。

## 5. 移除出貨紀錄並更新文件

- [ ] 5.1 依 design D4 刪除 `scripts/skills/retired-rename-manifest.txt`、`scripts/skills/gen-retired-rename-manifest.sh` 與 installer 中不再使用的 `rr_*` 函式，刪除比對 manifest 與 git 歷史的測試。
  - 測試要求：`grep -rn "retired-rename-manifest\|rr_sig\|rr_skill_matches" scripts tests` 無結果；`bash tests/run_all.sh` 全部通過。
- [ ] 5.2 更新 `AGENTS.md`（installer 清理說明）與 `docs/skills/template-profiles.md`「升級時檢查退役檔案」段落，改述為存在就刪、symlink 保留並回報。
  - 測試要求：非行為變更，人工核對兩份文件與 spec 一致，連結有效。
- [ ] 5.3 量測並記錄：`bash tests/run_all.sh` 的總時間與各檔耗時，以及 `test_repo_handoff.sh` 的 installer 執行次數，寫入 `work-items/WI-20261203-test-suite-speed/context.md` 的執行紀錄。
  - 測試要求：紀錄含程式版本、`TEST_JOBS`、`HANDOFF_TEST_JOBS` 與結果。

## Workflow follow-up

- 實作完成後執行 OpenSpec verify，經使用者審查後封存並 commit。

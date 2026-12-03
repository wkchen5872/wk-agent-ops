# Tasks

## 1. 退役 skill 目錄與 agent 存在就刪

- [x] 1.1 新增 `tests/test_retired_cleanup.sh`（退役清理的集中測試，可單獨執行）：一個目標放入 `github-issue`、`github-pr`、`change-review`（兩處 skill 目錄）與四個 `github-*-agent` 的已修改副本（改 `SKILL.md`、加未出貨檔案、改執行位），安裝一次後斷言全部不存在，輸出逐項含路徑與替代項目；再加一個未修改副本的目標。
  - 測試要求：先對現行 installer 執行，記錄 Red（已修改副本被保留，斷言失敗）的指令、失敗案例名稱與輸出摘要。
  - Red（2026-12-03，`3c7a964` 的 installer）：`bash tests/test_retired_cleanup.sh` exit 1。`FAIL modified: .claude/skills/github-pr is removed` 等 20 項（已修改副本被保留，輸出 `left … in place: it differs from every shipped version`）；`FAIL the link's target is reported with its replacement`、`FAIL beside a kept link: .claude/skills/github-issue is removed`。未修改副本 12 項通過（現行行為本就刪除）。
- [x] 1.2 依 design D1、D2 改 `scripts/skills/install.sh`：skill 目錄與 agent 改走 `legacy_cleanup_allowed`，刪除時輸出 `ℹ️  removed retired <path> (<替代說明>)`。
  - 測試要求：1.1 轉為 Green。
  - Green：`bash tests/test_retired_cleanup.sh` PASS。
- [x] 1.3 補 symlink 與重跑案例：`.agents/skills/github-pr` 為指向 `.claude/skills/github-pr` 的連結時兩者保留並回報；第二次安裝不刪除也不輸出刪除訊息。刪除 NRS-2.2 與 NRS-2.1 中只驗證 skill／agent 內容比對的案例，以及 `tests/test_change_impl_review.sh` 的 5.2 段落。
  - 測試要求：`bash tests/test_repo_handoff.sh` 與 `bash tests/test_change_impl_review.sh` 全部通過。
  - 結果：兩者 PASS。NRS-2.2 的「skills 根目錄是 symlink」案例移到 `tests/test_retired_cleanup.sh`；`test_change_impl_review.sh` 5.2 只留 `roles.yaml` 警告案例；NRS-1.4 舊名稱掃描的 allowlist 加入新測試檔。

## 2. 兩代 handoff 指南存在就刪

- [x] 2.1 在 `tests/test_retired_cleanup.sh` 加入 rule（`.claude/rules/`、`.agents/rules/` 的 `github-handoff.md`、`repo-handoff.md`）與六個 docs 指南／圖的已修改副本，斷言安裝後全部不存在並逐項回報；加入一個 Antigravity rule 為 symlink 的案例。
  - 測試要求：先對 1.2 之後的 installer 執行，記錄 Red。
  - Red：`bash tests/test_retired_cleanup.sh` exit 1；`FAIL modified guidance: .claude/rules/github-handoff.md is removed` 等 20 項（改過的指南被保留），`FAIL beside a linked rule: .claude/rules/repo-handoff.md is removed`。
- [x] 2.2 rule 與 docs 指南改走 `legacy_cleanup_allowed`，維持在規則鏡像之後處理；保留根指示引用退役指南的回報。
  - 測試要求：2.1 轉為 Green；根指示引用退役指南的既有案例仍通過。
  - Green：`tests/test_retired_cleanup.sh` PASS；manifest 的 `if` 區塊整段由 `retire_paths` 取代。
- [x] 2.3 刪除 retire-repo-handoff-guidance 各節中只驗證內容比對的案例（historical copies、local copies、executable permissions and hash failures、Git object format）。
  - 測試要求：`bash tests/test_repo_handoff.sh` 全部通過。
  - 結果：PASS。刪除 hash failures、Git object format 兩節與 T21K；local copies 改為斷言自訂副本被刪、symlink 保留；historical copies（未修改副本被刪、旁邊的檔案保留）與根指示回報案例原樣保留。連結指向的原檔現在回報為 `it is needed by symlink <link>`，相關斷言接受兩種寫法。

## 3. check-identity 腳本存在就刪

- [x] 3.1 在 `tests/test_retired_cleanup.sh` 加入已修改的 `scripts/github/check-identity.sh`，斷言安裝後腳本不存在、已空的 `scripts/github` 與 `scripts` 一併移除；另一案例 `scripts/` 內有其他檔案時 `scripts` 保留。
  - 測試要求：先對現行 installer 執行，記錄 Red（已修改腳本被保留）。
  - Red：`bash tests/test_retired_cleanup.sh` exit 1；`FAIL modified identity script: scripts/github/check-identity.sh is removed`、`FAIL the emptied scripts/github and scripts are removed`、`FAIL the identity script is removed` 等 5 項。
- [x] 3.2 依 design D3 改 installer：移除 `LEGACY_ID_BLOBS` 比對，腳本走 `legacy_cleanup_allowed` 後刪除並回報，空目錄清理沿用現行邏輯。
  - 測試要求：3.1 轉為 Green；test_repo_handoff.sh 中 3.1、F-01 等 identity 連結案例維持通過，其中只驗證內容比對的案例刪除。
  - 結果：兩者 PASS。`retire_paths`、`rr_status`、`rr_new_name` 移到 legacy helper 旁，讓較早的清理步驟也能呼叫；刪除 test_repo_handoff.sh 中「已修改腳本被保留」的案例。

## 4. acceptance-cases 與 commit-scoped 存在就刪

- [x] 4.1 在 `tests/test_retired_cleanup.sh` 加入：`openspec-commit`、`git-commit-writer` 兩處 skill 目錄的已修改 `references/acceptance-cases.md` 與已修改的 `git-commit-writer/scripts/commit-scoped`，安裝後全部不存在並逐項回報；`references` 內有其他檔案時目錄保留。
  - 測試要求：先對現行 installer 執行，記錄 Red。
  - Red：`bash tests/test_retired_cleanup.sh` exit 1；`FAIL modified acceptance reference: .claude/skills/openspec-commit/references/acceptance-cases.md is removed`、`FAIL modified commit-scoped: .claude/skills/git-commit-writer/scripts/commit-scoped is removed`、`FAIL an emptied references directory is removed` 等 13 項。空目錄斷言改用 `git-commit-writer`，因為現役 `openspec-commit` 本身出貨 `references/`。
- [x] 4.2 改 installer：移除 `RETIRED_CASE_BLOBS` 與 commit-scoped 簽章比對，改走 `legacy_cleanup_allowed`，刪除後對空 `references` 執行 `rmdir`。
  - 測試要求：4.1 轉為 Green；刪除 `tests/test_acceptance_bank.sh` 中只驗證 blob 比對的舊案例；`bash tests/test_acceptance_bank.sh` 全部通過。
  - 結果：兩者 PASS。`test_acceptance_bank.sh` 刪除從 Git 歷史取版本與比對 blob 清單的檢查，fixture 改用任意內容；「已修改副本被保留」改為「被刪除」；symlink、旁邊檔案、第三方 skill 案例保留。

## 5. 移除出貨紀錄並更新文件

- [x] 5.1 依 design D4 刪除 `scripts/skills/retired-rename-manifest.txt`、`scripts/skills/gen-retired-rename-manifest.sh` 與 installer 中不再使用的 `rr_*` 函式，刪除比對 manifest 與 git 歷史的測試。
  - 測試要求：`grep -rn "retired-rename-manifest\|rr_sig\|rr_skill_matches" scripts tests` 無結果；`bash tests/run_all.sh` 全部通過。
  - 結果：grep 無結果（exit 1）；`bash tests/run_all.sh` 25 檔全過（251s）。`rr_link`、`rr_status`、`rr_new_name` 仍在使用，保留。
- [x] 5.2 更新 `AGENTS.md`（installer 清理說明）與 `docs/skills/template-profiles.md`「升級時檢查退役檔案」段落，改述為存在就刪、symlink 保留並回報。
  - 測試要求：非行為變更，人工核對兩份文件與 spec 一致，連結有效。
  - 結果：兩份文件改述完成；`AGENTS.md` 相關文件清單加入 `tests/test_retired_cleanup.sh`。NRS-1.4 舊名稱掃描（含 `AGENTS.md`、`docs/`）在 run_all 中通過。
- [x] 5.3 量測並記錄：`bash tests/run_all.sh` 的總時間與各檔耗時，以及 `test_repo_handoff.sh` 的 installer 執行次數，寫入 `work-items/WI-20261203-test-suite-speed/context.md` 的執行紀錄。
  - 測試要求：紀錄含程式版本、`TEST_JOBS`、`HANDOFF_TEST_JOBS` 與結果。
  - 結果：記錄為 R8、R9。單獨執行時 test_repo_handoff.sh 105s → 83s，installer 執行 133 → 81 次。

## 6. Verify 回饋

- [x] 6.1 依 `/openspec-verify-change` 的回饋修正：(a) 「The earlier skill can still be triggered」只附在退役 skill 目錄的保留訊息，不再附在 acceptance-cases 與 commit-scoped；(b) `tests/test_retired_cleanup.sh` 新增 SRC-0「全新安裝沒有退役項目、不輸出刪除訊息」；(c) `docs/architecture.md` Verification Tools 表加入新測試檔。
  - 測試要求：(a) 先把 `install.sh` 的 `case` 換回 `*/skills/*` 執行，`FAIL a kept acceptance reference is not described as a skill`（Red）；還原後 `bash tests/test_retired_cleanup.sh` PASS。(b) 為補覆蓋，新舊 installer 都通過。`bash tests/test_acceptance_bank.sh` PASS。

## Workflow follow-up

- 實作完成後執行 OpenSpec verify，經使用者審查後封存並 commit。

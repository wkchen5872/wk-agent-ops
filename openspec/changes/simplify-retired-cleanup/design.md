# Design

## Context

動機見 proposal.md「Why」；需求見 `specs/install-profile-cli/spec.md`。

`scripts/skills/install.sh` 目前有兩種退役清理：

| 方式 | 對象 | 程式 |
|---|---|---|
| 只檢查 symlink，存在就刪 | 舊 agent 名稱、`openspec-commits.md`、entropy-check、舊 mutation skill | `LEGACY_*_PATHS` → `refresh_legacy_link_paths` → `legacy_cleanup_allowed` → `remove_legacy_paths` |
| 內容完全相同才刪 | 本 change 的四處 | `RETIRED_RENAME_MANIFEST` 與 `rr_sig`／`rr_skill_matches`、`LEGACY_ID_BLOBS`、`RETIRED_CASE_BLOBS`、commit-scoped 的簽章 `case` |

第一種已經涵蓋 symlink 與「被保留連結依賴」的保護（spec「舊版清理遇到符號連結時保留並回報」），但刪除時不輸出訊息。第二種各自重寫了一套逐層 symlink 檢查（`rr_link`、acceptance-cases 的 `case_walk` 迴圈）。

測試面：`tests/test_repo_handoff.sh` 的 NRS-2.1、NRS-2.2 與 retire-repo-handoff-guidance 各節、`tests/test_acceptance_bank.sh` 的退役段落、`tests/test_change_impl_review.sh` 的 5.2，每個「不相同就保留」的情況都準備一個目標再完整跑一次 installer。

## Goals / Non-Goals

**Goals:**
- 所有退役清理只剩一條路徑：`legacy_cleanup_allowed` 判斷能不能刪，能刪就刪。
- 刪除逐項回報替代項目，訊息格式沿用 `ℹ️  removed retired <path> (<替代說明>)`。
- 測試以少數幾次安裝涵蓋全部退役路徑。

**Non-Goals:**
- 不改現役 skill 的安裝方式（`sync_dir` 的 `rsync -a`）。
- 不改 `roles.yaml`、handoff runtime 舊名稱的警告，以及根指示引用退役指南的回報。
- 不改 symlink 保護的判斷邏輯本身（`collect_legacy_link_paths`、`legacy_same_entry`）。
- 不改 Antigravity rule 鏡像的 `--omit-retired`。

## Decisions

### D1：退役路徑併入既有的 legacy 清單

新增一組退役路徑清單（skill 目錄、agent、rule、docs 指南、check-identity、acceptance-cases、commit-scoped），每一項帶一段替代說明。`refresh_legacy_link_paths` 走訪的清單納入這些路徑，讓「被保留連結依賴」的保護一體適用；刪除走 `legacy_cleanup_allowed`。

- 替代方案：保留 `rr_link` 等既有程式，只拿掉內容比對。不採用，因為會留下兩套 symlink 檢查，而且 `rr_link` 不處理「刪除會讓別的連結失去指向」。
- 清理位置維持原處：rule 與指南仍在規則鏡像之後處理，`check-identity`、acceptance-cases、commit-scoped 維持原本的順序，避免改變鏡像與清理之間的依賴。

### D2：刪除時輸出訊息

`remove_legacy_paths` 目前刪除時不輸出。新增一個帶替代說明的版本（或在新清單的迴圈內直接輸出），只有實際刪除成功的項目才回報；不存在的路徑不輸出，第二次安裝因此安靜。

既有 legacy 項目（舊 agent、entropy 等）維持不輸出，不在本 change 範圍。

### D3：空目錄清理

- `check-identity.sh` 刪除後，依序對 `scripts/github`、`scripts` 執行 `legacy_cleanup_allowed` 再 `rmdir`（沿用現行邏輯）。
- acceptance-cases 刪除後，對該 skill 的 `references` 執行 `rmdir`（不空就失敗並忽略，沿用現行邏輯）。
- 其他退役項目的上層目錄（如 `docs/repo-handoff/`）不清理，與現行行為相同。

### D4：移除出貨紀錄

刪除 `scripts/skills/retired-rename-manifest.txt`、`scripts/skills/gen-retired-rename-manifest.sh`，以及 installer 內的 `RETIRED_RENAME_MANIFEST`、`rr_sig`、`rr_skill_matches`、`rr_keep`、`LEGACY_ID_BLOBS`、`RETIRED_CASE_BLOBS` 與 commit-scoped 的簽章比對。`rr_new_name`／`rr_status` 若仍用於產生替代說明則保留，否則一併刪除。

### D5：TDD 策略與測試邊界

1. **Red**：先寫新的 focused 測試——一個目標放入每個退役路徑的「已修改」副本（改內容、加檔案、改執行位），安裝一次後斷言全部不存在、輸出逐項含該路徑。對現行 installer 執行應失敗（現行會保留已修改副本）。
2. **Green**：依 D1–D4 改 installer。
3. 同一個新測試段落再補：一個 symlink 案例（`.agents/skills/github-pr` 指向 `.claude/skills/github-pr`，兩者保留並回報）、第二次安裝不刪也不輸出、`references` 與 `scripts/github` 的空目錄行為。
4. 刪除只驗證內容比對的舊案例：test_repo_handoff.sh 的 NRS-2.1、NRS-2.2、retire-repo-handoff-guidance 各節，test_acceptance_bank.sh 的退役段落，test_change_impl_review.sh 的 5.2，以及比對 manifest 與 git 歷史的測試。保留與退役無關的斷言（例如「出貨的 skill 不含 acceptance-cases.md」）。
5. 測試只斷言檔案狀態與輸出中出現的路徑，不 grep Skill 或文件內文。
6. 邊界：測試以暫存 git repo 為目標執行真正的 `install.sh`，不 mock installer 內部函式。

## Risks / Trade-offs

- [使用者確實在退役副本放了自己的內容] → 升級時被刪除。緩解：逐項回報刪除路徑；目標專案若有納入 Git 可從歷史還原。proposal 標記 **BREAKING**。
- [新增路徑進入 `refresh_legacy_link_paths` 後，與既有 legacy 項目的連結依賴互相影響] → 由 D5 的 symlink 案例與既有的 symlink 測試共同涵蓋；既有測試必須維持通過。
- [刪掉舊測試時誤刪與退役無關的斷言] → 逐節刪除前先確認該節只測退役行為；整套測試在每個 task 邊界跑 `tests/run_all.sh`。

## Migration Plan

目標專案不需要額外步驟，下次執行 installer 即完成清理。回復方式：revert 本 change 的 commit，installer 回到「完全相同才刪」。

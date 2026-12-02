# Proposal

## Why

指令型 skill 的行為現在靠 `tests/acceptance/` 的重播案例驗證：請 agent 讀案例與模擬回覆後「描述」它會下哪些指令，再由人逐項比對。這個做法沒有真的執行任何指令，判定靠閱讀，題庫又已長到八份檔案、八百多個標題，每次調整 skill 都要對齊大量案例（Issue #25 的量測）。

接下來兩個 change（`extract-trailer-script`、`simplify-git-commit-writer`）都會改動 skill 的行為，需要先有一套成本合理、結果可信的驗證方式。

## What Changes

- **BREAKING** 行為驗證改為真實執行：在 `handoff-drill` 的 worktree 安裝開發中的 skill，用真的 agent 執行案例，再檢查實際產生的結果（commit、檔案、Issue、PR）。
- 執行案例的 agent 用自己所在的工具啟動 headless session：Claude Code 用 `claude -p`，Codex 用 `codex exec`。不要求每次跨工具都跑。
- 題庫重新開始：每個 skill 一份案例檔，依 skill 的目的先放 1 到 3 個常發生的案例；小機率情境不收。
- 案例格式由五欄（Fixture、模擬回覆、預期呼叫、禁止、判定）縮為三欄（準備、指令、檢查），不再有全題庫唯一的代號。
- **BREAKING** 一次刪除現有題庫：`tests/acceptance/` 的八份案例檔與 README 的去重對照表、移除紀錄表；`shared.md` 這種跨入口案例檔不再存在。
- 刪除其他測試中以舊案例標題作為錨點的檢查；`tests/test_acceptance_bank.sh` 改為只檢查新格式與「出貨的 skill 不含案例」。
- 新增一支建立與移除 drill worktree 的輔助腳本（TDD）。
- 放入第一個真實案例（`git-commit-writer` 未指定範圍的 commit）並實際跑通，作為這套做法可行的證據。
- 更新 `docs/conventions.md` 第 7 節與 `tests/acceptance/README.md`。

不變的部分：腳本維持 TDD 與一般測試；結構檢查維持靜態檢查；出貨的 skill 不含案例；重播結果只寫在 Work Item 或 GitHub PR。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `skill-acceptance-cases`: 案例改為真實執行並檢查實際結果；案例格式、選題原則與題庫組成改變；移除「刪除案例須記錄」與「被沿用的案例須先展開」兩條需求。

## Impact

- 刪除：`tests/acceptance/{shared,repo-issue,repo-pr,change-design-review,change-impl-review,openspec-commit,git-commit-writer,doc-updater}.md` 的現有內容。
- 修改：`tests/acceptance/README.md`、`tests/test_acceptance_bank.sh`、`docs/conventions.md`，以及引用舊題庫的 `tests/test_change_design_review.sh`、`tests/test_change_impl_review.sh`、`tests/test_openspec_commit.sh`、`tests/test_repo_handoff.sh`、`tests/test_repo_pr_publication.sh`。
- 新增：`tests/acceptance/drill-worktree`（輔助腳本）與 `tests/test_drill_worktree.sh`；新的 `tests/acceptance/git-commit-writer.md`（一案）。
- 文件：`AGENTS.md`、`README.md`、`docs/architecture.md`、`docs/diagrams/` 中提到題庫的說明；`template/common/docs/repo-handoff.md` 若提到題庫，改來源後重跑 installer。
- 外部相依：本機需有 `handoff-drill` 的 checkout（`wkchen5872/handoff-drill`）與可用的 `claude` 或 `codex` CLI；兩者都只在開發期使用，不影響安裝到其他專案的內容。
- 部分 skill 在下次被修改前沒有案例。舊案例本來就不會自動執行，實際保護沒有減少。

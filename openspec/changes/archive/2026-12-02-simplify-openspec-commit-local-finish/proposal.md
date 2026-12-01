# Proposal

## Why

`openspec-commit` 目前先封存、`git add -A`、呼叫 `doc-updater` 讀 `git diff HEAD`，最後才 commit，並在授權時接著做 push、PR 更新、最終版 Review 與 Closure。`doc-updater` 即將改為只看已提交的 commit 範圍（Change `rescope-doc-updater-by-change`），這個順序就不成立：實作沒先提交時 `doc-updater` 沒有範圍，而它寫出的文件會被緊接的 commit 直接收走。Issue #26 要求決定兩者的銜接方式。

使用者的決定是把 `openspec-commit` 縮成一條本地收尾流程：一次只收尾一個未封存的 Change，封存與文件各自一個 commit，不再處理 PR 與 Issue。

## What Changes

- `openspec-commit` 的流程改為固定六步：
  1. 指定 Change：只看未封存的 Change；只有一個就用它，有多個且沒指定就列出讓使用者選；沒有就停下。
  2. 檢查工作區：有任何未 commit 的內容就停下並列出，不封存。
  3. 封存：呼叫 `openspec-archive-change`，一律同步規格。
  4. commit 封存：呼叫 `git-commit-writer`。
  5. 更新文件：呼叫 `doc-updater`，範圍為 `--branch <目前分支>`，並傳入 `archive_path`。
  6. commit 文件：有文件變更時再呼叫 `git-commit-writer`；沒有變更就略過。
- 步驟 5 的 `doc-updater` 停下時：保留封存 commit、不做步驟 6，回報「文件未更新」與使用者可自行執行的指令。
- **BREAKING** 移除遠端交付：push、`repo-pr update`、最終版 Review、ready-to-merge Closure、`repo-pr close`，以及交付意圖（local／handoff／abandon）的判斷。需要時由使用者另外呼叫 `repo-pr`、`repo-issue`。
- **BREAKING** 移除續跑：不再偵測「已封存但未 commit」的殘留，也不再從 commit、remote head 與 PR 留言重建進度。中途停下時回報剩下的步驟，由使用者接手。
- **BREAKING** 移除「沒有 OpenSpec context 也做文件與 commit」的路徑；沒有未封存的 Change 就停下。
- **BREAKING** 交接迴圈移除 `finish.delivery` 設定與 `{delivery}` placeholder。`roles.yaml` 的 finish 範本仍寫著它時，`handoff-start`、`handoff-role` 拒絕執行，`handoff-doctor` 回報為失敗；既有 `loop.yaml` 仍記著它時，`handoff-finish`（首次與重試）、hook 的自動收尾與 `handoff-role` 的 finish 置換都在任何改動前拒絕。訊息指出要刪掉什麼。
- 交接迴圈的 finish：流程走完記 `done`；任何一步停下記 `blocked` 並寫明停在哪一步。`handoff-finish` 的重試只在 Change 尚未封存時進行，訊息改為重新執行 `openspec-commit`；Change 已封存時拒絕重試，請使用者手動補完後以 `handoff-cleanup --abandon` 結束。
- 流程的前提是 worktree 同時間只有一個寫入者；本 Skill 不為流程進行中新出現的檔案加檢查，回報列出每個 commit 的路徑。
- 不修改其他 Skill。組合後留下的缺口照實記錄：`change-impl-review` 的「最終版 Review」模式不再有呼叫者，由 Issue #27 追蹤。
- 已確認的 GitHub 引用仍原樣交給 `git-commit-writer` 寫成 `Refs:`；這不需要任何遠端呼叫，行為不變。

驗收條件（對應 Issue #26）：

- 收尾一個 Change 時，使用者從回報看得出文件是否已更新；未更新時看得到要自己執行什麼。
- `openspec-commit` 的規格、Skill、測試、驗收題庫，以及 `docs/workflow/` 的收尾說明與上述流程一致。
- 執行 `openspec-commit` 不會 push，也不會讀寫任何 PR 或 Issue。

前置條件：本 Change 的實作依賴新版 `doc-updater`（接受 `--branch`）。`rescope-doc-updater-by-change` 已合併進 `main`，實作前確認本分支包含它。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `openspec-commit`：流程順序、Change 的選定、工作區檢查、文件步驟停下時的收尾、迴圈的 finish 交件單；移除續跑、staging、遠端交付相關的需求。過長的「Execute git commit step」依使用者要求拆成七條，行為不變。
- `agent-crew-launcher`：finish 範本不再有 `delivery`；仍寫著它的範本與既有 loop 被拒絕；blocked finish 的重試只限尚未封存的 Change。過長的「Templates define how each role is opened」依使用者要求拆成三條。
- `agent-handoff-records`：`loop.yaml` 不再記錄 delivery 設定。

## Impact

- Skill：`template/common/skills/openspec-commit/`（`SKILL.md`、`references/examples.md`，新增 `scripts/select-change`）、`template/common/skills/agent-handoff/`（`SKILL.md`、`roles.example.yaml`）。
- 交接迴圈 runtime：`scripts/handoff/handoff-start`、`scripts/handoff/handoff-finish`、`scripts/handoff/handoff-role`、`scripts/handoff/handoff-route`、`scripts/handoff/lib/handoff.sh`、`scripts/handoff/install.sh`（只改註解）、`scripts/handoff/README.md`。
- 測試：新增 `tests/test_select_change.sh`；`tests/test_openspec_commit.sh`、`tests/acceptance/openspec-commit.md`、`tests/acceptance/shared.md`（C-79、C-189、C-190）、`tests/acceptance/git-commit-writer.md`（WC-12，只改案例的呼叫情境，不改 writer）、`tests/handoff/`（`lib.sh`、`finish.sh`、`install.sh`、`start.sh`、`route.sh`）、`tests/test_repo_handoff.sh` 中因此失效的字串斷言。
- 文件與圖稿：`docs/README.md`、`docs/skills/openspec-commit.md`、`docs/skills/agent-handoff.md`、`docs/workflow/commit.md`、`docs/workflow/local-development.md`、`docs/workflow/guide.md`、`docs/diagrams/`（`local-development-finish.svg` 由 `openspec-commit-flow.svg` 的內容取代，其餘提到遠端交付的圖一併更新）、managed 的 `template/common/docs/repo-handoff.md` 與其 SVG、`AGENTS.md`、`README.md`。
- 使用者本機的 `.agent-handoff/roles.yaml` 不受版控，需要使用者自己刪掉 `delivery:` 與 finish prompt 裡的「交付方式」句。
- 不改 `doc-updater`、`git-commit-writer`、`change-impl-review`、`repo-pr`、`repo-issue` 的 Skill 與行為。

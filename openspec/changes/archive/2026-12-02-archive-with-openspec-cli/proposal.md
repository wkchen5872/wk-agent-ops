# Proposal

## Why

`openspec-commit` Step 3 呼叫 OpenSpec 產生的 `openspec-archive-change`，它要求 agent 讀 delta spec、自己改寫主規格、再自己搬移 change。結果取決於那一次 agent 的做法，不可重現（#29）。

`simplify-git-commit-writer` 的收尾就停在這裡：agent 自寫 Python 合併 delta spec，正規表示式寫錯，交件單記為 `blocked`；同一個 change 以 `openspec archive simplify-git-commit-writer -y` 一次完成驗證、同步（新增 5、修改 1、移除 3）與封存。OpenSpec 的 MODIFIED 帶完整需求區塊，合併本來就是機械式的取代，CLI 已經做得到；更糟的情況是合併錯了沒被發現，錯誤的主規格隨封存 commit 一起提交。

## What Changes

- 新增 `openspec-commit/scripts/archive-change <change-id>`：確認任務全部完成，執行 `openspec archive <change-id> -y --json`，從輸出取得封存路徑與同步結果，印出 `key=value`；無法確認時以 exit 3 停下。
- Step 3 改為執行這支腳本。agent 不再改寫主規格、搬移 change 目錄或自行執行 `openspec archive`，也不使用 `--skip-specs`、`--no-validate`。
- **BREAKING** 移除「Provider action routing」一節與 `openspec-archive-change` 的 provider 路由；它只服務 Step 3。
- 任務未完成時在封存前停下。CLI 加上 `-y` 會略過這項確認，舊流程由 `openspec-archive-change` 詢問使用者；收尾不再詢問，直接停下回報。
- `SKILL.md` 不比現在長（目前 12810 bytes）。

不在範圍內：修改 `openspec-archive-change`、`openspec-sync-specs`（由 OpenSpec 安裝）；Step 1、2、4–6；artifact 完成度檢查（`openspec archive` 的驗證已涵蓋 delta spec 的正確性）。

## Acceptance criteria

- 同步與封存由 `openspec archive <change-id> -y` 完成；agent 不自行改寫主規格或搬移 change 目錄。
- 指令失敗、任務未完成，或輸出沒有確認規格已同步（或沒有 delta spec）時，在任何 commit 之前停下並回報；不改用 `--skip-specs` 或 `--no-validate`。
- 封存路徑與同步結果取自指令輸出，Step 4 的封存 commit 照舊接續。
- `openspec-commit/SKILL.md` 不比 12810 bytes 長。
- 一個帶 ADDED、MODIFIED、REMOVED 的 change 經收尾後，主規格與直接執行 `openspec archive` 的結果相同。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `openspec-commit`: 封存與規格同步改由 `openspec archive` CLI 經測試過的腳本完成；移除 provider 封存路由。

## Impact

- Skill：`template/common/skills/openspec-commit/SKILL.md`（Step 3、移除 provider 路由）、新增 `scripts/archive-change`、`references/examples.md` 的封存列。
- 測試：新增 `tests/test_archive_change.sh`（真實 OpenSpec CLI 與暫存 repo）；`tests/test_openspec_commit.sh` 刪除 provider 路由的斷言。
- 文件：`docs/skills/openspec-commit.md`、`docs/workflow/diagrams/local-development-finish.svg`。
- 依賴：腳本使用 `jq`（`agent-handoff` 已使用）。

# Design

## Context

動機見 proposal.md。OpenSpec CLI 2.1.1 的 `openspec archive <id> -y --json` 實測行為：

| 情況 | exit | 輸出 |
|---|---|---|
| 有 delta spec，同步成功 | 0 | `archive.path`、`specsUpdated: true`、`totals` |
| 沒有 delta spec | 0 | `specsUpdated: false`，沒有 `totals` |
| delta 與主規格內容已相同 | 0 | `specsUpdated: false`，`totals` 全為 0 |
| ADDED 的需求已存在且內容不同 | 1 | `archive: null`，`archive_spec_update_failed`，「No files were changed.」 |
| delta spec 驗證失敗 | 1 | `archive: null`，`archive_validation_failed` |
| change 不存在、封存目錄已存在 | 1 | `archive: null`，`archive_change_not_found`／`archive_target_exists` |
| 任務未完成 | 0 | 照常封存；只在非 JSON 輸出印「Continuing due to --yes flag」 |

## Goals / Non-Goals

**Goals:**

- 同步與封存的判斷全部在一支有測試的腳本裡，agent 只依 `status=` 分支。
- 只有三種結果可以繼續：`synced`、`already-synced`、`none`。

**Non-Goals:**

- 不檢查 artifact 完成度，也不比對 delta spec 與主規格；這些交給 CLI 的驗證與套用。
- 不提供「任務未完成仍要封存」的選項。

## Decisions

### 1. `scripts/archive-change <change-id>`

在 `git rev-parse --show-toplevel` 執行，依序：

1. `openspec list --json` 找出名稱完全相符的那一筆，`completedTasks < totalTasks` 時停下（`reason=incomplete-tasks`、`incomplete=N`），不封存。
2. `openspec status --change <id> --json` 取 `artifactPaths.specs.existingOutputPaths` 的數量，作為「有沒有 delta spec」；封存後 change 目錄已搬走，必須先讀。
3. `openspec archive <id> -y --json`。非零 exit、輸出不是 JSON 或 `archive` 為 null 時停下（`reason=archive-failed`），印出 CLI 的 `code`、`message`。
4. 檢查 `openspec/changes/archive/<archivedAs>` 存在且與 `archive.path` 為同一目錄，否則停下（`reason=sync-unconfirmed`）。
5. 判斷同步結果：

| delta spec | `specsUpdated` | `totals` | 結果 |
|---|---|---|---|
| 有 | true | 有 | `specs=synced` |
| 有 | false | 全為 0 | `specs=already-synced` |
| 沒有 | false | 沒有 | `specs=none` |
| 其他組合 | | | 停下（`reason=sync-unconfirmed`，附 `archive_path`） |

成功輸出（exit 0）：

```text
status=ok
change=<id>
archive_path=openspec/changes/archive/<date>-<id>
specs=synced
added=5
modified=1
removed=3
renamed=0
```

`specs=none` 時不印數量。停下時印 `status=stopped`、`reason=`、`change=` 與該原因的欄位，exit 3。查詢指令失敗時為 `reason=status-failed`。參數不是恰好一個時 exit 64。

`archive_path` 用 repo 相對路徑，與 `git-commit-writer`、`doc-updater` 現行的輸入相同。

### 2. Step 3 的文字

只寫：執行腳本、不得自行改寫或搬移、不得使用兩個繞過旗標、依 `status=` 分支、停下時回報哪些欄位。移除「Provider action routing」整節。`sync-unconfirmed` 時封存目錄可能已存在：照舊回報實際狀態，請使用者確認後再提交。

### 3. 已封存但同步未確認

只有「其他組合」會走到這裡；CLI 實測的失敗都在寫入前，`No files were changed`。腳本不嘗試復原，交給使用者，與現行 Step 3 的「Report the directory's actual state」一致。

## TDD 策略與測試邊界

`tests/test_archive_change.sh` 在 `mktemp -d` 的暫存 git repo 用真實 `openspec` CLI 執行腳本，不使用假 CLI，因為要驗證的正是 CLI 的輸出解讀：

- ADDED、MODIFIED、REMOVED 各一的 change：輸出 `specs=synced` 與數量；另一份相同的 repo 直接執行 `openspec archive -y`，兩邊 `openspec/` 以 `diff -r` 比對相同。
- 沒有 delta spec：`specs=none`。
- delta 已同步：`specs=already-synced`。
- 任務未完成：`reason=incomplete-tasks`，change 目錄仍在、主規格未變。
- delta spec 驗證失敗與 ADDED 衝突：`reason=archive-failed`，含 CLI 的 `code`。
- 參數錯誤：exit 64。

`tests/test_openspec_commit.sh` 只檢查 Step 3 指向腳本、不再提到 `openspec-archive-change`、`SKILL.md` 不超過 12810 bytes。完整收尾以已安裝的 skill 在暫存 repo 實際跑一次，結果記在 Work Item。

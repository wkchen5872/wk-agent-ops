# openspec-commit 範例

Change 為 `add-export`，封存至 `openspec/changes/archive/2026-11-14-add-export`。
下列 commit 識別碼用於示意。

## 封存與文件分開提交

| 步驟 | 結果 |
| --- | --- |
| 1. 選定 Change | `add-export` |
| 2. 檢查工作區 | 乾淨 |
| 3. 封存 | `openspec/changes/archive/2026-11-14-add-export`，`specs=synced`（新增 1、修改 1、移除 0、改名 0） |
| 4. 提交封存 | `a1` |
| 5. 更新文件 | `--branch feature/add-export`，base 為 `main`。檢視三個 commit（`i1`、`i2`、`a1`），更新兩份指南。排除 merge commit `m1`，未檢視該 merge 帶進的變更。略過 `docs/agent-protocol.md`，需更新 managed 來源 |
| 6. 提交文件 | `d1` |

封存 commit `a1` 包含以下路徑。

- `openspec/specs/export/spec.md`
- `openspec/changes/add-export/proposal.md` → `openspec/changes/archive/2026-11-14-add-export/proposal.md`

文件 commit `d1` 包含以下路徑。

- `docs/a/guide.md`
- `docs/b/very/long/path/guide.md`

## 在 base 分支上停在文件步驟

| 步驟 | 結果 |
| --- | --- |
| 1. 選定 Change | `add-export` |
| 2. 檢查工作區 | 乾淨 |
| 3. 封存 | `openspec/changes/archive/2026-11-14-add-export`，`specs=synced`（新增 1、修改 1、移除 0、改名 0） |
| 4. 提交封存 | `a1` |
| 5. 更新文件 | 文件未更新。`--branch main` 相對預設 base `main` 沒有 commit，工作區乾淨 |
| 6. 提交文件 | 未執行 |

封存 commit `a1` 包含以下路徑。

- `openspec/specs/export/spec.md`
- `openspec/changes/add-export/proposal.md` → `openspec/changes/archive/2026-11-14-add-export/proposal.md`

若 `b0` 是第一個實作 commit 的 parent，可手動執行 `doc-updater --range b0..a1`，
並傳入 `archive_path=openspec/changes/archive/2026-11-14-add-export`。這個範圍也會排除
merge commit 帶進的變更。檢視文件 diff 後，再提交需要保留的文件變更。

## 已檢視且沒有文件影響

步驟 1–4 照常完成。文件檢視 `feature/add-export` 相對 `main` 的三個 commit，
回覆「沒有文件影響」，沒有排除的 merge 或略過的文件，工作區乾淨。步驟 6 略過，
只回報封存 commit `a1` 和其中的完整路徑。

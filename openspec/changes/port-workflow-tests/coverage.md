# Coverage: `tests/test_workflow.sh` → `tests/workflow/`

`baseline.txt` 是 2026-12-04 執行 `bash tests/test_workflow.sh all` 的完整輸出（macOS，29 個 `ok`、0 個 `FAIL`）。
4 個區段各對應一個測試檔，方法編號沿用全檔原輸出順序（`test_001`–`test_029`）。沒有措辭斷言。

**退役清理相關的案例**：#14–#19（`test_retire.py`；#14 同時驗證 opsx-branch 部署，需保留該部分），#20、#22 部分涉及。
約 2027-03-04 移除 wt-*/pm-start 退役清理時，依下表備註刪除或縮減這些方法。

## 刪除的案例

（無）

## 因果檢查

每個新測試檔各做一次：暫時改壞受測條件，確認對應測試失敗，再還原（`git diff` 為空）。

| 測試檔 | 暫時的改動 | 失敗的測試 |
|---|---|---|

<!-- rows -->

### 區段 `branch` → `tests/workflow/test_branch.py`（8）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | creates and switches to a new planning branch |  |  |
| 2 | switches to an existing planning branch |  |  |
| 3 | rejects a branch held by another worktree |  |  |
| 4 | rejects a non-kebab-case change ID |  |  |
| 5 | hook delegates Claude/Codex payloads to opsx-branch |  |  |
| 6 | hook normalizes Copilot camelCase payloads |  |  |
| 7 | hook ignores explicit Codex command failure |  |  |
| 8 | delegated branch failure remains fail-soft |  |  |

### 區段 `installer` → `tests/workflow/test_installer.py`（11）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 9 | installer deploys opsx-branch and its completion |  |  |
| 10 | installer is idempotent across two runs |  |  |
| 11 | installer registers Claude, Codex, and Copilot without an Antigravity hook |  |  |
| 12 | installer removes legacy entropy hooks without changing unrelated hooks |  |  |
| 13 | installer preserves one migrated Codex registration |  |  |
| 14 | new Codex branch hook is named; Claude and Copilot formats are unchanged |  | **退役清理**（原 l.322）：同時驗證 opsx-branch 部署，移除退役清理時保留部署的部分 |
| 15 | migrated Codex branch entry gets its name in place |  | **退役清理**（原 l.343） |
| 16 | null, empty, and whitespace branch names are filled |  | **退役清理**（原 l.348） |
| 17 | custom branch name and same-group third-party handler survive two installs unchanged |  | **退役清理**（原 l.357） |
| 18 | filling a branch name changes only that handler's statusMessage |  | **退役清理**（原 l.380） |
| 19 | uninstaller removes Codex and Copilot registrations |  | **退役清理**（原 l.390） |

### 區段 `retire` → `tests/workflow/test_retire.py`（6）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 20 | fresh install deploys only opsx-branch and its completion |  | **部分涉及退役清理**（原 l.409）：同時檢查不註冊 wt-*/pm-start |
| 21 | upgrade removes and reports recognized legacy copies |  |  |
| 22 | upgrade leaves work data and unrelated files untouched |  | **部分涉及退役清理**（原 l.432）：同時檢查不提供 wt- 與舊選項 |
| 23 | repeat install after upgrade is idempotent |  |  |
| 24 | modified, unknown, and symlinked legacy entries are preserved |  |  |
| 25 | preserved legacy entries are reported for manual cleanup |  |  |

### 區段 `completion` → `tests/workflow/test_completion.py`（4）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 26 | completion registers only opsx-branch |  |  |
| 27 | completion suggests each local feature ID once |  |  |
| 28 | completion offers no retired commands or options |  |  |
| 29 | completion is silent outside a repository |  |  |

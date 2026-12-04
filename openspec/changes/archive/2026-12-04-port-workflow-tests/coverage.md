# Coverage: `tests/test_workflow.sh` → `tests/workflow/`

`baseline.txt` 是 2026-12-04 執行 `bash tests/test_workflow.sh all` 的完整輸出（macOS，29 個 `ok`、0 個 `FAIL`）。
4 個區段各對應一個測試檔，方法編號沿用全檔原輸出順序（`test_001`–`test_029`）。沒有措辭斷言。

**退役清理相關的案例**：#20–#25（`test_retire.py`；#20 同時驗證 opsx-branch 部署，需保留該部分），#26、#28 部分涉及。
約 2027-03-04 移除 wt-*/pm-start 退役清理時，依下表備註刪除或縮減這些方法。

## 刪除的案例

（無）

## 完整性檢查

2026-12-04，`python3 -I -B -m unittest discover -s tests/workflow -v`：29 個方法、exit 0、0 個 skip。`baseline.txt` 的 29 個案例
逐一比對 docstring：每個恰好對應一個方法、結果 ok，沒有多出的方法。`python3 -I -B tests/workflow/test_all.py` 約 6 秒；
`bash tests/run_all.sh` 中 `workflow/test_all.py` 為 10 秒。

## 因果檢查

每個新測試檔各做一次：暫時改壞受測條件，確認對應測試失敗，再還原（`git diff` 為空）。

| 測試檔 | 暫時的改動 | 失敗的測試 |
|---|---|---|
| `test_branch.py` | `openspec-branch-creator/hook.sh` l.37：'.toolArgs' -> '.toolArguments' | `test_006` |
| `test_installer.py` | `scripts/workflow/install.sh` l.72：PATH marker 改字 | `test_010` |
| `test_retire.py` | `scripts/workflow/install.sh` l.47：'Removed legacy' -> 'Deleted legacy' | `test_021` |
| `test_completion.py` | `scripts/workflow/_opsx-branch` l.5：去掉 `feature/` 前綴時改加 `f-` | `test_027` |

<!-- rows -->

### 區段 `branch` → `tests/workflow/test_branch.py`（8）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | creates and switches to a new planning branch | BranchTests.test_001 | `BranchTests` 依序執行；所有 git、opsx-branch.sh 與 hook 呼叫加 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`（D4） |
| 2 | switches to an existing planning branch | BranchTests.test_002 | `BranchTests` 依序執行；所有 git、opsx-branch.sh 與 hook 呼叫加 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`（D4） |
| 3 | rejects a branch held by another worktree | BranchTests.test_003 | `BranchTests` 依序執行；所有 git、opsx-branch.sh 與 hook 呼叫加 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`（D4）；原 `bad` 的兩種描述改為兩個斷言的失敗訊息；`pwd -P` 改 `os.path.realpath` |
| 4 | rejects a non-kebab-case change ID | BranchTests.test_004 | `BranchTests` 依序執行；所有 git、opsx-branch.sh 與 hook 呼叫加 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`（D4）；原 `bad` 的另一描述改為斷言的失敗訊息 |
| 5 | hook delegates Claude/Codex payloads to opsx-branch | BranchTests.test_005 | `BranchTests` 依序執行；所有 git、opsx-branch.sh 與 hook 呼叫加 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`（D4）；4 個 hook 案例共用 `compat_repo`、stub 與 log；stdin JSON 照原字串；`grep -Fxq` 改整行比對 |
| 6 | hook normalizes Copilot camelCase payloads | BranchTests.test_006 | `BranchTests` 依序執行；所有 git、opsx-branch.sh 與 hook 呼叫加 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`（D4）；4 個 hook 案例共用 `compat_repo`、stub 與 log；stdin JSON 照原字串；`grep -Fxq` 改整行比對 |
| 7 | hook ignores explicit Codex command failure | BranchTests.test_007 | `BranchTests` 依序執行；所有 git、opsx-branch.sh 與 hook 呼叫加 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`（D4）；4 個 hook 案例共用 `compat_repo`、stub 與 log；stdin JSON 照原字串；`grep -Fxq` 改整行比對 |
| 8 | delegated branch failure remains fail-soft | BranchTests.test_008 | `BranchTests` 依序執行；所有 git、opsx-branch.sh 與 hook 呼叫加 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`（D4）；4 個 hook 案例共用 `compat_repo`、stub 與 log；stdin JSON 照原字串；`grep -Fxq` 改整行比對 |

### 區段 `installer` → `tests/workflow/test_installer.py`（11）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 9 | installer deploys opsx-branch and its completion | InstallerTests.test_009 | `InstallerTests` 依序執行；jq 讀取改 `json`（`\|\| printf 0` 的後備為 0，沒有後備的讀取失敗時不等於任何數） |
| 10 | installer is idempotent across two runs | InstallerTests.test_010 | `InstallerTests` 依序執行；jq 讀取改 `json`（`\|\| printf 0` 的後備為 0，沒有後備的讀取失敗時不等於任何數）；`cksum` 改內容雜湊前後比較；第二次安裝照原樣忽略 exit code（`\|\| true`） |
| 11 | installer registers Claude, Codex, and Copilot without an Antigravity hook | InstallerTests.test_011 | `InstallerTests` 依序執行；jq 讀取改 `json`（`\|\| printf 0` 的後備為 0，沒有後備的讀取失敗時不等於任何數） |
| 12 | installer removes legacy entropy hooks without changing unrelated hooks | InstallerTests.test_012 | `InstallerTests` 依序執行；jq 讀取改 `json`（`\|\| printf 0` 的後備為 0，沒有後備的讀取失敗時不等於任何數） |
| 13 | installer preserves one migrated Codex registration | InstallerTests.test_013 | `InstallerTests` 依序執行；jq 讀取改 `json`（`\|\| printf 0` 的後備為 0，沒有後備的讀取失敗時不等於任何數）；安裝照原樣忽略 exit code（`\|\| true`） |
| 14 | new Codex branch hook is named; Claude and Copilot formats are unchanged | InstallerTests.test_014 | `InstallerTests` 依序執行；jq 讀取改 `json`（`\|\| printf 0` 的後備為 0，沒有後備的讀取失敗時不等於任何數） |
| 15 | migrated Codex branch entry gets its name in place | InstallerTests.test_015 | `InstallerTests` 依序執行；jq 讀取改 `json`（`\|\| printf 0` 的後備為 0，沒有後備的讀取失敗時不等於任何數） |
| 16 | null, empty, and whitespace branch names are filled | InstallerTests.test_016 | `InstallerTests` 依序執行；jq 讀取改 `json`（`\|\| printf 0` 的後備為 0，沒有後備的讀取失敗時不等於任何數）；原 l.233 的三種空值（`null`、`""`、`"   "`）在同一方法內逐一執行，失敗訊息列出失敗的值 |
| 17 | custom branch name and same-group third-party handler survive two installs unchanged | InstallerTests.test_017 | `InstallerTests` 依序執行；jq 讀取改 `json`（`\|\| printf 0` 的後備為 0，沒有後備的讀取失敗時不等於任何數）；`jq -S` 的文字比較改為解析後的 JSON 相等 |
| 18 | filling a branch name changes only that handler's statusMessage | InstallerTests.test_018 | `InstallerTests` 依序執行；jq 讀取改 `json`（`\|\| printf 0` 的後備為 0，沒有後備的讀取失敗時不等於任何數）；`walk(del(.statusMessage))` 改 `without_names()` |
| 19 | uninstaller removes Codex and Copilot registrations | InstallerTests.test_019 | `InstallerTests` 依序執行；jq 讀取改 `json`（`\|\| printf 0` 的後備為 0，沒有後備的讀取失敗時不等於任何數）；uninstall 照原樣忽略 exit code（`\|\| true`） |

### 區段 `retire` → `tests/workflow/test_retire.py`（6）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 20 | fresh install deploys only opsx-branch and its completion | RetireTests.test_020 | **退役清理**（原 l.322）：同時驗證 opsx-branch 部署，移除退役清理時保留部署的部分；`RetireTests` 依序執行；fixture 沿用 `tests/fixtures/workflow-legacy/`；安裝輸出合併 stderr（`2>&1`）；`ls \\| grep -Exq` 改 `re.fullmatch` |
| 21 | upgrade removes and reports recognized legacy copies | RetireTests.test_021 | **退役清理**（原 l.343）；`RetireTests` 依序執行；fixture 沿用 `tests/fixtures/workflow-legacy/`；安裝輸出合併 stderr（`2>&1`） |
| 22 | upgrade leaves work data and unrelated files untouched | RetireTests.test_022 | **退役清理**（原 l.348）；`RetireTests` 依序執行；fixture 沿用 `tests/fixtures/workflow-legacy/`；安裝輸出合併 stderr（`2>&1`） |
| 23 | repeat install after upgrade is idempotent | RetireTests.test_023 | **退役清理**（原 l.357）；`RetireTests` 依序執行；fixture 沿用 `tests/fixtures/workflow-legacy/`；安裝輸出合併 stderr（`2>&1`） |
| 24 | modified, unknown, and symlinked legacy entries are preserved | RetireTests.test_024 | **退役清理**（原 l.380）；`RetireTests` 依序執行；fixture 沿用 `tests/fixtures/workflow-legacy/`；安裝輸出合併 stderr（`2>&1`）；`cksum` 改內容雜湊前後比較；`readlink` 改 `os.readlink` |
| 25 | preserved legacy entries are reported for manual cleanup | RetireTests.test_025 | **退役清理**（原 l.390）；`RetireTests` 依序執行；fixture 沿用 `tests/fixtures/workflow-legacy/`；安裝輸出合併 stderr（`2>&1`） |

### 區段 `completion` → `tests/workflow/test_completion.py`（4）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 26 | completion registers only opsx-branch | CompletionTests.test_026 | **部分涉及退役清理**（原 l.409）：同時檢查不註冊 wt-*/pm-start；`CompletionTests`；原 zsh 片段以 `zsh -fc` 照原樣執行；`grep -Eq` 改 `re.match` |
| 27 | completion suggests each local feature ID once | CompletionTests.test_027 | `CompletionTests`；原 zsh 片段以 `zsh -fc` 照原樣執行 |
| 28 | completion offers no retired commands or options | CompletionTests.test_028 | **部分涉及退役清理**（原 l.432）：同時檢查不提供 wt- 與舊選項；`CompletionTests`；原 zsh 片段以 `zsh -fc` 照原樣執行；`grep -Eq` 改 `re.search` |
| 29 | completion is silent outside a repository | CompletionTests.test_029 | `CompletionTests`；原 zsh 片段以 `zsh -fc` 照原樣執行；`GIT_CEILING_DIRECTORIES` 照原樣 |

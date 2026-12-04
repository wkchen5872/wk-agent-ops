# Coverage: openspec-commit Bash 測試 → `tests/openspec-commit/`

`baseline.txt` 是 2026-12-04 逐檔執行 `bash tests/test_<name>.sh` 的完整輸出（macOS，全部通過、0 個 SKIP）：
`openspec_commit` 3 個 `ok`、`archive_change` 11 個 `PASS`（結尾單獨的 `PASS` 是總結行，不是案例）、
`select_change` 40 個 `PASS`、`doc_range_resolver` 45 個 `✓`，共 99 個案例。4 支檔都沒有措辭斷言。

下表依檔案與基準輸出順序逐列對應：完整描述、方法 ID（`類別.方法`，模組為 `tests/openspec-commit/test_<name>.py`），
以及只在失敗時印出的檢查歸屬與非字面比較的改寫。

## 只在失敗時印出的檢查（select_change）

`assert_snapshot` 在原始碼有 9 處、實際執行 15 次（`check_empty_filters` 4 次、`check_partial` 4 次）；fetch 檢查在
`check_partial` 內，實際執行 4 次。每次都在案例執行後立刻計算，由下一個案例的方法開頭回報（design D2）；最後一個
（l.300）後面沒有案例，在同一方法回報。承接的結果失敗時，下一個案例仍照常執行自己的準備步驟，最後一併回報。
各列備註寫出原行號。

## 刪除的案例

（無）

## 完整性檢查

2026-12-04，`python3 -I -B -m unittest discover -s tests/openspec-commit -v`：99 個方法、exit 0、0 個 skip（git-lfs 可用，
與基準的 0 個 SKIP 相同）。`baseline.txt` 的 99 個案例逐一以描述比對 docstring：每個恰好對應一個方法、結果 ok，
沒有多出的方法。

## 因果檢查

每個新測試檔各做一次：暫時改壞受測條件，確認對應測試失敗，再還原（`git diff` 為空）。

| 測試檔 | 暫時的改動 | 失敗的測試 |
|---|---|---|
| `test_openspec_commit.py` | `scripts/skills/install.sh` l.108：`sync_dir` 的 rsync 加 `--exclude examples.md` | `test_001` |
| `test_archive_change.py` | `openspec-commit/scripts/archive-change` l.57：'"already-synced"' -> '"synced-again"' | `test_004` |
| `test_select_change.py` | `openspec-commit/scripts/select-change`：'worktree-mismatch' -> 'worktree-differs' | `test_018`, `test_020`, `test_022` |
| `test_doc_range_resolver.py` | `doc-updater/scripts/resolve-range`：'ambiguous-branch' -> 'ambiguous-name' | `test_013`, `test_017` |

<!-- rows -->

### `test_openspec_commit.sh` → `tests/openspec-commit/test_openspec_commit.py`（3）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | skill and references reach both skill roots after reinstall | InstallationTests.test_001 | 兩次安裝在 `setUpClass`；`diff -r` 照原樣呼叫取 exit code（D4）；git 照原樣不隔離（D6） |
| 2 | third-party skill and Work Item survive | InstallationTests.test_002 |  |
| 3 | personal flow doc is not installed | InstallationTests.test_003 |  |

### `test_archive_change.sh` → `tests/openspec-commit/test_archive_change.py`（11）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | delta specs are synced | ArchiveChangeTests.test_001 | 同一類別依序執行（D2）；`FULL_DELTA` 照 `$(...)` 去掉結尾換行；封存日期在 `setUpClass` 以 `datetime.date.today()` 推算（跨午夜問題照舊） |
| 2 | result matches a direct openspec archive | ArchiveChangeTests.test_002 | 同一類別依序執行（D2）；對照組仍以真的 `openspec archive demo -y` 建立，`diff -r` 照原樣呼叫 |
| 3 | no delta specs | ArchiveChangeTests.test_003 | 同一類別依序執行（D2） |
| 4 | delta already synced | ArchiveChangeTests.test_004 | 同一類別依序執行（D2） |
| 5 | incomplete tasks stop | ArchiveChangeTests.test_005 | 同一類別依序執行（D2） |
| 6 | incomplete tasks leave the tree untouched | ArchiveChangeTests.test_006 | 同一類別依序執行（D2） |
| 7 | validation failure stops | ArchiveChangeTests.test_007 | 同一類別依序執行（D2）；`[[ $out == *…* ]]` 改 `assertIn` |
| 8 | conflicting delta stops | ArchiveChangeTests.test_008 | 同一類別依序執行（D2）；`[[ $out == *…* ]]` 改 `assertIn` |
| 9 | conflicting delta leaves the tree untouched | ArchiveChangeTests.test_009 | 同一類別依序執行（D2） |
| 10 | missing argument | ArchiveChangeTests.test_010 | 同一類別依序執行（D2）；沿用 test_003 的 `none` repo |
| 11 | extra argument | ArchiveChangeTests.test_011 | 同一類別依序執行（D2）；沿用 test_003 的 `none` repo |

### `test_select_change.sh` → `tests/openspec-commit/test_select_change.py`（40）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | outside Git | SelectChangeTests.test_001 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 2 | extra arguments | SelectChangeTests.test_002 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 3 | no changes directory | SelectChangeTests.test_003 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 4 | explicit active change | SelectChangeTests.test_004 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 5 | mixed candidates sorted | SelectChangeTests.test_005 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 6 | unknown name with candidates | SelectChangeTests.test_006 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 7 | archive dated name refused | SelectChangeTests.test_007 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 8 | archive directory refused | SelectChangeTests.test_008 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 9 | only registered change | SelectChangeTests.test_009 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 10 | only unregistered change | SelectChangeTests.test_010 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 11 | unstaged path | SelectChangeTests.test_011 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 12 | staged path | SelectChangeTests.test_012 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 13 | untracked nested path | SelectChangeTests.test_013 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 14 | ignored content | SelectChangeTests.test_014 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 15 | mtime-only change | SelectChangeTests.test_015 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 16 | matching finish worktree is clean | SelectChangeTests.test_016 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；`cd` 改為共用的 `S.cwd` |
| 17 | unresolvable project directory stops | SelectChangeTests.test_017 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；`CLAUDE_PROJECT_DIR` 前綴同樣作用於 index／stash 檢查 |
| 18 | different linked worktree cannot hide untracked content | SelectChangeTests.test_018 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 19 | matching finish worktree detects untracked content | SelectChangeTests.test_019 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 20 | different linked worktree cannot hide unstaged content | SelectChangeTests.test_020 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 21 | matching finish worktree detects unstaged content | SelectChangeTests.test_021 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 22 | different linked worktree cannot hide staged content | SelectChangeTests.test_022 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 23 | matching finish worktree detects staged content | SelectChangeTests.test_023 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 24 | archived leftovers are not resumed | SelectChangeTests.test_024 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 25 | cached clean filtered file is accepted | SelectChangeTests.test_025 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 26 | filtered mtime-only change stops without running clean filter | SelectChangeTests.test_026 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 25 列的 `assert_snapshot`（原 l.158） |
| 27 | same-size filtered content change stops without running clean filter | SelectChangeTests.test_027 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 26 列的 `assert_snapshot`（原 l.163） |
| 28 | untracked submodule content is still dirty | SelectChangeTests.test_028 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 27 列的 `assert_snapshot`（原 l.169） |
| 29 | submodule filter cannot run during status | SelectChangeTests.test_029 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法 |
| 30 | empty-name clean filter in root stops verification | SelectChangeTests.test_030 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 29 列的 `assert_snapshot`（原 l.182） |
| 31 | empty-name process filter in root stops verification | SelectChangeTests.test_031 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 30 列的 `assert_snapshot`（原 l.196（root clean）） |
| 32 | empty-name clean filter in submodule stops verification | SelectChangeTests.test_032 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 31 列的 `assert_snapshot`（原 l.196（root process）） |
| 33 | empty-name process filter in submodule stops verification | SelectChangeTests.test_033 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 32 列的 `assert_snapshot`（原 l.196（submodule clean）） |
| 34 | same-size LFS content change stops without writing objects | SelectChangeTests.test_034 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 33 列的 `assert_snapshot`（原 l.196（submodule process））；沒有 git-lfs 時 `skipTest`，理由同原 SKIP |
| 35 | partial clone stops when index attributes are missing | SelectChangeTests.test_035 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 34 列的 `assert_snapshot`（原 l.225）；`partial_repo` 的 fixture 防護（原 l.245–248）改為斷言；`GIT_TRACE` 也作用於本次的所有 git 呼叫 |
| 36 | partial clone never treats missing attributes as clean | SelectChangeTests.test_036 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 35 列的 `assert_snapshot` 與 fetch 檢查（原 l.255–260）；`partial_repo` 的 fixture 防護（原 l.245–248）改為斷言；`GIT_TRACE` 也作用於本次的所有 git 呼叫 |
| 37 | partial clone stops when its configured attributes tree lacks a blob | SelectChangeTests.test_037 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 36 列的 `assert_snapshot` 與 fetch 檢查（原 l.255–260）；`partial_repo` 的 fixture 防護（原 l.245–248）改為斷言；`GIT_TRACE` 也作用於本次的所有 git 呼叫 |
| 38 | partial clone stops when attributes specified in the environment are missing | SelectChangeTests.test_038 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 37 列的 `assert_snapshot` 與 fetch 檢查（原 l.255–260）；`partial_repo` 的 fixture 防護（原 l.245–248）改為斷言；`GIT_TRACE` 也作用於本次的所有 git 呼叫 |
| 39 | partial clone continues when its required attributes are local | SelectChangeTests.test_039 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 38 列的 `assert_snapshot` 與 fetch 檢查（原 l.255–260） |
| 40 | locally available attributes subtree is accepted | SelectChangeTests.test_040 | 同一類別依序執行；rc、完整 stdout（`$(...)`）、index sha256、`git stash list` 在同一方法；開頭回報第 39 列的 `assert_snapshot`（原 l.287）；後面沒有案例，`assert_snapshot`（原 l.300）在本方法回報；l.297 的 `[[ ]]` 改為本方法內的斷言 |

### `test_doc_range_resolver.sh` → `tests/openspec-commit/test_doc_range_resolver.py`（45）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | scope is required | ArgumentTests.test_001 | `ArgumentTests`；原本遇錯即停，改為各方法各自回報（D2） |
| 2 | two scopes conflict | ArgumentTests.test_002 | `ArgumentTests`；原本遇錯即停，改為各方法各自回報（D2） |
| 3 | repeated scope conflicts | ArgumentTests.test_003 | `ArgumentTests`；原本遇錯即停，改為各方法各自回報（D2） |
| 4 | base is branch-only | ArgumentTests.test_004 | `ArgumentTests`；原本遇錯即停，改為各方法各自回報（D2） |
| 5 | missing flag value | ArgumentTests.test_005 | `ArgumentTests`；原本遇錯即停，改為各方法各自回報（D2） |
| 6 | exact, non-contiguous change scope and raw paths | ChangeScopeTests.test_006 | `ChangeScopeTests`，依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 7 | missing change | ChangeScopeTests.test_007 | `ChangeScopeTests`，依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 8 | invalid change name | ChangeScopeTests.test_008 | `ChangeScopeTests`，依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 9 | newline path fails atomically | ChangeScopeTests.test_009 | `ChangeScopeTests`，依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 10 | local branch wins and main is the default | BranchScopeTests.test_010 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 11 | remote-tracking branch | BranchScopeTests.test_011 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 12 | equal remote-tracking tips agree | BranchScopeTests.test_012 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 13 | different remote-tracking tips | BranchScopeTests.test_013 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 14 | branch is missing | BranchScopeTests.test_014 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 15 | remote name with a slash | BranchScopeTests.test_015 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 16 | remote namespace is not part of the branch name | BranchScopeTests.test_016 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 17 | a slash-named remote can disagree with another remote | BranchScopeTests.test_017 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 18 | a similarly qualified tag is not a branch | BranchScopeTests.test_018 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 19 | base is missing | BranchScopeTests.test_019 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 20 | branch has no own commits | BranchScopeTests.test_020 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 21 | branch merged into main | BranchScopeTests.test_021 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 22 | specified base uses release merge even on main | BranchScopeTests.test_022 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 23 | multiple landing merges | BranchScopeTests.test_023 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 24 | new commits since an earlier merge | BranchScopeTests.test_024 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 25 | topic tip reachable on another branch | BranchScopeTests.test_025 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 26 | new topic tip unreachable on base | BranchScopeTests.test_026 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 27 | unreachable tip takes precedence over multiple merge bases | BranchScopeTests.test_027 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 28 | criss-cross merge bases after an earlier landing | BranchScopeTests.test_028 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 29 | branch and base have no shared ancestor | BranchScopeTests.test_029 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 30 | fast-forward has no landing merge | BranchScopeTests.test_030 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 31 | merge inside branch scope excludes its own paths | BranchScopeTests.test_031 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 32 | unmerged branch with explicit base | BranchScopeTests.test_032 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 33 | explicit range | BranchScopeTests.test_033 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 34 | missing range start | BranchScopeTests.test_034 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 35 | missing range end | BranchScopeTests.test_035 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 36 | backward range | BranchScopeTests.test_036 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 37 | triple-dot is not a range | BranchScopeTests.test_037 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 38 | equal ends | BranchScopeTests.test_038 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 39 | range end outside checkout | BranchScopeTests.test_039 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 40 | merge-only range | BranchScopeTests.test_040 | `BranchScopeTests`，初始圖在 `setUpClass`（原 l.88–107），其後依序執行；原本遇錯即停，改為各方法各自回報（D2） |
| 41 | only touched paths can be dirty and staged changes survive worktree cancellation | DirtyTests.test_041 | `DirtyTests`；在 `invocation/` 子目錄執行；執行前取 status、refs、config、index、blob 的原始位元組；原本遇錯即停，改為各方法各自回報（D2） |
| 42 | resolver leaves worktree, index, refs and config unchanged | DirtyTests.test_042 | 原 l.281–285 的 5 個 `cmp` 都在本方法，以位元組比較；原本遇錯即停，改為各方法各自回報（D2） |
| 43 | outside a Git repository | OutsideTests.test_043 | `OutsideTests`，在 scratch 目錄執行；原本遇錯即停，改為各方法各自回報（D2） |
| 44 | modified filtered file is still dirty | FilterTests.test_044 | `FilterTests`；原本遇錯即停，改為各方法各自回報（D2） |
| 45 | configured clean filter was not executed | FilterTests.test_045 | 原 l.305–308 的 `filter-was-run` 檢查在本方法；原本遇錯即停，改為各方法各自回報（D2） |

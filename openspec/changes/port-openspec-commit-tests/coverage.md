# Coverage: openspec-commit Bash 測試 → `tests/openspec-commit/`

`baseline.txt` 是 2026-12-04 逐檔執行 `bash tests/test_<name>.sh` 的完整輸出（macOS，全部通過、0 個 SKIP）：
`openspec_commit` 3 個 `ok`、`archive_change` 11 個 `PASS`（結尾單獨的 `PASS` 是總結行，不是案例）、
`select_change` 40 個 `PASS`、`doc_range_resolver` 45 個 `✓`，共 99 個案例。4 支檔都沒有措辭斷言。

下表依檔案與基準輸出順序逐列對應：完整描述、方法 ID（`類別.方法`，模組為 `tests/openspec-commit/test_<name>.py`），
以及只在失敗時印出的檢查歸屬與非字面比較的改寫。

## 刪除的案例

（無）

## 因果檢查

每個新測試檔各做一次：暫時改壞受測條件，確認對應測試失敗，再還原（`git diff` 為空）。

| 測試檔 | 暫時的改動 | 失敗的測試 |
|---|---|---|
| `test_openspec_commit.py` | `scripts/skills/install.sh` l.108：`sync_dir` 的 rsync 加 `--exclude examples.md` | `test_001` |
| `test_archive_change.py` | `openspec-commit/scripts/archive-change` l.57：'"already-synced"' -> '"synced-again"' | `test_004` |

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
| 1 | outside Git |  |  |
| 2 | extra arguments |  |  |
| 3 | no changes directory |  |  |
| 4 | explicit active change |  |  |
| 5 | mixed candidates sorted |  |  |
| 6 | unknown name with candidates |  |  |
| 7 | archive dated name refused |  |  |
| 8 | archive directory refused |  |  |
| 9 | only registered change |  |  |
| 10 | only unregistered change |  |  |
| 11 | unstaged path |  |  |
| 12 | staged path |  |  |
| 13 | untracked nested path |  |  |
| 14 | ignored content |  |  |
| 15 | mtime-only change |  |  |
| 16 | matching finish worktree is clean |  |  |
| 17 | unresolvable project directory stops |  |  |
| 18 | different linked worktree cannot hide untracked content |  |  |
| 19 | matching finish worktree detects untracked content |  |  |
| 20 | different linked worktree cannot hide unstaged content |  |  |
| 21 | matching finish worktree detects unstaged content |  |  |
| 22 | different linked worktree cannot hide staged content |  |  |
| 23 | matching finish worktree detects staged content |  |  |
| 24 | archived leftovers are not resumed |  |  |
| 25 | cached clean filtered file is accepted |  |  |
| 26 | filtered mtime-only change stops without running clean filter |  |  |
| 27 | same-size filtered content change stops without running clean filter |  |  |
| 28 | untracked submodule content is still dirty |  |  |
| 29 | submodule filter cannot run during status |  |  |
| 30 | empty-name clean filter in root stops verification |  |  |
| 31 | empty-name process filter in root stops verification |  |  |
| 32 | empty-name clean filter in submodule stops verification |  |  |
| 33 | empty-name process filter in submodule stops verification |  |  |
| 34 | same-size LFS content change stops without writing objects |  |  |
| 35 | partial clone stops when index attributes are missing |  |  |
| 36 | partial clone never treats missing attributes as clean |  |  |
| 37 | partial clone stops when its configured attributes tree lacks a blob |  |  |
| 38 | partial clone stops when attributes specified in the environment are missing |  |  |
| 39 | partial clone continues when its required attributes are local |  |  |
| 40 | locally available attributes subtree is accepted |  |  |

### `test_doc_range_resolver.sh` → `tests/openspec-commit/test_doc_range_resolver.py`（45）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | scope is required |  |  |
| 2 | two scopes conflict |  |  |
| 3 | repeated scope conflicts |  |  |
| 4 | base is branch-only |  |  |
| 5 | missing flag value |  |  |
| 6 | exact, non-contiguous change scope and raw paths |  |  |
| 7 | missing change |  |  |
| 8 | invalid change name |  |  |
| 9 | newline path fails atomically |  |  |
| 10 | local branch wins and main is the default |  |  |
| 11 | remote-tracking branch |  |  |
| 12 | equal remote-tracking tips agree |  |  |
| 13 | different remote-tracking tips |  |  |
| 14 | branch is missing |  |  |
| 15 | remote name with a slash |  |  |
| 16 | remote namespace is not part of the branch name |  |  |
| 17 | a slash-named remote can disagree with another remote |  |  |
| 18 | a similarly qualified tag is not a branch |  |  |
| 19 | base is missing |  |  |
| 20 | branch has no own commits |  |  |
| 21 | branch merged into main |  |  |
| 22 | specified base uses release merge even on main |  |  |
| 23 | multiple landing merges |  |  |
| 24 | new commits since an earlier merge |  |  |
| 25 | topic tip reachable on another branch |  |  |
| 26 | new topic tip unreachable on base |  |  |
| 27 | unreachable tip takes precedence over multiple merge bases |  |  |
| 28 | criss-cross merge bases after an earlier landing |  |  |
| 29 | branch and base have no shared ancestor |  |  |
| 30 | fast-forward has no landing merge |  |  |
| 31 | merge inside branch scope excludes its own paths |  |  |
| 32 | unmerged branch with explicit base |  |  |
| 33 | explicit range |  |  |
| 34 | missing range start |  |  |
| 35 | missing range end |  |  |
| 36 | backward range |  |  |
| 37 | triple-dot is not a range |  |  |
| 38 | equal ends |  |  |
| 39 | range end outside checkout |  |  |
| 40 | merge-only range |  |  |
| 41 | only touched paths can be dirty and staged changes survive worktree cancellation |  |  |
| 42 | resolver leaves worktree, index, refs and config unchanged |  |  |
| 43 | outside a Git repository |  |  |
| 44 | modified filtered file is still dirty |  |  |
| 45 | configured clean filter was not executed |  |  |

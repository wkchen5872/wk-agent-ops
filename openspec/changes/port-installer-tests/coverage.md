# Coverage: installer Bash 測試 → `tests/installer/`

`baseline.txt` 是 2026-12-04 逐檔執行 `bash tests/test_<name>.sh` 的完整輸出（macOS，全部通過、0 個 skip）：
`agents_dir` 73、`installed_sync` 5、`retired_cleanup` 106、`tdd_enforcement` 6、`mutation_skills` 59、
`change_impl_review` 21、`work_items` 55，共 325 個 `ok`。7 支檔都沒有嚴格意義的措辭斷言。

下表依檔案與基準輸出順序逐列對應：完整描述、方法 ID（`類別.方法`，模組為 `tests/installer/test_<name>.py`），以及只在失敗時印出的
檢查歸屬與非字面比較的改寫。docstring 中的 `{…}` 是原描述的動態值，對照時當成萬用字元。

## 刪除的案例

（無）

## 完整性檢查

2026-12-04，`python3 -I -B -m unittest discover -s tests/installer -v`：325 個方法、exit 0、0 個 skip（與基準相同）。
`baseline.txt` 的 325 個案例逐一比對 docstring（`{…}` 為萬用字元，只有 `installed_sync` 的 `compared {…} installed files`
一處）：每個恰好對應一個方法、結果 ok，沒有多出的方法。

## 耗時（task 7.2，供是否另開共用平行執行器的判斷）

| 量測 | 結果 |
|---|---|
| `T-ALL` 單獨循序執行 | 73 秒（325 個方法） |
| 原 7 支 Bash 檔各自單獨執行的時間加總（design 的表） | 約 192 秒 |
| `bash tests/run_all.sh` 中的 `installer/test_all.py` | 139 秒（整體 229 秒，最慢的仍是 `test_agent_handoff.sh` 的 229 秒） |

`run_all.sh` 的總時間由 `test_agent_handoff.sh` 決定，`installer/test_all.py` 沒有成為瓶頸；本 change 不建立共用平行執行器。

## 因果檢查

每個新測試檔各做一次：暫時改壞受測條件，確認對應測試失敗，再還原（`git diff` 為空）。

| 測試檔 | 暫時的改動 | 失敗的測試 |
|---|---|---|
| `test_installed_sync.py` | `template/common/.claude/rules/work-items.md` 末尾加一行（未重跑 installer） | `test_004` |
| `test_tdd_enforcement.py` | `scripts/skills/install.sh` 的 `MANAGED_FILES` 拿掉 `docs/openspec-workflow.md` | `test_002` |
| `test_change_impl_review.py` | `scripts/skills/install.sh` l.807：'calls change-review' -> 'invokes change-review' | `test_006`, `test_007`, `test_008`, `test_019` |
| `test_mutation_skills.py` | `scripts/skills/install.sh` l.746：刪除 `--yes`（`--agent codex` → `codexx` 試過，`grep -F` 子字串比對仍符合，照原樣不算有效） | `test_008`, `test_019` |
| `test_agents_dir.py` | `scripts/skills/install.sh` l.274：'$link is a symlink.' -> '$link is a link.' | `test_027`–`test_033` |
| `test_work_items.py` | `scripts/skills/install.sh`：'protection is NOT in effect' -> 'protection is NOT active' | `test_018`, `test_019`, `test_044`, `test_050` |
| `test_retired_cleanup.py` | `scripts/skills/install.sh` l.325：'no longer uses it' -> 'does not use it' | `test_075` |

<!-- rows -->

### `test_agents_dir.sh` → `tests/installer/test_agents_dir.py`（73）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | first install succeeds | AgentsDirTests.test_001 | 同一類別依序執行；假 `npx`（只 exit 0）放在 PATH 最前面，安裝 `python` profile |
| 2 | .agents/workflows populated | AgentsDirTests.test_002 | 同一類別依序執行 |
| 3 | .agents/rules populated | AgentsDirTests.test_003 | 同一類別依序執行 |
| 4 | Claude commit entrypoint copied exactly | AgentsDirTests.test_004 | 同一類別依序執行 |
| 5 | Antigravity commit entrypoint copied exactly | AgentsDirTests.test_005 | 同一類別依序執行 |
| 6 | no singular .agent/ dir created | AgentsDirTests.test_006 | 同一類別依序執行 |
| 7 | Claude commit agent copied exactly | AgentsDirTests.test_007 | 同一類別依序執行 |
| 8 | Claude doc agent copied exactly | AgentsDirTests.test_008 | 同一類別依序執行 |
| 9 | Codex commit agent copied exactly | AgentsDirTests.test_009 | 同一類別依序執行 |
| 10 | Codex doc agent copied exactly | AgentsDirTests.test_010 | 同一類別依序執行 |
| 11 | unrelated Codex content preserved | AgentsDirTests.test_011 | 同一類別依序執行 |
| 12 | obsolete managed agent names removed | AgentsDirTests.test_012 | 同一類別依序執行 |
| 13 | unrelated custom agents preserved | AgentsDirTests.test_013 | 同一類別依序執行 |
| 14 | retired openspec commit rule removed | AgentsDirTests.test_014 | 同一類別依序執行 |
| 15 | retired entropy artifacts removed | AgentsDirTests.test_015 | 同一類別依序執行 |
| 16 | unrelated ignore kept, retired rule removed, Work Item rule added once | AgentsDirTests.test_016 | 同一類別依序執行；`grep -qxF`／`grep -cxF` 改整行比對與計數 |
| 17 | records effectively ignored and convention trackable | AgentsDirTests.test_017 | 同一類別依序執行 |
| 18 | second install succeeds | AgentsDirTests.test_018 | 同一類別依序執行；假 `npx`（只 exit 0）放在 PATH 最前面，安裝 `python` profile |
| 19 | second install has no further retirements and keeps custom content | AgentsDirTests.test_019 | 同一類別依序執行 |
| 20 | install with linked legacy paths succeeds | AgentsDirTests.test_020 | 同一類別依序執行 |
| 21 | .claude/agents/git-commit-writer.md keeps its link target | AgentsDirTests.test_021 | 同一類別依序執行；`readlink` 改 `os.readlink` |
| 22 | .codex/agents keeps its link target | AgentsDirTests.test_022 | 同一類別依序執行；`readlink` 改 `os.readlink` |
| 23 | .claude/rules/openspec-commits.md keeps its link target | AgentsDirTests.test_023 | 同一類別依序執行；`readlink` 改 `os.readlink` |
| 24 | .agents/rules/openspec-commits.md keeps its link target | AgentsDirTests.test_024 | 同一類別依序執行；`readlink` 改 `os.readlink` |
| 25 | .claude/skills keeps its link target | AgentsDirTests.test_025 | 同一類別依序執行；`readlink` 改 `os.readlink` |
| 26 | openspec/.entropy-state keeps its link target | AgentsDirTests.test_026 | 同一類別依序執行；`readlink` 改 `os.readlink` |
| 27 | .claude/agents/git-commit-writer.md reports its protection | AgentsDirTests.test_027 | 同一類別依序執行 |
| 28 | .codex/agents/git-commit-writer.toml reports its protection | AgentsDirTests.test_028 | 同一類別依序執行 |
| 29 | .codex/agents/doc-updater.toml reports its protection | AgentsDirTests.test_029 | 同一類別依序執行 |
| 30 | .claude/rules/openspec-commits.md reports its protection | AgentsDirTests.test_030 | 同一類別依序執行 |
| 31 | .agents/rules/openspec-commits.md reports its protection | AgentsDirTests.test_031 | 同一類別依序執行 |
| 32 | .claude/skills/entropy-check reports its protection | AgentsDirTests.test_032 | 同一類別依序執行 |
| 33 | openspec/.entropy-state reports its protection | AgentsDirTests.test_033 | 同一類別依序執行 |
| 34 | linked agent, rule and entropy content is retained | AgentsDirTests.test_034 | 同一類別依序執行 |
| 35 | ordinary agent and entropy paths still retire in a mixed install | AgentsDirTests.test_035 | 同一類別依序執行 |
| 36 | install with referenced retirement targets succeeds | AgentsDirTests.test_036 | 同一類別依序執行 |
| 37 | .claude/agents/git-commit-writer.md keeps its destination and content | AgentsDirTests.test_037 | 同一類別依序執行；`readlink` 改 `os.readlink` |
| 38 | .claude/agents/doc-updater.md reports the referring symlink | AgentsDirTests.test_038 | 同一類別依序執行 |
| 39 | openspec/.entropy-state keeps its destination and content | AgentsDirTests.test_039 | 同一類別依序執行；`readlink` 改 `os.readlink` |
| 40 | .claude/skills/entropy-check reports the referring symlink | AgentsDirTests.test_040 | 同一類別依序執行 |
| 41 | .agents/skills/mutation-setup keeps its destination and content | AgentsDirTests.test_041 | 同一類別依序執行；`readlink` 改 `os.readlink` |
| 42 | .claude/skills/mutation-check reports the referring symlink | AgentsDirTests.test_042 | 同一類別依序執行 |
| 43 | unrelated retirements still complete | AgentsDirTests.test_043 | 同一類別依序執行 |
| 44 | install with added mirror link succeeds | AgentsDirTests.test_044 | 同一類別依序執行 |
| 45 | mirrored rule link and both references survive | AgentsDirTests.test_045 | 同一類別依序執行 |
| 46 | added mirror link is reported as an entropy dependency | AgentsDirTests.test_046 | 同一類別依序執行 |
| 47 | install with replaced mirror link succeeds | AgentsDirTests.test_047 | 同一類別依序執行 |
| 48 | replaced mirror link no longer prevents entropy cleanup | AgentsDirTests.test_048 | 同一類別依序執行 |
| 49 | plain link install succeeds | AgentsDirTests.test_049 | 同一類別依序執行；開頭回報原 l.229（replaced mirror link still reported as a dependency）的只在失敗時印出檢查 |
| 50 | plain link keeps exact target and content | AgentsDirTests.test_050 | 同一類別依序執行；`readlink` 改 `os.readlink`；`readlink -n … && printf .` 改 `os.readlink() + "."`，保留結尾換行 |
| 51 | plain link is reported as a mutation dependency | AgentsDirTests.test_051 | 同一類別依序執行 |
| 52 | trailing-newline link install succeeds | AgentsDirTests.test_052 | 同一類別依序執行 |
| 53 | trailing-newline link keeps exact target and content | AgentsDirTests.test_053 | 同一類別依序執行；`readlink` 改 `os.readlink`；`readlink -n … && printf .` 改 `os.readlink() + "."`，保留結尾換行 |
| 54 | trailing-newline link is reported as a mutation dependency | AgentsDirTests.test_054 | 同一類別依序執行 |
| 55 | readlink error stops cleanup with 0 output bytes | AgentsDirTests.test_055 | 同一類別依序執行；描述中的位元組數來自固定常數（0、5），docstring 寫實際值；假 `readlink`（`READLINK_PARTIAL`，exit 67） |
| 56 | readlink error stops cleanup with 5 output bytes | AgentsDirTests.test_056 | 同一類別依序執行；描述中的位元組數來自固定常數（0、5），docstring 寫實際值；假 `readlink`（`READLINK_PARTIAL`，exit 67） |
| 57 | agent batch reports and returns the removal failure | AgentsDirTests.test_057 | 同一類別依序執行；假 `rm`（`LEGACY_TEST_FAIL_PATH`、`LEGACY_TEST_REAL_RM`）；失敗路徑以 `realpath` 取代 `pwd -P` |
| 58 | agent batch still removes a later ordinary path | AgentsDirTests.test_058 | 同一類別依序執行 |
| 59 | rule batch reports and returns the removal failure | AgentsDirTests.test_059 | 同一類別依序執行；假 `rm`（`LEGACY_TEST_FAIL_PATH`、`LEGACY_TEST_REAL_RM`）；失敗路徑以 `realpath` 取代 `pwd -P` |
| 60 | rule batch still removes a later ordinary path | AgentsDirTests.test_060 | 同一類別依序執行 |
| 61 | entropy batch reports and returns the removal failure | AgentsDirTests.test_061 | 同一類別依序執行；假 `rm`（`LEGACY_TEST_FAIL_PATH`、`LEGACY_TEST_REAL_RM`）；失敗路徑以 `realpath` 取代 `pwd -P` |
| 62 | entropy batch still removes a later ordinary path | AgentsDirTests.test_062 | 同一類別依序執行 |
| 63 | mutation batch reports and returns the removal failure | AgentsDirTests.test_063 | 同一類別依序執行；假 `rm`（`LEGACY_TEST_FAIL_PATH`、`LEGACY_TEST_REAL_RM`）；失敗路徑以 `realpath` 取代 `pwd -P` |
| 64 | mutation batch still removes a later ordinary path | AgentsDirTests.test_064 | 同一類別依序執行 |
| 65 | linked worktree accepted as repository root | AgentsDirTests.test_065 | 同一類別依序執行；假 `npx`（只 exit 0）放在 PATH 最前面，安裝 `python` profile；worktree 區塊所有 git 與 installer 呼叫加 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`（D4）；準備時以 `git rev-parse HEAD` 確認 baseline commit 存在（本機全域 `init.templatedir` 存在，隔離後仍成功） |
| 66 | linked worktree receives Claude entrypoint | AgentsDirTests.test_066 | 同一類別依序執行；worktree 區塊所有 git 與 installer 呼叫加 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`（D4） |
| 67 | linked worktree receives Antigravity entrypoint | AgentsDirTests.test_067 | 同一類別依序執行；worktree 區塊所有 git 與 installer 呼叫加 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`（D4） |
| 68 | linked worktree profile hook uses Git hooks path | AgentsDirTests.test_068 | 同一類別依序執行；worktree 區塊所有 git 與 installer 呼叫加 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`（D4） |
| 69 | repository subdirectory rejected as install target | AgentsDirTests.test_069 | 同一類別依序執行；worktree 區塊所有 git 與 installer 呼叫加 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`（D4） |
| 70 | installer copies Claude repo-pr-agent | AgentsDirTests.test_070 | 同一類別依序執行 |
| 71 | installer copies Codex repo-pr-agent | AgentsDirTests.test_071 | 同一類別依序執行 |
| 72 | installer copies Claude repo-issue-agent | AgentsDirTests.test_072 | 同一類別依序執行 |
| 73 | installer copies Codex repo-issue-agent | AgentsDirTests.test_073 | 同一類別依序執行 |

### `test_installed_sync.sh` → `tests/installer/test_installed_sync.py`（5）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | installer runs into a fresh target | InstalledSyncTests.test_001 | 安裝在 `setUpClass` |
| 2 | installer MANAGED_FILES list is readable | InstalledSyncTests.test_002 | awk 讀 `MANAGED_FILES` 改為 Python 逐行擷取 |
| 3 | compared 138 installed files | InstalledSyncTests.test_003 | 描述含動態數量，docstring 為 `compared {…} installed files` |
| 4 | every installed file matches this repository's copy | InstalledSyncTests.test_004 | `find … \\| sort -u` 改 `os.walk`＋`set`；`cmp -s` 改位元組比較；與本 repo 工作樹唯讀比較 |
| 5 | installed executables are executable here too | InstalledSyncTests.test_005 | `[[ -x ]]` 改 `os.access(X_OK)` |

### `test_retired_cleanup.sh` → `tests/installer/test_retired_cleanup.py`（106）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | no retired entry exists | RetiredCleanupTests.test_001 | 同一類別依序執行 |
| 2 | no removal is reported | RetiredCleanupTests.test_002 | 同一類別依序執行 |
| 3 | install succeeds over modified retired entries | RetiredCleanupTests.test_003 | 同一類別依序執行 |
| 4 | modified: .claude/skills/github-issue is removed | RetiredCleanupTests.test_004 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 5 | modified: removal of .claude/skills/github-issue names repo-issue | RetiredCleanupTests.test_005 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 6 | modified: .claude/skills/github-pr is removed | RetiredCleanupTests.test_006 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 7 | modified: removal of .claude/skills/github-pr names repo-pr | RetiredCleanupTests.test_007 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 8 | modified: .claude/skills/change-review is removed | RetiredCleanupTests.test_008 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 9 | modified: removal of .claude/skills/change-review names change-design-review and change-impl-review | RetiredCleanupTests.test_009 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 10 | modified: .agents/skills/github-issue is removed | RetiredCleanupTests.test_010 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 11 | modified: removal of .agents/skills/github-issue names repo-issue | RetiredCleanupTests.test_011 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 12 | modified: .agents/skills/github-pr is removed | RetiredCleanupTests.test_012 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 13 | modified: removal of .agents/skills/github-pr names repo-pr | RetiredCleanupTests.test_013 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 14 | modified: .agents/skills/change-review is removed | RetiredCleanupTests.test_014 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 15 | modified: removal of .agents/skills/change-review names change-design-review and change-impl-review | RetiredCleanupTests.test_015 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 16 | modified: .claude/agents/github-issue-agent.md is removed | RetiredCleanupTests.test_016 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 17 | modified: removal of .claude/agents/github-issue-agent.md names repo-issue | RetiredCleanupTests.test_017 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 18 | modified: .claude/agents/github-pr-agent.md is removed | RetiredCleanupTests.test_018 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 19 | modified: removal of .claude/agents/github-pr-agent.md names repo-pr | RetiredCleanupTests.test_019 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 20 | modified: .codex/agents/github-issue-agent.toml is removed | RetiredCleanupTests.test_020 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 21 | modified: removal of .codex/agents/github-issue-agent.toml names repo-issue | RetiredCleanupTests.test_021 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 22 | modified: .codex/agents/github-pr-agent.toml is removed | RetiredCleanupTests.test_022 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 23 | modified: removal of .codex/agents/github-pr-agent.toml names repo-pr | RetiredCleanupTests.test_023 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 24 | repo-issue is installed beside the removal | RetiredCleanupTests.test_024 | 同一類別依序執行 |
| 25 | repo-pr is installed beside the removal | RetiredCleanupTests.test_025 | 同一類別依序執行 |
| 26 | change-design-review is installed beside the removal | RetiredCleanupTests.test_026 | 同一類別依序執行 |
| 27 | change-impl-review is installed beside the removal | RetiredCleanupTests.test_027 | 同一類別依序執行 |
| 28 | a second run reports no removal | RetiredCleanupTests.test_028 | 同一類別依序執行 |
| 29 | unmodified: .claude/skills/github-issue is removed | RetiredCleanupTests.test_029 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in`；`git archive \\| tar -x --strip-components=4` 照原樣執行（讀 `33d7c80^`、`6c45adc^`），缺歷史時 `skipTest`（理由同原 skip） |
| 30 | unmodified: removal of .claude/skills/github-issue names repo-issue | RetiredCleanupTests.test_030 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in`；`git archive \\| tar -x --strip-components=4` 照原樣執行（讀 `33d7c80^`、`6c45adc^`），缺歷史時 `skipTest`（理由同原 skip） |
| 31 | unmodified: .claude/skills/github-pr is removed | RetiredCleanupTests.test_031 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in`；`git archive \\| tar -x --strip-components=4` 照原樣執行（讀 `33d7c80^`、`6c45adc^`），缺歷史時 `skipTest`（理由同原 skip） |
| 32 | unmodified: removal of .claude/skills/github-pr names repo-pr | RetiredCleanupTests.test_032 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in`；`git archive \\| tar -x --strip-components=4` 照原樣執行（讀 `33d7c80^`、`6c45adc^`），缺歷史時 `skipTest`（理由同原 skip） |
| 33 | unmodified: .claude/skills/change-review is removed | RetiredCleanupTests.test_033 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in`；`git archive \\| tar -x --strip-components=4` 照原樣執行（讀 `33d7c80^`、`6c45adc^`），缺歷史時 `skipTest`（理由同原 skip） |
| 34 | unmodified: removal of .claude/skills/change-review names change-design-review and change-impl-review | RetiredCleanupTests.test_034 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in`；`git archive \\| tar -x --strip-components=4` 照原樣執行（讀 `33d7c80^`、`6c45adc^`），缺歷史時 `skipTest`（理由同原 skip） |
| 35 | unmodified: .agents/skills/github-issue is removed | RetiredCleanupTests.test_035 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in`；`git archive \\| tar -x --strip-components=4` 照原樣執行（讀 `33d7c80^`、`6c45adc^`），缺歷史時 `skipTest`（理由同原 skip） |
| 36 | unmodified: removal of .agents/skills/github-issue names repo-issue | RetiredCleanupTests.test_036 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in`；`git archive \\| tar -x --strip-components=4` 照原樣執行（讀 `33d7c80^`、`6c45adc^`），缺歷史時 `skipTest`（理由同原 skip） |
| 37 | unmodified: .agents/skills/github-pr is removed | RetiredCleanupTests.test_037 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in`；`git archive \\| tar -x --strip-components=4` 照原樣執行（讀 `33d7c80^`、`6c45adc^`），缺歷史時 `skipTest`（理由同原 skip） |
| 38 | unmodified: removal of .agents/skills/github-pr names repo-pr | RetiredCleanupTests.test_038 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in`；`git archive \\| tar -x --strip-components=4` 照原樣執行（讀 `33d7c80^`、`6c45adc^`），缺歷史時 `skipTest`（理由同原 skip） |
| 39 | unmodified: .agents/skills/change-review is removed | RetiredCleanupTests.test_039 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in`；`git archive \\| tar -x --strip-components=4` 照原樣執行（讀 `33d7c80^`、`6c45adc^`），缺歷史時 `skipTest`（理由同原 skip） |
| 40 | unmodified: removal of .agents/skills/change-review names change-design-review and change-impl-review | RetiredCleanupTests.test_040 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in`；`git archive \\| tar -x --strip-components=4` 照原樣執行（讀 `33d7c80^`、`6c45adc^`），缺歷史時 `skipTest`（理由同原 skip） |
| 41 | the linked skill and its target are kept | RetiredCleanupTests.test_041 | 同一類別依序執行 |
| 42 | the link is reported with its replacement | RetiredCleanupTests.test_042 | 同一類別依序執行 |
| 43 | the link's target is reported with its replacement | RetiredCleanupTests.test_043 | 同一類別依序執行 |
| 44 | beside a kept link: .claude/skills/github-issue is removed | RetiredCleanupTests.test_044 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 45 | beside a kept link: removal of .claude/skills/github-issue names repo-issue | RetiredCleanupTests.test_045 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 46 | the skill behind the linked root is kept | RetiredCleanupTests.test_046 | 同一類別依序執行 |
| 47 | the linked skills root is reported | RetiredCleanupTests.test_047 | 同一類別依序執行 |
| 48 | modified guidance: .claude/rules/github-handoff.md is removed | RetiredCleanupTests.test_048 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 49 | modified guidance: removal of .claude/rules/github-handoff.md names handoff guidance is retired | RetiredCleanupTests.test_049 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 50 | modified guidance: .agents/rules/github-handoff.md is removed | RetiredCleanupTests.test_050 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 51 | modified guidance: removal of .agents/rules/github-handoff.md names handoff guidance is retired | RetiredCleanupTests.test_051 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 52 | modified guidance: .claude/rules/repo-handoff.md is removed | RetiredCleanupTests.test_052 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 53 | modified guidance: removal of .claude/rules/repo-handoff.md names handoff guidance is retired | RetiredCleanupTests.test_053 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 54 | modified guidance: .agents/rules/repo-handoff.md is removed | RetiredCleanupTests.test_054 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 55 | modified guidance: removal of .agents/rules/repo-handoff.md names handoff guidance is retired | RetiredCleanupTests.test_055 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 56 | modified guidance: docs/github-handoff.md is removed | RetiredCleanupTests.test_056 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 57 | modified guidance: removal of docs/github-handoff.md names handoff guidance is retired | RetiredCleanupTests.test_057 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 58 | modified guidance: docs/diagrams/github-handoff.svg is removed | RetiredCleanupTests.test_058 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 59 | modified guidance: removal of docs/diagrams/github-handoff.svg names handoff guidance is retired | RetiredCleanupTests.test_059 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 60 | modified guidance: docs/repo-handoff.md is removed | RetiredCleanupTests.test_060 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 61 | modified guidance: removal of docs/repo-handoff.md names handoff guidance is retired | RetiredCleanupTests.test_061 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 62 | modified guidance: docs/diagrams/repo-handoff.svg is removed | RetiredCleanupTests.test_062 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 63 | modified guidance: removal of docs/diagrams/repo-handoff.svg names handoff guidance is retired | RetiredCleanupTests.test_063 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 64 | modified guidance: docs/repo-handoff/README.md is removed | RetiredCleanupTests.test_064 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 65 | modified guidance: removal of docs/repo-handoff/README.md names handoff guidance is retired | RetiredCleanupTests.test_065 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 66 | modified guidance: docs/repo-handoff/diagrams/repo-handoff.svg is removed | RetiredCleanupTests.test_066 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 67 | modified guidance: removal of docs/repo-handoff/diagrams/repo-handoff.svg names handoff guidance is retired | RetiredCleanupTests.test_067 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 68 | a file beside the retired guide is kept | RetiredCleanupTests.test_068 | 同一類別依序執行 |
| 69 | a second run reports no guidance removal | RetiredCleanupTests.test_069 | 同一類別依序執行 |
| 70 | beside a linked rule: .claude/rules/repo-handoff.md is removed | RetiredCleanupTests.test_070 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 71 | beside a linked rule: removal of .claude/rules/repo-handoff.md names handoff guidance is retired | RetiredCleanupTests.test_071 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 72 | the linked Antigravity rule and its target are kept | RetiredCleanupTests.test_072 | 同一類別依序執行 |
| 73 | the linked rule is reported | RetiredCleanupTests.test_073 | 同一類別依序執行 |
| 74 | modified identity script: scripts/github/check-identity.sh is removed | RetiredCleanupTests.test_074 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 75 | modified identity script: removal of scripts/github/check-identity.sh names no longer uses it | RetiredCleanupTests.test_075 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 76 | the emptied scripts/github and scripts are removed | RetiredCleanupTests.test_076 | 同一類別依序執行 |
| 77 | the identity script is removed | RetiredCleanupTests.test_077 | 同一類別依序執行 |
| 78 | only the emptied scripts/github is removed | RetiredCleanupTests.test_078 | 同一類別依序執行 |
| 79 | modified acceptance reference: .claude/skills/openspec-commit/references/acceptance-cases.md is removed | RetiredCleanupTests.test_079 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 80 | modified acceptance reference: removal of .claude/skills/openspec-commit/references/acceptance-cases.md names tests/acceptance/ | RetiredCleanupTests.test_080 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 81 | modified acceptance reference: .claude/skills/git-commit-writer/references/acceptance-cases.md is removed | RetiredCleanupTests.test_081 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 82 | modified acceptance reference: removal of .claude/skills/git-commit-writer/references/acceptance-cases.md names tests/acceptance/ | RetiredCleanupTests.test_082 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 83 | modified acceptance reference: .agents/skills/openspec-commit/references/acceptance-cases.md is removed | RetiredCleanupTests.test_083 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 84 | modified acceptance reference: removal of .agents/skills/openspec-commit/references/acceptance-cases.md names tests/acceptance/ | RetiredCleanupTests.test_084 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 85 | modified acceptance reference: .agents/skills/git-commit-writer/references/acceptance-cases.md is removed | RetiredCleanupTests.test_085 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 86 | modified acceptance reference: removal of .agents/skills/git-commit-writer/references/acceptance-cases.md names tests/acceptance/ | RetiredCleanupTests.test_086 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 87 | modified commit-scoped: .claude/skills/git-commit-writer/scripts/commit-scoped is removed | RetiredCleanupTests.test_087 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 88 | modified commit-scoped: removal of .claude/skills/git-commit-writer/scripts/commit-scoped names native Git | RetiredCleanupTests.test_088 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 89 | modified commit-scoped: .agents/skills/git-commit-writer/scripts/commit-scoped is removed | RetiredCleanupTests.test_089 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 90 | modified commit-scoped: removal of .agents/skills/git-commit-writer/scripts/commit-scoped names native Git | RetiredCleanupTests.test_090 | 同一類別依序執行；`removed` 表格列（每次 2 個案例，D2）；`grep -F … \\| grep -qF` 改逐行 `in` |
| 91 | a kept acceptance reference is not described as a skill | RetiredCleanupTests.test_091 | 同一類別依序執行 |
| 92 | a references directory holding other files is kept | RetiredCleanupTests.test_092 | 同一類別依序執行 |
| 93 | an emptied references directory is removed | RetiredCleanupTests.test_093 | 同一類別依序執行 |
| 94 | a same-named file in an unlisted skill is untouched | RetiredCleanupTests.test_094 | 同一類別依序執行 |
| 95 | a second run removes nothing more | RetiredCleanupTests.test_095 | 同一類別依序執行 |
| 96 | a copy beside a symlinked one is removed | RetiredCleanupTests.test_096 | 同一類別依序執行 |
| 97 | a symlink is kept | RetiredCleanupTests.test_097 | 同一類別依序執行 |
| 98 | a kept symlink is reported | RetiredCleanupTests.test_098 | 同一類別依序執行 |
| 99 | a symlink target is untouched | RetiredCleanupTests.test_099 | 同一類別依序執行 |
| 100 | installer completes with symlinked ancestors | RetiredCleanupTests.test_100 | 同一類別依序執行 |
| 101 | a file behind a symlinked references directory is untouched | RetiredCleanupTests.test_101 | 同一類別依序執行；`shasum` 改 `sha_of` |
| 102 | the symlinked references directory is kept | RetiredCleanupTests.test_102 | 同一類別依序執行 |
| 103 | a symlinked references directory is reported | RetiredCleanupTests.test_103 | 同一類別依序執行 |
| 104 | a file behind a symlinked skills root is untouched | RetiredCleanupTests.test_104 | 同一類別依序執行；`shasum` 改 `sha_of` |
| 105 | the symlinked skills root is kept | RetiredCleanupTests.test_105 | 同一類別依序執行 |
| 106 | a symlinked skills root is reported | RetiredCleanupTests.test_106 | 同一類別依序執行 |

### `test_tdd_enforcement.sh` → `tests/installer/test_tdd_enforcement.py`（6）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | OpenSpec playbook installed exactly | TddEnforcementTests.test_001 | 安裝在 `setUpClass`；`cmp -s` 改 `filecmp.cmp(shallow=False)` |
| 2 | OpenSpec playbook refreshed on reinstall | TddEnforcementTests.test_002 | 本方法覆寫 playbook 後重新安裝 |
| 3 | Claude receives thin entrypoint | TddEnforcementTests.test_003 | 安裝在 `setUpClass`；`cmp -s` 改 `filecmp.cmp(shallow=False)` |
| 4 | Antigravity receives identical thin entrypoint | TddEnforcementTests.test_004 | 安裝在 `setUpClass`；`cmp -s` 改 `filecmp.cmp(shallow=False)` |
| 5 | installed AGENTS.md keeps portable pointer | TddEnforcementTests.test_005 | 邊界案例保留（installer 自己讀這個字串）；`grep -Fq` 改 `in` |
| 6 | installer does not invent .codex/rules | TddEnforcementTests.test_006 | 安裝在 `setUpClass`；`cmp -s` 改 `filecmp.cmp(shallow=False)` |

### `test_mutation_skills.sh` → `tests/installer/test_mutation_skills.py`（59）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | node profile installs | MutationSkillsTests.test_001 | 同一類別依序執行；`assert_profile` 的安裝在本方法，本列與其後 10 列以表格逐列建立（D2）；假 `npx` 記錄 argv、cwd，`PATH=$FAKE_BIN:/usr/bin:/bin` |
| 2 | node uses testland/qa | MutationSkillsTests.test_002 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 3 | node installs one runner | MutationSkillsTests.test_003 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 4 | node installs triage once | MutationSkillsTests.test_004 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 5 | node selects Claude Code | MutationSkillsTests.test_005 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 6 | node selects Codex | MutationSkillsTests.test_006 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 7 | node selects Antigravity | MutationSkillsTests.test_007 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 8 | node installs non-interactively | MutationSkillsTests.test_008 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 9 | node stays project-local | MutationSkillsTests.test_009 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 10 | node keeps link mode | MutationSkillsTests.test_010 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 11 | node runs skills CLI in target | MutationSkillsTests.test_011 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count`；cwd 與 `pwd -P` 的 target 比較 |
| 12 | python profile installs | MutationSkillsTests.test_012 | 同一類別依序執行；`assert_profile` 的安裝在本方法，本列與其後 10 列以表格逐列建立（D2）；假 `npx` 記錄 argv、cwd，`PATH=$FAKE_BIN:/usr/bin:/bin` |
| 13 | python uses testland/qa | MutationSkillsTests.test_013 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 14 | python installs one runner | MutationSkillsTests.test_014 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 15 | python installs triage once | MutationSkillsTests.test_015 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 16 | python selects Claude Code | MutationSkillsTests.test_016 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 17 | python selects Codex | MutationSkillsTests.test_017 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 18 | python selects Antigravity | MutationSkillsTests.test_018 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 19 | python installs non-interactively | MutationSkillsTests.test_019 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 20 | python stays project-local | MutationSkillsTests.test_020 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 21 | python keeps link mode | MutationSkillsTests.test_021 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count` |
| 22 | python runs skills CLI in target | MutationSkillsTests.test_022 | 同一類別依序執行；`assert_profile` 表格列；`grep -Fq`／`grep -oF \\| wc -l` 改 `in`／逐行 `str.count`；cwd 與 `pwd -P` 的 target 比較 |
| 23 | multiple profiles install | MutationSkillsTests.test_023 | 同一類別依序執行 |
| 24 | multi-profile installs stryker-mutation once | MutationSkillsTests.test_024 | 同一類別依序執行 |
| 25 | multi-profile installs mutmut-mutation once | MutationSkillsTests.test_025 | 同一類別依序執行 |
| 26 | multi-profile installs triage once | MutationSkillsTests.test_026 | 同一類別依序執行 |
| 27 | common-only install succeeds | MutationSkillsTests.test_027 | 同一類別依序執行 |
| 28 | common-only skips npx | MutationSkillsTests.test_028 | 同一類別依序執行 |
| 29 | playbook propagates as managed doc | MutationSkillsTests.test_029 | 同一類別依序執行 |
| 30 | protocol propagates as managed doc | MutationSkillsTests.test_030 | 同一類別依序執行 |
| 31 | ruby is rejected | MutationSkillsTests.test_031 | 同一類別依序執行 |
| 32 | ruby reports an unknown profile | MutationSkillsTests.test_032 | 同一類別依序執行 |
| 33 | ruby lists supported profiles | MutationSkillsTests.test_033 | 同一類別依序執行 |
| 34 | ruby stops before install | MutationSkillsTests.test_034 | 同一類別依序執行 |
| 35 | jvm is rejected | MutationSkillsTests.test_035 | 同一類別依序執行 |
| 36 | jvm reports an unknown profile | MutationSkillsTests.test_036 | 同一類別依序執行 |
| 37 | jvm lists supported profiles | MutationSkillsTests.test_037 | 同一類別依序執行 |
| 38 | jvm stops before install | MutationSkillsTests.test_038 | 同一類別依序執行 |
| 39 | dotnet is rejected | MutationSkillsTests.test_039 | 同一類別依序執行 |
| 40 | dotnet reports an unknown profile | MutationSkillsTests.test_040 | 同一類別依序執行 |
| 41 | dotnet lists supported profiles | MutationSkillsTests.test_041 | 同一類別依序執行 |
| 42 | dotnet stops before install | MutationSkillsTests.test_042 | 同一類別依序執行 |
| 43 | missing npx fails | MutationSkillsTests.test_043 | 同一類別依序執行；受限 PATH（`restricted_bin`：git dirname basename mkdir rsync cp mktemp grep mv find chmod rm）以 `/bin/bash` 執行，找得到 bash 與 rsync |
| 44 | missing npx prints replay command | MutationSkillsTests.test_044 | 同一類別依序執行 |
| 45 | skills CLI failure propagates | MutationSkillsTests.test_045 | 同一類別依序執行；`NPX_EXIT_CODE=42` |
| 46 | skills CLI failure prints replay command | MutationSkillsTests.test_046 | 同一類別依序執行 |
| 47 | .claude removes mutation-setup | MutationSkillsTests.test_047 | 同一類別依序執行；原 l.160 只在失敗時印出的 cleanup 安裝檢查（緊接其後就是本案例）在本方法 |
| 48 | .claude removes mutation-check | MutationSkillsTests.test_048 | 同一類別依序執行 |
| 49 | .claude preserves user skill | MutationSkillsTests.test_049 | 同一類別依序執行 |
| 50 | .agents removes mutation-setup | MutationSkillsTests.test_050 | 同一類別依序執行 |
| 51 | .agents removes mutation-check | MutationSkillsTests.test_051 | 同一類別依序執行 |
| 52 | .agents preserves user skill | MutationSkillsTests.test_052 | 同一類別依序執行 |
| 53 | mutation install with linked legacy paths succeeds | MutationSkillsTests.test_053 | 同一類別依序執行 |
| 54 | reports ancestor of mutation-setup | MutationSkillsTests.test_054 | 同一類別依序執行 |
| 55 | reports ancestor of mutation-check | MutationSkillsTests.test_055 | 同一類別依序執行 |
| 56 | reports linked mutation-setup | MutationSkillsTests.test_056 | 同一類別依序執行 |
| 57 | mutation links and their contents are retained | MutationSkillsTests.test_057 | 同一類別依序執行；`readlink` 改 `os.readlink` |
| 58 | ordinary mutation-check still retires | MutationSkillsTests.test_058 | 同一類別依序執行 |
| 59 | manual mutation decisions remain readable | MutationSkillsTests.test_059 | 同一類別依序執行 |

### `test_change_impl_review.sh` → `tests/installer/test_change_impl_review.py`（21）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | change-impl-review reaches both skill directories | InstallationTests.test_001 | `InstallationTests`，安裝在 `setUpClass`；`diff -r` 照原樣呼叫 |
| 2 | change-design-review reaches both skill directories | InstallationTests.test_002 | `InstallationTests`，安裝在 `setUpClass`；`diff -r` 照原樣呼叫 |
| 3 | a second install refreshes the examples | InstallationTests.test_003 | `InstallationTests`，安裝在 `setUpClass`；`diff -r` 照原樣呼叫 |
| 4 | unrelated skills are untouched | InstallationTests.test_004 | `InstallationTests`，安裝在 `setUpClass`；`diff -r` 照原樣呼叫 |
| 5 | roles.yaml that calls change-review is reported with change-impl-review and left unchanged | RolePromptTests.test_005 | `RolePromptTests`，`grep -F` 改 `in` |
| 6 | roles.yaml calling $change-review is reported and left unchanged | RolePromptTests.test_006 | `RolePromptTests`，`grep -F` 改 `in` |
| 7 | roles.yaml calling /change-review is reported and left unchanged | RolePromptTests.test_007 | `RolePromptTests`，`grep -F` 改 `in`；目錄名照 `tr -c 'a-z' 'x' <<<` 產生（含結尾換行），與 #6 相撞、沿用同一目錄，照原樣 |
| 8 | roles.yaml calling /skill:change-review is reported and left unchanged | RolePromptTests.test_008 | `RolePromptTests`，`grep -F` 改 `in` |
| 9 | roles.yaml calling /skill:change-impl-review gives no earlier-name warning | RolePromptTests.test_009 | `RolePromptTests`，`grep -F` 改 `in` |
| 10 | roles.yaml calling $change-review-extra gives no earlier-name warning | RolePromptTests.test_010 | `RolePromptTests`，`grep -F` 改 `in` |
| 11 | roles.yaml calling /skill:change-reviewer gives no earlier-name warning | RolePromptTests.test_011 | `RolePromptTests`，`grep -F` 改 `in` |
| 12 | a shipped earlier review prompt renamed only (line 35) is reported as missing the report directory and {report} | RolePromptTests.test_012 | `RolePromptTests`，`grep -F` 改 `in`；`grep -A2` 改 `window()`；讀 `a86fcfa` 的歷史 |
| 13 | a shipped earlier review prompt renamed only (line 75) is reported as missing the report directory and {report} | RolePromptTests.test_013 | `RolePromptTests`，`grep -F` 改 `in`；`grep -A2` 改 `window()`；讀 `a86fcfa` 的歷史 |
| 14 | an earlier name only in a comment gives no warning | RolePromptTests.test_014 | `RolePromptTests`，`grep -F` 改 `in` |
| 15 | another role's prompt mentioning change-impl-review gives no missing-part warning | RolePromptTests.test_015 | `RolePromptTests`，`grep -F` 改 `in` |
| 16 | the missing-part warning says how to convert the example for each tool | RolePromptTests.test_016 | `RolePromptTests`，`grep -F` 改 `in`；`grep -A4` 改 `window()` |
| 17 | an unreadable roles.yaml is reported as not checked, the install completes and the file is untouched | RolePromptTests.test_017 | `RolePromptTests`，`grep -F` 改 `in`；`ls -l \\| cut -c1-10` 改 `stat.filemode`；`chmod 644` 在 `finally` 還原 |
| 18 | a named-pipe roles.yaml is not read: one warning, the install completes within 30 s, the pipe stays | RolePromptTests.test_018 | `RolePromptTests`，`grep -F` 改 `in`；輪詢＋killtree 改 `Popen(start_new_session=True)` 與 `communicate(timeout=30)`，逾時以 `killpg` 殺整個行程群組（D4） |
| 19 | an earlier review call is still reported when a 1 MiB prompt follows it | RolePromptTests.test_019 | `RolePromptTests`，`grep -F` 改 `in` |
| 20 | a review prompt copied from the example gives no warning | RolePromptTests.test_020 | `RolePromptTests`，`grep -F` 改 `in` |
| 21 | without roles.yaml there is no warning and the example uses change-impl-review | RolePromptTests.test_021 | `RolePromptTests`，`grep -F` 改 `in`；`grep -qE '(\$\\|/)change-review'` 改 `re.search`；邊界案例保留（handoff runtime 會讀 roles.yaml） |

### `test_work_items.sh` → `tests/installer/test_work_items.py`（55）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | first install creates work-items/AGENTS.md byte-identical | WorkItemsTests.test_001 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 2 | re-install overwrites a locally edited managed file | WorkItemsTests.test_002 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 3 | managed docs still delivered | WorkItemsTests.test_003 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 4 | seed docs still delivered | WorkItemsTests.test_004 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 5 | existing AGENTS.md untouched | WorkItemsTests.test_005 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 6 | existing CLAUDE.md untouched | WorkItemsTests.test_006 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 7 | existing record content untouched | WorkItemsTests.test_007 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 8 | no file added or removed inside WI-*/ | WorkItemsTests.test_008 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 9 | rule appended once to an existing .gitignore | WorkItemsTests.test_009 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 10 | pre-existing lines preserved in order | WorkItemsTests.test_010 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 11 | exactly one rule line after two runs | WorkItemsTests.test_011 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 12 | existing versioned equivalent rule is not duplicated | WorkItemsTests.test_012 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；`wi_view`（兩段 awk）改 Python：去掉 handoff 忽略區塊的兩行與結尾空行 |
| 13 | missing .gitignore is created with the rule | WorkItemsTests.test_013 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 14 | untracked record resolves as ignored | WorkItemsTests.test_014 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 15 | convention file stays trackable | WorkItemsTests.test_015 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 16 | git add -A stages no record | WorkItemsTests.test_016 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；`git diff --cached --name-only \\| grep -q` 改逐行 `re.search` |
| 17 | parent-level rule reported | WorkItemsTests.test_017 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 18 | parent-level case does not claim protection | WorkItemsTests.test_018 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 19 | negation reported with path and responsible rule | WorkItemsTests.test_019 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；`grep -qE` 改 `re.search` |
| 20 | negation case appends no duplicate rule | WorkItemsTests.test_020 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 21 | tracked record reported | WorkItemsTests.test_021 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 22 | installer leaves the Git index unmodified | WorkItemsTests.test_022 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 23 | info/exclude effect still gets the versioned rule | WorkItemsTests.test_023 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 24 | repository-local exclude file not edited | WorkItemsTests.test_024 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 25 | personal excludesFile effect still gets the versioned rule | WorkItemsTests.test_025 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；`GIT_CONFIG_GLOBAL` 指向本案例的設定檔，照原樣隔離 |
| 26 | personal Git configuration not changed | WorkItemsTests.test_026 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；`GIT_CONFIG_GLOBAL` 指向本案例的設定檔，照原樣隔離 |
| 27 | versioned rule alone supplies the effect | WorkItemsTests.test_027 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 28 | versioned rule alone keeps records out of staging | WorkItemsTests.test_028 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；`git diff --cached --name-only \\| grep -q` 改逐行 `re.search` |
| 29 | rules entry reaches .claude/rules and the .agents/rules mirror | WorkItemsTests.test_029 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 30 | every protocol reference ships into the target | WorkItemsTests.test_030 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；邊界案例保留（protocol 提到的文件是否送達）；`grep -oE` 改逐行 `re.finditer` |
| 31 | install leaves a target CLAUDE.md byte-identical | WorkItemsTests.test_031 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 32 | complete chain is confirmed | WorkItemsTests.test_032 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 33 | broken first link reported | WorkItemsTests.test_033 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 34 | report names the examined file | WorkItemsTests.test_034 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；BRE `grep -q `AGENTS.md`` 改 `re.search`（`.` 仍為任意字元） |
| 35 | report states the pointer section to add | WorkItemsTests.test_035 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 36 | project AGENTS.md left byte-identical | WorkItemsTests.test_036 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 37 | broken chain is not reported as confirmed | WorkItemsTests.test_037 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 38 | provider rules installed yet chain still reported broken | WorkItemsTests.test_038 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 39 | override file is the one examined | WorkItemsTests.test_039 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；BRE `grep -q `AGENTS.override.md`` 改 `re.search`（`.` 仍為任意字元） |
| 40 | override case reported broken | WorkItemsTests.test_040 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 41 | no project-owned instruction file modified | WorkItemsTests.test_041 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 42 | undeterminable root instruction reported unverified | WorkItemsTests.test_042 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 43 | per-record exception reported with the concrete path | WorkItemsTests.test_043 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 44 | per-record exception does not claim protection | WorkItemsTests.test_044 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 45 | report names the rule source and line | WorkItemsTests.test_045 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；`grep -qE` 改 `re.search` |
| 46 | user exception is not rewritten | WorkItemsTests.test_046 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；`wi_view`（兩段 awk）改 Python：去掉 handoff 忽略區塊的兩行與結尾空行 |
| 47 | staging of the exempt record is a reported gap, not a silent pass | WorkItemsTests.test_047 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；`git diff --cached --name-only \\| grep -q` 改逐行 `re.search` |
| 48 | per-file exception reported (top-level file) | WorkItemsTests.test_048 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；BRE `grep -q `context.md`` 改 `re.search`（`.` 仍為任意字元） |
| 49 | per-file exception reported (nested file) | WorkItemsTests.test_049 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；BRE `grep -q `agents/note.md`` 改 `re.search`（`.` 仍為任意字元） |
| 50 | per-file exception does not claim protection | WorkItemsTests.test_050 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 51 | report names the file-specific rule that wins | WorkItemsTests.test_051 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；`grep -qE` 改 `re.search` |
| 52 | per-file exception is not rewritten | WorkItemsTests.test_052 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；`wi_view`（兩段 awk）改 Python：去掉 handoff 忽略區塊的兩行與結尾空行 |
| 53 | subtree-equivalent versioned rule is not duplicated | WorkItemsTests.test_053 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；`wi_view`（兩段 awk）改 Python：去掉 handoff 忽略區塊的兩行與結尾空行 |
| 54 | subtree-equivalent rule counts as protection in effect | WorkItemsTests.test_054 | 同一類別依序執行；target 以 `new_target(user=True)` 建立 |
| 55 | targets are created under the single cleanup root | WorkItemsTests.test_055 | 同一類別依序執行；target 以 `new_target(user=True)` 建立；依 D2 改為檢查本類別建立的所有 target 都在 Sandbox 根目錄下 |

# Coverage: repo Bash 測試 → `tests/repo/`

`baseline.txt` 是 design D5 刪除措辭斷言後，逐檔執行 `bash tests/test_<name>.sh` 的完整輸出（2026-12-04，macOS，
全部通過、0 個 skip）：`repo_handoff` 298、`repo_resolver` 236、`repo_pr_publication` 29、`queue_next` 11、
`template_copies` 11 個 `ok`，`trailer` 1 個 `✓`（遇錯即停，涵蓋下表的 18 個具名斷言）。

下表依檔案與基準輸出順序逐列對應：完整描述（`trailer` 為斷言名稱）、方法 ID（`類別.方法`，模組為
`tests/repo/test_<name>.py`），以及只在失敗時印出的檢查歸屬、BRE 與非字面比較的改寫。

## D5 刪除的措辭斷言

| 原位置 | 項目 | 理由 |
|---|---|---|
| `test_repo_handoff.sh` l.757–764 | 「installed skill, agent and protocol agree on progress comments」（NRS-6.2） | 整個案例都是 `grep -qF` 文件措辭，不檢查行為 |
| `test_repo_handoff.sh` l.766–772 | 「installed skill, agent and protocol agree on fix reports」（NRS-6.3） | 同上 |
| `test_template_copies.sh` l.35 | review-identity 區塊內的標記註解文字 `keep identical in repo-pr, change-design-review and change-impl-review` | 只檢查註解措辭；同案例的三份位元相同比對保留 |

## 各檔共通的改寫

- `run()`、`res()` 的輸出去掉結尾換行，對應 `$(...)`；需要逐位元比較的地方（`trailer` 的 `diff`、`-s`）直接比較原始輸出。
- `grep -F` 改 `in`；BRE／ERE 改 `re`，逐列寫在備註。
- 只在失敗時印出的檢查，若在 helper（`expect`、`hc`、`ic`、`pcase`、`f01`、`mixed`、`run_qn` 等）裡，檢查的是該 helper
  這一次執行的結果，所以放在執行它的那個方法裡；helper 以外、獨立寫在案例之間的，依 design D2 放進緊接其後的案例。
- `repo_resolver`：`res`、`expect`、`hc`、`ic`、`pcase` 的每次執行都在同一個方法裡做原本的「repo 與設定未變（`state`）、
  設定檔未變（`snap`）、沒有啟動假程式、30 秒內結束」檢查。perl `alarm` 照搬；被訊號結束時 Python 的負值 returncode
  換成 shell 的 128+n，`RC != 142` 的判斷不變。`state`／`snap` 的 `find | sort`、`cksum` 改為 Python（只做前後比較）。
- `repo_handoff`：獨立寫在案例之間的只在失敗時印出檢查以 `case.after` 登記，在下一個案例的方法開頭執行；它失敗時
  該案例仍照常執行自己的準備步驟（後續案例依賴它），最後一併回報。各列備註寫出原行號。`shipped_at` 照原方式讀取本 repo
  `main` 的歷史（結果快取，只讀）。

## 完整性檢查

2026-12-04，`python3 -I -B -m unittest discover -s tests/repo -v`：603 個方法、exit 0、0 個 skip（與基準相同）。
`baseline.txt` 的 603 個案例（`trailer` 為 18 個斷言名稱）逐一以描述比對 docstring：每個恰好對應一個方法、結果 ok，
沒有多出的方法。`repo_pr_publication` 第 21–23 列的描述含當次 commit SHA，比對時把 40 位 SHA 換成 `<sha>`。

## 因果檢查

每個新測試檔各做一次：暫時改壞受測條件，確認對應測試失敗，再還原（`git diff` 為空）。

| 測試檔 | 暫時的改動 | 失敗的測試 |
|---|---|---|
| `test_trailer.py` | `git-commit-writer/scripts/trailer`：'noreply@openai.com' -> 'noreply@openai.org' | `test_002`, `test_015`, `test_016` |
| `test_template_copies.py` | `change-impl-review/SKILL.md` review-identity 區塊第 2 行末尾加 ' X' | `test_002` |
| `test_queue_next.py` | `repo-issue/scripts/queue-next`：'takeable.sort(key=lambda x: x["number"])' -> 'key=lambda x: str(x["number"])' | `test_002` |
| `test_repo_pr_publication.py` | `repo-pr/references/create.md`：'git commit --cleanup=verbatim -m' -> 'git commit -m'（文件中的指令被實際執行，`core.commentChar A` 吃掉 `AI-Assisted-By`） | `test_002` |
| `test_repo_resolver.py` | `shared-scripts/resolve-repo` l.271：去掉 `\|\| "$h" == *.ghe.com` | `test_115` |
| `test_repo_handoff.py` | `scripts/skills/install.sh` l.274：'$link is a symlink.' -> '$link is a link.' | `test_038`, `test_041`, `test_044`；承接檢查另使 `test_145`、`test_156`、`test_167`–`test_174`、`test_179`–`test_190` 失敗 |

<!-- rows -->

### `test_repo_handoff.sh` → `tests/repo/test_repo_handoff.py`（298）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | template no longer ships scripts/github/check-identity.sh | RepoHandoffTests.test_001 |  |
| 2 | fresh install omits .claude/rules/github-handoff.md | RepoHandoffTests.test_002 |  |
| 3 | fresh install omits .agents/rules/github-handoff.md | RepoHandoffTests.test_003 |  |
| 4 | fresh install omits .claude/rules/repo-handoff.md | RepoHandoffTests.test_004 |  |
| 5 | fresh install omits .agents/rules/repo-handoff.md | RepoHandoffTests.test_005 |  |
| 6 | fresh install omits docs/github-handoff.md | RepoHandoffTests.test_006 |  |
| 7 | fresh install omits docs/diagrams/github-handoff.svg | RepoHandoffTests.test_007 |  |
| 8 | fresh install omits docs/repo-handoff.md | RepoHandoffTests.test_008 |  |
| 9 | fresh install omits docs/diagrams/repo-handoff.svg | RepoHandoffTests.test_009 |  |
| 10 | fresh install omits docs/repo-handoff/README.md | RepoHandoffTests.test_010 |  |
| 11 | fresh install omits docs/repo-handoff/diagrams/repo-handoff.svg | RepoHandoffTests.test_011 |  |
| 12 | fresh install delivers .claude/skills/repo-issue | RepoHandoffTests.test_012 |  |
| 13 | fresh install delivers .agents/skills/repo-issue | RepoHandoffTests.test_013 |  |
| 14 | fresh install delivers .claude/skills/repo-pr | RepoHandoffTests.test_014 |  |
| 15 | fresh install delivers .agents/skills/repo-pr | RepoHandoffTests.test_015 |  |
| 16 | fresh install delivers .claude/skills/change-design-review | RepoHandoffTests.test_016 |  |
| 17 | fresh install delivers .agents/skills/change-design-review | RepoHandoffTests.test_017 |  |
| 18 | fresh install delivers .claude/skills/change-impl-review | RepoHandoffTests.test_018 |  |
| 19 | fresh install delivers .agents/skills/change-impl-review | RepoHandoffTests.test_019 |  |
| 20 | fresh install delivers .claude/agents/repo-issue-agent.md | RepoHandoffTests.test_020 |  |
| 21 | fresh install delivers .codex/agents/repo-issue-agent.toml | RepoHandoffTests.test_021 |  |
| 22 | fresh install delivers .claude/agents/repo-pr-agent.md | RepoHandoffTests.test_022 |  |
| 23 | fresh install delivers .codex/agents/repo-pr-agent.toml | RepoHandoffTests.test_023 |  |
| 24 | first install delivers docs/agent-protocol.md | RepoHandoffTests.test_024 |  |
| 25 | first install delivers docs/openspec-workflow.md | RepoHandoffTests.test_025 |  |
| 26 | fresh install does not deliver the retired script | RepoHandoffTests.test_026 |  |
| 27 | re-install refreshes edited docs/agent-protocol.md | RepoHandoffTests.test_027 |  |
| 28 | re-install refreshes edited docs/openspec-workflow.md | RepoHandoffTests.test_028 |  |
| 29 | a further install is idempotent | RepoHandoffTests.test_029 | `shasum` 改 `hashlib.sha1` |
| 30 | unrelated scripts, diagrams, Work Items and credential config preserved | RepoHandoffTests.test_030 |  |
| 31 | installer output carries no credential configuration | RepoHandoffTests.test_031 | BRE `grep -q` 改 `re.search` |
| 32 | unmodified legacy script is removed | RepoHandoffTests.test_032 |  |
| 33 | neighbouring project script survives the removal | RepoHandoffTests.test_033 |  |
| 34 | removal is reported | RepoHandoffTests.test_034 | BRE `grep -q "removed retired $LEGACY"` 改 `re.search`（`.` 仍為任意字元） |
| 35 | both empty identity script parents are removed | RepoHandoffTests.test_035 |  |
| 36 | identity symlink at scripts keeps its target | RepoHandoffTests.test_036 | 含原 l.117（安裝成功，只在失敗時印出）；`readlink` 改 `os.readlink` |
| 37 | identity symlink at scripts preserves destination bytes | RepoHandoffTests.test_037 |  |
| 38 | identity symlink at scripts is reported | RepoHandoffTests.test_038 |  |
| 39 | identity symlink at scripts/github keeps its target | RepoHandoffTests.test_039 | 含原 l.117（安裝成功，只在失敗時印出）；`readlink` 改 `os.readlink` |
| 40 | identity symlink at scripts/github preserves destination bytes | RepoHandoffTests.test_040 |  |
| 41 | identity symlink at scripts/github is reported | RepoHandoffTests.test_041 |  |
| 42 | identity symlink at scripts/github/check-identity.sh keeps its target | RepoHandoffTests.test_042 | 含原 l.117（安裝成功，只在失敗時印出）；`readlink` 改 `os.readlink` |
| 43 | identity symlink at scripts/github/check-identity.sh preserves destination bytes | RepoHandoffTests.test_043 |  |
| 44 | identity symlink at scripts/github/check-identity.sh is reported | RepoHandoffTests.test_044 |  |
| 45 | symlink to scripts/github/check-identity.sh keeps its exact destination | RepoHandoffTests.test_045 | 含原 l.139（安裝成功）；`readlink` 改 `os.readlink` |
| 46 | symlink to scripts/github/check-identity.sh keeps the shipped identity bytes | RepoHandoffTests.test_046 |  |
| 47 | warning identifies scripts/github/check-identity.sh and .claude/agents/git-commit-writer.md for scripts/github/check-identity.sh | RepoHandoffTests.test_047 |  |
| 48 | symlink to scripts/github keeps its exact destination | RepoHandoffTests.test_048 | 含原 l.139（安裝成功）；`readlink` 改 `os.readlink` |
| 49 | referenced scripts/github directory survives | RepoHandoffTests.test_049 |  |
| 50 | ordinary identity script inside the referenced directory is removed | RepoHandoffTests.test_050 |  |
| 51 | warning identifies scripts/github and .claude/agents/git-commit-writer.md for scripts/github | RepoHandoffTests.test_051 |  |
| 52 | symlink to scripts/github/CHECK-IDENTITY.SH keeps its exact destination | RepoHandoffTests.test_052 | 含原 l.139（安裝成功）；`readlink` 改 `os.readlink` |
| 53 | symlink to scripts/github/CHECK-IDENTITY.SH keeps the shipped identity bytes | RepoHandoffTests.test_053 |  |
| 54 | warning identifies scripts/github/check-identity.sh and .claude/agents/git-commit-writer.md for scripts/github/CHECK-IDENTITY.SH | RepoHandoffTests.test_054 |  |
| 55 | installer succeeds with hardlinked cleanup paths | RepoHandoffTests.test_055 |  |
| 56 | hardlinked cleanup path .claude/agents/doc-updater.md is removed | RepoHandoffTests.test_056 |  |
| 57 | hardlinked cleanup path .agents/rules/openspec-commits.md is removed | RepoHandoffTests.test_057 |  |
| 58 | hardlinked cleanup path scripts/github/check-identity.sh is removed | RepoHandoffTests.test_058 |  |
| 59 | hardlinked cleanup path openspec/.entropy-state is removed | RepoHandoffTests.test_059 |  |
| 60 | symlink to the kept hardlink name keeps its exact destination | RepoHandoffTests.test_060 | 含原 l.139（安裝成功）；`readlink` 改 `os.readlink` |
| 61 | symlink to the kept hardlink name keeps the shipped bytes | RepoHandoffTests.test_061 |  |
| 62 | no dependency warning for distinct hardlink names | RepoHandoffTests.test_062 |  |
| 63 | r04/F-01 C scripts/github/check-identity.sh via checK-identity.sh installer succeeds | RepoHandoffTests.test_063 | 別名中的 K 是 U+212A KELVIN SIGN，與原檔相同 |
| 64 | r04/F-01 C scripts/github/check-identity.sh via checK-identity.sh keeps the exact link target | RepoHandoffTests.test_064 |  |
| 65 | r04/F-01 C scripts/github/check-identity.sh via checK-identity.sh keeps the linked bytes | RepoHandoffTests.test_065 |  |
| 66 | r04/F-01 C scripts/github/check-identity.sh via checK-identity.sh keeps the cleanup entry | RepoHandoffTests.test_066 |  |
| 67 | r04/F-01 C scripts/github/check-identity.sh via checK-identity.sh warning names scripts/github/check-identity.sh and .claude/agents/git-commit-writer.md | RepoHandoffTests.test_067 |  |
| 68 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh installer succeeds | RepoHandoffTests.test_068 |  |
| 69 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh keeps the exact link target | RepoHandoffTests.test_069 |  |
| 70 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh keeps the linked bytes | RepoHandoffTests.test_070 |  |
| 71 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh keeps the cleanup entry | RepoHandoffTests.test_071 |  |
| 72 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh warning names scripts/github/check-identity.sh and .claude/agents/git-commit-writer.md | RepoHandoffTests.test_072 |  |
| 73 | r04/F-01 en_US.UTF-8 scripts/github/check-identity.sh via check-identity.ſh installer succeeds | RepoHandoffTests.test_073 |  |
| 74 | r04/F-01 en_US.UTF-8 scripts/github/check-identity.sh via check-identity.ſh keeps the exact link target | RepoHandoffTests.test_074 |  |
| 75 | r04/F-01 en_US.UTF-8 scripts/github/check-identity.sh via check-identity.ſh keeps the linked bytes | RepoHandoffTests.test_075 |  |
| 76 | r04/F-01 en_US.UTF-8 scripts/github/check-identity.sh via check-identity.ſh keeps the cleanup entry | RepoHandoffTests.test_076 |  |
| 77 | r04/F-01 en_US.UTF-8 scripts/github/check-identity.sh via check-identity.ſh warning names scripts/github/check-identity.sh and .claude/agents/git-commit-writer.md | RepoHandoffTests.test_077 |  |
| 78 | r04/F-01 C .claude/rules/openspec-commits.md via openspec-commitſ.md installer succeeds | RepoHandoffTests.test_078 |  |
| 79 | r04/F-01 C .claude/rules/openspec-commits.md via openspec-commitſ.md keeps the exact link target | RepoHandoffTests.test_079 |  |
| 80 | r04/F-01 C .claude/rules/openspec-commits.md via openspec-commitſ.md keeps the linked bytes | RepoHandoffTests.test_080 |  |
| 81 | r04/F-01 C .claude/rules/openspec-commits.md via openspec-commitſ.md keeps the cleanup entry | RepoHandoffTests.test_081 |  |
| 82 | r04/F-01 C .claude/rules/openspec-commits.md via openspec-commitſ.md warning names .claude/rules/openspec-commits.md and .claude/agents/git-commit-writer.md | RepoHandoffTests.test_082 |  |
| 83 | r04/F-01 C .agents/rules/openspec-commits.md via openspec-commitſ.md installer succeeds | RepoHandoffTests.test_083 |  |
| 84 | r04/F-01 C .agents/rules/openspec-commits.md via openspec-commitſ.md keeps the exact link target | RepoHandoffTests.test_084 |  |
| 85 | r04/F-01 C .agents/rules/openspec-commits.md via openspec-commitſ.md keeps the linked bytes | RepoHandoffTests.test_085 |  |
| 86 | r04/F-01 C .agents/rules/openspec-commits.md via openspec-commitſ.md keeps the cleanup entry | RepoHandoffTests.test_086 |  |
| 87 | r04/F-01 C .agents/rules/openspec-commits.md via openspec-commitſ.md warning names .agents/rules/openspec-commits.md and .claude/agents/git-commit-writer.md | RepoHandoffTests.test_087 |  |
| 88 | r04/F-01 C openspec/.entropy-state via .entropy-ſtate installer succeeds | RepoHandoffTests.test_088 |  |
| 89 | r04/F-01 C openspec/.entropy-state via .entropy-ſtate keeps the exact link target | RepoHandoffTests.test_089 |  |
| 90 | r04/F-01 C openspec/.entropy-state via .entropy-ſtate keeps the linked bytes | RepoHandoffTests.test_090 |  |
| 91 | r04/F-01 C openspec/.entropy-state via .entropy-ſtate keeps the cleanup entry | RepoHandoffTests.test_091 |  |
| 92 | r04/F-01 C openspec/.entropy-state via .entropy-ſtate warning names openspec/.entropy-state and .claude/agents/git-commit-writer.md | RepoHandoffTests.test_092 |  |
| 93 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh (sibling hardlink) installer succeeds | RepoHandoffTests.test_093 |  |
| 94 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh (sibling hardlink) keeps the exact link target | RepoHandoffTests.test_094 |  |
| 95 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh (sibling hardlink) keeps the linked bytes | RepoHandoffTests.test_095 |  |
| 96 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh (sibling hardlink) keeps the cleanup entry | RepoHandoffTests.test_096 |  |
| 97 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh (sibling hardlink) preserves the distinct hardlink | RepoHandoffTests.test_097 |  |
| 98 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh (sibling hardlink) warning names scripts/github/check-identity.sh and .claude/agents/git-commit-writer.md | RepoHandoffTests.test_098 |  |
| 99 | r04/F-01 C scripts/github/check-identity.sh via local-noteſ.sh (referent hardlink) installer succeeds | RepoHandoffTests.test_099 |  |
| 100 | r04/F-01 C scripts/github/check-identity.sh via local-noteſ.sh (referent hardlink) keeps the exact link target | RepoHandoffTests.test_100 |  |
| 101 | r04/F-01 C scripts/github/check-identity.sh via local-noteſ.sh (referent hardlink) keeps the linked bytes | RepoHandoffTests.test_101 |  |
| 102 | r04/F-01 C scripts/github/check-identity.sh via local-noteſ.sh (referent hardlink) removes the separate cleanup name | RepoHandoffTests.test_102 |  |
| 103 | r04/F-01 C scripts/github/check-identity.sh via local-noteſ.sh (referent hardlink) has no dependency warning | RepoHandoffTests.test_103 |  |
| 104 | repo-issue and its cases reach both skill directories | RepoHandoffTests.test_104 | `diff -r --exclude=resolve-repo` 改 `dir_equal()` |
| 105 | repo-pr and its cases reach both skill directories | RepoHandoffTests.test_105 | `diff -r --exclude=resolve-repo` 改 `dir_equal()` |
| 106 | repository no longer carries the retired script | RepoHandoffTests.test_106 |  |
| 107 | first install creates no docs/agent-trailers.md | RepoHandoffTests.test_107 |  |
| 108 | reinstall leaves an existing override unchanged | RepoHandoffTests.test_108 |  |
| 109 | .claude/skills/repo-issue installed with name repo-issue | RepoHandoffTests.test_109 |  |
| 110 | .agents/skills/repo-issue installed with name repo-issue | RepoHandoffTests.test_110 |  |
| 111 | .claude/skills/repo-pr installed with name repo-pr | RepoHandoffTests.test_111 |  |
| 112 | .agents/skills/repo-pr installed with name repo-pr | RepoHandoffTests.test_112 |  |
| 113 | .claude/agents/repo-issue-agent.md named repo-issue-agent | RepoHandoffTests.test_113 |  |
| 114 | .codex/agents/repo-issue-agent.toml named repo-issue-agent | RepoHandoffTests.test_114 |  |
| 115 | .claude/agents/repo-pr-agent.md named repo-pr-agent | RepoHandoffTests.test_115 |  |
| 116 | .codex/agents/repo-pr-agent.toml named repo-pr-agent | RepoHandoffTests.test_116 |  |
| 117 | installed instruction and workflow links resolve | RepoHandoffTests.test_117 | `grep -oE … \\| sed` 改逐行 `re.finditer` |
| 118 | every Issue/PR entry a caller names is installed | RepoHandoffTests.test_118 | `grep -oE "$ENTRY_RE"` 改逐行 `re.finditer`（與 BSD grep 在 214 個檔案上結果相同） |
| 119 | upgrade removes shipped .claude/rules/github-handoff.md | RepoHandoffTests.test_119 | 含原 l.349（fixture 存在）、l.353（安裝成功） |
| 120 | upgrade removes shipped .agents/rules/github-handoff.md | RepoHandoffTests.test_120 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.356） |
| 121 | upgrade removes shipped .claude/rules/repo-handoff.md | RepoHandoffTests.test_121 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.356） |
| 122 | upgrade removes shipped .agents/rules/repo-handoff.md | RepoHandoffTests.test_122 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.356） |
| 123 | upgrade removes shipped docs/github-handoff.md | RepoHandoffTests.test_123 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.356） |
| 124 | upgrade removes shipped docs/diagrams/github-handoff.svg | RepoHandoffTests.test_124 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.356） |
| 125 | upgrade removes shipped docs/repo-handoff.md | RepoHandoffTests.test_125 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.356） |
| 126 | upgrade removes shipped docs/diagrams/repo-handoff.svg | RepoHandoffTests.test_126 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.356） |
| 127 | upgrade removes shipped docs/repo-handoff/README.md | RepoHandoffTests.test_127 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.356） |
| 128 | upgrade removes shipped docs/repo-handoff/diagrams/repo-handoff.svg | RepoHandoffTests.test_128 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.356） |
| 129 | custom or changed .agents/rules/repo-handoff.md is removed on AGENTS.md install | RepoHandoffTests.test_129 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.356、原 l.358）；含原 l.382–383（安裝成功、Claude 規則已移除） |
| 130 | custom or changed .agents/rules/github-handoff.md is removed on AGENTS.md install | RepoHandoffTests.test_130 |  |
| 131 | custom or changed .claude/rules/github-handoff.md is removed on AGENTS.md install | RepoHandoffTests.test_131 |  |
| 132 | custom or changed docs/repo-handoff.md is removed on AGENTS.md install | RepoHandoffTests.test_132 |  |
| 133 | only the stale reference from the active AGENTS.md is reported | RepoHandoffTests.test_133 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.387–394、原 l.395–396） |
| 134 | custom or changed .agents/rules/repo-handoff.md is removed on AGENTS.override.md install | RepoHandoffTests.test_134 | 含原 l.382–383（安裝成功、Claude 規則已移除） |
| 135 | custom or changed .agents/rules/github-handoff.md is removed on AGENTS.override.md install | RepoHandoffTests.test_135 |  |
| 136 | custom or changed .claude/rules/github-handoff.md is removed on AGENTS.override.md install | RepoHandoffTests.test_136 |  |
| 137 | custom or changed docs/repo-handoff.md is removed on AGENTS.override.md install | RepoHandoffTests.test_137 |  |
| 138 | only the stale reference from the active AGENTS.override.md is reported | RepoHandoffTests.test_138 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.387–394、原 l.395–396） |
| 139 | backup filename in active override does not trigger retirement warning | RepoHandoffTests.test_139 | 含原 l.409（安裝成功） |
| 140 | prose reference in AGENTS.md is reported for Read docs/repo-handoff/README.md. | RepoHandoffTests.test_140 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.413–414）；含原 l.423（安裝成功） |
| 141 | prose reference in AGENTS.md is reported for 請先看 @docs/repo-handoff/README.md。 | RepoHandoffTests.test_141 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.428）；含原 l.423（安裝成功） |
| 142 | prose reference in AGENTS.override.md is reported for Read docs/repo-handoff/README.md. | RepoHandoffTests.test_142 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.428）；含原 l.423（安裝成功） |
| 143 | prose reference in AGENTS.override.md is reported for 請先看 @docs/repo-handoff/README.md。 | RepoHandoffTests.test_143 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.428）；含原 l.423（安裝成功） |
| 144 | first install preserves symlink and original and custom rules | RepoHandoffTests.test_144 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.428）；含原 l.441（安裝成功） |
| 145 | first install preserves mode 0700 for .claude/rules | RepoHandoffTests.test_145 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.447–448） |
| 146 | first linked install delivers .claude/rules/multi-tool-compatibility.md | RepoHandoffTests.test_146 |  |
| 147 | first linked install delivers .claude/rules/supabase-migrations.md | RepoHandoffTests.test_147 |  |
| 148 | first linked install delivers .claude/rules/tdd-enforcement.md | RepoHandoffTests.test_148 |  |
| 149 | first linked install delivers .claude/rules/work-items.md | RepoHandoffTests.test_149 |  |
| 150 | first install preserves mode 0700 for .agents/rules | RepoHandoffTests.test_150 |  |
| 151 | first linked install delivers .agents/rules/multi-tool-compatibility.md | RepoHandoffTests.test_151 |  |
| 152 | first linked install delivers .agents/rules/supabase-migrations.md | RepoHandoffTests.test_152 |  |
| 153 | first linked install delivers .agents/rules/tdd-enforcement.md | RepoHandoffTests.test_153 |  |
| 154 | first linked install delivers .agents/rules/work-items.md | RepoHandoffTests.test_154 |  |
| 155 | second install preserves symlink and original and custom rules | RepoHandoffTests.test_155 | 含原 l.441（安裝成功） |
| 156 | second install preserves mode 0700 for .claude/rules | RepoHandoffTests.test_156 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.447–448） |
| 157 | second linked install delivers .claude/rules/multi-tool-compatibility.md | RepoHandoffTests.test_157 |  |
| 158 | second linked install delivers .claude/rules/supabase-migrations.md | RepoHandoffTests.test_158 |  |
| 159 | second linked install delivers .claude/rules/tdd-enforcement.md | RepoHandoffTests.test_159 |  |
| 160 | second linked install delivers .claude/rules/work-items.md | RepoHandoffTests.test_160 |  |
| 161 | second install preserves mode 0700 for .agents/rules | RepoHandoffTests.test_161 |  |
| 162 | second linked install delivers .agents/rules/multi-tool-compatibility.md | RepoHandoffTests.test_162 |  |
| 163 | second linked install delivers .agents/rules/supabase-migrations.md | RepoHandoffTests.test_163 |  |
| 164 | second linked install delivers .agents/rules/tdd-enforcement.md | RepoHandoffTests.test_164 |  |
| 165 | second linked install delivers .agents/rules/work-items.md | RepoHandoffTests.test_165 |  |
| 166 | first install preserves github-handoff.md shared through .claude | RepoHandoffTests.test_166 | 含原 l.473–477（安裝成功、連結與自訂規則保留） |
| 167 | first install preserves repo-handoff.md shared through .claude | RepoHandoffTests.test_167 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.482–485） |
| 168 | second install preserves github-handoff.md shared through .claude | RepoHandoffTests.test_168 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.482–485、原 l.487–490）；含原 l.473–477（安裝成功、連結與自訂規則保留） |
| 169 | second install preserves repo-handoff.md shared through .claude | RepoHandoffTests.test_169 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.482–485） |
| 170 | first install preserves github-handoff.md shared through .agents | RepoHandoffTests.test_170 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.482–485、原 l.487–490）；含原 l.473–477（安裝成功、連結與自訂規則保留） |
| 171 | first install preserves repo-handoff.md shared through .agents | RepoHandoffTests.test_171 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.482–485） |
| 172 | second install preserves github-handoff.md shared through .agents | RepoHandoffTests.test_172 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.482–485、原 l.487–490）；含原 l.473–477（安裝成功、連結與自訂規則保留） |
| 173 | second install preserves repo-handoff.md shared through .agents | RepoHandoffTests.test_173 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.482–485） |
| 174 | installer reports the blocked .claude/rules destination | RepoHandoffTests.test_174 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.482–485、原 l.487–490）；原 l.501–509 的分支照搬；可寫入（root）時先確認安裝成功再 `skipTest`（Bash 在此情況不印 ok） |
| 175 | install preserves mode 0500, symlink and custom rule for .claude/rules | RepoHandoffTests.test_175 | `stat` 改 `os.stat`；結束時 `chmod u+w`（原 l.514） |
| 176 | installer reports the blocked .agents/rules destination | RepoHandoffTests.test_176 | 原 l.501–509 的分支照搬；可寫入（root）時先確認安裝成功再 `skipTest`（Bash 在此情況不印 ok） |
| 177 | install preserves mode 0500, symlink and custom rule for .agents/rules | RepoHandoffTests.test_177 | `stat` 改 `os.stat`；結束時 `chmod u+w`（原 l.514） |
| 178 | first install preserves .claude/rules/github-handoff.md and its shipped target | RepoHandoffTests.test_178 | 含原 l.527（安裝成功） |
| 179 | first install preserves .claude/rules/repo-handoff.md and its shipped target | RepoHandoffTests.test_179 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.535–538） |
| 180 | second install preserves .claude/rules/github-handoff.md and its shipped target | RepoHandoffTests.test_180 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.535–538）；含原 l.527（安裝成功） |
| 181 | second install preserves .claude/rules/repo-handoff.md and its shipped target | RepoHandoffTests.test_181 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.535–538） |
| 182 | first install preserves .agents/rules/github-handoff.md and its shipped target | RepoHandoffTests.test_182 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.535–538）；含原 l.527（安裝成功） |
| 183 | first install preserves .agents/rules/repo-handoff.md and its shipped target | RepoHandoffTests.test_183 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.535–538） |
| 184 | second install preserves .agents/rules/github-handoff.md and its shipped target | RepoHandoffTests.test_184 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.535–538）；含原 l.527（安裝成功） |
| 185 | second install preserves .agents/rules/repo-handoff.md and its shipped target | RepoHandoffTests.test_185 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.535–538） |
| 186 | first install preserves linked docs/repo-handoff/README.md and its target | RepoHandoffTests.test_186 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.535–538）；含原 l.552（安裝成功）；`-ef` 改 `os.path.samefile` |
| 187 | first install preserves linked docs/repo-handoff/diagrams/repo-handoff.svg and its target | RepoHandoffTests.test_187 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.558–561） |
| 188 | second install preserves linked docs/repo-handoff/README.md and its target | RepoHandoffTests.test_188 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.558–561、原 l.566–567）；含原 l.552（安裝成功）；`-ef` 改 `os.path.samefile` |
| 189 | second install preserves linked docs/repo-handoff/diagrams/repo-handoff.svg and its target | RepoHandoffTests.test_189 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.558–561） |
| 190 | install preserves mode 0500 and content in the plain team subtree | RepoHandoffTests.test_190 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.558–561、原 l.566–567）；含原 l.584–592（可寫與不可寫兩個分支） |
| 191 | first install syncs the plain team subtree and preserves all modes | RepoHandoffTests.test_191 | 含原 l.600（安裝成功） |
| 192 | second install syncs the plain team subtree and preserves all modes | RepoHandoffTests.test_192 | 含原 l.600（安裝成功） |
| 193 | install preserves mode 0500 and content in the linked team subtree | RepoHandoffTests.test_193 | 含原 l.584–592（可寫與不可寫兩個分支） |
| 194 | first install syncs the linked team subtree and preserves all modes | RepoHandoffTests.test_194 | 含原 l.600（安裝成功） |
| 195 | second install syncs the linked team subtree and preserves all modes | RepoHandoffTests.test_195 | 含原 l.600（安裝成功） |
| 196 | first install reports destination and source for source-root mirror overlap | RepoHandoffTests.test_196 | 開頭先執行承接前一案例的只在失敗時印出檢查（原 l.610–612）；`printf '%q' "$PWD"` 仍以 bash 計算 |
| 197 | first install preserves source-root symlink and complete source rules tree | RepoHandoffTests.test_197 |  |
| 198 | second install reports destination and source for source-root mirror overlap | RepoHandoffTests.test_198 | `printf '%q' "$PWD"` 仍以 bash 計算 |
| 199 | second install preserves source-root symlink and complete source rules tree | RepoHandoffTests.test_199 |  |
| 200 | first install reports destination and source for source-sibling mirror overlap | RepoHandoffTests.test_200 | `printf '%q' "$PWD"` 仍以 bash 計算 |
| 201 | first install preserves source-sibling symlink and complete source rules tree | RepoHandoffTests.test_201 |  |
| 202 | second install reports destination and source for source-sibling mirror overlap | RepoHandoffTests.test_202 | `printf '%q' "$PWD"` 仍以 bash 計算 |
| 203 | second install preserves source-sibling symlink and complete source rules tree | RepoHandoffTests.test_203 |  |
| 204 | first install reports destination and source for top-overlap mirror overlap | RepoHandoffTests.test_204 | `printf '%q' "$PWD"` 仍以 bash 計算 |
| 205 | first install preserves top-overlap symlink and complete source rules tree | RepoHandoffTests.test_205 |  |
| 206 | second install reports destination and source for top-overlap mirror overlap | RepoHandoffTests.test_206 | `printf '%q' "$PWD"` 仍以 bash 計算 |
| 207 | second install preserves top-overlap symlink and complete source rules tree | RepoHandoffTests.test_207 |  |
| 208 | first install mirrors writable external layout | RepoHandoffTests.test_208 |  |
| 209 | first install preserves external symlink and complete source rules tree | RepoHandoffTests.test_209 |  |
| 210 | second install mirrors writable external layout | RepoHandoffTests.test_210 |  |
| 211 | second install preserves external symlink and complete source rules tree | RepoHandoffTests.test_211 |  |
| 212 | first install mirrors writable corresponding layout | RepoHandoffTests.test_212 |  |
| 213 | first install preserves corresponding symlink and complete source rules tree | RepoHandoffTests.test_213 |  |
| 214 | second install mirrors writable corresponding layout | RepoHandoffTests.test_214 |  |
| 215 | second install preserves corresponding symlink and complete source rules tree | RepoHandoffTests.test_215 |  |
| 216 | first install reports destination and source for case-alias mirror overlap | RepoHandoffTests.test_216 | `printf '%q' "$PWD"` 仍以 bash 計算 |
| 217 | first install preserves case-alias symlink and complete source rules tree | RepoHandoffTests.test_217 |  |
| 218 | second install reports destination and source for case-alias mirror overlap | RepoHandoffTests.test_218 | `printf '%q' "$PWD"` 仍以 bash 計算 |
| 219 | second install preserves case-alias symlink and complete source rules tree | RepoHandoffTests.test_219 |  |
| 220 | first install reports destination and source for trailing-newline mirror overlap | RepoHandoffTests.test_220 | `printf '%q' "$PWD"` 仍以 bash 計算 |
| 221 | first install preserves trailing-newline symlink and complete source rules tree | RepoHandoffTests.test_221 |  |
| 222 | second install reports destination and source for trailing-newline mirror overlap | RepoHandoffTests.test_222 | `printf '%q' "$PWD"` 仍以 bash 計算 |
| 223 | second install preserves trailing-newline symlink and complete source rules tree | RepoHandoffTests.test_223 |  |
| 224 | first install mirrors independent path with the same prefix | RepoHandoffTests.test_224 |  |
| 225 | first install preserves prefix-external symlink and complete source rules tree | RepoHandoffTests.test_225 |  |
| 226 | second install mirrors independent path with the same prefix | RepoHandoffTests.test_226 |  |
| 227 | second install preserves prefix-external symlink and complete source rules tree | RepoHandoffTests.test_227 |  |
| 228 | dangling symlink is preserved and unavailable rules are reported for both providers | RepoHandoffTests.test_228 | 含原 l.713–714（安裝必須失敗） |
| 229 | fresh install prints no removal or keep message | RepoHandoffTests.test_229 |  |
| 230 | unmodified .claude/agents/github-pr-agent.md is removed | RepoHandoffTests.test_230 |  |
| 231 | removal of .claude/agents/github-pr-agent.md is reported | RepoHandoffTests.test_231 |  |
| 232 | unmodified .claude/agents/github-issue-agent.md is removed | RepoHandoffTests.test_232 |  |
| 233 | removal of .claude/agents/github-issue-agent.md is reported | RepoHandoffTests.test_233 |  |
| 234 | unmodified .codex/agents/github-pr-agent.toml is removed | RepoHandoffTests.test_234 |  |
| 235 | removal of .codex/agents/github-pr-agent.toml is reported | RepoHandoffTests.test_235 |  |
| 236 | unmodified .codex/agents/github-issue-agent.toml is removed | RepoHandoffTests.test_236 |  |
| 237 | removal of .codex/agents/github-issue-agent.toml is reported | RepoHandoffTests.test_237 |  |
| 238 | unmodified .claude/rules/github-handoff.md is removed | RepoHandoffTests.test_238 |  |
| 239 | removal of .claude/rules/github-handoff.md is reported | RepoHandoffTests.test_239 |  |
| 240 | unmodified .agents/rules/github-handoff.md is removed | RepoHandoffTests.test_240 |  |
| 241 | removal of .agents/rules/github-handoff.md is reported | RepoHandoffTests.test_241 |  |
| 242 | unmodified docs/github-handoff.md is removed | RepoHandoffTests.test_242 |  |
| 243 | removal of docs/github-handoff.md is reported | RepoHandoffTests.test_243 |  |
| 244 | unmodified docs/diagrams/github-handoff.svg is removed | RepoHandoffTests.test_244 |  |
| 245 | removal of docs/diagrams/github-handoff.svg is reported | RepoHandoffTests.test_245 |  |
| 246 | a removal names the replacement | RepoHandoffTests.test_246 |  |
| 247 | the repo-* names are installed beside the removal | RepoHandoffTests.test_247 |  |
| 248 | a second run removes nothing more | RepoHandoffTests.test_248 |  |
| 249 | both repo-issue tool references are installed | RepoHandoffTests.test_249 |  |
| 250 | both repo-pr tool references are installed | RepoHandoffTests.test_250 |  |
| 251 | .claude/skills/repo-issue/scripts/resolve-repo is installed executable and matches source | RepoHandoffTests.test_251 |  |
| 252 | .claude/skills/repo-issue copy gives the template's result | RepoHandoffTests.test_252 |  |
| 253 | .claude/skills/repo-pr/scripts/resolve-repo is installed executable and matches source | RepoHandoffTests.test_253 |  |
| 254 | .claude/skills/repo-pr copy gives the template's result | RepoHandoffTests.test_254 |  |
| 255 | .agents/skills/repo-issue/scripts/resolve-repo is installed executable and matches source | RepoHandoffTests.test_255 |  |
| 256 | .agents/skills/repo-issue copy gives the template's result | RepoHandoffTests.test_256 |  |
| 257 | .agents/skills/repo-pr/scripts/resolve-repo is installed executable and matches source | RepoHandoffTests.test_257 |  |
| 258 | .agents/skills/repo-pr copy gives the template's result | RepoHandoffTests.test_258 |  |
| 259 | no earlier-name file under .claude/, .agents/, .codex/agents/ or docs/ | RepoHandoffTests.test_259 |  |
| 260 | fresh install: .claude/skills/repo-issue/scripts/resolve-repo is executable and matches source | RepoHandoffTests.test_260 |  |
| 261 | fresh install: .claude/skills/repo-pr/scripts/resolve-repo is executable and matches source | RepoHandoffTests.test_261 |  |
| 262 | fresh install: .agents/skills/repo-issue/scripts/resolve-repo is executable and matches source | RepoHandoffTests.test_262 |  |
| 263 | fresh install: .agents/skills/repo-pr/scripts/resolve-repo is executable and matches source | RepoHandoffTests.test_263 |  |
| 264 | upgrade+reinstall: .claude/skills/repo-issue/scripts/resolve-repo is executable and matches source | RepoHandoffTests.test_264 |  |
| 265 | upgrade+reinstall: .claude/skills/repo-pr/scripts/resolve-repo is executable and matches source | RepoHandoffTests.test_265 |  |
| 266 | upgrade+reinstall: .agents/skills/repo-issue/scripts/resolve-repo is executable and matches source | RepoHandoffTests.test_266 |  |
| 267 | upgrade+reinstall: .agents/skills/repo-pr/scripts/resolve-repo is executable and matches source | RepoHandoffTests.test_267 |  |
| 268 | standalone copied repo-issue skill resolves test repo independently | RepoHandoffTests.test_268 |  |
| 269 | all relative links and anchors in installed .claude/skills/repo-pr resolve | RepoHandoffTests.test_269 | 原 Python heredoc 照搬為 `check_md_links()` |
| 270 | installed .claude/skills/repo-pr/SKILL.md matches template | RepoHandoffTests.test_270 |  |
| 271 | installed .claude/skills/repo-pr/references/create.md matches template | RepoHandoffTests.test_271 |  |
| 272 | installed .claude/skills/repo-pr/references/update.md matches template | RepoHandoffTests.test_272 |  |
| 273 | installed .claude/skills/repo-pr/references/reply.md matches template | RepoHandoffTests.test_273 |  |
| 274 | installed .claude/skills/repo-pr/references/close.md matches template | RepoHandoffTests.test_274 |  |
| 275 | installed .claude/skills/repo-pr/references/closing-eligibility.md matches template | RepoHandoffTests.test_275 |  |
| 276 | installed .claude/skills/repo-pr/references/approval-records.md matches template | RepoHandoffTests.test_276 |  |
| 277 | installed .claude/skills/repo-pr/references/examples.md matches template | RepoHandoffTests.test_277 |  |
| 278 | installed .claude/skills/repo-pr/references/tool-gh.md matches template | RepoHandoffTests.test_278 |  |
| 279 | installed .claude/skills/repo-pr/references/tool-github-mcp.md matches template | RepoHandoffTests.test_279 |  |
| 280 | installed .claude/skills/repo-pr/references/tool-gitlab.md matches template | RepoHandoffTests.test_280 |  |
| 281 | installed .claude/skills/repo-pr/scripts/trailer matches template | RepoHandoffTests.test_281 |  |
| 282 | installed .claude/skills/repo-pr/scripts/resolve-repo matches shared source | RepoHandoffTests.test_282 |  |
| 283 | all relative links and anchors in installed .agents/skills/repo-pr resolve | RepoHandoffTests.test_283 | 原 Python heredoc 照搬為 `check_md_links()` |
| 284 | installed .agents/skills/repo-pr/SKILL.md matches template | RepoHandoffTests.test_284 |  |
| 285 | installed .agents/skills/repo-pr/references/create.md matches template | RepoHandoffTests.test_285 |  |
| 286 | installed .agents/skills/repo-pr/references/update.md matches template | RepoHandoffTests.test_286 |  |
| 287 | installed .agents/skills/repo-pr/references/reply.md matches template | RepoHandoffTests.test_287 |  |
| 288 | installed .agents/skills/repo-pr/references/close.md matches template | RepoHandoffTests.test_288 |  |
| 289 | installed .agents/skills/repo-pr/references/closing-eligibility.md matches template | RepoHandoffTests.test_289 |  |
| 290 | installed .agents/skills/repo-pr/references/approval-records.md matches template | RepoHandoffTests.test_290 |  |
| 291 | installed .agents/skills/repo-pr/references/examples.md matches template | RepoHandoffTests.test_291 |  |
| 292 | installed .agents/skills/repo-pr/references/tool-gh.md matches template | RepoHandoffTests.test_292 |  |
| 293 | installed .agents/skills/repo-pr/references/tool-github-mcp.md matches template | RepoHandoffTests.test_293 |  |
| 294 | installed .agents/skills/repo-pr/references/tool-gitlab.md matches template | RepoHandoffTests.test_294 |  |
| 295 | installed .agents/skills/repo-pr/scripts/trailer matches template | RepoHandoffTests.test_295 |  |
| 296 | installed .agents/skills/repo-pr/scripts/resolve-repo matches shared source | RepoHandoffTests.test_296 |  |
| 297 | installed Claude repo-pr-agent.md matches template | RepoHandoffTests.test_297 |  |
| 298 | installed Codex repo-pr-agent.toml matches template | RepoHandoffTests.test_298 |  |

### `test_repo_resolver.sh` → `tests/repo/test_repo_resolver.py`（236）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | a run that starts ssh is caught | ResolverTests.test_001 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 2 | a run that starts gh is caught | ResolverTests.test_002 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 3 | a run that starts ls is caught | ResolverTests.test_003 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 4 | a run that starts find is caught | ResolverTests.test_004 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 5 | a run that starts sort is caught | ResolverTests.test_005 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 6 | a run that starts cat is caught | ResolverTests.test_006 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 7 | a run that starts sed is caught | ResolverTests.test_007 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 8 | a run that starts awk is caught | ResolverTests.test_008 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 9 | a run that starts tr is caught | ResolverTests.test_009 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 10 | a run that starts dirname is caught | ResolverTests.test_010 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 11 | a run that starts basename is caught | ResolverTests.test_011 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 12 | a run that starts readlink is caught | ResolverTests.test_012 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 13 | a run that starts stat is caught | ResolverTests.test_013 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 14 | a run that starts realpath is caught | ResolverTests.test_014 | `RES` 換成 probe 腳本，以 `res(script=)` 執行 |
| 15 | resolve-repo exists and is executable | ResolverTests.test_015 |  |
| 16 | https://github.com/acme/widgets.git resolves to github.com/acme/widgets | ResolverTests.test_016 |  |
| 17 | git@github.com:acme/widgets.git resolves to github.com/acme/widgets | ResolverTests.test_017 |  |
| 18 | ssh://git@github.com:22/acme/widgets resolves to github.com/acme/widgets | ResolverTests.test_018 |  |
| 19 | ssh://git@github.com:2222/acme/widgets.git resolves to github.com/acme/widgets | ResolverTests.test_019 |  |
| 20 | https://github.com/acme/widgets resolves to github.com/acme/widgets | ResolverTests.test_020 |  |
| 21 | a URL rewritten by url.insteadOf resolves as rewritten | ResolverTests.test_021 |  |
| 22 | a GitLab subgroup keeps every segment before the last as the owner | ResolverTests.test_022 |  |
| 23 | a URL carrying a user and a token | ResolverTests.test_023 |  |
| 24 | output contains neither the user nor the secret | ResolverTests.test_024 | `grep -qE` 改 `re.search` |
| 25 | not a git repository | ResolverTests.test_025 |  |
| 26 | no remote | ResolverTests.test_026 |  |
| 27 | the only remote cannot be parsed | ResolverTests.test_027 |  |
| 28 | two remotes that cannot be parsed are none/unparsed, not ambiguous | ResolverTests.test_028 |  |
| 29 | a changed remote URL is read again on the next run | ResolverTests.test_029 |  |
| 30 | HTTPS and SSH remotes for the same repository count as one | ResolverTests.test_030 |  |
| 31 | fork with default 'base' on upstream | ResolverTests.test_031 |  |
| 32 | fork with default 'github.com/acme/widgets' on upstream | ResolverTests.test_032 |  |
| 33 | fork with default 'acme/widgets' on upstream | ResolverTests.test_033 |  |
| 34 | fork with default 'acme/widgets' written on the first remote, as gh does | ResolverTests.test_034 |  |
| 35 | fork without a default chooses neither origin nor upstream | ResolverTests.test_035 |  |
| 36 | two defaults pointing at different repositories conflict | ResolverTests.test_036 |  |
| 37 | an owner/repo default matching candidates on two hosts is not unique | ResolverTests.test_037 |  |
| 38 | a default matching no candidate is ignored | ResolverTests.test_038 |  |
| 39 | a default of unrecognised form is ignored | ResolverTests.test_039 |  |
| 40 | one repository with an unusable default is still resolved | ResolverTests.test_040 |  |
| 41 | one parsed and one unparsed remote are ambiguous | ResolverTests.test_041 |  |
| 42 | --remote upstream is used as named | ResolverTests.test_042 |  |
| 43 | --remote naming a missing remote does not fall back | ResolverTests.test_043 |  |
| 44 | --remote naming an unparsable remote does not fall back | ResolverTests.test_044 |  |
| 45 | HTTPS remote ignores an SSH configuration with Match | ResolverTests.test_045 |  |
| 46 | literal alias mapped statically | ResolverTests.test_046 |  |
| 47 | dotted alias mapped statically | ResolverTests.test_047 |  |
| 48 | user configuration with Match | ResolverTests.test_048 |  |
| 49 | user configuration with Include of a missing file | ResolverTests.test_049 |  |
| 50 | user configuration with CanonicalizeHostname | ResolverTests.test_050 |  |
| 51 | dotted host under a static wildcard HostName takes that HostName, not the written host | ResolverTests.test_051 |  |
| 52 | wildcard entry before the literal alias, both with HostName | ResolverTests.test_052 |  |
| 53 | Host * with options other than HostName | ResolverTests.test_053 |  |
| 54 | only HostName entry negates this host | ResolverTests.test_054 |  |
| 55 | only HostName entry negates another host | ResolverTests.test_055 |  |
| 56 | core.sshCommand is set | ResolverTests.test_056 |  |
| 57 | the replacement command is not printed | ResolverTests.test_057 |  |
| 58 | GIT_SSH_COMMAND is set | ResolverTests.test_058 |  |
| 59 | GIT_SSH_COMMAND is not printed | ResolverTests.test_059 |  |
| 60 | GIT_SSH is set | ResolverTests.test_060 |  |
| 61 | GIT_SSH is not printed | ResolverTests.test_061 |  |
| 62 | global HostName before any Host | ResolverTests.test_062 |  |
| 63 | HostName with a %h token | ResolverTests.test_063 |  |
| 64 | dotless host with no mapping | ResolverTests.test_064 |  |
| 65 | no SSH configuration files | ResolverTests.test_065 |  |
| 66 | an existing but unreadable configuration file | ResolverTests.test_066 | 可讀時 `skipTest`（理由同原 skip 訊息） |
| 67 | an unreadable file leaves a dotted SSH host unconfirmed | ResolverTests.test_067 | 可讀時 `skipTest`（理由同原 skip 訊息） |
| 68 | quoted Host patterns: target unconfirmed | ResolverTests.test_068 | f01 的執行與「沒有啟動假程式」檢查（原 l.202）在本方法 |
| 69 | quoted Host patterns: candidate, push and pushread unconfirmed | ResolverTests.test_069 | `grep -c .` 改計非空行；`grep -v ' unconfirmed$'` 改 `endswith` |
| 70 | quoted Host patterns: no comment text in any host | ResolverTests.test_070 | `grep -qE` 改 `re.search` |
| 71 | a literal bracket in a Host pattern: target unconfirmed | ResolverTests.test_071 | f01 的執行與「沒有啟動假程式」檢查（原 l.202）在本方法 |
| 72 | a literal bracket in a Host pattern: candidate, push and pushread unconfirmed | ResolverTests.test_072 | `grep -c .` 改計非空行；`grep -v ' unconfirmed$'` 改 `endswith` |
| 73 | a literal bracket in a Host pattern: no comment text in any host | ResolverTests.test_073 | `grep -qE` 改 `re.search` |
| 74 | a HostName with a trailing comment: target unconfirmed | ResolverTests.test_074 | f01 的執行與「沒有啟動假程式」檢查（原 l.202）在本方法 |
| 75 | a HostName with a trailing comment: candidate, push and pushread unconfirmed | ResolverTests.test_075 | `grep -c .` 改計非空行；`grep -v ' unconfirmed$'` 改 `endswith` |
| 76 | a HostName with a trailing comment: no comment text in any host | ResolverTests.test_076 | `grep -qE` 改 `re.search` |
| 77 | a quoted HostName: target unconfirmed | ResolverTests.test_077 | f01 的執行與「沒有啟動假程式」檢查（原 l.202）在本方法 |
| 78 | a quoted HostName: candidate, push and pushread unconfirmed | ResolverTests.test_078 | `grep -c .` 改計非空行；`grep -v ' unconfirmed$'` 改 `endswith` |
| 79 | a quoted HostName: no comment text in any host | ResolverTests.test_079 | `grep -qE` 改 `re.search` |
| 80 | a Host line with a trailing comment: target unconfirmed | ResolverTests.test_080 | f01 的執行與「沒有啟動假程式」檢查（原 l.202）在本方法 |
| 81 | a Host line with a trailing comment: candidate, push and pushread unconfirmed | ResolverTests.test_081 | `grep -c .` 改計非空行；`grep -v ' unconfirmed$'` 改 `endswith` |
| 82 | a Host line with a trailing comment: no comment text in any host | ResolverTests.test_082 | `grep -qE` 改 `re.search` |
| 83 | a quoted directive name: target unconfirmed | ResolverTests.test_083 | f01 的執行與「沒有啟動假程式」檢查（原 l.202）在本方法 |
| 84 | a quoted directive name: candidate, push and pushread unconfirmed | ResolverTests.test_084 | `grep -c .` 改計非空行；`grep -v ' unconfirmed$'` 改 `endswith` |
| 85 | a quoted directive name: no comment text in any host | ResolverTests.test_085 | `grep -qE` 改 `re.search` |
| 86 | an upper-case Host pattern does not match the lower-case host, as in OpenSSH | ResolverTests.test_086 |  |
| 87 | upper-case pattern: candidate, push and pushread keep github.com | ResolverTests.test_087 | BRE `grep -c 'github.com/acme/widgets'`、`grep 'gh.internal'` 改 `re.search`（`.` 仍為任意字元） |
| 88 | mixed-case scp URL: host mixed.example, as OpenSSH selects | ResolverTests.test_088 | mixed 的執行與「沒有啟動假程式」檢查（原 l.227）在本方法 |
| 89 | mixed-case scp URL: candidate, push and pushread name mixed.example | ResolverTests.test_089 | BRE `grep -c "$3/acme/widgets"` 改 `re.search`（`.` 仍為任意字元） |
| 90 | mixed-case ssh:// URL: host mixed.example, as OpenSSH selects | ResolverTests.test_090 | mixed 的執行與「沒有啟動假程式」檢查（原 l.227）在本方法 |
| 91 | mixed-case ssh:// URL: candidate, push and pushread name mixed.example | ResolverTests.test_091 | BRE `grep -c "$3/acme/widgets"` 改 `re.search`（`.` 仍為任意字元） |
| 92 | mixed-case URL while the lower-case alias maps to github.com: host mixed.example, as OpenSSH selects | ResolverTests.test_092 | mixed 的執行與「沒有啟動假程式」檢查（原 l.227）在本方法 |
| 93 | mixed-case URL while the lower-case alias maps to github.com: candidate, push and pushread name mixed.example | ResolverTests.test_093 | BRE `grep -c "$3/acme/widgets"` 改 `re.search`（`.` 仍為任意字元） |
| 94 | lower-case scp URL (control): host lower.example, as OpenSSH selects | ResolverTests.test_094 | mixed 的執行與「沒有啟動假程式」檢查（原 l.227）在本方法 |
| 95 | lower-case scp URL (control): candidate, push and pushread name lower.example | ResolverTests.test_095 | BRE `grep -c "$3/acme/widgets"` 改 `re.search`（`.` 仍為任意字元） |
| 96 | lower-case ssh:// URL (control): host lower.example, as OpenSSH selects | ResolverTests.test_096 | mixed 的執行與「沒有啟動假程式」檢查（原 l.227）在本方法 |
| 97 | lower-case ssh:// URL (control): candidate, push and pushread name lower.example | ResolverTests.test_097 | BRE `grep -c "$3/acme/widgets"` 改 `re.search`（`.` 仍為任意字元） |
| 98 | a mixed-case host with no SSH entry is reported in lower case | ResolverTests.test_098 |  |
| 99 | ssh:// URL with an encoded host: unparsed, nothing resolved | ResolverTests.test_099 |  |
| 100 | ssh:// URL with an encoded host: candidate, push and pushread unparsed | ResolverTests.test_100 | `$(echo $lines)` 改 `" ".join(split())` |
| 101 | ssh:// URL with an encoded host: no encoded text in the output | ResolverTests.test_101 |  |
| 102 | ssh:// URL with an encoded owner: unparsed, nothing resolved | ResolverTests.test_102 |  |
| 103 | ssh:// URL with an encoded owner: candidate, push and pushread unparsed | ResolverTests.test_103 | `$(echo $lines)` 改 `" ".join(split())` |
| 104 | ssh:// URL with an encoded owner: no encoded text in the output | ResolverTests.test_104 |  |
| 105 | ssh:// URL with an encoded repository: unparsed, nothing resolved | ResolverTests.test_105 |  |
| 106 | ssh:// URL with an encoded repository: candidate, push and pushread unparsed | ResolverTests.test_106 | `$(echo $lines)` 改 `" ".join(split())` |
| 107 | ssh:// URL with an encoded repository: no encoded text in the output | ResolverTests.test_107 |  |
| 108 | https URL with an encoded owner: unparsed, nothing resolved | ResolverTests.test_108 |  |
| 109 | https URL with an encoded owner: candidate, push and pushread unparsed | ResolverTests.test_109 | `$(echo $lines)` 改 `" ".join(split())` |
| 110 | https URL with an encoded owner: no encoded text in the output | ResolverTests.test_110 |  |
| 111 | plain ssh:// URL (control) still resolves | ResolverTests.test_111 |  |
| 112 | encoded credentials are dropped, not judged | ResolverTests.test_112 | `grep -qE` 改 `re.search` |
| 113 | scp form keeps its literal path, as Git passes it | ResolverTests.test_113 |  |
| 114 | github.com is GitHub | ResolverTests.test_114 |  |
| 115 | *.ghe.com is GitHub | ResolverTests.test_115 |  |
| 116 | gitlab.com is GitLab | ResolverTests.test_116 |  |
| 117 | gitlab.<domain> is GitLab | ResolverTests.test_117 |  |
| 118 | another host is unknown | ResolverTests.test_118 |  |
| 119 | cli is none when gh is not on PATH | ResolverTests.test_119 |  |
| 120 | one url, no pushurl, no push-only rewrite: push lines | ResolverTests.test_120 | pcase 的執行與「沒有啟動假程式」檢查（原 l.276）在本方法 |
| 121 | one url, no pushurl, no push-only rewrite: the candidate is the fetch side | ResolverTests.test_121 | `grep -qxF` 改為整行 `in` |
| 122 | status and repository are unchanged by push settings | ResolverTests.test_122 |  |
| 123 | one url, no pushurl, pushInsteadOf sends pushes elsewhere: push lines | ResolverTests.test_123 | pcase 的執行與「沒有啟動假程式」檢查（原 l.276）在本方法 |
| 124 | one url, no pushurl, pushInsteadOf sends pushes elsewhere: the candidate is the fetch side | ResolverTests.test_124 | `grep -qxF` 改為整行 `in` |
| 125 | pushInsteadOf does not change the target | ResolverTests.test_125 |  |
| 126 | two urls and no pushurl push to both: push lines | ResolverTests.test_126 | pcase 的執行與「沒有啟動假程式」檢查（原 l.276）在本方法 |
| 127 | two urls and no pushurl push to both: the candidate is the fetch side | ResolverTests.test_127 | `grep -qxF` 改為整行 `in` |
| 128 | a pushurl for another repository: push lines | ResolverTests.test_128 | pcase 的執行與「沒有啟動假程式」檢查（原 l.276）在本方法 |
| 129 | a pushurl for another repository: the candidate is the fetch side | ResolverTests.test_129 | `grep -qxF` 改為整行 `in` |
| 130 | a pushurl is never reported as the target | ResolverTests.test_130 |  |
| 131 | two pushurls: push lines | ResolverTests.test_131 | pcase 的執行與「沒有啟動假程式」檢查（原 l.276）在本方法 |
| 132 | two pushurls: the candidate is the fetch side | ResolverTests.test_132 | `grep -qxF` 改為整行 `in` |
| 133 | pushInsteadOf does not rewrite an explicit pushurl: push lines | ResolverTests.test_133 | pcase 的執行與「沒有啟動假程式」檢查（原 l.276）在本方法 |
| 134 | pushInsteadOf does not rewrite an explicit pushurl: the candidate is the fetch side | ResolverTests.test_134 | `grep -qxF` 改為整行 `in` |
| 135 | a push URL that cannot be parsed: push lines | ResolverTests.test_135 | pcase 的執行與「沒有啟動假程式」檢查（原 l.276）在本方法 |
| 136 | a push URL that cannot be parsed: the candidate is the fetch side | ResolverTests.test_136 | `grep -qxF` 改為整行 `in` |
| 137 | a push destination through an unconfirmed SSH host: push lines | ResolverTests.test_137 | pcase 的執行與「沒有啟動假程式」檢查（原 l.276）在本方法 |
| 138 | a push destination through an unconfirmed SSH host: the candidate is the fetch side | ResolverTests.test_138 | `grep -qxF` 改為整行 `in` |
| 139 | HTTPS push whose read side is rewritten to SSH with a replaced SSH command: push lines | ResolverTests.test_139 | pcase 的執行與「沒有啟動假程式」檢查（原 l.276）在本方法 |
| 140 | HTTPS push whose read side is rewritten to SSH with a replaced SSH command: the candidate is the fetch side | ResolverTests.test_140 | `grep -qxF` 改為整行 `in` |
| 141 | reading the push destination is rewritten to another repository: push lines | ResolverTests.test_141 | pcase 的執行與「沒有啟動假程式」檢查（原 l.276）在本方法 |
| 142 | reading the push destination is rewritten to another repository: the candidate is the fetch side | ResolverTests.test_142 | `grep -qxF` 改為整行 `in` |
| 143 | an included file maps the alias | ResolverTests.test_143 |  |
| 144 | control: the same Include after a Host line | ResolverTests.test_144 |  |
| 145 | a missing file under an enterable directory includes nothing | ResolverTests.test_145 |  |
| 146 | a missing file under a directory that can be entered but not listed includes nothing | ResolverTests.test_146 | root 下 `skipTest`（理由同原 skip 訊息） |
| 147 | control: a directory on the way cannot be entered | ResolverTests.test_147 | root 下 `skipTest`（理由同原 skip 訊息） |
| 148 | two paths on one line are both read | ResolverTests.test_148 |  |
| 149 | control: only the first path | ResolverTests.test_149 |  |
| 150 | a relative path is read from the user configuration's directory | ResolverTests.test_150 |  |
| 151 | control: a file of that name elsewhere is not read | ResolverTests.test_151 |  |
| 152 | a ~/ path in the user configuration | ResolverTests.test_152 |  |
| 153 | control: a ~/ path in the system configuration | ResolverTests.test_153 |  |
| 154 | a global HostName after an included Host entry stays global | ResolverTests.test_154 |  |
| 155 | control: the same HostName before the Include gives the same result | ResolverTests.test_155 |  |
| 156 | a second Include after an included Host entry is still global | ResolverTests.test_156 |  |
| 157 | control: a Host line of its own before the second Include | ResolverTests.test_157 |  |
| 158 | a missing path and an existing one on one line | ResolverTests.test_158 |  |
| 159 | text after a comment mark is never read as a path | ResolverTests.test_159 |  |
| 160 | an Include after a Host line | ResolverTests.test_160 |  |
| 161 | an Include with a trailing comment | ResolverTests.test_161 |  |
| 162 | a backslash-escaped space | ResolverTests.test_162 |  |
| 163 | a quoted path | ResolverTests.test_163 |  |
| 164 | a %h token | ResolverTests.test_164 |  |
| 165 | an environment variable | ResolverTests.test_165 |  |
| 166 | a bracket pattern | ResolverTests.test_166 |  |
| 167 | a brace pattern | ResolverTests.test_167 |  |
| 168 | a ~user path | ResolverTests.test_168 |  |
| 169 | a ~/ path in the system configuration | ResolverTests.test_169 |  |
| 170 | a path naming a directory | ResolverTests.test_170 |  |
| 171 | an included file that cannot be read | ResolverTests.test_171 | 可讀時 `skipTest`（理由同原 skip 訊息） |
| 172 | an included file holding Match host * | ResolverTests.test_172 |  |
| 173 | an included file holding CanonicalizeHostname yes | ResolverTests.test_173 |  |
| 174 | an included file holding "HostName" proxy.example.com | ResolverTests.test_174 |  |
| 175 | an Include after a Host line inside an included file | ResolverTests.test_175 |  |
| 176 | HTTPS ignores an Include after a Host line | ResolverTests.test_176 |  |
| 177 | HTTPS ignores an Include with a comment | ResolverTests.test_177 |  |
| 178 | system default shape with an empty include directory | ResolverTests.test_178 |  |
| 179 | system default shape with no include directory | ResolverTests.test_179 |  |
| 180 | a wildcard matching a file that maps the alias | ResolverTests.test_180 |  |
| 181 | control: the same wildcard after a Host line | ResolverTests.test_181 |  |
| 182 | a ? wildcard | ResolverTests.test_182 |  |
| 183 | two matches, one with an applicable HostName | ResolverTests.test_183 |  |
| 184 | the same two matches with their names swapped | ResolverTests.test_184 |  |
| 185 | two matches that both map the alias | ResolverTests.test_185 |  |
| 186 | a match whose name holds a space is one file | ResolverTests.test_186 |  |
| 187 | control: the same name written out is two paths | ResolverTests.test_187 |  |
| 188 | a match whose name holds a line break is one file | ResolverTests.test_188 |  |
| 189 | a hidden file is not matched by * | ResolverTests.test_189 |  |
| 190 | control: the same file without the leading dot | ResolverTests.test_190 |  |
| 191 | a wildcard in a directory component | ResolverTests.test_191 |  |
| 192 | a wildcard matching a directory | ResolverTests.test_192 |  |
| 193 | a match holding Match | ResolverTests.test_193 |  |
| 194 | a wildcard in a directory that can be entered but not listed | ResolverTests.test_194 | root 下 `skipTest`（理由同原 skip 訊息） |
| 195 | a wildcard in a directory that cannot be entered | ResolverTests.test_195 | root 下 `skipTest`（理由同原 skip 訊息） |
| 196 | one of the matches cannot be read | ResolverTests.test_196 | root 下 `skipTest`（理由同原 skip 訊息） |
| 197 | an empty wildcard match with a later mapping (default options) | ResolverTests.test_197 |  |
| 198 | the same with failglob set at startup | ResolverTests.test_198 |  |
| 199 | a hidden file and *.conf (default options) | ResolverTests.test_199 |  |
| 200 | the same with dotglob set at startup | ResolverTests.test_200 |  |
| 201 | an upper-case suffix and *.conf (default options) | ResolverTests.test_201 |  |
| 202 | the same with nocaseglob set at startup | ResolverTests.test_202 |  |
| 203 | an extended-glob-looking name (default options) | ResolverTests.test_203 |  |
| 204 | the same with extglob set at startup | ResolverTests.test_204 |  |
| 205 | a GLOBIGNORE set at startup filters no match | ResolverTests.test_205 |  |
| 206 | a writable GLOBIGNORE set at startup | ResolverTests.test_206 |  |
| 207 | a read-only non-empty GLOBIGNORE leaves the host unconfirmed | ResolverTests.test_207 |  |
| 208 | a read-only GLOBIGNORE causes no shell error | ResolverTests.test_208 |  |
| 209 | a read-only empty GLOBIGNORE filters nothing | ResolverTests.test_209 |  |
| 210 | a read-only empty GLOBIGNORE causes no shell error | ResolverTests.test_210 |  |
| 211 | system default shape with an empty directory under a read-only GLOBIGNORE | ResolverTests.test_211 |  |
| 212 | a match that a read-only GLOBIGNORE would hide leaves the host unconfirmed | ResolverTests.test_212 |  |
| 213 | a base directory with brackets and a match (default options) | ResolverTests.test_213 |  |
| 214 | a base directory with brackets and a match under a read-only GLOBIGNORE | ResolverTests.test_214 |  |
| 215 | a base directory with brackets and no match under a read-only GLOBIGNORE | ResolverTests.test_215 |  |
| 216 | two paths on one line are split on blanks whatever IFS a startup file set | ResolverTests.test_216 |  |
| 217 | expand_glob leaves the caller's state as it was (set -f; shopt -s dotglob failglob extglob nocaseglob; GLOBIGNORE="x*") | ResolverTests.test_217 | `sed -n '/^expand_glob() {/,/^}/p'` 改 Python 逐行擷取，仍以 bash 執行 |
| 218 | expand_glob leaves the caller's state as it was (set +f; unset GLOBIGNORE) | ResolverTests.test_218 | `sed -n '/^expand_glob() {/,/^}/p'` 改 Python 逐行擷取，仍以 bash 執行 |
| 219 | expand_glob leaves the caller's state as it was (set -f; readonly GLOBIGNORE="*.bak") | ResolverTests.test_219 | `sed -n '/^expand_glob() {/,/^}/p'` 改 Python 逐行擷取，仍以 bash 執行 |
| 220 | Host * after a wildcard Include is matched, not expanded | ResolverTests.test_220 |  |
| 221 | control: the same entry without the Include | ResolverTests.test_221 |  |
| 222 | two levels, the second maps the alias | ResolverTests.test_222 |  |
| 223 | control: the nested Include after its own Host line | ResolverTests.test_223 |  |
| 224 | sixteen included files are all read | ResolverTests.test_224 |  |
| 225 | a seventeenth level is not followed | ResolverTests.test_225 |  |
| 226 | one file included once by each of two chains is not a cycle | ResolverTests.test_226 |  |
| 227 | control: a file that includes its includer is a cycle | ResolverTests.test_227 |  |
| 228 | a relative path in a nested file resolves against the starting directory | ResolverTests.test_228 |  |
| 229 | a file that includes itself | ResolverTests.test_229 |  |
| 230 | two files that include each other | ResolverTests.test_230 |  |
| 231 | a nested file holding Match | ResolverTests.test_231 |  |
| 232 | push, read and candidate locations are judged separately with a followed Include | ResolverTests.test_232 | 「沒有啟動假程式」檢查（原 l.569）在本方法 |
| 233 | delivered .claude/skills/repo-issue/scripts/resolve-repo is executable and matches maintained source | ResolverTests.test_233 | `cmp -s` 改位元組比較；安裝在第一次使用時執行一次 |
| 234 | delivered .claude/skills/repo-pr/scripts/resolve-repo is executable and matches maintained source | ResolverTests.test_234 | `cmp -s` 改位元組比較；安裝在第一次使用時執行一次 |
| 235 | delivered .agents/skills/repo-issue/scripts/resolve-repo is executable and matches maintained source | ResolverTests.test_235 | `cmp -s` 改位元組比較；安裝在第一次使用時執行一次 |
| 236 | delivered .agents/skills/repo-pr/scripts/resolve-repo is executable and matches maintained source | ResolverTests.test_236 | `cmp -s` 改位元組比較；安裝在第一次使用時執行一次 |

### `test_repo_pr_publication.sh` → `tests/repo/test_repo_pr_publication.py`（29）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | scoped commit succeeds (git commit --cleanup=verbatim -m "<message>" -- <pr-paths>) | PublicationTests.test_001 | 指令照原樣從 `create.md` 的 `## Operation: create` 之後擷取第一個 `^ *git commit ` 行，以 `bash -c` 在 WORK 執行（`$msg` 由環境提供）；描述中的指令是基準當時擷取到的文字，Python 不另外比對 |
| 2 | the committed message ends with Refs followed by the scripted trailer | PublicationTests.test_002 | `tail -n 3 \\| diff` 改為比較 `cat-file` 原始輸出的最後三行 |
| 3 | the scoped commit has no Committed-By | PublicationTests.test_003 | BRE `grep -q '^Committed-By:'` 改 `str.startswith` |
| 4 | commit holds only the PR files (pr_a.txt pr_new.txt ) | PublicationTests.test_004 | `sort \\| tr '\n' ' '` 改 `spaced()`；本方法開頭先 `--unset` cleanup 與 commentChar（原 l.54） |
| 5 | unrelated staged, unstaged and untracked state is unchanged | PublicationTests.test_005 | BRE `grep ' u_\\|^. u_\\|^.. u_'` 改 `re.search(r" u_\\|^. u_\\|^.. u_")`；基準值在 `setUpClass` 以 `' u_' in line` 取得 |
| 6 | unrelated staged entry is still staged | PublicationTests.test_006 |  |
| 7 | unrelated unstaged edit stays unstaged | PublicationTests.test_007 |  |
| 8 | push destination is the verified remote | PublicationTests.test_008 |  |
| 9 | normal push succeeds | PublicationTests.test_009 |  |
| 10 | remote head equals the local commit | PublicationTests.test_010 |  |
| 11 | no PR change left, so no second commit | PublicationTests.test_011 |  |
| 12 | repeat push is a no-op | PublicationTests.test_012 |  |
| 13 | commit count and remote head unchanged after rerun | PublicationTests.test_013 |  |
| 14 | a failing hook stops the commit | PublicationTests.test_014 |  |
| 15 | HEAD unchanged after the hook failure | PublicationTests.test_015 |  |
| 16 | staged work survives the failed commit | PublicationTests.test_016 |  |
| 17 | existing commit is published without a new commit | PublicationTests.test_017 | 本方法開頭先移除 pre-commit hook（原 l.85） |
| 18 | a non-fast-forward push is rejected | PublicationTests.test_018 |  |
| 19 | remote head is not overwritten | PublicationTests.test_019 |  |
| 20 | the existing base ref is published as it is | PublicationTests.test_020 |  |
| 21 | (a) push lands in the fork only and is read back there (published <sha>) | PushDestinationTests.test_021 | 描述中的 commit SHA 每次執行不同，docstring 以 `<sha>` 代替；對照時把基準的 40 位 SHA 換成 `<sha>`。斷言照原樣只檢查 `published` 開頭；`publish()`／`check_dest()` 改寫為 Python，git 指令與順序不變 |
| 22 | (b) a same-named ref in the base is not taken as published (published <sha>) | PushDestinationTests.test_022 | 描述中的 commit SHA 每次執行不同，docstring 以 `<sha>` 代替；對照時把基準的 40 位 SHA 換成 `<sha>`。斷言照原樣只檢查 `published` 開頭；`publish()`／`check_dest()` 改寫為 Python，git 指令與順序不變 |
| 23 | (c) pushing by remote name reaches the fork and nowhere else (published <sha>) | PushDestinationTests.test_023 | 描述中的 commit SHA 每次執行不同，docstring 以 `<sha>` 代替；對照時把基準的 40 位 SHA 換成 `<sha>`。斷言照原樣只檢查 `published` 開頭；`publish()`／`check_dest()` 改寫為 Python，git 指令與順序不變 |
| 24 | (d) the rewritten push destination is reported and the procedure stops with no new ref (stop: push destination github.com/third/widgets is not a confirmed head) | PushDestinationTests.test_024 | `publish()`／`check_dest()` 改寫為 Python，git 指令與順序不變；`r == stop:*` 改 `startswith` |
| 25 | (e) a read side rewritten elsewhere stops with no new commit or ref (stop: read side github.com/third/widgets confirmed) | PushDestinationTests.test_025 | `publish()`／`check_dest()` 改寫為 Python，git 指令與順序不變 |
| 26 | (f) an unconfirmed SSH read side stops before any remote read, commit or push (stop: read side github.com/me/widgets unconfirmed) | PushDestinationTests.test_026 | `publish()`／`check_dest()` 改寫為 Python，git 指令與順序不變 |
| 27 | (f) no tool check, remote read, stage, commit or push ran | PushDestinationTests.test_027 | 讀取 test_026 留下的 actions 紀錄（同類別、依序執行） |
| 28 | (g) an unconfirmed predecessor base stops with no remote read, stage, commit or push (stop: push destination unconfirmed (predecessor base)) | PushDestinationTests.test_028 | `publish()`／`check_dest()` 改寫為 Python，git 指令與順序不變；`r == *"(predecessor base)"` 改 `endswith`；`PRED_REMOTE` 改為 `pred_remote` 參數 |
| 29 | on success the remote calls start only after the check | PushDestinationTests.test_029 | `publish()`／`check_dest()` 改寫為 Python，git 指令與順序不變 |

### `test_queue_next.sh` → `tests/repo/test_queue_next.py`（11）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | queue-next exists and is executable | QueueNextTests.test_001 | `[[ -x ]]` 改 `os.path.isfile` + `os.access(X_OK)` |
| 2 | complete-mixed matches expected JSON contract | QueueNextTests.test_002 | `run_qn` 的副作用檢查（工作目錄不變、沒有啟動假程式；原 l.42–47，只在失敗時印出）在本方法內 |
| 3 | incomplete-fields matches expected JSON contract | QueueNextTests.test_003 | `run_qn` 的副作用檢查（工作目錄不變、沒有啟動假程式；原 l.42–47，只在失敗時印出）在本方法內 |
| 4 | partial-empty reports list_complete=false with empty takeable list | QueueNextTests.test_004 | `run_qn` 的副作用檢查（工作目錄不變、沒有啟動假程式；原 l.42–47，只在失敗時印出）在本方法內 |
| 5 | gh and MCP equivalent observations yield byte-identical output | QueueNextTests.test_005 | `run_qn` 的副作用檢查（工作目錄不變、沒有啟動假程式；原 l.42–47，只在失敗時印出）在本方法內；`cmp -s` 改為比較兩次的 stdout 位元組 |
| 6 | malformed input rejected: not json | QueueNextTests.test_006 | `run_qn` 的副作用檢查（工作目錄不變、沒有啟動假程式；原 l.42–47，只在失敗時印出）在本方法內；`! -s` stdout、`-s` stderr 以位元組比較 |
| 7 | malformed input rejected: [] | QueueNextTests.test_007 | `run_qn` 的副作用檢查（工作目錄不變、沒有啟動假程式；原 l.42–47，只在失敗時印出）在本方法內；`! -s` stdout、`-s` stderr 以位元組比較 |
| 8 | malformed input rejected: {"issues": []} | QueueNextTests.test_008 | `run_qn` 的副作用檢查（工作目錄不變、沒有啟動假程式；原 l.42–47，只在失敗時印出）在本方法內；`! -s` stdout、`-s` stderr 以位元組比較 |
| 9 | malformed input rejected: {"list_complete": "yes", "issues": []} | QueueNextTests.test_009 | `run_qn` 的副作用檢查（工作目錄不變、沒有啟動假程式；原 l.42–47，只在失敗時印出）在本方法內；`! -s` stdout、`-s` stderr 以位元組比較 |
| 10 | malformed input rejected: {"list_complete": true} | QueueNextTests.test_010 | `run_qn` 的副作用檢查（工作目錄不變、沒有啟動假程式；原 l.42–47，只在失敗時印出）在本方法內；`! -s` stdout、`-s` stderr 以位元組比較 |
| 11 | malformed input rejected: {"list_complete": true, "issues": [{"number": | QueueNextTests.test_011 | `run_qn` 的副作用檢查（工作目錄不變、沒有啟動假程式；原 l.42–47，只在失敗時印出）在本方法內；`! -s` stdout、`-s` stderr 以位元組比較 |

### `test_trailer.sh` → `tests/repo/test_trailer.py`（18）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | Claude Code mapping | TrailerTests.test_001 | check_output：exit 0，stdout 逐位元等於預期加一個換行 |
| 2 | Codex mapping | TrailerTests.test_002 | check_output：exit 0，stdout 逐位元等於預期加一個換行 |
| 3 | unmapped tool | TrailerTests.test_003 | check_output：exit 0，stdout 逐位元等於預期加一個換行 |
| 4 | case-insensitive mapping | TrailerTests.test_004 | check_output：exit 0，stdout 逐位元等於預期加一個換行 |
| 5 | omitted model | TrailerTests.test_005 | check_output：exit 0，stdout 逐位元等於預期加一個換行 |
| 6 | empty model | TrailerTests.test_006 | check_output：exit 0，stdout 逐位元等於預期加一個換行 |
| 7 | omitted tool | TrailerTests.test_007 | check_error：exit 非 0、stdout 為空位元組、stderr 非空 |
| 8 | empty tool | TrailerTests.test_008 | check_error：exit 非 0、stdout 為空位元組、stderr 非空 |
| 9 | unknown flag | TrailerTests.test_009 | check_error：exit 非 0、stdout 為空位元組、stderr 非空 |
| 10 | missing flag value | TrailerTests.test_010 | check_error：exit 非 0、stdout 為空位元組、stderr 非空 |
| 11 | multiline input | TrailerTests.test_011 | check_error：exit 非 0、stdout 為空位元組、stderr 非空 |
| 12 | Pi runtime model | TrailerTests.test_012 | check_output：exit 0，stdout 逐位元等於預期加一個換行 |
| 13 | Pi subagent runtime model | TrailerTests.test_013 | check_output：exit 0，stdout 逐位元等於預期加一個換行 |
| 14 | empty Pi runtime model | TrailerTests.test_014 | check_output：exit 0，stdout 逐位元等於預期加一個換行 |
| 15 | Pi model outside Pi | TrailerTests.test_015 | check_output：exit 0，stdout 逐位元等於預期加一個換行 |
| 16 | unrelated model environment variable | TrailerTests.test_016 | check_output：exit 0，stdout 逐位元等於預期加一個換行 |
| 17 | explicit model takes priority | TrailerTests.test_017 | check_output：exit 0，stdout 逐位元等於預期加一個換行 |
| 18 | explicit empty model takes priority | TrailerTests.test_018 | check_output：exit 0，stdout 逐位元等於預期加一個換行 |

### `test_template_copies.sh` → `tests/repo/test_template_copies.py`（11）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | repo-issue and repo-pr hold an identical shared frame | TemplateCopiesTests.test_001 | `diff <(frame_of …)` 比對未去結尾換行的輸出；awk 範圍擷取改寫為 `block()`（含標記行） |
| 2 | repo-pr, change-design-review and change-impl-review hold identical review-identity blocks | TemplateCopiesTests.test_002 | D5 已刪除標記註解文字檢查；三份區塊以 `$(...)` 去結尾換行後比較 |
| 3 | template/common/skills/repo-issue/SKILL.md trailer block matches git-commit-writer | TemplateCopiesTests.test_003 |  |
| 4 | template/common/skills/repo-pr/SKILL.md trailer block matches git-commit-writer | TemplateCopiesTests.test_004 |  |
| 5 | the two target-and-tool blocks are byte-identical and non-empty | TemplateCopiesTests.test_005 |  |
| 6 | the two tool-gh.md issue.closer sections are identical | TemplateCopiesTests.test_006 |  |
| 7 | repo-issue/scripts/trailer is executable and identical to git-commit-writer's | TemplateCopiesTests.test_007 | `[[ -x ]]` 改 `os.path.isfile` + `os.access(X_OK)`；`cmp -s` 改 `filecmp.cmp(shallow=False)` |
| 8 | repo-pr/scripts/trailer is executable and identical to git-commit-writer's | TemplateCopiesTests.test_008 | `[[ -x ]]` 改 `os.path.isfile` + `os.access(X_OK)`；`cmp -s` 改 `filecmp.cmp(shallow=False)` |
| 9 | Claude and Codex repo-issue-agent list the same operations | TemplateCopiesTests.test_009 | `grep -oE '^operation=<[^>]*>'` 改 `re.match` 逐行 |
| 10 | Claude and Codex repo-issue-agent bodies are identical | TemplateCopiesTests.test_010 | `claude_body`：awk 取第二個 `---` 之後、`sed '/./,$!d'` 去開頭空行；`codex_body`：`developer_instructions = ` 行之後到單獨一行 `'''` |
| 11 | Claude and Codex repo-pr-agent bodies are identical | TemplateCopiesTests.test_011 | `claude_body`：awk 取第二個 `---` 之後、`sed '/./,$!d'` 去開頭空行；`codex_body`：`developer_instructions = ` 行之後到單獨一行 `'''` |

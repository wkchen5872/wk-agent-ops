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

## 因果檢查

每個新測試檔各做一次：暫時改壞受測條件，確認對應測試失敗，再還原（`git diff` 為空）。

| 測試檔 | 暫時的改動 | 失敗的測試 |
|---|---|---|
| `test_trailer.py` | `git-commit-writer/scripts/trailer`：'noreply@openai.com' -> 'noreply@openai.org' | `test_002`, `test_015`, `test_016` |
| `test_template_copies.py` | `change-impl-review/SKILL.md` review-identity 區塊第 2 行末尾加 ' X' | `test_002` |
| `test_queue_next.py` | `repo-issue/scripts/queue-next`：'takeable.sort(key=lambda x: x["number"])' -> 'key=lambda x: str(x["number"])' | `test_002` |
| `test_repo_pr_publication.py` | `repo-pr/references/create.md`：'git commit --cleanup=verbatim -m' -> 'git commit -m'（文件中的指令被實際執行，`core.commentChar A` 吃掉 `AI-Assisted-By`） | `test_002` |

<!-- rows -->

### `test_repo_handoff.sh` → `tests/repo/test_repo_handoff.py`（298）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | template no longer ships scripts/github/check-identity.sh |  |  |
| 2 | fresh install omits .claude/rules/github-handoff.md |  |  |
| 3 | fresh install omits .agents/rules/github-handoff.md |  |  |
| 4 | fresh install omits .claude/rules/repo-handoff.md |  |  |
| 5 | fresh install omits .agents/rules/repo-handoff.md |  |  |
| 6 | fresh install omits docs/github-handoff.md |  |  |
| 7 | fresh install omits docs/diagrams/github-handoff.svg |  |  |
| 8 | fresh install omits docs/repo-handoff.md |  |  |
| 9 | fresh install omits docs/diagrams/repo-handoff.svg |  |  |
| 10 | fresh install omits docs/repo-handoff/README.md |  |  |
| 11 | fresh install omits docs/repo-handoff/diagrams/repo-handoff.svg |  |  |
| 12 | fresh install delivers .claude/skills/repo-issue |  |  |
| 13 | fresh install delivers .agents/skills/repo-issue |  |  |
| 14 | fresh install delivers .claude/skills/repo-pr |  |  |
| 15 | fresh install delivers .agents/skills/repo-pr |  |  |
| 16 | fresh install delivers .claude/skills/change-design-review |  |  |
| 17 | fresh install delivers .agents/skills/change-design-review |  |  |
| 18 | fresh install delivers .claude/skills/change-impl-review |  |  |
| 19 | fresh install delivers .agents/skills/change-impl-review |  |  |
| 20 | fresh install delivers .claude/agents/repo-issue-agent.md |  |  |
| 21 | fresh install delivers .codex/agents/repo-issue-agent.toml |  |  |
| 22 | fresh install delivers .claude/agents/repo-pr-agent.md |  |  |
| 23 | fresh install delivers .codex/agents/repo-pr-agent.toml |  |  |
| 24 | first install delivers docs/agent-protocol.md |  |  |
| 25 | first install delivers docs/openspec-workflow.md |  |  |
| 26 | fresh install does not deliver the retired script |  |  |
| 27 | re-install refreshes edited docs/agent-protocol.md |  |  |
| 28 | re-install refreshes edited docs/openspec-workflow.md |  |  |
| 29 | a further install is idempotent |  |  |
| 30 | unrelated scripts, diagrams, Work Items and credential config preserved |  |  |
| 31 | installer output carries no credential configuration |  |  |
| 32 | unmodified legacy script is removed |  |  |
| 33 | neighbouring project script survives the removal |  |  |
| 34 | removal is reported |  |  |
| 35 | both empty identity script parents are removed |  |  |
| 36 | identity symlink at scripts keeps its target |  |  |
| 37 | identity symlink at scripts preserves destination bytes |  |  |
| 38 | identity symlink at scripts is reported |  |  |
| 39 | identity symlink at scripts/github keeps its target |  |  |
| 40 | identity symlink at scripts/github preserves destination bytes |  |  |
| 41 | identity symlink at scripts/github is reported |  |  |
| 42 | identity symlink at scripts/github/check-identity.sh keeps its target |  |  |
| 43 | identity symlink at scripts/github/check-identity.sh preserves destination bytes |  |  |
| 44 | identity symlink at scripts/github/check-identity.sh is reported |  |  |
| 45 | symlink to scripts/github/check-identity.sh keeps its exact destination |  |  |
| 46 | symlink to scripts/github/check-identity.sh keeps the shipped identity bytes |  |  |
| 47 | warning identifies scripts/github/check-identity.sh and .claude/agents/git-commit-writer.md for scripts/github/check-identity.sh |  |  |
| 48 | symlink to scripts/github keeps its exact destination |  |  |
| 49 | referenced scripts/github directory survives |  |  |
| 50 | ordinary identity script inside the referenced directory is removed |  |  |
| 51 | warning identifies scripts/github and .claude/agents/git-commit-writer.md for scripts/github |  |  |
| 52 | symlink to scripts/github/CHECK-IDENTITY.SH keeps its exact destination |  |  |
| 53 | symlink to scripts/github/CHECK-IDENTITY.SH keeps the shipped identity bytes |  |  |
| 54 | warning identifies scripts/github/check-identity.sh and .claude/agents/git-commit-writer.md for scripts/github/CHECK-IDENTITY.SH |  |  |
| 55 | installer succeeds with hardlinked cleanup paths |  |  |
| 56 | hardlinked cleanup path .claude/agents/doc-updater.md is removed |  |  |
| 57 | hardlinked cleanup path .agents/rules/openspec-commits.md is removed |  |  |
| 58 | hardlinked cleanup path scripts/github/check-identity.sh is removed |  |  |
| 59 | hardlinked cleanup path openspec/.entropy-state is removed |  |  |
| 60 | symlink to the kept hardlink name keeps its exact destination |  |  |
| 61 | symlink to the kept hardlink name keeps the shipped bytes |  |  |
| 62 | no dependency warning for distinct hardlink names |  |  |
| 63 | r04/F-01 C scripts/github/check-identity.sh via checK-identity.sh installer succeeds |  |  |
| 64 | r04/F-01 C scripts/github/check-identity.sh via checK-identity.sh keeps the exact link target |  |  |
| 65 | r04/F-01 C scripts/github/check-identity.sh via checK-identity.sh keeps the linked bytes |  |  |
| 66 | r04/F-01 C scripts/github/check-identity.sh via checK-identity.sh keeps the cleanup entry |  |  |
| 67 | r04/F-01 C scripts/github/check-identity.sh via checK-identity.sh warning names scripts/github/check-identity.sh and .claude/agents/git-commit-writer.md |  |  |
| 68 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh installer succeeds |  |  |
| 69 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh keeps the exact link target |  |  |
| 70 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh keeps the linked bytes |  |  |
| 71 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh keeps the cleanup entry |  |  |
| 72 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh warning names scripts/github/check-identity.sh and .claude/agents/git-commit-writer.md |  |  |
| 73 | r04/F-01 en_US.UTF-8 scripts/github/check-identity.sh via check-identity.ſh installer succeeds |  |  |
| 74 | r04/F-01 en_US.UTF-8 scripts/github/check-identity.sh via check-identity.ſh keeps the exact link target |  |  |
| 75 | r04/F-01 en_US.UTF-8 scripts/github/check-identity.sh via check-identity.ſh keeps the linked bytes |  |  |
| 76 | r04/F-01 en_US.UTF-8 scripts/github/check-identity.sh via check-identity.ſh keeps the cleanup entry |  |  |
| 77 | r04/F-01 en_US.UTF-8 scripts/github/check-identity.sh via check-identity.ſh warning names scripts/github/check-identity.sh and .claude/agents/git-commit-writer.md |  |  |
| 78 | r04/F-01 C .claude/rules/openspec-commits.md via openspec-commitſ.md installer succeeds |  |  |
| 79 | r04/F-01 C .claude/rules/openspec-commits.md via openspec-commitſ.md keeps the exact link target |  |  |
| 80 | r04/F-01 C .claude/rules/openspec-commits.md via openspec-commitſ.md keeps the linked bytes |  |  |
| 81 | r04/F-01 C .claude/rules/openspec-commits.md via openspec-commitſ.md keeps the cleanup entry |  |  |
| 82 | r04/F-01 C .claude/rules/openspec-commits.md via openspec-commitſ.md warning names .claude/rules/openspec-commits.md and .claude/agents/git-commit-writer.md |  |  |
| 83 | r04/F-01 C .agents/rules/openspec-commits.md via openspec-commitſ.md installer succeeds |  |  |
| 84 | r04/F-01 C .agents/rules/openspec-commits.md via openspec-commitſ.md keeps the exact link target |  |  |
| 85 | r04/F-01 C .agents/rules/openspec-commits.md via openspec-commitſ.md keeps the linked bytes |  |  |
| 86 | r04/F-01 C .agents/rules/openspec-commits.md via openspec-commitſ.md keeps the cleanup entry |  |  |
| 87 | r04/F-01 C .agents/rules/openspec-commits.md via openspec-commitſ.md warning names .agents/rules/openspec-commits.md and .claude/agents/git-commit-writer.md |  |  |
| 88 | r04/F-01 C openspec/.entropy-state via .entropy-ſtate installer succeeds |  |  |
| 89 | r04/F-01 C openspec/.entropy-state via .entropy-ſtate keeps the exact link target |  |  |
| 90 | r04/F-01 C openspec/.entropy-state via .entropy-ſtate keeps the linked bytes |  |  |
| 91 | r04/F-01 C openspec/.entropy-state via .entropy-ſtate keeps the cleanup entry |  |  |
| 92 | r04/F-01 C openspec/.entropy-state via .entropy-ſtate warning names openspec/.entropy-state and .claude/agents/git-commit-writer.md |  |  |
| 93 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh (sibling hardlink) installer succeeds |  |  |
| 94 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh (sibling hardlink) keeps the exact link target |  |  |
| 95 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh (sibling hardlink) keeps the linked bytes |  |  |
| 96 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh (sibling hardlink) keeps the cleanup entry |  |  |
| 97 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh (sibling hardlink) preserves the distinct hardlink |  |  |
| 98 | r04/F-01 C scripts/github/check-identity.sh via check-identity.ſh (sibling hardlink) warning names scripts/github/check-identity.sh and .claude/agents/git-commit-writer.md |  |  |
| 99 | r04/F-01 C scripts/github/check-identity.sh via local-noteſ.sh (referent hardlink) installer succeeds |  |  |
| 100 | r04/F-01 C scripts/github/check-identity.sh via local-noteſ.sh (referent hardlink) keeps the exact link target |  |  |
| 101 | r04/F-01 C scripts/github/check-identity.sh via local-noteſ.sh (referent hardlink) keeps the linked bytes |  |  |
| 102 | r04/F-01 C scripts/github/check-identity.sh via local-noteſ.sh (referent hardlink) removes the separate cleanup name |  |  |
| 103 | r04/F-01 C scripts/github/check-identity.sh via local-noteſ.sh (referent hardlink) has no dependency warning |  |  |
| 104 | repo-issue and its cases reach both skill directories |  |  |
| 105 | repo-pr and its cases reach both skill directories |  |  |
| 106 | repository no longer carries the retired script |  |  |
| 107 | first install creates no docs/agent-trailers.md |  |  |
| 108 | reinstall leaves an existing override unchanged |  |  |
| 109 | .claude/skills/repo-issue installed with name repo-issue |  |  |
| 110 | .agents/skills/repo-issue installed with name repo-issue |  |  |
| 111 | .claude/skills/repo-pr installed with name repo-pr |  |  |
| 112 | .agents/skills/repo-pr installed with name repo-pr |  |  |
| 113 | .claude/agents/repo-issue-agent.md named repo-issue-agent |  |  |
| 114 | .codex/agents/repo-issue-agent.toml named repo-issue-agent |  |  |
| 115 | .claude/agents/repo-pr-agent.md named repo-pr-agent |  |  |
| 116 | .codex/agents/repo-pr-agent.toml named repo-pr-agent |  |  |
| 117 | installed instruction and workflow links resolve |  |  |
| 118 | every Issue/PR entry a caller names is installed |  |  |
| 119 | upgrade removes shipped .claude/rules/github-handoff.md |  |  |
| 120 | upgrade removes shipped .agents/rules/github-handoff.md |  |  |
| 121 | upgrade removes shipped .claude/rules/repo-handoff.md |  |  |
| 122 | upgrade removes shipped .agents/rules/repo-handoff.md |  |  |
| 123 | upgrade removes shipped docs/github-handoff.md |  |  |
| 124 | upgrade removes shipped docs/diagrams/github-handoff.svg |  |  |
| 125 | upgrade removes shipped docs/repo-handoff.md |  |  |
| 126 | upgrade removes shipped docs/diagrams/repo-handoff.svg |  |  |
| 127 | upgrade removes shipped docs/repo-handoff/README.md |  |  |
| 128 | upgrade removes shipped docs/repo-handoff/diagrams/repo-handoff.svg |  |  |
| 129 | custom or changed .agents/rules/repo-handoff.md is removed on AGENTS.md install |  |  |
| 130 | custom or changed .agents/rules/github-handoff.md is removed on AGENTS.md install |  |  |
| 131 | custom or changed .claude/rules/github-handoff.md is removed on AGENTS.md install |  |  |
| 132 | custom or changed docs/repo-handoff.md is removed on AGENTS.md install |  |  |
| 133 | only the stale reference from the active AGENTS.md is reported |  |  |
| 134 | custom or changed .agents/rules/repo-handoff.md is removed on AGENTS.override.md install |  |  |
| 135 | custom or changed .agents/rules/github-handoff.md is removed on AGENTS.override.md install |  |  |
| 136 | custom or changed .claude/rules/github-handoff.md is removed on AGENTS.override.md install |  |  |
| 137 | custom or changed docs/repo-handoff.md is removed on AGENTS.override.md install |  |  |
| 138 | only the stale reference from the active AGENTS.override.md is reported |  |  |
| 139 | backup filename in active override does not trigger retirement warning |  |  |
| 140 | prose reference in AGENTS.md is reported for Read docs/repo-handoff/README.md. |  |  |
| 141 | prose reference in AGENTS.md is reported for 請先看 @docs/repo-handoff/README.md。 |  |  |
| 142 | prose reference in AGENTS.override.md is reported for Read docs/repo-handoff/README.md. |  |  |
| 143 | prose reference in AGENTS.override.md is reported for 請先看 @docs/repo-handoff/README.md。 |  |  |
| 144 | first install preserves symlink and original and custom rules |  |  |
| 145 | first install preserves mode 0700 for .claude/rules |  |  |
| 146 | first linked install delivers .claude/rules/multi-tool-compatibility.md |  |  |
| 147 | first linked install delivers .claude/rules/supabase-migrations.md |  |  |
| 148 | first linked install delivers .claude/rules/tdd-enforcement.md |  |  |
| 149 | first linked install delivers .claude/rules/work-items.md |  |  |
| 150 | first install preserves mode 0700 for .agents/rules |  |  |
| 151 | first linked install delivers .agents/rules/multi-tool-compatibility.md |  |  |
| 152 | first linked install delivers .agents/rules/supabase-migrations.md |  |  |
| 153 | first linked install delivers .agents/rules/tdd-enforcement.md |  |  |
| 154 | first linked install delivers .agents/rules/work-items.md |  |  |
| 155 | second install preserves symlink and original and custom rules |  |  |
| 156 | second install preserves mode 0700 for .claude/rules |  |  |
| 157 | second linked install delivers .claude/rules/multi-tool-compatibility.md |  |  |
| 158 | second linked install delivers .claude/rules/supabase-migrations.md |  |  |
| 159 | second linked install delivers .claude/rules/tdd-enforcement.md |  |  |
| 160 | second linked install delivers .claude/rules/work-items.md |  |  |
| 161 | second install preserves mode 0700 for .agents/rules |  |  |
| 162 | second linked install delivers .agents/rules/multi-tool-compatibility.md |  |  |
| 163 | second linked install delivers .agents/rules/supabase-migrations.md |  |  |
| 164 | second linked install delivers .agents/rules/tdd-enforcement.md |  |  |
| 165 | second linked install delivers .agents/rules/work-items.md |  |  |
| 166 | first install preserves github-handoff.md shared through .claude |  |  |
| 167 | first install preserves repo-handoff.md shared through .claude |  |  |
| 168 | second install preserves github-handoff.md shared through .claude |  |  |
| 169 | second install preserves repo-handoff.md shared through .claude |  |  |
| 170 | first install preserves github-handoff.md shared through .agents |  |  |
| 171 | first install preserves repo-handoff.md shared through .agents |  |  |
| 172 | second install preserves github-handoff.md shared through .agents |  |  |
| 173 | second install preserves repo-handoff.md shared through .agents |  |  |
| 174 | installer reports the blocked .claude/rules destination |  |  |
| 175 | install preserves mode 0500, symlink and custom rule for .claude/rules |  |  |
| 176 | installer reports the blocked .agents/rules destination |  |  |
| 177 | install preserves mode 0500, symlink and custom rule for .agents/rules |  |  |
| 178 | first install preserves .claude/rules/github-handoff.md and its shipped target |  |  |
| 179 | first install preserves .claude/rules/repo-handoff.md and its shipped target |  |  |
| 180 | second install preserves .claude/rules/github-handoff.md and its shipped target |  |  |
| 181 | second install preserves .claude/rules/repo-handoff.md and its shipped target |  |  |
| 182 | first install preserves .agents/rules/github-handoff.md and its shipped target |  |  |
| 183 | first install preserves .agents/rules/repo-handoff.md and its shipped target |  |  |
| 184 | second install preserves .agents/rules/github-handoff.md and its shipped target |  |  |
| 185 | second install preserves .agents/rules/repo-handoff.md and its shipped target |  |  |
| 186 | first install preserves linked docs/repo-handoff/README.md and its target |  |  |
| 187 | first install preserves linked docs/repo-handoff/diagrams/repo-handoff.svg and its target |  |  |
| 188 | second install preserves linked docs/repo-handoff/README.md and its target |  |  |
| 189 | second install preserves linked docs/repo-handoff/diagrams/repo-handoff.svg and its target |  |  |
| 190 | install preserves mode 0500 and content in the plain team subtree |  |  |
| 191 | first install syncs the plain team subtree and preserves all modes |  |  |
| 192 | second install syncs the plain team subtree and preserves all modes |  |  |
| 193 | install preserves mode 0500 and content in the linked team subtree |  |  |
| 194 | first install syncs the linked team subtree and preserves all modes |  |  |
| 195 | second install syncs the linked team subtree and preserves all modes |  |  |
| 196 | first install reports destination and source for source-root mirror overlap |  |  |
| 197 | first install preserves source-root symlink and complete source rules tree |  |  |
| 198 | second install reports destination and source for source-root mirror overlap |  |  |
| 199 | second install preserves source-root symlink and complete source rules tree |  |  |
| 200 | first install reports destination and source for source-sibling mirror overlap |  |  |
| 201 | first install preserves source-sibling symlink and complete source rules tree |  |  |
| 202 | second install reports destination and source for source-sibling mirror overlap |  |  |
| 203 | second install preserves source-sibling symlink and complete source rules tree |  |  |
| 204 | first install reports destination and source for top-overlap mirror overlap |  |  |
| 205 | first install preserves top-overlap symlink and complete source rules tree |  |  |
| 206 | second install reports destination and source for top-overlap mirror overlap |  |  |
| 207 | second install preserves top-overlap symlink and complete source rules tree |  |  |
| 208 | first install mirrors writable external layout |  |  |
| 209 | first install preserves external symlink and complete source rules tree |  |  |
| 210 | second install mirrors writable external layout |  |  |
| 211 | second install preserves external symlink and complete source rules tree |  |  |
| 212 | first install mirrors writable corresponding layout |  |  |
| 213 | first install preserves corresponding symlink and complete source rules tree |  |  |
| 214 | second install mirrors writable corresponding layout |  |  |
| 215 | second install preserves corresponding symlink and complete source rules tree |  |  |
| 216 | first install reports destination and source for case-alias mirror overlap |  |  |
| 217 | first install preserves case-alias symlink and complete source rules tree |  |  |
| 218 | second install reports destination and source for case-alias mirror overlap |  |  |
| 219 | second install preserves case-alias symlink and complete source rules tree |  |  |
| 220 | first install reports destination and source for trailing-newline mirror overlap |  |  |
| 221 | first install preserves trailing-newline symlink and complete source rules tree |  |  |
| 222 | second install reports destination and source for trailing-newline mirror overlap |  |  |
| 223 | second install preserves trailing-newline symlink and complete source rules tree |  |  |
| 224 | first install mirrors independent path with the same prefix |  |  |
| 225 | first install preserves prefix-external symlink and complete source rules tree |  |  |
| 226 | second install mirrors independent path with the same prefix |  |  |
| 227 | second install preserves prefix-external symlink and complete source rules tree |  |  |
| 228 | dangling symlink is preserved and unavailable rules are reported for both providers |  |  |
| 229 | fresh install prints no removal or keep message |  |  |
| 230 | unmodified .claude/agents/github-pr-agent.md is removed |  |  |
| 231 | removal of .claude/agents/github-pr-agent.md is reported |  |  |
| 232 | unmodified .claude/agents/github-issue-agent.md is removed |  |  |
| 233 | removal of .claude/agents/github-issue-agent.md is reported |  |  |
| 234 | unmodified .codex/agents/github-pr-agent.toml is removed |  |  |
| 235 | removal of .codex/agents/github-pr-agent.toml is reported |  |  |
| 236 | unmodified .codex/agents/github-issue-agent.toml is removed |  |  |
| 237 | removal of .codex/agents/github-issue-agent.toml is reported |  |  |
| 238 | unmodified .claude/rules/github-handoff.md is removed |  |  |
| 239 | removal of .claude/rules/github-handoff.md is reported |  |  |
| 240 | unmodified .agents/rules/github-handoff.md is removed |  |  |
| 241 | removal of .agents/rules/github-handoff.md is reported |  |  |
| 242 | unmodified docs/github-handoff.md is removed |  |  |
| 243 | removal of docs/github-handoff.md is reported |  |  |
| 244 | unmodified docs/diagrams/github-handoff.svg is removed |  |  |
| 245 | removal of docs/diagrams/github-handoff.svg is reported |  |  |
| 246 | a removal names the replacement |  |  |
| 247 | the repo-* names are installed beside the removal |  |  |
| 248 | a second run removes nothing more |  |  |
| 249 | both repo-issue tool references are installed |  |  |
| 250 | both repo-pr tool references are installed |  |  |
| 251 | .claude/skills/repo-issue/scripts/resolve-repo is installed executable and matches source |  |  |
| 252 | .claude/skills/repo-issue copy gives the template's result |  |  |
| 253 | .claude/skills/repo-pr/scripts/resolve-repo is installed executable and matches source |  |  |
| 254 | .claude/skills/repo-pr copy gives the template's result |  |  |
| 255 | .agents/skills/repo-issue/scripts/resolve-repo is installed executable and matches source |  |  |
| 256 | .agents/skills/repo-issue copy gives the template's result |  |  |
| 257 | .agents/skills/repo-pr/scripts/resolve-repo is installed executable and matches source |  |  |
| 258 | .agents/skills/repo-pr copy gives the template's result |  |  |
| 259 | no earlier-name file under .claude/, .agents/, .codex/agents/ or docs/ |  |  |
| 260 | fresh install: .claude/skills/repo-issue/scripts/resolve-repo is executable and matches source |  |  |
| 261 | fresh install: .claude/skills/repo-pr/scripts/resolve-repo is executable and matches source |  |  |
| 262 | fresh install: .agents/skills/repo-issue/scripts/resolve-repo is executable and matches source |  |  |
| 263 | fresh install: .agents/skills/repo-pr/scripts/resolve-repo is executable and matches source |  |  |
| 264 | upgrade+reinstall: .claude/skills/repo-issue/scripts/resolve-repo is executable and matches source |  |  |
| 265 | upgrade+reinstall: .claude/skills/repo-pr/scripts/resolve-repo is executable and matches source |  |  |
| 266 | upgrade+reinstall: .agents/skills/repo-issue/scripts/resolve-repo is executable and matches source |  |  |
| 267 | upgrade+reinstall: .agents/skills/repo-pr/scripts/resolve-repo is executable and matches source |  |  |
| 268 | standalone copied repo-issue skill resolves test repo independently |  |  |
| 269 | all relative links and anchors in installed .claude/skills/repo-pr resolve |  |  |
| 270 | installed .claude/skills/repo-pr/SKILL.md matches template |  |  |
| 271 | installed .claude/skills/repo-pr/references/create.md matches template |  |  |
| 272 | installed .claude/skills/repo-pr/references/update.md matches template |  |  |
| 273 | installed .claude/skills/repo-pr/references/reply.md matches template |  |  |
| 274 | installed .claude/skills/repo-pr/references/close.md matches template |  |  |
| 275 | installed .claude/skills/repo-pr/references/closing-eligibility.md matches template |  |  |
| 276 | installed .claude/skills/repo-pr/references/approval-records.md matches template |  |  |
| 277 | installed .claude/skills/repo-pr/references/examples.md matches template |  |  |
| 278 | installed .claude/skills/repo-pr/references/tool-gh.md matches template |  |  |
| 279 | installed .claude/skills/repo-pr/references/tool-github-mcp.md matches template |  |  |
| 280 | installed .claude/skills/repo-pr/references/tool-gitlab.md matches template |  |  |
| 281 | installed .claude/skills/repo-pr/scripts/trailer matches template |  |  |
| 282 | installed .claude/skills/repo-pr/scripts/resolve-repo matches shared source |  |  |
| 283 | all relative links and anchors in installed .agents/skills/repo-pr resolve |  |  |
| 284 | installed .agents/skills/repo-pr/SKILL.md matches template |  |  |
| 285 | installed .agents/skills/repo-pr/references/create.md matches template |  |  |
| 286 | installed .agents/skills/repo-pr/references/update.md matches template |  |  |
| 287 | installed .agents/skills/repo-pr/references/reply.md matches template |  |  |
| 288 | installed .agents/skills/repo-pr/references/close.md matches template |  |  |
| 289 | installed .agents/skills/repo-pr/references/closing-eligibility.md matches template |  |  |
| 290 | installed .agents/skills/repo-pr/references/approval-records.md matches template |  |  |
| 291 | installed .agents/skills/repo-pr/references/examples.md matches template |  |  |
| 292 | installed .agents/skills/repo-pr/references/tool-gh.md matches template |  |  |
| 293 | installed .agents/skills/repo-pr/references/tool-github-mcp.md matches template |  |  |
| 294 | installed .agents/skills/repo-pr/references/tool-gitlab.md matches template |  |  |
| 295 | installed .agents/skills/repo-pr/scripts/trailer matches template |  |  |
| 296 | installed .agents/skills/repo-pr/scripts/resolve-repo matches shared source |  |  |
| 297 | installed Claude repo-pr-agent.md matches template |  |  |
| 298 | installed Codex repo-pr-agent.toml matches template |  |  |

### `test_repo_resolver.sh` → `tests/repo/test_repo_resolver.py`（236）

| # | 完整描述 | 方法 ID | 備註 |
|---|---|---|---|
| 1 | a run that starts ssh is caught |  |  |
| 2 | a run that starts gh is caught |  |  |
| 3 | a run that starts ls is caught |  |  |
| 4 | a run that starts find is caught |  |  |
| 5 | a run that starts sort is caught |  |  |
| 6 | a run that starts cat is caught |  |  |
| 7 | a run that starts sed is caught |  |  |
| 8 | a run that starts awk is caught |  |  |
| 9 | a run that starts tr is caught |  |  |
| 10 | a run that starts dirname is caught |  |  |
| 11 | a run that starts basename is caught |  |  |
| 12 | a run that starts readlink is caught |  |  |
| 13 | a run that starts stat is caught |  |  |
| 14 | a run that starts realpath is caught |  |  |
| 15 | resolve-repo exists and is executable |  |  |
| 16 | https://github.com/acme/widgets.git resolves to github.com/acme/widgets |  |  |
| 17 | git@github.com:acme/widgets.git resolves to github.com/acme/widgets |  |  |
| 18 | ssh://git@github.com:22/acme/widgets resolves to github.com/acme/widgets |  |  |
| 19 | ssh://git@github.com:2222/acme/widgets.git resolves to github.com/acme/widgets |  |  |
| 20 | https://github.com/acme/widgets resolves to github.com/acme/widgets |  |  |
| 21 | a URL rewritten by url.insteadOf resolves as rewritten |  |  |
| 22 | a GitLab subgroup keeps every segment before the last as the owner |  |  |
| 23 | a URL carrying a user and a token |  |  |
| 24 | output contains neither the user nor the secret |  |  |
| 25 | not a git repository |  |  |
| 26 | no remote |  |  |
| 27 | the only remote cannot be parsed |  |  |
| 28 | two remotes that cannot be parsed are none/unparsed, not ambiguous |  |  |
| 29 | a changed remote URL is read again on the next run |  |  |
| 30 | HTTPS and SSH remotes for the same repository count as one |  |  |
| 31 | fork with default 'base' on upstream |  |  |
| 32 | fork with default 'github.com/acme/widgets' on upstream |  |  |
| 33 | fork with default 'acme/widgets' on upstream |  |  |
| 34 | fork with default 'acme/widgets' written on the first remote, as gh does |  |  |
| 35 | fork without a default chooses neither origin nor upstream |  |  |
| 36 | two defaults pointing at different repositories conflict |  |  |
| 37 | an owner/repo default matching candidates on two hosts is not unique |  |  |
| 38 | a default matching no candidate is ignored |  |  |
| 39 | a default of unrecognised form is ignored |  |  |
| 40 | one repository with an unusable default is still resolved |  |  |
| 41 | one parsed and one unparsed remote are ambiguous |  |  |
| 42 | --remote upstream is used as named |  |  |
| 43 | --remote naming a missing remote does not fall back |  |  |
| 44 | --remote naming an unparsable remote does not fall back |  |  |
| 45 | HTTPS remote ignores an SSH configuration with Match |  |  |
| 46 | literal alias mapped statically |  |  |
| 47 | dotted alias mapped statically |  |  |
| 48 | user configuration with Match |  |  |
| 49 | user configuration with Include of a missing file |  |  |
| 50 | user configuration with CanonicalizeHostname |  |  |
| 51 | dotted host under a static wildcard HostName takes that HostName, not the written host |  |  |
| 52 | wildcard entry before the literal alias, both with HostName |  |  |
| 53 | Host * with options other than HostName |  |  |
| 54 | only HostName entry negates this host |  |  |
| 55 | only HostName entry negates another host |  |  |
| 56 | core.sshCommand is set |  |  |
| 57 | the replacement command is not printed |  |  |
| 58 | GIT_SSH_COMMAND is set |  |  |
| 59 | GIT_SSH_COMMAND is not printed |  |  |
| 60 | GIT_SSH is set |  |  |
| 61 | GIT_SSH is not printed |  |  |
| 62 | global HostName before any Host |  |  |
| 63 | HostName with a %h token |  |  |
| 64 | dotless host with no mapping |  |  |
| 65 | no SSH configuration files |  |  |
| 66 | an existing but unreadable configuration file |  |  |
| 67 | an unreadable file leaves a dotted SSH host unconfirmed |  |  |
| 68 | quoted Host patterns: target unconfirmed |  |  |
| 69 | quoted Host patterns: candidate, push and pushread unconfirmed |  |  |
| 70 | quoted Host patterns: no comment text in any host |  |  |
| 71 | a literal bracket in a Host pattern: target unconfirmed |  |  |
| 72 | a literal bracket in a Host pattern: candidate, push and pushread unconfirmed |  |  |
| 73 | a literal bracket in a Host pattern: no comment text in any host |  |  |
| 74 | a HostName with a trailing comment: target unconfirmed |  |  |
| 75 | a HostName with a trailing comment: candidate, push and pushread unconfirmed |  |  |
| 76 | a HostName with a trailing comment: no comment text in any host |  |  |
| 77 | a quoted HostName: target unconfirmed |  |  |
| 78 | a quoted HostName: candidate, push and pushread unconfirmed |  |  |
| 79 | a quoted HostName: no comment text in any host |  |  |
| 80 | a Host line with a trailing comment: target unconfirmed |  |  |
| 81 | a Host line with a trailing comment: candidate, push and pushread unconfirmed |  |  |
| 82 | a Host line with a trailing comment: no comment text in any host |  |  |
| 83 | a quoted directive name: target unconfirmed |  |  |
| 84 | a quoted directive name: candidate, push and pushread unconfirmed |  |  |
| 85 | a quoted directive name: no comment text in any host |  |  |
| 86 | an upper-case Host pattern does not match the lower-case host, as in OpenSSH |  |  |
| 87 | upper-case pattern: candidate, push and pushread keep github.com |  |  |
| 88 | mixed-case scp URL: host mixed.example, as OpenSSH selects |  |  |
| 89 | mixed-case scp URL: candidate, push and pushread name mixed.example |  |  |
| 90 | mixed-case ssh:// URL: host mixed.example, as OpenSSH selects |  |  |
| 91 | mixed-case ssh:// URL: candidate, push and pushread name mixed.example |  |  |
| 92 | mixed-case URL while the lower-case alias maps to github.com: host mixed.example, as OpenSSH selects |  |  |
| 93 | mixed-case URL while the lower-case alias maps to github.com: candidate, push and pushread name mixed.example |  |  |
| 94 | lower-case scp URL (control): host lower.example, as OpenSSH selects |  |  |
| 95 | lower-case scp URL (control): candidate, push and pushread name lower.example |  |  |
| 96 | lower-case ssh:// URL (control): host lower.example, as OpenSSH selects |  |  |
| 97 | lower-case ssh:// URL (control): candidate, push and pushread name lower.example |  |  |
| 98 | a mixed-case host with no SSH entry is reported in lower case |  |  |
| 99 | ssh:// URL with an encoded host: unparsed, nothing resolved |  |  |
| 100 | ssh:// URL with an encoded host: candidate, push and pushread unparsed |  |  |
| 101 | ssh:// URL with an encoded host: no encoded text in the output |  |  |
| 102 | ssh:// URL with an encoded owner: unparsed, nothing resolved |  |  |
| 103 | ssh:// URL with an encoded owner: candidate, push and pushread unparsed |  |  |
| 104 | ssh:// URL with an encoded owner: no encoded text in the output |  |  |
| 105 | ssh:// URL with an encoded repository: unparsed, nothing resolved |  |  |
| 106 | ssh:// URL with an encoded repository: candidate, push and pushread unparsed |  |  |
| 107 | ssh:// URL with an encoded repository: no encoded text in the output |  |  |
| 108 | https URL with an encoded owner: unparsed, nothing resolved |  |  |
| 109 | https URL with an encoded owner: candidate, push and pushread unparsed |  |  |
| 110 | https URL with an encoded owner: no encoded text in the output |  |  |
| 111 | plain ssh:// URL (control) still resolves |  |  |
| 112 | encoded credentials are dropped, not judged |  |  |
| 113 | scp form keeps its literal path, as Git passes it |  |  |
| 114 | github.com is GitHub |  |  |
| 115 | *.ghe.com is GitHub |  |  |
| 116 | gitlab.com is GitLab |  |  |
| 117 | gitlab.<domain> is GitLab |  |  |
| 118 | another host is unknown |  |  |
| 119 | cli is none when gh is not on PATH |  |  |
| 120 | one url, no pushurl, no push-only rewrite: push lines |  |  |
| 121 | one url, no pushurl, no push-only rewrite: the candidate is the fetch side |  |  |
| 122 | status and repository are unchanged by push settings |  |  |
| 123 | one url, no pushurl, pushInsteadOf sends pushes elsewhere: push lines |  |  |
| 124 | one url, no pushurl, pushInsteadOf sends pushes elsewhere: the candidate is the fetch side |  |  |
| 125 | pushInsteadOf does not change the target |  |  |
| 126 | two urls and no pushurl push to both: push lines |  |  |
| 127 | two urls and no pushurl push to both: the candidate is the fetch side |  |  |
| 128 | a pushurl for another repository: push lines |  |  |
| 129 | a pushurl for another repository: the candidate is the fetch side |  |  |
| 130 | a pushurl is never reported as the target |  |  |
| 131 | two pushurls: push lines |  |  |
| 132 | two pushurls: the candidate is the fetch side |  |  |
| 133 | pushInsteadOf does not rewrite an explicit pushurl: push lines |  |  |
| 134 | pushInsteadOf does not rewrite an explicit pushurl: the candidate is the fetch side |  |  |
| 135 | a push URL that cannot be parsed: push lines |  |  |
| 136 | a push URL that cannot be parsed: the candidate is the fetch side |  |  |
| 137 | a push destination through an unconfirmed SSH host: push lines |  |  |
| 138 | a push destination through an unconfirmed SSH host: the candidate is the fetch side |  |  |
| 139 | HTTPS push whose read side is rewritten to SSH with a replaced SSH command: push lines |  |  |
| 140 | HTTPS push whose read side is rewritten to SSH with a replaced SSH command: the candidate is the fetch side |  |  |
| 141 | reading the push destination is rewritten to another repository: push lines |  |  |
| 142 | reading the push destination is rewritten to another repository: the candidate is the fetch side |  |  |
| 143 | an included file maps the alias |  |  |
| 144 | control: the same Include after a Host line |  |  |
| 145 | a missing file under an enterable directory includes nothing |  |  |
| 146 | a missing file under a directory that can be entered but not listed includes nothing |  |  |
| 147 | control: a directory on the way cannot be entered |  |  |
| 148 | two paths on one line are both read |  |  |
| 149 | control: only the first path |  |  |
| 150 | a relative path is read from the user configuration's directory |  |  |
| 151 | control: a file of that name elsewhere is not read |  |  |
| 152 | a ~/ path in the user configuration |  |  |
| 153 | control: a ~/ path in the system configuration |  |  |
| 154 | a global HostName after an included Host entry stays global |  |  |
| 155 | control: the same HostName before the Include gives the same result |  |  |
| 156 | a second Include after an included Host entry is still global |  |  |
| 157 | control: a Host line of its own before the second Include |  |  |
| 158 | a missing path and an existing one on one line |  |  |
| 159 | text after a comment mark is never read as a path |  |  |
| 160 | an Include after a Host line |  |  |
| 161 | an Include with a trailing comment |  |  |
| 162 | a backslash-escaped space |  |  |
| 163 | a quoted path |  |  |
| 164 | a %h token |  |  |
| 165 | an environment variable |  |  |
| 166 | a bracket pattern |  |  |
| 167 | a brace pattern |  |  |
| 168 | a ~user path |  |  |
| 169 | a ~/ path in the system configuration |  |  |
| 170 | a path naming a directory |  |  |
| 171 | an included file that cannot be read |  |  |
| 172 | an included file holding Match host * |  |  |
| 173 | an included file holding CanonicalizeHostname yes |  |  |
| 174 | an included file holding "HostName" proxy.example.com |  |  |
| 175 | an Include after a Host line inside an included file |  |  |
| 176 | HTTPS ignores an Include after a Host line |  |  |
| 177 | HTTPS ignores an Include with a comment |  |  |
| 178 | system default shape with an empty include directory |  |  |
| 179 | system default shape with no include directory |  |  |
| 180 | a wildcard matching a file that maps the alias |  |  |
| 181 | control: the same wildcard after a Host line |  |  |
| 182 | a ? wildcard |  |  |
| 183 | two matches, one with an applicable HostName |  |  |
| 184 | the same two matches with their names swapped |  |  |
| 185 | two matches that both map the alias |  |  |
| 186 | a match whose name holds a space is one file |  |  |
| 187 | control: the same name written out is two paths |  |  |
| 188 | a match whose name holds a line break is one file |  |  |
| 189 | a hidden file is not matched by * |  |  |
| 190 | control: the same file without the leading dot |  |  |
| 191 | a wildcard in a directory component |  |  |
| 192 | a wildcard matching a directory |  |  |
| 193 | a match holding Match |  |  |
| 194 | a wildcard in a directory that can be entered but not listed |  |  |
| 195 | a wildcard in a directory that cannot be entered |  |  |
| 196 | one of the matches cannot be read |  |  |
| 197 | an empty wildcard match with a later mapping (default options) |  |  |
| 198 | the same with failglob set at startup |  |  |
| 199 | a hidden file and *.conf (default options) |  |  |
| 200 | the same with dotglob set at startup |  |  |
| 201 | an upper-case suffix and *.conf (default options) |  |  |
| 202 | the same with nocaseglob set at startup |  |  |
| 203 | an extended-glob-looking name (default options) |  |  |
| 204 | the same with extglob set at startup |  |  |
| 205 | a GLOBIGNORE set at startup filters no match |  |  |
| 206 | a writable GLOBIGNORE set at startup |  |  |
| 207 | a read-only non-empty GLOBIGNORE leaves the host unconfirmed |  |  |
| 208 | a read-only GLOBIGNORE causes no shell error |  |  |
| 209 | a read-only empty GLOBIGNORE filters nothing |  |  |
| 210 | a read-only empty GLOBIGNORE causes no shell error |  |  |
| 211 | system default shape with an empty directory under a read-only GLOBIGNORE |  |  |
| 212 | a match that a read-only GLOBIGNORE would hide leaves the host unconfirmed |  |  |
| 213 | a base directory with brackets and a match (default options) |  |  |
| 214 | a base directory with brackets and a match under a read-only GLOBIGNORE |  |  |
| 215 | a base directory with brackets and no match under a read-only GLOBIGNORE |  |  |
| 216 | two paths on one line are split on blanks whatever IFS a startup file set |  |  |
| 217 | expand_glob leaves the caller's state as it was (set -f; shopt -s dotglob failglob extglob nocaseglob; GLOBIGNORE="x*") |  |  |
| 218 | expand_glob leaves the caller's state as it was (set +f; unset GLOBIGNORE) |  |  |
| 219 | expand_glob leaves the caller's state as it was (set -f; readonly GLOBIGNORE="*.bak") |  |  |
| 220 | Host * after a wildcard Include is matched, not expanded |  |  |
| 221 | control: the same entry without the Include |  |  |
| 222 | two levels, the second maps the alias |  |  |
| 223 | control: the nested Include after its own Host line |  |  |
| 224 | sixteen included files are all read |  |  |
| 225 | a seventeenth level is not followed |  |  |
| 226 | one file included once by each of two chains is not a cycle |  |  |
| 227 | control: a file that includes its includer is a cycle |  |  |
| 228 | a relative path in a nested file resolves against the starting directory |  |  |
| 229 | a file that includes itself |  |  |
| 230 | two files that include each other |  |  |
| 231 | a nested file holding Match |  |  |
| 232 | push, read and candidate locations are judged separately with a followed Include |  |  |
| 233 | delivered .claude/skills/repo-issue/scripts/resolve-repo is executable and matches maintained source |  |  |
| 234 | delivered .claude/skills/repo-pr/scripts/resolve-repo is executable and matches maintained source |  |  |
| 235 | delivered .agents/skills/repo-issue/scripts/resolve-repo is executable and matches maintained source |  |  |
| 236 | delivered .agents/skills/repo-pr/scripts/resolve-repo is executable and matches maintained source |  |  |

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

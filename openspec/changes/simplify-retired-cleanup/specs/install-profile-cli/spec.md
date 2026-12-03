# Spec Delta

## ADDED Requirements

### Requirement: Retired entries are removed whether or not they were modified
On every install, install.sh SHALL remove each retired entry that exists in the target project, whatever its content, permissions or extra files, and SHALL report each removal with what replaces it. Paths with a symbolic link follow the symbolic-link cleanup requirement. This step SHALL remove no other path, and running it again SHALL remove and report nothing.

#### Scenario: Paths covered
- **WHEN** the step runs
- **THEN** it considers the skill directories `github-issue`, `github-pr` and `change-review` under `.claude/skills/` and `.agents/skills/`; `github-issue-agent` and `github-pr-agent` under `.claude/agents/` (`.md`) and `.codex/agents/` (`.toml`); `github-handoff.md` and `repo-handoff.md` under `.claude/rules/` and `.agents/rules/`; `docs/github-handoff.md`, `docs/diagrams/github-handoff.svg`, `docs/repo-handoff.md`, `docs/diagrams/repo-handoff.svg`, `docs/repo-handoff/README.md` and `docs/repo-handoff/diagrams/repo-handoff.svg`; `scripts/github/check-identity.sh`; `references/acceptance-cases.md` of the `openspec-commit` and `git-commit-writer` skills and `scripts/commit-scoped` of the `git-commit-writer` skill, under both skill directories
- **AND** it deletes no other file or directory, except the emptied parent directories named below

#### Scenario: Fresh install
- **WHEN** install.sh runs on a project with no earlier installation
- **THEN** no retired entry exists afterwards and no removal is reported

#### Scenario: Unmodified earlier copies
- **WHEN** a project holds retired entries exactly as an earlier version shipped them
- **THEN** install.sh removes all of them, reports each removal, and installs `repo-issue`, `repo-pr`, `change-design-review`, `change-impl-review` and their agents

#### Scenario: Locally modified copies
- **WHEN** `.claude/skills/github-pr/SKILL.md` was edited, `.claude/skills/change-review/` holds a file that was never shipped, a retired agent definition has its executable bit changed, and `scripts/github/check-identity.sh` holds local changes
- **THEN** install.sh removes each of them exactly as it removes an unmodified copy and reports each removal

#### Scenario: Reports name the replacement
- **WHEN** install.sh removes a retired entry
- **THEN** the report names the path and what replaces it: `repo-issue` or `repo-pr` for a `github-*` skill or agent, `change-design-review` and `change-impl-review` for `change-review`, the retirement of the handoff guidance for a guide, rule or diagram, that the GitHub handoff no longer uses it for `check-identity.sh`, the source repository's test bank for an acceptance reference, and native Git for `commit-scoped`

#### Scenario: Emptied parent directories
- **WHEN** removing `scripts/github/check-identity.sh` leaves `scripts/github` empty, or removing an acceptance reference leaves that skill's `references` directory empty
- **THEN** install.sh removes `scripts/github`, then `scripts` if it is empty too, or the empty `references` directory
- **AND** a parent directory that still holds other entries is left in place with those entries untouched

#### Scenario: Second run
- **WHEN** install.sh runs again on the same project
- **THEN** it removes nothing further and prints no removal report

## MODIFIED Requirements

### Requirement: Retired repo-handoff guidance is removed safely
On upgrade, the installer SHALL remove the retired repo-handoff guidance at its original paths as a retired entry, whether or not a copy was modified. It SHALL preserve and report symlinked copies, including symlinked ancestors. Rule copies in different provider directories SHALL be assessed independently.

#### Scenario: Mixed installation
- **WHEN** an upgrade finds original guides at old and new paths, an original Claude rule, and a locally modified Antigravity rule
- **THEN** all of them are removed and each removal is reported, and a second install neither recreates retired files nor reports them again

#### Scenario: One provider rule is a symbolic link
- **WHEN** `.claude/rules/repo-handoff.md` is a regular file and `.agents/rules/repo-handoff.md` is a symbolic link
- **THEN** the Claude rule is removed, and the Antigravity link and the file it points to are left in place and reported

#### Scenario: Project instructions reference the retired guide
- **WHEN** a project-owned root instruction file links to the retired guide
- **THEN** the installer leaves the instructions intact and reports the stale reference for the project owner

### Requirement: 舊版清理遇到符號連結時保留並回報
installer SHALL 逐項檢查安裝根目錄以下直到清理目標本身的路徑。任何一層是符號連結時，清理步驟 MUST 保留連結及其指向的內容，並在輸出指出目標與遇到的連結。此條件適用於兩處 mutation-setup、mutation-check、entropy-check，openspec/.entropy-state，舊 git-commit-writer 與 doc-updater agent、兩處 openspec-commits.md，以及所有退役項目和其空目錄清理。

當這些清理項目互相重疊時，installer MUST 優先保留符號連結指向的檔案或目錄。刪除目標若會使本要求所保留的連結失去指向的內容，installer MUST 跳過該目標，並回報目標和依賴它的連結。此規則適用於同批、跨批、遞迴刪除和空目錄清理。

清理依賴 MUST 以當前仍存且可解析的連結為準。解析 MUST 保留指向字串的全部字元，包含末端換行。若無法讀取需要解析的連結，installer MUST 在該階段刪除前回傳非零。

#### Scenario: 祖先或目標是符號連結
- **WHEN** 清理路徑含有目錄連結，或其末端是有效或已失效的連結
- **THEN** 該項保留並回報；同次安裝中的其他一般路徑仍依原有條件清理

#### Scenario: 一般清理目標與保留的連結重疊
- **WHEN** 普通檔案是保留連結的指向，或待刪目錄是指向的目錄或包含該內容
- **THEN** 保留會影響連結的清理目標與其中的內容，顯示該清理目標與相關連結，並照常處理無關的一般路徑

#### Scenario: 退役 skill 被另一個退役路徑的連結指向
- **WHEN** `.agents/skills/github-pr` 是指向 `.claude/skills/github-pr` 的符號連結
- **THEN** 兩者都保留並回報，連結仍可讀；同次安裝中其他沒有連結依賴的退役項目照常刪除

#### Scenario: 安裝途中新增或移除連結依賴
- **WHEN** 規則鏡像建立新的連結或替換原本有依賴的連結
- **THEN** 後續清理保留新連結所需的路徑，照常清理失去依賴且符合條件的路徑，輸出對應實際保留結果

#### Scenario: 硬連結有不同的目錄項目
- **WHEN** 一般清理目標與保留的符號連結指向共用 inode，但刪除該目標不會移除解析使用的目錄項目
- **THEN** 清理該目標，不回報連結依賴，保留的連結及其指向仍可讀

#### Scenario: 不同拼法解析到同一目錄項目
- **WHEN** 檔案系統把保留連結的指向拼法解析到清理目標的同一目錄項目
- **THEN** 保留該項及內容並回報清理目標與相關連結，結果不受 installer 的 locale 影響

#### Scenario: 清理舊 identity 腳本及空目錄
- **WHEN** 腳本路徑完全沒有連結，且沒有保留的連結指向該腳本
- **THEN** 不論內容是否修改，移除腳本，僅依序移除已空且無連結依賴的 scripts/github 和 scripts。若腳本路徑含連結，或保留的連結依賴該腳本，保留腳本及目錄

#### Scenario: 一般專案重跑
- **WHEN** 清理路徑皆無連結且連續安裝兩次
- **THEN** 退役副本經第一次安裝即消失，應保留的內容在兩次安裝後均存在，第二次安裝成功

## REMOVED Requirements

### Requirement: Retired skill acceptance references are removed only when unmodified
**Reason**: Installed skills are managed copies that the installer overwrites on every run; protecting only retired copies from local edits was inconsistent and required a list of shipped blobs.
**Migration**: Covered by "Retired entries are removed whether or not they were modified". A modified `references/acceptance-cases.md` is now removed on upgrade; keep local cases outside the installed skill directories.

### Requirement: Entries retired by the rename are removed only when unmodified
**Reason**: Same as above; the shipped-version record (`scripts/skills/retired-rename-manifest.txt`) and per-version comparison are removed.
**Migration**: Covered by "Retired entries are removed whether or not they were modified". Modified `github-*` skills and agents are removed on upgrade; move local work to the `repo-*` entries' source or outside the installed directories before upgrading.

### Requirement: The earlier change-review skill is removed only when unmodified
**Reason**: Same as above.
**Migration**: Covered by "Retired entries are removed whether or not they were modified". A modified `change-review` directory is removed on upgrade.

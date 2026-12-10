# Spec: install-profile-cli

## Purpose

Defines the CLI interface and runtime behaviours of `install.sh` — the script used to install template profiles into a target project.

## Requirements

### Requirement: 預設只裝 common
不帶參數執行 `install.sh` 時，腳本 SHALL 只安裝 `template/common/` 的內容。

#### Scenario: 無參數執行
- **WHEN** `bash install.sh`
- **THEN** `common/` 內容複製到目標專案，語言 profile 內容與 mutation skills 不被安裝

### Requirement: profile 參數選擇安裝內容
`install.sh` SHALL 透過位置參數接受要額外安裝的 `python` 或 `node` profile。

#### Scenario: 指定單一 profile
- **WHEN** `bash install.sh python`
- **THEN** `common/` + `python/` 內容皆安裝，並選擇 Python 對應的第三方 mutation skills

#### Scenario: 指定多個 profile
- **WHEN** `bash install.sh python node`
- **THEN** `common/` + `python/` + `node/` 內容皆安裝，並選擇兩個語言 runner 與一個共用 triage

#### Scenario: 未知 profile 名稱
- **WHEN** `bash install.sh ruby`
- **THEN** 印出錯誤訊息，列出可用 profile，exit code 非零，且在寫入目標專案或呼叫 third-party installer 前停止

### Requirement: skills 複製到兩個目的地
`common/skills/` 中由 wk-agent-ops 維護的 skills SHALL 同時複製到 `.claude/skills/` 和 `.agents/skills/`。第三方 mutation skills MUST NOT 放入或由 `common/skills/` 複製，必須經 skills CLI 以 project-local canonical install 與 Provider links 管理。

#### Scenario: skills 安裝
- **WHEN** 安裝任何 profile
- **THEN** `common/skills/<name>/` 出現在目標的 `.claude/skills/<name>/` 和 `.agents/skills/<name>/`

#### Scenario: 第三方 mutation skills 不納入 template copy
- **WHEN** installer 安裝語言 profile
- **THEN** runner 與 triage 來自 `testland/qa` 的 project-local install，而不是 template 中的複本

#### Scenario: legacy 自有 mutation skills 清理
- **WHEN** target 中存在舊 installer 產生的 `.claude/skills/mutation-setup`、`.agents/skills/mutation-setup`、`.claude/skills/mutation-check` 或 `.agents/skills/mutation-check`
- **THEN** installer 逐項依下列舊版清理路徑條件移除可清理的目標，並保留其他 skill 目錄

### Requirement: 語言 profile 自動安裝第三方 mutation skills
當使用者選擇 `node` 或 `python` profile 時，installer SHALL 在 target repository 以 skills CLI 的 project scope，一次安裝對應 `testland/qa` runner 與去重後的 `mutant-survival-triage`，並選擇 Claude Code、Codex 與 Antigravity。installer MUST 保持預設 link mode，MUST NOT 使用 global scope 或 copy mode，也 MUST NOT 修改目標專案的 application manifest、lockfile 或 mutation runner 設定。

#### Scenario: 安裝 node profile
- **WHEN** 使用者執行 `bash install.sh node`
- **THEN** installer 對 target project 安裝 `stryker-mutation` 與 `mutant-survival-triage`，並選擇三個支援 Provider

#### Scenario: 安裝多個 profile
- **WHEN** 使用者執行 `bash install.sh python node`
- **THEN** installer 在同一次 third-party install 中選擇 `mutmut-mutation`、`stryker-mutation` 與一個 `mutant-survival-triage`

#### Scenario: common-only 不安裝 mutation skills
- **WHEN** 使用者不帶 profile 執行 installer
- **THEN** installer 不呼叫 skills CLI，也不猜測目標專案語言

### Requirement: 第三方 skill 安裝失敗時提供可重播提示
installer SHALL 在執行前檢查 `npx`，並以 third-party command 的 exit code 判定安裝是否成功。缺少 `npx` 或 command 失敗時，installer MUST 清楚列出未安裝 skills 與可在 target repository 重播的完整命令，MUST NOT 自動改用 global/copy fallback，且整體命令 MUST 以非零結束。

#### Scenario: npx 不存在
- **WHEN** 使用者安裝語言 profile 但 PATH 中沒有 `npx`
- **THEN** installer 不執行第三方安裝，顯示對應 `npx skills add` 命令並以非零結束

#### Scenario: skills CLI 執行失敗
- **WHEN** third-party install 因網路、registry、repository 或 skill 名稱問題失敗
- **THEN** installer 保留原始錯誤、顯示相同的可重播命令與未完成 skills，並以非零結束

#### Scenario: 失敗後重跑
- **WHEN** 使用者修正環境後以相同 profiles 重跑 installer
- **THEN** common/profile 檔案同步與 third-party skill 安裝可安全重複執行，不產生重複 runner 或 triage

### Requirement: hooks 安裝到 .git/hooks/ 並設定執行權限
語言 profile 的 `hooks/` 腳本 SHALL 複製到目標專案的 `.git/hooks/`。

#### Scenario: python profile 的 pre-commit hook 安裝
- **WHEN** `bash install.sh python`
- **THEN** `template/python/hooks/pre-commit` 複製到 `TARGET/.git/hooks/pre-commit`，且有執行權限

#### Scenario: 目標不是 git repo
- **WHEN** TARGET 目錄下沒有 `.git/`
- **THEN** 印出錯誤訊息並中止安裝

### Requirement: 顯示安裝目標與結果
install.sh 執行時 SHALL 顯示 source、target 和安裝的 profile 清單。

#### Scenario: 安裝完成輸出
- **WHEN** 安裝成功
- **THEN** 顯示已安裝的 profile 名稱與目標路徑

### Requirement: Managed vs seed doc ownership
install.sh SHALL classify shipped files as managed or seed using target-root-relative paths.
Managed files SHALL be overwritten on each install; seed files SHALL be copied only if absent.
Managed files MAY live outside `docs/`. Missing parents SHALL be created; installed paths SHALL NOT change.
Managed: `docs/agent-protocol.md`, `docs/okf-conventions.md`, `docs/mutation-testing.md`,
`docs/openspec-workflow.md`, `work-items/AGENTS.md`.
Seed: `docs/architecture.md`, `docs/conventions.md`.

#### Scenario: Managed doc is overwritten on re-install
- **WHEN** a target already has a modified `docs/agent-protocol.md` and install.sh runs
- **THEN** `docs/agent-protocol.md` is overwritten with the template's current version

#### Scenario: Seed doc is preserved on re-install
- **WHEN** a target already has a `docs/architecture.md` with project content and install.sh runs
- **THEN** `docs/architecture.md` is left unchanged (not overwritten)

#### Scenario: First install seeds both kinds
- **WHEN** install.sh runs against a target with no `docs/`
- **THEN** both managed and seed docs are created from the template

#### Scenario: Managed file outside docs/ is created and refreshed
- **WHEN** install.sh runs against a target with no `work-items/` directory, and runs again after
  the installed `work-items/AGENTS.md` has been edited locally
- **THEN** the first run creates `work-items/AGENTS.md` from the template
- **AND** the second run overwrites it with the template's current version

#### Scenario: Managed delivery does not touch records
- **WHEN** a target contains `work-items/WI-20260101-topic/` with record files and install.sh runs
- **THEN** only `work-items/AGENTS.md` is written
- **AND** no file inside any `work-items/WI-*/` directory is created, modified, or removed

### Requirement: Managed files carry a do-not-edit banner
Every managed file shipped by install.sh SHALL carry a banner at the top indicating it is
managed by wk-agent-ops and that local edits are overwritten on install, so downstream editors
are not surprised by clobbered changes.

#### Scenario: Managed doc banner present
- **WHEN** a managed doc (e.g. `docs/agent-protocol.md`) is read
- **THEN** its first lines state it is managed upstream and that edits will be overwritten on install

#### Scenario: Seed doc has no managed banner
- **WHEN** a seed doc (e.g. `docs/architecture.md`) is read
- **THEN** it does not carry the managed banner (it is project-owned)

#### Scenario: Managed file outside docs/ carries the banner
- **WHEN** `work-items/AGENTS.md` is read in the template or in an installed target
- **THEN** it carries the same managed banner

### Requirement: AGENTS.md remains copy-once
install.sh SHALL continue to copy `AGENTS.md` only when absent in the target, preserving the
downstream project's own additions. Protocol updates reach the project through the managed
`docs/agent-protocol.md`, not by overwriting `AGENTS.md`.

#### Scenario: Existing AGENTS.md is preserved but protocol doc updates
- **WHEN** a target already has an `AGENTS.md` and install.sh runs
- **THEN** `AGENTS.md` is not overwritten
- **AND** `docs/agent-protocol.md` is (re)written to the current template version

### Requirement: Work Item ignore rule is merged idempotently
install.sh SHALL ensure the target's root `.gitignore` ignores disposable Work Item records, by
appending the single rule `/work-items/WI-*/` only when the project's versioned `.gitignore` does
not already carry an equivalent rule. It SHALL create `.gitignore` only when the file is absent.
The merge MUST NOT remove, reorder, or rewrite any other line, MUST NOT append a duplicate on any
later run, and MUST NOT modify the Git index or remove any file.

#### Scenario: Rule is appended to an existing .gitignore
- **WHEN** a target's `.gitignore` contains unrelated rules and no Work Item rule, and install.sh runs
- **THEN** `/work-items/WI-*/` is appended once
- **AND** every pre-existing line remains present and unchanged

#### Scenario: Re-running does not duplicate the rule
- **WHEN** install.sh runs twice against a target that needed the rule appended
- **THEN** `.gitignore` contains exactly one `/work-items/WI-*/` line

#### Scenario: Re-running a target that never needed the rule
- **WHEN** install.sh runs twice against a target whose versioned `.gitignore` already carries an
  equivalent rule
- **THEN** no `/work-items/WI-*/` line is added, and the rule count does not grow on either run

#### Scenario: Versioned rule already present
- **WHEN** a target's own versioned `.gitignore` already carries an equivalent rule, records resolve
  as ignored, and `work-items/AGENTS.md` stays trackable
- **THEN** install.sh does not append a second rule

#### Scenario: Missing .gitignore is created
- **WHEN** a target has no `.gitignore` and install.sh runs
- **THEN** `.gitignore` is created containing the Work Item rule

### Requirement: Only a versioned project rule can justify skipping the append
Exclusion that comes only from a non-versioned source — the repository-local exclude file or a
personal global excludes file — SHALL NOT justify skipping the append, because the project would
then carry no rule and a fresh clone would have no protection. install.sh SHALL still write the
rule into the project's root `.gitignore`, and MUST NOT modify personal or repository-local Git
configuration, or the index.

#### Scenario: Effect comes only from the repository-local exclude file
- **WHEN** the records resolve as ignored solely because the repository-local exclude file carries
  the rule, and the versioned `.gitignore` does not
- **THEN** install.sh appends the rule to the project's `.gitignore`
- **AND** it does not edit the repository-local exclude file

#### Scenario: Effect comes only from a personal global excludes file
- **WHEN** the records resolve as ignored solely because a personal global excludes file carries the
  rule, and the versioned `.gitignore` does not
- **THEN** install.sh appends the rule to the project's `.gitignore`
- **AND** it does not change any personal Git configuration

#### Scenario: Fresh clone without local configuration
- **WHEN** the same project files are used with no repository-local or personal exclusion
- **THEN** the versioned rule alone makes the records resolve as ignored
- **AND** `git add -A` stages no record file

### Requirement: Rule preservation is scoped to the Work Item merge
The preservation rule above SHALL bound the Work Item merge only. Retired-artifact cleanup that
install.sh already performs on `.gitignore` remains a separate, documented operation and SHALL NOT
be widened or blocked by this change. Acceptance for `.gitignore` SHALL check the required
properties separately rather than asserting the file equals one exact string.

#### Scenario: Retired rule removal coexists with the merge
- **WHEN** a target's `.gitignore` holds an unrelated rule plus a retired rule the installer removes,
  and install.sh runs twice
- **THEN** the unrelated rule survives, the retired rule is gone, the records are effectively ignored,
  and no duplicate Work Item rule is added

#### Scenario: Acceptance is property-based
- **WHEN** `.gitignore` acceptance is evaluated after install
- **THEN** each required property is checked on its own
- **AND** no check requires the whole file to equal a single fixed string

### Requirement: Ignore protection is verified by effect in both directions
install.sh SHALL verify the outcome with Git rather than the presence of a rule line. After
merging, an untracked path under `work-items/WI-*/` SHALL resolve as ignored, and
`work-items/AGENTS.md` SHALL NOT be ignored, so the convention stays trackable. Verification MUST
consult the index as well as the ignore rules, because a tracked path is not reported as ignored
even when a matching rule exists.

#### Scenario: Parent-level rule also hides the convention
- **WHEN** a target's `.gitignore` already contains `/work-items/`
- **THEN** install.sh reports that `work-items/AGENTS.md` cannot be tracked under the existing rules
- **AND** it does not claim the Work Item ignore protection is in effect

#### Scenario: Later negation defeats the literal rule
- **WHEN** a target's `.gitignore` contains `/work-items/WI-*/` followed by a negation of the same path
- **THEN** install.sh reports that records are not effectively ignored even though the literal rule is present
- **AND** it does not append a duplicate rule

#### Scenario: Both directions hold after a clean merge
- **WHEN** install.sh merges the rule into a target with no conflicting rules
- **THEN** an untracked record path resolves as ignored
- **AND** `work-items/AGENTS.md` resolves as not ignored

### Requirement: Unresolvable ignore conflicts are reported, not silently resolved
When protection cannot be achieved while preserving the target's existing rules and without
appending a duplicate, install.sh SHALL report the conflict and the specific rules involved,
SHALL NOT remove, reorder, or rewrite existing rules, and SHALL NOT report the protection as
established.

#### Scenario: Existing rules cannot be reconciled
- **WHEN** existing rules prevent both effective record ignoring and a trackable convention file
- **THEN** install.sh reports the conflict and leaves `.gitignore` otherwise unchanged
- **AND** the install result does not state that records are protected

### Requirement: Already-tracked records are reported without index changes
install.sh SHALL detect records tracked inside `work-items/WI-*/`, report them, and state that
ignore protection is not in force for those files. It MUST NOT modify the Git index, untrack, or
delete them, because an added rule does not stop `git add -A` from staging a tracked file's
modifications.

#### Scenario: Tracked record is modified after the rule is added
- **WHEN** a target tracks a record file, install.sh adds the rule, and the record is then modified
- **THEN** install.sh has reported the tracked record and the protection gap
- **AND** the Git index is unchanged by the installer

#### Scenario: Staging guarantee is scoped
- **WHEN** a target holds one untracked and one tracked record and the worktree is staged with `git add -A`
- **THEN** the untracked, effectively ignored record is not staged
- **AND** the tracked record is still staged, as reported

### Requirement: Handoff ignore rule is merged and verified
The installer SHALL ensure the target repository's versioned `.gitignore` contains `/.agent-handoff/`, appending it idempotently, and SHALL verify by effect that a file under `.agent-handoff/` is ignored. A conflict that leaves it unignored SHALL be reported, not silently resolved.

#### Scenario: Rule is added once
- **WHEN** the installer runs twice on a repository without the rule
- **THEN** `.gitignore` contains `/.agent-handoff/` exactly once

#### Scenario: Ignore is verified by effect
- **WHEN** the installer finishes
- **THEN** `git check-ignore .agent-handoff/roles.yaml` succeeds in the target repository

### Requirement: Role templates are seeded only when missing
The installer SHALL place an example `.agent-handoff/roles.yaml` in the target repository's main worktree only when the file does not exist, and MUST NOT overwrite or modify an existing one.

#### Scenario: User-edited templates survive reinstall
- **WHEN** `roles.yaml` exists with user edits and the installer runs again
- **THEN** the file is unchanged

### Requirement: Issue and pull request entries install under platform-neutral names
install.sh SHALL install the Issue and PR skills and their dedicated agents under their repo-* names. It MUST NOT distribute a repo-handoff rule, integration guide or diagram.

#### Scenario: Fresh install
- **WHEN** a project installs the common profile
- **THEN** the current skills and agents are available and no handoff integration rule, guide or diagram is installed under any current or historical path

#### Scenario: Managed guide and diagram are refreshed
- **WHEN** a project refreshes an installation containing original shipped copies
- **THEN** the installer retires the guide and diagram and installs the current Issue and PR entries

### Requirement: Project-owned role prompts that name earlier entries are reported
When the target repository's `.agent-handoff/roles.yaml` names `github-pr` or `github-issue`, install.sh SHALL print a warning that names the file and the replacement names, MUST NOT modify the file, and SHALL still complete.

#### Scenario: Role prompts name the earlier PR entry
- **WHEN** install.sh runs in a repository whose `roles.yaml` contains `github-pr update`
- **THEN** it warns that the file names an earlier entry and that `repo-pr` replaces it, and leaves the file unchanged

#### Scenario: Role prompts already use the new names
- **WHEN** `roles.yaml` names only `repo-pr` and `repo-issue`, or does not exist
- **THEN** install.sh prints no such warning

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

### Requirement: Retired entries are removed whether or not they were modified
On every install, install.sh SHALL remove each retired entry that exists in the target project, whatever its content, permissions or extra files, and SHALL report each removal with what replaces it. Paths with a symbolic link follow the symbolic-link cleanup requirement. This step SHALL remove no other path, and running it again SHALL remove and report nothing.

#### Scenario: Paths covered
- **WHEN** the step runs
- **THEN** it considers the skill directories `github-issue`, `github-pr` and `change-review` under `.claude/skills/` and `.agents/skills/`; `github-issue-agent` and `github-pr-agent` under `.claude/agents/` (`.md`) and `.codex/agents/` (`.toml`); `github-handoff.md` and `repo-handoff.md` under `.claude/rules/` and `.agents/rules/`; `docs/github-handoff.md`, `docs/diagrams/github-handoff.svg`, `docs/repo-handoff.md`, `docs/diagrams/repo-handoff.svg`, `docs/repo-handoff/README.md` and `docs/repo-handoff/diagrams/repo-handoff.svg`; `scripts/github/check-identity.sh`; `references/acceptance-cases.md` of the `openspec-commit` and `git-commit-writer` skills, `scripts/commit-scoped` of the `git-commit-writer` skill, and `scripts/handoff-write` and `scripts/kv.sh` of the `agent-handoff` skill, under both skill directories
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
- **THEN** the report names the path and what replaces it: `repo-issue` or `repo-pr` for a `github-*` skill or agent, `change-design-review` and `change-impl-review` for `change-review`, the retirement of the handoff guidance for a guide, rule or diagram, that the GitHub handoff no longer uses it for `check-identity.sh`, the source repository's test bank for an acceptance reference, native Git for `commit-scoped`, and the handoff runtime's `handoff-write` for the `agent-handoff` skill's `handoff-write` and `kv.sh`

#### Scenario: Emptied parent directories
- **WHEN** removing `scripts/github/check-identity.sh` leaves `scripts/github` empty, removing an acceptance reference leaves that skill's `references` directory empty, or removing the `agent-handoff` skill's `handoff-write` and `kv.sh` leaves its `scripts` directory empty
- **THEN** install.sh removes `scripts/github`, then `scripts` if it is empty too, the empty `references` directory, or the empty `agent-handoff/scripts` directory
- **AND** a parent directory that still holds other entries is left in place with those entries untouched

#### Scenario: Second run
- **WHEN** install.sh runs again on the same project
- **THEN** it removes nothing further and prints no removal report

#### Scenario: Earlier writer copies of the handoff skill
- **WHEN** a project holds `.agents/skills/agent-handoff/scripts/handoff-write` with local edits and `.claude/skills/agent-handoff/scripts/kv.sh` as shipped
- **THEN** install.sh removes both, reports each with the runtime's `handoff-write` as the replacement, and leaves `SKILL.md`, `roles.example.yaml`, `workflows.example.yaml` and an installed `handoff-author` in place

### Requirement: Handoff example files are refreshed beside the project's own
The installer SHALL write `roles.example.yaml`, `workflows.example.yaml`, and `afk-orchestrator.example.md` into `.agent-handoff/` of the target repository's main worktree on every run, replacing earlier copies. It MUST NOT modify `roles.yaml`, `workflows.yaml`, or `afk-orchestrator.md` when they exist. When `WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED=1`, it SHALL write none of these files.

#### Scenario: Examples replace earlier copies
- **WHEN** `.agent-handoff/roles.example.yaml` exists with other content and the installer runs
- **THEN** the file equals the shipped example

#### Scenario: Project files stay as edited
- **WHEN** `roles.yaml`, `workflows.yaml`, and `afk-orchestrator.md` exist with user edits and the installer runs
- **THEN** the three files are unchanged and the three example files are present beside them

#### Scenario: Seeding switched off
- **WHEN** the installer runs with `WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED=1` for a worktree whose main worktree has no `.agent-handoff/` directory
- **THEN** the main worktree still has no `.agent-handoff/` directory

### Requirement: The installer reports the runtime's check of the handoff configuration
After installing, the installer SHALL run the installed runtime's `handoff-doctor --config` in the main worktree and print its `fail` and `warn` lines. With a `fail config` line it SHALL name the example files and exit with status 2, after everything else is installed; status 1 stays the status of a failed installation. With only `warn` lines or none it SHALL keep its exit status.

#### Scenario: Configuration that must change
- **WHEN** `roles.yaml` sets `max_rounds` and the installer runs with a current runtime
- **THEN** the skills and example files are installed, the output names `max_rounds` and `.agent-handoff/roles.example.yaml`, and the installer exits with status 2

#### Scenario: Setting no longer used
- **WHEN** `roles.yaml` has a top-level `host` and is otherwise valid, and the installer runs
- **THEN** the output says the top-level `host` is no longer used, `roles.yaml` is unchanged, and the installer exits zero

#### Scenario: Valid configuration
- **WHEN** the configuration files are unedited copies of the examples and the installer runs
- **THEN** it prints no `fail` or `warn` line about them and exits zero

### Requirement: The installer says when the configuration was not checked
When the installed runtime does not support `--config`, or `WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED=1`, the installer SHALL NOT run the check and SHALL keep its exit status. When the check ends non-zero without a `fail config` line, it SHALL print the check's output unchanged, say the configuration was not checked, and exit with status 2.

#### Scenario: Runtime without the check
- **WHEN** the installed runtime does not support `handoff-doctor --config` and `roles.yaml` sets `max_rounds`
- **THEN** the installer prints its runtime upgrade notice, says the configuration files were not checked, does not name `max_rounds`, and exits zero

#### Scenario: Check that could not run
- **WHEN** the installed runtime supports `--config` but the check ends non-zero and prints no `fail config` line
- **THEN** the installer prints what the check printed, says the configuration was not checked, and exits with status 2

#### Scenario: Drill worktree
- **WHEN** the installer runs with `WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED=1` and the main worktree has no `roles.yaml` or `workflows.yaml`
- **THEN** it does not run the check and exits zero

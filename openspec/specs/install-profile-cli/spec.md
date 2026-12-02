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
`install.sh` SHALL 透過位置參數接受要額外安裝的 `python`、`node`、`jvm` 或 `dotnet` profile。

#### Scenario: 指定單一 profile
- **WHEN** `bash install.sh python`
- **THEN** `common/` + `python/` 內容皆安裝，並選擇 Python 對應的第三方 mutation skills

#### Scenario: 指定多個 profile
- **WHEN** `bash install.sh python node`
- **THEN** `common/` + `python/` + `node/` 內容皆安裝，並選擇兩個語言 runner 與一個共用 triage

#### Scenario: 指定 JVM profile
- **WHEN** `bash install.sh jvm`
- **THEN** `common/` + `jvm/` 內容皆安裝，並選擇 PIT 對應的第三方 mutation skills

#### Scenario: 指定 .NET profile
- **WHEN** `bash install.sh dotnet`
- **THEN** `common/` + `dotnet/` 內容皆安裝，並選擇 Stryker.NET 對應的第三方 mutation skills

#### Scenario: 未知 profile 名稱
- **WHEN** `bash install.sh ruby`
- **THEN** 印出錯誤訊息，列出可用 profile，exit code 非零，且不呼叫 third-party installer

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
當使用者選擇 `node`、`python`、`jvm` 或 `dotnet` profile 時，installer SHALL 在 target repository 以 skills CLI 的 project scope，一次安裝對應 `testland/qa` runner 與去重後的 `mutant-survival-triage`，並選擇 Claude Code、Codex 與 Antigravity。installer MUST 保持預設 link mode，MUST NOT 使用 global scope 或 copy mode，也 MUST NOT 修改目標專案的 application manifest、lockfile 或 mutation runner 設定。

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

### Requirement: Retired skill acceptance references are removed only when unmodified
install.sh SHALL remove an installed `references/acceptance-cases.md` of the openspec-commit and git-commit-writer skills under `.claude/skills/` and `.agents/skills/` only when the file is byte-identical to a version this installer shipped. A modified or unknown copy, and a symbolic link, SHALL be left in place and reported. No other file or directory SHALL be deleted by this step, and running it again SHALL change nothing.

#### Scenario: Fresh install
- **WHEN** install.sh runs on a project with no earlier installation
- **THEN** neither of the two skills has an acceptance-cases file in either skills directory, and no earlier `github-*` or `change-review` skill directory exists

#### Scenario: Reinstall over an unmodified shipped copy
- **WHEN** a project holds a copy identical to any version the installer shipped, current or earlier
- **THEN** install.sh removes that copy and reports the removal

#### Scenario: Reinstall over a modified copy
- **WHEN** a project's copy differs from every shipped version
- **THEN** install.sh leaves it in place and reports that the cases now live in the source repository's test bank
- **AND** the user decides whether to delete it

#### Scenario: The copy is a symbolic link
- **WHEN** the path is a symbolic link
- **THEN** install.sh leaves it in place and reports it

#### Scenario: Unrelated content is beside the retired file
- **WHEN** the same references directory holds other files, or another skill not in the list has a file with the same name
- **THEN** those files are untouched
- **AND** a references directory is removed only when the retired file was its last entry

#### Scenario: Installer runs twice
- **WHEN** install.sh runs a second time on the same project
- **THEN** it removes nothing further and reports the same kept files

#### Scenario: Acceptance reference inside an earlier renamed skill
- **WHEN** an earlier `github-pr`, `github-issue` or `change-review` directory holds its acceptance reference
- **THEN** this step does not consider that file; it is handled only together with its whole directory by the retirement step for that directory

#### Scenario: Earlier renamed skill with a modified sibling
- **WHEN** an earlier `github-pr` directory holds its unmodified acceptance reference and another file in that directory was modified locally
- **THEN** the acceptance reference stays in place and the whole directory is kept and reported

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

### Requirement: Entries retired by the rename are removed only when unmodified
install.sh SHALL remove a github-* entry only when its path, content and executable permissions match shipped history. A retired skill directory SHALL match one shipped version as a whole, allowing only extra files once shipped at their same relative paths. Unrecognized copies SHALL be preserved and reported with the replacement name or, for retired handoff guidance, its retirement status.

#### Scenario: Paths covered
- **WHEN** the step runs
- **THEN** it considers the skill directories `github-issue` and `github-pr` under `.claude/skills/` and `.agents/skills/`, the agent definitions `github-issue-agent` and `github-pr-agent` under `.claude/agents/` and `.codex/agents/`, `github-handoff.md` under `.claude/rules/` and `.agents/rules/`, and `docs/github-handoff.md` with `docs/diagrams/github-handoff.svg`
- **AND** it deletes no other file or directory

#### Scenario: Reinstall over unmodified earlier copies
- **WHEN** a project holds the `github-*` skills, agents, rule, guide, and diagram exactly as an earlier version shipped them
- **THEN** install.sh removes all of them, reports each removal, and installs the current Issue and PR skills and agents

#### Scenario: Earlier skill with one modified file
- **WHEN** `.claude/skills/github-pr/SKILL.md` was edited locally and the directory's other files are unmodified
- **THEN** install.sh leaves the whole `github-pr` directory in place and reports that it differs from every shipped version and that `repo-pr` replaces it
- **AND** the report states that the earlier skill can still be triggered until it is deleted

#### Scenario: Earlier skill with an added file
- **WHEN** an earlier skill directory holds a file at a path the installer never shipped
- **THEN** install.sh leaves the whole directory in place and reports it

#### Scenario: Added file copies a shipped file's content
- **WHEN** an earlier skill directory holds an extra file whose content equals a file shipped at a different path, or in the other skill
- **THEN** install.sh leaves the whole directory in place, because the content was never shipped at that path

#### Scenario: Files from different shipped versions
- **WHEN** an earlier skill directory's `SKILL.md` equals one shipped version and its examples reference equals another, and no shipped version had that pair
- **THEN** install.sh leaves the whole directory in place and reports it

#### Scenario: Leftover file from an earlier version
- **WHEN** an earlier skill directory equals the last shipped version and also holds a file that an earlier version shipped at that path and a later version dropped
- **THEN** install.sh removes the directory

#### Scenario: Entry that is not a regular file
- **WHEN** an earlier skill directory contains a symbolic link, or any entry that is not a regular file or directory
- **THEN** install.sh leaves the whole directory in place and reports it

#### Scenario: Only the executable bit differs
- **WHEN** an earlier skill file or agent definition has the shipped content but its executable permission was changed
- **THEN** install.sh leaves the file, or the whole skill directory holding it, in place and reports it

#### Scenario: Subdirectory that was never shipped
- **WHEN** an earlier skill directory equals a shipped version and also holds an empty subdirectory that no shipped version had
- **THEN** install.sh leaves the whole directory in place and reports it

#### Scenario: Earlier copy from any shipped version
- **WHEN** an earlier agent definition matches a version shipped at that path before the current one
- **THEN** install.sh removes it

#### Scenario: Agent file with another file's content
- **WHEN** `github-pr-agent.md` holds content that was only ever shipped as `github-issue-agent.md`
- **THEN** install.sh leaves it in place and reports it

#### Scenario: Symbolic link in the path
- **WHEN** an earlier skill directory, or a directory above it inside the project, is a symbolic link
- **THEN** install.sh removes nothing through it and reports the link

#### Scenario: Second run
- **WHEN** install.sh runs again after the earlier copies were removed or reported
- **THEN** no further file is removed and the reports for copies left in place are repeated unchanged

#### Scenario: Earlier acceptance reference inside an earlier skill
- **WHEN** an earlier skill directory equals a shipped version and also holds the acceptance reference exactly as an earlier version shipped it at that path
- **THEN** the directory is removed as a whole, the reference being accounted for as a file once shipped there

#### Scenario: Acceptance reference with a changed permission
- **WHEN** an earlier skill directory's acceptance reference has the shipped content but its executable permission was changed
- **THEN** install.sh leaves the whole directory in place, the reference included, and reports it

#### Scenario: Acceptance reference beside a modified file
- **WHEN** an earlier skill directory's acceptance reference is unmodified and another file in the directory was modified locally
- **THEN** install.sh leaves the whole directory in place, the reference included, and reports it

### Requirement: Project-owned role prompts that name earlier entries are reported
When the target repository's `.agent-handoff/roles.yaml` names `github-pr` or `github-issue`, install.sh SHALL print a warning that names the file and the replacement names, MUST NOT modify the file, and SHALL still complete.

#### Scenario: Role prompts name the earlier PR entry
- **WHEN** install.sh runs in a repository whose `roles.yaml` contains `github-pr update`
- **THEN** it warns that the file names an earlier entry and that `repo-pr` replaces it, and leaves the file unchanged

#### Scenario: Role prompts already use the new names
- **WHEN** `roles.yaml` names only `repo-pr` and `repo-issue`, or does not exist
- **THEN** install.sh prints no such warning

### Requirement: The earlier change-review skill is removed only when unmodified
install.sh SHALL remove an installed `change-review` skill directory under `.claude/skills/` and `.agents/skills/` only when the whole directory matches one shipped version, judged as for entries retired by the earlier rename: every file, subdirectory and permission accounted for. A directory that cannot be shown to match SHALL be left in place and reported with the two skills that replace it.

#### Scenario: Unmodified earlier skill
- **WHEN** a project holds `change-review` exactly as an earlier version shipped it
- **THEN** install.sh removes it from both skill locations, reports each removal, and installs `change-design-review` and `change-impl-review`

#### Scenario: Earlier skill with a local edit
- **WHEN** `.claude/skills/change-review/SKILL.md` was edited locally
- **THEN** install.sh leaves the whole directory in place and reports that `change-design-review` and `change-impl-review` replace it
- **AND** the report states that the earlier skill can still be triggered until it is deleted

#### Scenario: Unmodified earlier skill that still holds its acceptance reference
- **WHEN** a project holds a `change-review` directory exactly as an earlier version shipped it, including its `references/acceptance-cases.md`
- **THEN** install.sh removes the whole directory, the reference being accounted for as a file shipped at that path

#### Scenario: Earlier skill with an added local file and its acceptance reference
- **WHEN** a `change-review` directory equals a shipped version, holds its unmodified acceptance reference, and also holds a file that was never shipped
- **THEN** install.sh leaves the whole directory in place, the acceptance reference included, and reports it

#### Scenario: Earlier skill with a modified acceptance reference
- **WHEN** only the acceptance reference inside a `change-review` directory was modified
- **THEN** install.sh leaves the whole directory in place and reports it

#### Scenario: Symbolic link in the path
- **WHEN** the earlier skill directory, or a directory above it inside the project, is a symbolic link
- **THEN** install.sh removes nothing through it and reports the link

#### Scenario: Second run
- **WHEN** install.sh runs again after the earlier skill was removed or reported
- **THEN** no further file is removed and the report for a copy left in place is repeated unchanged

### Requirement: Role prompts that name the earlier review skill are reported
When the project's `.agent-handoff/roles.yaml` names `change-review` as a skill call in any shipped syntax (`$`, `/` or `/skill:`), install.sh SHALL report that the review role must call `change-impl-review` and SHALL NOT edit the file. A name that only contains the earlier name as part of a new one SHALL NOT be reported.

#### Scenario: Role prompt still calls the earlier skill
- **WHEN** `roles.yaml` holds a review prompt beginning `$change-review {change}`
- **THEN** install.sh prints a warning naming `change-impl-review` and leaves `roles.yaml` unchanged

#### Scenario: Pi role prompt still calls the earlier skill
- **WHEN** `roles.yaml` holds a review prompt beginning `/skill:change-review {change}`
- **THEN** install.sh prints the same warning and leaves `roles.yaml` unchanged

#### Scenario: Earlier name only in a comment
- **WHEN** `roles.yaml` holds the example review prompt and a comment line that mentions `/skill:change-review`
- **THEN** install.sh prints no such warning

#### Scenario: Role prompt already uses the new name
- **WHEN** `roles.yaml` holds the example review prompt beginning `$change-impl-review {change}` and no call to the earlier name
- **THEN** install.sh prints no such warning

#### Scenario: No role file
- **WHEN** the project has no `.agent-handoff/roles.yaml`
- **THEN** install.sh prints no such warning and creates the example file with the new names

### Requirement: Review prompts that lack what a loop round needs are reported
When a review prompt in `.agent-handoff/roles.yaml` calls `change-impl-review` but lacks the report directory `.agent-handoff/{change}/reviews/`, `{report}` or `{handoff_write}`, install.sh SHALL report the missing parts and point to the example review prompt to copy, and SHALL NOT edit the file.

#### Scenario: Earlier prompt renamed only
- **WHEN** `roles.yaml` holds the earlier shipped Codex or Pi review prompt with only `change-review` replaced by `change-impl-review`
- **THEN** install.sh reports that the prompt lacks the report directory and `{report}`, points to the example prompt, and leaves `roles.yaml` unchanged

#### Scenario: Example prompt copied
- **WHEN** `roles.yaml` holds the review prompt copied from the example
- **THEN** install.sh prints no such warning

#### Scenario: Another role mentions the new name
- **WHEN** the review prompt is copied from the example and the implement prompt mentions `$change-impl-review` in its text
- **THEN** install.sh prints no warning about missing parts, because only the review role's prompt is checked

### Requirement: Retired repo-handoff guidance is removed safely
On upgrade, the installer SHALL remove recognized shipped copies of the retired repo-handoff guidance at their original paths. It SHALL preserve and report modified, unknown or symlinked copies, including symlinked ancestors. Rule copies in different provider directories SHALL be assessed independently.

#### Scenario: Mixed installation
- **WHEN** an upgrade finds original guides at old and new paths, an original Claude rule, and a locally modified Antigravity rule
- **THEN** only the originals are removed, the customized rule is reported, and a second install neither recreates retired files nor overwrites the retained rule

#### Scenario: Project instructions reference the retired guide
- **WHEN** a project-owned root instruction file links to the retired guide
- **THEN** the installer leaves the instructions intact and reports the stale reference for the project owner

### Requirement: 舊版清理遇到符號連結時保留並回報
installer SHALL 逐項檢查安裝根目錄以下直到清理目標本身的路徑。任何一層是符號連結時，清理步驟 MUST 保留連結及其指向的內容，並在輸出指出目標與遇到的連結。此條件適用於兩處 mutation-setup、mutation-check、entropy-check，openspec/.entropy-state，舊 git-commit-writer 與 doc-updater agent、兩處 openspec-commits.md，以及 scripts/github/check-identity.sh 和其空目錄清理。

當這些清理項目互相重疊時，installer MUST 優先保留符號連結指向的檔案或目錄。刪除目標若會使本要求所保留的連結失去指向的內容，installer MUST 跳過該目標，並回報目標和依賴它的連結。此規則適用於同批、跨批、遞迴刪除和空目錄清理。

清理依賴 MUST 以當前仍存且可解析的連結為準。解析 MUST 保留指向字串的全部字元，包含末端換行。若無法讀取需要解析的連結，installer MUST 在該階段刪除前回傳非零。

#### Scenario: 祖先或目標是符號連結
- **WHEN** 清理路徑含有目錄連結，或其末端是有效或已失效的連結
- **THEN** 該項保留並回報；同次安裝中的其他一般路徑仍依原有條件清理

#### Scenario: 一般清理目標與保留的連結重疊
- **WHEN** 普通檔案是保留連結的指向，或待刪目錄是指向的目錄或包含該內容
- **THEN** 保留會影響連結的清理目標與其中的內容，顯示該清理目標與相關連結，並照常處理無關的一般路徑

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
- **WHEN** 腳本路徑完全沒有連結、沒有保留的連結指向該腳本，且內容符合已知出貨版本
- **THEN** 移除腳本，僅依序移除已空且無連結依賴的 scripts/github 和 scripts。若腳本路徑含連結、保留的連結依賴該腳本，或腳本經修改，保留腳本及目錄

#### Scenario: 一般專案重跑
- **WHEN** 清理路徑皆無連結且連續安裝兩次
- **THEN** 原可移除的副本經第一次安裝即消失，應保留的內容在兩次安裝後均存在，第二次安裝成功

# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: 舊版清理遇到符號連結時保留並回報
installer SHALL 逐項檢查安裝根目錄以下直到清理目標本身的路徑。任何一層是符號連結時，清理步驟 MUST 保留連結及其指向的內容，並在輸出指出目標與遇到的連結。此條件適用於兩處 mutation-setup、mutation-check、entropy-check，openspec/.entropy-state，舊 git-commit-writer 與 doc-updater agent、兩處 openspec-commits.md，以及 scripts/github/check-identity.sh 和其空目錄清理。

#### Scenario: 祖先或目標是符號連結
- **WHEN** 清理路徑含有目錄連結，或其末端是有效或已失效的連結
- **THEN** 該項保留並回報；同次安裝中的其他一般路徑仍依原有條件清理

#### Scenario: 清理舊 identity 腳本及空目錄
- **WHEN** 腳本路徑完全沒有連結且內容符合已知出貨版本
- **THEN** 移除腳本，僅依序移除已空的 scripts/github 和 scripts；若路徑含連結或腳本經修改，保留腳本及目錄

#### Scenario: 一般專案重跑
- **WHEN** 清理路徑皆無連結且連續安裝兩次
- **THEN** 原可移除的副本經第一次安裝即消失，應保留的內容在兩次安裝後均存在，第二次安裝成功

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

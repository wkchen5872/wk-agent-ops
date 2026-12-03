# Proposal

## Why

Installer 對已退役的項目採用「內容與出貨版本完全相同才刪」，理由是目標專案可能改過這些檔案。但現役 skill 每次安裝都由 `rsync -a` 直接覆蓋，本機修改不會保留也沒有警告；專案規範也規定已安裝的配置不得直接編輯。只保護退役項目的前提不成立，卻帶來 244 行的出貨紀錄、逐版本比對程式，以及大量只為證明「不相同就保留」的測試案例（`tests/test_repo_handoff.sh` 每個案例都完整跑一次 installer，共 64 次，是全體測試最慢的檔案之一）。

## What Changes

- 下列退役項目改為：路徑上沒有 symlink、也不是保留中 symlink 的指向時，存在就刪除並回報替代項目；不再比對內容、執行權限或檔案清單。
  - `.claude/skills/`、`.agents/skills/` 下的 `github-issue`、`github-pr`、`change-review` 目錄
  - `.claude/agents/github-{issue,pr}-agent.md`、`.codex/agents/github-{issue,pr}-agent.toml`
  - 兩代 handoff 指南：`.claude/rules/`、`.agents/rules/` 的 `github-handoff.md` 與 `repo-handoff.md`，`docs/github-handoff.md`、`docs/diagrams/github-handoff.svg`、`docs/repo-handoff.md`、`docs/diagrams/repo-handoff.svg`、`docs/repo-handoff/README.md`、`docs/repo-handoff/diagrams/repo-handoff.svg`
  - `scripts/github/check-identity.sh`（刪除後依序移除已空的 `scripts/github`、`scripts`）
  - `openspec-commit`、`git-commit-writer` 的 `references/acceptance-cases.md`（`references/` 變空時一併移除）
  - `git-commit-writer/scripts/commit-scoped`
- **BREAKING**：上述路徑中，使用者自行修改過的副本在升級時也會被刪除，不再保留。
- 這些路徑納入既有的 symlink 保護（`舊版清理遇到符號連結時保留並回報`）：路徑上任一層是 symlink，或刪除會使保留中的 symlink 失去指向時，保留並回報。
- 移除 `scripts/skills/retired-rename-manifest.txt`、`scripts/skills/gen-retired-rename-manifest.sh`，以及 installer 內的 blob／簽章清單與逐版本比對函式。
- 刪除只為驗證內容比對的測試案例；保留「存在就刪並回報」「symlink 保留」「第二次安裝不再刪除」「roles.yaml 舊名稱警告」等案例。
- 不變：`roles.yaml` 與 handoff runtime 仍寫舊名稱時的警告；根指示仍引用退役指南時的回報；現役 skill 的安裝方式。

驗收條件：

1. 一個含上述所有退役項目的目標專案，不論內容是否被改過，安裝一次後全部消失，輸出逐項回報刪除與替代項目。
2. 路徑上有 symlink 或被保留中 symlink 依賴的項目，保留並回報，連結指向的內容不變。
3. 第二次安裝不刪除任何東西，也不再輸出刪除訊息。
4. `tests/run_all.sh` 全部通過，`test_repo_handoff.sh` 的 installer 執行次數與耗時明顯下降（量測記錄於 Work Item）。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

- `install-profile-cli`：改寫退役項目的移除條件（acceptance reference、github-* 改名項目、change-review、repo-handoff 指南、check-identity 腳本），由「完全相同才刪」改為「存在就刪」；符號連結保護擴及這些路徑。

## Impact

- `scripts/skills/install.sh`：退役清理段落改用既有的 `legacy_cleanup_allowed`／`remove_legacy_paths`，刪除 manifest 比對（約 `install.sh:380-571` 中的 `rr_sig`、`rr_skill_matches`、`LEGACY_ID_BLOBS`、`RETIRED_CASE_BLOBS` 與 commit-scoped 簽章）。
- 刪除 `scripts/skills/retired-rename-manifest.txt`、`scripts/skills/gen-retired-rename-manifest.sh`。
- 測試：`tests/test_repo_handoff.sh`、`tests/test_acceptance_bank.sh`、`tests/test_change_impl_review.sh` 的退役案例。
- 文件：`AGENTS.md`、`docs/skills/template-profiles.md` 中描述「逐檔核對、保留自訂副本」的段落。
- 已安裝到其他專案的退役副本：下次升級時無論是否修改都會被移除。

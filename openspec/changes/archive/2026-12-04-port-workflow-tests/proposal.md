# Proposal

## Why

`scripts/workflow/`（`opsx-branch` 指令、branch hook、installer 與 zsh completion）的測試是一支 450 行的 Bash 檔
`tests/test_workflow.sh`，以第一個參數選區段（branch、installer、retire、completion）。這是剩餘 Bash 測試依 feature
移植的最後一個 change，接在 `port-installer-tests` 之後；它改得少（近 3 個月 6 次 commit），因此排最後，也可視需要延後。

## What Changes

- `tests/test_workflow.sh` 的 29 個案例逐一改寫成 `tests/workflow/` 下的 `unittest` 方法，**沿用相同的 fixture、輸入與斷言**，
  不新增、不刪減、不放寬。沒有措辭斷言需要刪除。
- branch 區段改為不讀開發者的全域與系統 git 設定（`GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`），
  避免開發者的 `~/.gitconfig`（例如 `init.templatedir` 帶進的 hook）影響結果。只改環境準備，不改斷言。
- 原本的 4 個區段各成一個測試檔（`test_branch.py`、`test_installer.py`、`test_retire.py`、`test_completion.py`），
  `python3 -I -B tests/workflow/test_all.py [section...]` 保留「只跑某個區段」的用法。
- 新增 helper `tests/workflow/workflowcases.py` 與入口 `test_all.py`（`unittest` discover，不平行）。
- 建立對照表 `coverage.md`；標出 wt-*/pm-start 退役清理相關的 6 個案例，供約 2027-03 移除退役清理時一併刪除。
- 刪除 `tests/test_workflow.sh`。**BREAKING**（僅開發者指令）：`bash tests/test_workflow.sh [section]` 改為
  `python3 -I -B tests/workflow/test_all.py [section]`。
- 更新文件：`AGENTS.md`「相關文件」新增 `tests/workflow/`；`docs/test-suite-performance.md` 只改現行指令。

### Non-goals

- 不修改 `scripts/workflow/` 與 `tests/fixtures/workflow-legacy/`；不提前移除退役清理（保留到約 2027-03-04）。
- 除下述 git 設定隔離外，不改變測試的環境準備。

支援的 AI CLI 工具不受影響（只改測試；hook 案例仍以 Claude Code／Codex 的 snake_case 與 Copilot 的 camelCase 輸入驗證）。

驗收條件：

- `tests/test_workflow.sh` 已刪除；repo（封存除外）沒有程式或文件仍要求執行它。
- `coverage.md` 的 29 個基準案例都對應到在 `python3 -I -B -m unittest discover -s tests/workflow -v` 輸出中實際執行並通過的方法。
- `python3 -I -B tests/workflow/test_all.py`、`python3 -I -B tests/workflow/test_all.py retire` 與 `bash tests/run_all.sh` 通過。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

（無；只改測試與開發者文件，`.openspec.yaml` 設 `skip_specs: true`。）

## Impact

- 測試：新增 `tests/workflow/`（4 個測試檔、`workflowcases.py`、`test_all.py`）；刪除 `tests/test_workflow.sh`。
  `tests/fixtures/workflow-legacy/` 不動。
- 文件：`AGENTS.md`、`docs/test-suite-performance.md`。
- 相依：與現況相同（git、zsh；jq 仍由受測的 hook 與 installer 使用，測試本身改用 `json`）。

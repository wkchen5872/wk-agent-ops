# Proposal

## Why

`scripts/skills/install.sh` 的測試分散在 7 支 Bash 檔（約 1,350 行、325 個案例），各檔重複定義 `ok`／`bad`、
`new_target`（三種寫法）、`run_install`、`log_of` 與假 `npx`。依 2026-12-04 的決定，剩餘 Bash 測試每個 feature
一個 change 移植到 `tests/<feature>/test_all.py`；本 change 接在 `port-openspec-commit-tests` 之後，沿用同一做法。

## What Changes

- 7 支 Bash 檔的案例逐一改寫成 `tests/installer/` 下的 `unittest` 方法，**沿用相同的 fixture、輸入與斷言**，
  不新增、不刪減、不放寬：`test_agents_dir.sh`（73）、`test_installed_sync.sh`（5）、`test_retired_cleanup.sh`（106）、
  `test_tdd_enforcement.sh`（6）、`test_mutation_skills.sh`（59）、`test_change_impl_review.sh`（21）、`test_work_items.sh`（55）。
- `agents_dir` 的 linked worktree 區塊改為不讀開發者的全域與系統 git 設定（`GIT_CONFIG_GLOBAL=/dev/null`、
  `GIT_CONFIG_NOSYSTEM=1`）。原本開發者全域 `init.templatedir` 的 pre-commit hook 會擋下準備用的 baseline commit，
  使該區塊在不同機器上跑不同情境。只改環境準備，不改斷言。
- 7 支檔都沒有嚴格意義的措辭斷言；3 個邊界案例（檢查的是 installer 自己會讀的字串或連結是否送達）保留。
- 新增共用 helper `tests/installer/installcases.py`，統一 target 建立、執行 installer、讀 log 與假程式；入口
  `python3 -I -B tests/installer/test_all.py [name...]`（`unittest` discover，不平行）。
- 建立對照表 `coverage.md`。
- 刪除上述 7 支 `tests/test_*.sh`。**BREAKING**（僅開發者指令）：例如 `bash tests/test_installed_sync.sh` 改為
  `python3 -I -B tests/installer/test_all.py installed_sync`。
- `tests/run_all.sh` 更新 `SLOW`；更新 `AGENTS.md`、`docs/architecture.md`、`docs/test-suite-performance.md`（只改現行指令）。

### Non-goals

- 不修改 `scripts/skills/install.sh` 與 template。
- 不處理 workflow 的 Bash 測試；不與其他 feature 共用 helper 或執行器（若整體太慢，另開共用執行器的 change）。

支援的 AI CLI 工具不受影響（只改測試）。

驗收條件：

- 7 支 Bash 檔已刪除；repo（封存除外）沒有程式或文件仍要求執行它們。
- `coverage.md` 的 325 個基準案例都對應到在 `python3 -I -B -m unittest discover -s tests/installer -v` 輸出中
  實際執行並通過的方法。
- `python3 -I -B tests/installer/test_all.py`、`python3 -I -B tests/installer/test_all.py installed_sync` 與
  `bash tests/run_all.sh` 通過。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

（無；只改測試與開發者文件，`.openspec.yaml` 設 `skip_specs: true`。）

## Impact

- 測試：新增 `tests/installer/`（7 個測試檔、`installcases.py`、`test_all.py`）；刪除 7 支 Bash 測試。
- 腳本：`tests/run_all.sh` 的 `SLOW`。
- 文件：上列三份。
- 相依：與現況相同（git、rsync、mkfifo；installer 本身的相依不變）。測試仍需要本 repo 的 git 歷史。

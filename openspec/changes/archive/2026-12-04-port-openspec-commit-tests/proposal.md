# Proposal

## Why

`openspec-commit` 與它呼叫的 `doc-updater` 的測試是 4 支 Bash 檔（約 770 行），`test_openspec_commit.sh` 近 3 個月
33 次 commit，是改動第二頻繁的測試。依 2026-12-04 的決定，剩餘 Bash 測試每個 feature 一個 change 移植到
`tests/<feature>/test_all.py`；本 change 接在 `port-repo-tests` 之後，沿用它的做法。

## What Changes

- 4 支 Bash 檔的案例逐一改寫成 `tests/openspec-commit/` 下的 `unittest` 方法，**沿用相同的 fixture、輸入與斷言**，
  不新增、不刪減、不放寬：
  - `test_openspec_commit.sh`（3 個案例）：installer 把 skill 裝到兩個 skill 根目錄；
  - `test_archive_change.sh`（11）：`openspec-commit/scripts/archive-change`，使用真的 OpenSpec CLI；
  - `test_select_change.sh`（40）：`openspec-commit/scripts/select-change`；
  - `test_doc_range_resolver.sh`（45）：`doc-updater/scripts/resolve-range`。
- 4 支檔都沒有檢查文件措辭的斷言，不需刪除。
- 新增共用 helper `tests/openspec-commit/commitcases.py` 與入口
  `python3 -I -B tests/openspec-commit/test_all.py [name...]`（`unittest` discover，不平行）。
- 建立對照表 `coverage.md`：基準輸出的每個案例對應到一個實際執行並通過的 Python 方法。
- 刪除上述 4 支 `tests/test_*.sh`。**BREAKING**（僅開發者指令）：改用
  `python3 -I -B tests/openspec-commit/test_all.py`。
- 更新文件：`AGENTS.md`「相關文件」新增 `tests/openspec-commit/`；`docs/test-suite-performance.md` 只改現行指令。

### Non-goals

- 不修改受測腳本（`archive-change`、`select-change`、`resolve-range`、`install.sh`）。改寫時發現程式問題，記錄下來交給使用者決定。
- 不處理其他 Bash 測試；不與其他 feature 共用 helper 或執行器。

支援的 AI CLI 工具不受影響（只改測試）。

驗收條件：

- 4 支 Bash 檔已刪除；repo（封存除外）沒有程式或文件仍要求執行它們。
- `coverage.md` 的 99 個基準案例都對應到在 `python3 -I -B -m unittest discover -s tests/openspec-commit -v`
  輸出中實際執行並通過的方法。
- `python3 -I -B tests/openspec-commit/test_all.py`、`python3 -I -B tests/openspec-commit/test_all.py select_change`
  與 `bash tests/run_all.sh` 通過。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

（無；只改測試與開發者文件，`.openspec.yaml` 設 `skip_specs: true`。）

## Impact

- 測試：新增 `tests/openspec-commit/`（4 個測試檔、`commitcases.py`、`test_all.py`）；刪除 4 支 Bash 測試。
- 文件：`AGENTS.md`、`docs/test-suite-performance.md`。
- 相依：與現況相同（git、OpenSpec CLI、jq 經由 `archive-change`；git-lfs 選用）。

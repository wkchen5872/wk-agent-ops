# Proposal

## Why

repo 相關工具（`repo-issue`、`repo-pr` 與其共用腳本）的測試是 6 支 Bash 檔，約 1,900 行，是近期最常改的測試
（`test_repo_handoff.sh` 近 3 個月 38 次 commit）。Bash 測試各自定義 `ok`／`bad`、失敗時看不到預期與實際值、
無法只跑單一案例。依 2026-12-04 的決定，每個 feature 的測試放在 `tests/<feature>/`，以 Python 的
`tests/<feature>/test_all.py` 為入口；這是 handoff 之後，剩餘 Bash 測試依序移植的第一個 change。

## What Changes

- 先刪除檢查文件措辭的斷言：`test_repo_handoff.sh` 的 2 個案例（skill、agent 與 protocol 對 progress comment／
  fix report 的措辭一致），以及 `test_template_copies.sh` 一個案例中檢查標記註解文字的那一項。
- 6 支 Bash 檔的案例逐一改寫成 `tests/repo/` 下的 `unittest` 方法，**沿用相同的 fixture、輸入與斷言**，
  不新增、不放寬：
  - `test_repo_handoff.sh`（刪除後 298 個）、`test_repo_resolver.sh`（236）、`test_repo_pr_publication.sh`（29）、
    `test_queue_next.sh`（11）、`test_template_copies.sh`（11）；
  - `test_trailer.sh` 原本遇錯即停、只印一行，拆成 18 個方法（每個具名斷言一個）。
- 新增共用 helper `tests/repo/repocases.py` 與入口 `python3 -I -B tests/repo/test_all.py [name...]`（`unittest`
  discover，不平行；可指定只跑某幾個測試檔）。
- 建立對照表 `coverage.md`：基準輸出的每個案例對應到一個實際執行並通過的 Python 方法；刪除的措辭斷言列出理由。
- 刪除上述 6 支 `tests/test_*.sh`。**BREAKING**（僅開發者指令）：`bash tests/test_repo_*.sh` 等改為
  `python3 -I -B tests/repo/test_all.py`。
- `tests/run_all.sh` 經由既有的 `tests/*/test_all.py` 收入；更新 `SLOW` 清單。
- 更新文件中指向舊檔的地方：`AGENTS.md`、`docs/architecture.md`、`docs/conventions.md`、
  `docs/test-suite-performance.md`（只改現行指令，歷史量測不動）。

### Non-goals

- 不修改受測腳本：`scripts/skills/install.sh`、`resolve-repo`、`trailer`、`queue-next` 與 template 內容。
  改寫時發現程式問題，記錄下來交給使用者決定。
- 不處理其他 Bash 測試（openspec-commit、installer、workflow 各有後續 change）。
- 不建立跨 feature 的共用執行器或 helper（等第三個 feature 需要平行執行時再抽）。

支援的 AI CLI 工具不受影響（只改測試）。

驗收條件：

- 6 支 Bash 檔已刪除；repo（封存除外）沒有程式或文件仍要求執行它們。
- `coverage.md` 的每個基準案例都對應到在 `python3 -I -B -m unittest discover -s tests/repo -v` 輸出中實際執行並通過的方法。
- `python3 -I -B tests/repo/test_all.py`、`python3 -I -B tests/repo/test_all.py trailer` 與 `bash tests/run_all.sh` 通過。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

（無；只改測試與開發者文件，`.openspec.yaml` 設 `skip_specs: true`。）

## Impact

- 測試：新增 `tests/repo/`（6 個測試檔、`repocases.py`、`test_all.py`）；刪除 6 支 Bash 測試。`tests/fixtures/queue-next/` 不動。
- 腳本：`tests/run_all.sh` 的 `SLOW`。
- 文件：上列四份。
- 相依：與現況相同（git、python3、perl、shasum）；測試本身不需要 jq。

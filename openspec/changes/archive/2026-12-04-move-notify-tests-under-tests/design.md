# Design

## Context

動機見 proposal.md。影響實作的現況：

- `scripts/notify/tests/` 有 33 個檔，其中約 20 個以 `Path(__file__).resolve().parents[1]` 取得 `scripts/notify/`
  （作為 `ROOT`、`SETUP` 的基準，或加進 `sys.path`）。搬到 `tests/notify/` 後 `parents[1]` 會變成 `tests/`。
- `run.py` 是平行執行器，用 `unittest.defaultTestLoader.discover(HERE)` 找測試，預設 pattern 是 `test*.py`。
  改名為 `test_all.py` 後，它自己也會被 discover 載入。
- `scripts/notify/notify_runtime/cli.py:17` 的 `TESTS` 指向 `scripts/notify/tests`，供選單第 7 項執行
  `python3 -I -B -m unittest discover -s <TESTS> -v`；`test_setup_entry.py` 的
  `test_menu_item_7_runs_only_the_python_suite` 斷言這個路徑等於測試檔所在目錄。
- `tests/run_all.sh` 只收 `tests/test_*.sh`，以 `bash "$DIR/$f"` 執行，log 檔名直接用檔名。
- 部署只複製 `telegram/`、`codex/`、`notify_runtime/`（`deploy.py` 的 `DEPLOYED_FILES`／`DEPLOYED_TREES`），
  不含 `tests/`，搬移不影響使用者機器上的安裝內容。

## Goals / Non-Goals

**Goals:**
- `tests/<feature>/test_all.py` 成為「只跑某個工具全部測試」的固定入口形式，notify 先套用。
- 搬移後測試案例、結果與執行時間不變。

**Non-Goals:**
- 不抽共用的路徑 helper、不重寫 `run_all.sh` 為 Python、不動 handoff（見 proposal Non-goals）。

## Decisions

### D1：以 `git mv` 整個目錄搬移，路徑基準改為 `parents[2] / "scripts" / "notify"`

各檔把 `Path(__file__).resolve().parents[1]` 機械式改成 `Path(__file__).resolve().parents[2] / "scripts" / "notify"`，
其餘程式不動。`git mv` 保留檔案歷史。

- 替代方案：新增共用模組（如 `paths.py`）集中常數 → 多一個檔與匯入順序問題（部分檔在匯入前就要設 `sys.path`），
  收益只是少寫幾個字，不採用。

### D2：`test_all.py` 的執行邏輯包進 `main()`，只在 `__name__ == "__main__"` 時執行

`test_all.py` 符合 `test*.py`，會被它自己的 discover 和 `unittest discover -s tests/notify` 匯入。
模組頂層只留 import 與函式定義，匯入時不做任何事、也不含測試案例，因此不會遞迴執行或多出案例。

- 替代方案：把 discover pattern 改窄（例如排除 `test_all.py`）→ 選單第 7 項與手動 `unittest discover` 仍會踩到，不採用。

### D3：`run_all.sh` 依副檔名決定執行方式

收檔清單變成 `tests/test_*.sh` 加上 `tests/*/test_all.py`（以相對 `tests/` 的路徑表示，如 `notify/test_all.py`）。
`.sh` 用 `bash`、`.py` 用 `python3 -I -B`。log／rc 檔名把 `/` 換成 `_`，避免在暫存目錄建子目錄。
`SLOW` 清單中的 `test_notify.sh` 換成 `notify/test_all.py`，摘要照舊每檔一行。

### D4：選單第 7 項保留原指令，只換路徑

`cli.py` 的 `TESTS` 改為 `Path(__file__).resolve().parents[3] / "tests" / "notify"`（`notify_runtime` →
`scripts/notify` → `scripts` → repo 根）。選單仍執行 `unittest discover`，不改成 `test_all.py`，
以維持現有選單行為與其測試的斷言形式。選單只在 repo 內以 `python3 scripts/notify/telegram/setup.py` 執行，
部署副本不提供這個選項以外的測試入口。

## TDD 策略與測試邊界

- **Red**：先 `git mv` 測試目錄並修正測試檔的路徑基準（D1），再跑
  `python3 -I -B -m unittest test_setup_entry.OfflineTestMenuTest -v`（在 `tests/notify/` 下）。
  預期失敗原因：`cli.TESTS` 仍指向 `scripts/notify/tests`，斷言的路徑是 `tests/notify`。
- **Green**：改 `cli.py` 的 `TESTS`（D4），同一測試通過。
- `test_all.py` 的匯入安全（D2）：以 `python3 -I -B -m unittest discover -s tests/notify -v` 驗證案例數與搬移前相同，
  且未出現第二次平行執行的輸出。
- `run_all.sh`（D3）目前沒有自動測試，屬測試基礎設施；以可重播指令驗收：`bash tests/run_all.sh` 的摘要含
  `notify/test_all.py` 且為 ok；暫時讓一個 notify 案例失敗時，摘要列為 FAIL 且 exit 1（驗完還原）。
- 邊界：不新增 notify 行為測試；搬移前後以 `python3 -I -B tests/notify/test_all.py` 的單元數與 failed=0 比對。

## Risks / Trade-offs

- [漏改某個檔的 `parents[1]`，測試讀到 `tests/` 底下不存在的路徑] → 搬移後跑完整套件；並以
  `grep -rn "parents\[1\]" tests/notify` 確認只剩刻意保留者。
- [開發者習慣的 `bash tests/test_notify.sh` 失效] → 文件全部改為新指令；這是開發者指令，不影響部署。

## Migration Plan

一次性搬移，無資料遷移。回滾以 `git revert` 該 commit 即可。

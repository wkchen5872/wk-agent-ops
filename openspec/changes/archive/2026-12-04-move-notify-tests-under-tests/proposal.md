# Proposal

## Why

repo 的測試分在兩處：多數在 `tests/`（handoff 在 `tests/handoff/`），只有 notify 放在 `scripts/notify/tests/`，
再由 `tests/test_notify.sh` 轉接。repo 的工具多數可獨立使用，只改一個工具時，應能用一個固定入口只跑該工具的全部測試。
統一成 `tests/<feature>/`，並讓每個 feature 有 Python 入口 `tests/<feature>/test_all.py`，位置與執行方式就只有一種。

## What Changes

- 將 `scripts/notify/tests/` 整個搬到 `tests/notify/`。
- notify 的執行器 `run.py` 改名為 `tests/notify/test_all.py`，以 `python3 -I -B tests/notify/test_all.py` 只跑 notify 的全部測試；
  平行數 `NOTIFY_TEST_JOBS` 與輸出格式不變。
- `tests/run_all.sh` 除了 `tests/test_*.sh`，也執行每個 `tests/*/test_all.py`，並照舊彙整每個檔的耗時與結果。
- 刪除轉接檔 `tests/test_notify.sh`。**BREAKING**（僅限開發者指令）：`bash tests/test_notify.sh` 不再存在，
  改用 `python3 -I -B tests/notify/test_all.py`。
- `setup.py update` 選單第 7 項（執行測試）改跑 `tests/notify/`。
- 同步更新引用舊路徑的文件與 spec：`docs/conventions.md`、`docs/notify/architecture.md`、`docs/notify/telegram.md`、
  `scripts/notify/README.md`、`openspec/specs/notify-test-harness/spec.md`。

### Non-goals

- handoff 的入口 `tests/test_agent_handoff.sh` 這次不動。它的區段測試仍是 bash；等區段改寫成 Python 時，
  再在同一個 change 把入口換成 `tests/handoff/test_all.py`。
- 頂層其他 `tests/test_*.sh`、`tests/acceptance/`、`tests/fixtures/` 不動；`tests/run_all.sh` 仍是 bash。
- notify 測試案例的內容與覆蓋範圍不變。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

- `notify-test-harness`：「notify 測試套件」需求的套件位置改為 `tests/notify/`、執行入口改為 `tests/notify/test_all.py`，
  且 `tests/run_all.sh` 直接執行該入口，不再經由 `tests/test_notify.sh`。

## Impact

- 搬移：`scripts/notify/tests/**` → `tests/notify/**`；測試內以相對位置推算 repo 根或 `scripts/notify/` 的路徑需隨之調整。
- 程式：`scripts/notify/notify_runtime/cli.py`（`TESTS` 路徑）、`tests/run_all.sh`（加入 `tests/*/test_all.py`）。
- 刪除：`tests/test_notify.sh`。
- 文件與 spec：見上列。
- 驗收：`python3 -I -B tests/notify/test_all.py` 全部通過且結果與搬移前相同；`bash tests/run_all.sh` 列出 notify 並通過；
  repo 內（封存除外）不再有 `scripts/notify/tests` 或 `tests/test_notify.sh` 的引用。

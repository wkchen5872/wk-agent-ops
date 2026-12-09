# Proposal

## Why

handoff 測試從 113 個執行單位增加到 236 個，已是全體測試中最慢的一組。2026-12-09 逐一量測 879 個測試，依序執行合計牆鐘 828 秒、CPU 608 秒。
其中只有 7 次 runtime 的整秒等待，時間主要花在啟動程式：每個測試準備 Git 專案就要執行約 9 次 git，runtime 本身也會多次查詢 git 狀態。
另外，有共用準備（`setUpClass`）的類別整個是一個執行單位，`PiCases` 122 個測試由一個程序從頭跑到尾，依序 100 秒（滿載時 217 秒），單獨執行 handoff 測試時其他核心只能等它。

使用者已同意五個方向（2026-12-09）：共用 Git 專案範本、合併準備步驟、拆分大類別、減少 runtime 呼叫 git 的次數、檢視重複或只測罕見情況的測試。

## What Changes

- **共用 Git 專案範本**：`tests/handoff/handoffcases.py` 的 `Sandbox` 在同一個程序內第一次需要時建立「已初始化並提交」的範本 repo，之後的 `new_repo`／`add_change` 改為複製範本。
  建立範本時直接寫入設定檔，不再分三次執行 `git config`（合併準備步驟併入這一項）。
- **拆分大類別**：依測試之間的接力關係（`type(self).x = ...`、`cls.x = ...`、`self.state` 上的共用值），把長時間的類別拆成幾個各自有 `setUpClass` 的類別。
  `tests/handoff/test_all.py` 仍以類別為執行單位，不改切分規則。
- **減少 runtime 的 git 呼叫**：先量測 `handoff-write`、`handoff-route`、`handoff-start` 等指令每次執行呼叫 git 的次數與內容；
  只合併同一次執行內答案不會變的重複查詢（例如 repo 根目錄、git common dir）。可合併的呼叫不到該指令 git 呼叫的 10% 時不修改，只記錄量測結果。
- **檢視測試**：列出重複或只測罕見情況的候選測試及理由，由使用者逐一決定；只刪除使用者核准的測試，並記錄刪除了什麼、為什麼。
- 每一項完成後量測，結果寫入 `docs/test-suite-performance.md`。

驗收條件：

- 每一項完成後，handoff 測試全部通過，且每個測試檔的測試方法名稱集合與基線相同（類別名稱可變）；只有使用者核准刪除的測試例外。
- 範本與合併準備完成後，依序執行全部 handoff 測試的 git 啟動次數與子程序 CPU 秒數都低於基線。兩者在同一段時間內連續量測，並記錄當時的 1 分鐘負載。
- 拆分完成後，最長區段 pi（`python3 -I -B tests/handoff/test_all.py pi`，預設並發數）的牆鐘時間低於拆分前，以拆分前後的副本交替量測並記錄負載；拆出的每個類別單獨執行都通過。（使用者 2026-12-09 決定：保留拆分並改為此條件。原條件是整組 `python3 -I -B tests/handoff/test_all.py` 的牆鐘低於拆分前，量測持平而未達；整組的數據與取捨記錄在 `docs/test-suite-performance.md` 的 S-2。）
- runtime 修改（若有）不改變任何指令的輸出、交件單與通知；`git diff` 只涉及 git 查詢的呼叫方式。
- `bash tests/run_all.sh` 全部通過。

## Capabilities

### New Capabilities

### Modified Capabilities

（測試結構調整與 runtime 內部重構，不改變任何規格行為；`.openspec.yaml` 設定 `skip_specs: true`。）

## Impact

- 測試：`tests/handoff/handoffcases.py`、`tests/handoff/loopfixture.py`（若需要）、各 `tests/handoff/test_*_cases.py` 的類別結構、`tests/handoff/test_all.py` 的 `SLOW` 清單。
- runtime：`scripts/handoff/handoff_runtime/` 中量測後確定的 git 查詢呼叫點，只在量測顯示值得時修改。
- 文件：`docs/test-suite-performance.md` 新增本次的原因、決策與量測紀錄；`AGENTS.md` 的測試說明只在用法改變時更新。
- 不改 `tests/run_all.sh` 的預設並發數，不改 installer 與已安裝的 runtime。

# Tasks

## 1. 基線

- [x] 1.1 依 design D5 量測基線：依序執行全部 handoff 測試的牆鐘秒數、子程序 CPU 秒數、git 啟動次數與每個類別的秒數，以及 `python3 -I -B tests/handoff/test_all.py`（預設並發數）的牆鐘秒數與 1 分鐘負載；每個測試檔的方法名稱集合存成 `baseline.txt`。
  - 測試要求：非行為變更。完成條件是 `baseline.txt` 存在、全部測試通過，且數據記入 `docs/test-suite-performance.md` 新的量測段落。

## 2. 共用 Git 專案範本（D1）

- [x] 2.1 `Sandbox` 建立並快取 `seed` 與 `seed+change` 範本，範本的設定直接寫入 `.git/config`；`new_repo`、`new_loop`、`new_project` 改為複製範本。
  - 測試要求：非行為變更，以既有測試為安全網。handoff 全部測試通過，方法名稱集合與 `baseline.txt` 相同。
- [x] 2.2 量測 2.1 的效果並記錄：與基線連續量測，git 啟動次數與子程序 CPU 秒數都低於基線；寫入 `docs/test-suite-performance.md`（原因、決策、數據）。
  - 測試要求：量測數據與負載記錄在文件中；未低於基線時停下回報，不進入第 3 組。

## 3. 拆分長類別（D2）

- [x] 3.1 拆分 `test_pi_cases.py` 中依序超過 30 秒的類別，沿接力邊界拆成多個類別，共用的 `setUpClass` 與輔助方法移到沒有測試的基底類別。
  - 測試要求：拆出的每個類別單獨執行通過；整個檔案通過；方法名稱集合與 `baseline.txt` 相同。
- [x] 3.2 同 3.1 的方式拆分 `test_herdr_cases.py`、`test_design_cases.py`、`test_route_cases.py` 中超過 30 秒的類別。
  - 測試要求：同 3.1，逐檔驗證。
- [x] 3.3 同 3.1 的方式拆分其餘基線中超過 30 秒的類別（預期包含 `test_happ_cases.py`、`test_finish_cases.py`、`test_cleanup_cases.py`、`test_install_cases.py`，以 1.1 的數據為準）。
  - 測試要求：同 3.1，逐檔驗證。接力鏈本身超過 30 秒而無法再拆的類別，在文件中寫明。
- [x] 3.4 依拆分後的量測更新 `test_all.py` 的 `SLOW` 清單，並以拆分前與拆分後的副本交替量測（A-B-B-A）最長區段 pi：`python3 -I -B tests/handoff/test_all.py pi`（預設並發數）；記入 `docs/test-suite-performance.md`。
  - 測試要求：handoff 全部測試通過；pi 區段的牆鐘時間低於拆分前，數據與負載記錄在文件中。
  - 條件變更：使用者 2026-12-09 決定保留拆分，並改為上述 pi 區段的條件。原條件是整組 `python3 -I -B tests/handoff/test_all.py` 的牆鐘低於拆分前，量測未達，數據保留在 `docs/test-suite-performance.md` 的 S-2。

## 4. runtime 的 git 查詢（D3）

- [x] 4.1 統計每個 runtime 指令單次執行的 git 呼叫與重複查詢，結果與結論（修改或不修改）記入 `docs/test-suite-performance.md`。
  - 測試要求：非行為變更。結論依 D3 的 10% 門檻判斷。
- [x] 4.2 若 4.1 結論為修改：合併單次執行內答案不變的重複查詢，以目錄為鍵快取。結論為不修改時，此任務只記錄「依 4.1 不修改」並勾選。
  - 測試要求：handoff 全部測試通過；改到 `scripts/agent/agent_runtime/` 時 `python3 -I -B tests/agent/test_all.py` 也通過；`bash tests/run_all.sh` 通過；重新統計確認 git 呼叫減少。

## 5. 測試檢視（D4）

- [x] 5.1 列出重複或只測罕見情況的候選測試，寫入 `test-review.md`（測試 ID、驗證內容、候選理由、秒數），並請使用者逐項決定。
  - 測試要求：非行為變更。完成條件是清單存在且每一項都有使用者的決定。
- [x] 5.2 刪除使用者核准的測試，並在 `docs/test-suite-performance.md` 記錄刪除的測試與理由；沒有核准項目時只記錄結果。
  - 測試要求：handoff 全部測試通過；方法名稱集合等於 `baseline.txt` 減去核准刪除的項目。

## 6. 整合檢查

- [x] 6.1 `bash tests/run_all.sh` 全部通過，並與基線連續量測一次 handoff 單獨執行與全體測試的時間，補進 `docs/test-suite-performance.md` 的結論表；`AGENTS.md` 中的測試說明若因本次改變而不符，一併更新。
  - 測試要求：全體測試通過；文件中的指令照寫可執行。

## Workflow follow-up

- 實作審查通過後，以 openspec-commit 封存並提交。
- runtime 若有修改，由使用者決定何時重新安裝 handoff runtime。

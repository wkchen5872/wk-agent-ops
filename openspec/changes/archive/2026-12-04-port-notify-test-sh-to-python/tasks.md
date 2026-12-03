# Tasks

範圍依 Work Item `WI-20261203-notify-python-port` 的 D-008、D-012：只處理常見情境；這是把既有斷言搬到 Python，不新增、不放寬。

每個 task 依 `docs/agent-protocol.md` §4 與 design D6 執行：

- 搬過來的案例在現有程式上應該直接通過；直接失敗就停下檢查，不可以放寬斷言。
- 每個新測試檔做一次因果檢查，記在 `coverage.md`。
- 只轉換既有案例，不新增測試（使用者指示）。

測試指令縮寫：

- `T-PY`：`python3 -I -B -m unittest discover -s scripts/notify/tests -v`
- `T-SH`：`bash scripts/notify/telegram/test.sh </dev/null`（task 4.1 刪除前）

## 1. 基準與共用工具

- [x] 1.1 在 Node 支援 type stripping 的環境執行 `T-SH`，把完整輸出存成 `openspec/changes/port-notify-test-sh-to-python/testsh-baseline.txt`，建立 `coverage.md` 的骨架：224 列，依輸出順序，每列是一筆完整描述，方法 ID 欄先留空。測試要求：基準是 224/224 通過，包含 10 筆 `PI-EXT-*`；`openspec validate port-notify-test-sh-to-python --strict` 通過。
- [x] 1.2 依 design D2 新增 `scripts/notify/tests/shellcases.py`，包含 `assertGrep`、`assertNotGrep`、`notify_setup`、`notify_registry`、`hook_layout`。不另寫測試。測試要求：`T-PY` 照常通過；後續 task 搬過來的案例都使用這些 helper。

## 2. 改寫 hook 與範本群組

- [x] 2.1 TPL、TABLE、LIFE-TPL、MODEL、MODEL-TPL（共 67 個）。測試要求：各案例依 design D1 命名，docstring 是原本的完整描述；在現有程式上直接通過；每個新測試檔做一次因果檢查；`coverage.md` 填好對應列，非字面樣式與 jq 的改寫寫在備註。
- [x] 2.2 CLAUDE-TYPE、AGY-REASON、REARM、DELIVERY-LOG、SEC-ARGV、BUG（共 49 個）。測試要求：同 2.1。
- [x] 2.3 HO-TPL、HO-SW、HO-FB（共 22 個）。測試要求：同 2.1。

## 3. 改寫註冊、生命週期與 Pi 群組

- [x] 3.1 REG-CODEX、REG-CODEX-NAME、REG-AGY、LIFE-UPDATE、LIFE-STATUS、LIFE-UNINSTALL、LIFE-DETECT（共 41 個）。測試要求：同 2.1；全部使用暫存 HOME 與暫存 repo。
- [x] 3.2 PI-REG、PI-SW、PI-EVT、PI-STATUS（共 35 個）。測試要求：同 2.1。
- [x] 3.3 依 design D3 改寫 PI-EXT（共 10 個）。測試要求：同 2.1。

## 4. 移除 `test.sh` 與收尾

- [x] 4.1 依 design D4 執行完整性檢查，通過後刪除 `scripts/notify/telegram/test.sh`。測試要求：在支援 type stripping 的環境，基準 224 筆、`coverage.md` 與 `T-PY` 輸出逐筆對應，每個方法 ID 恰好一次、docstring 相符、結果都是 `ok`；`T-PY` exit 0；`coverage.md` 沒有空白列。
- [x] 4.2 依 design D5 修改 `tests/test_notify.sh`、`notify_runtime/cli.py`（拿掉 `TEST_SCRIPT`，選單第 7 項只跑 Python 套件）與對應的測試。測試要求：
  - 修改既有的選單第 7 項測試，讓它確認只執行 Python 套件（不新增測試）；
  - `bash tests/test_notify.sh` 通過，輸出中沒有 `test.sh`。
- [x] 4.3 更新 `scripts/notify/README.md`、`docs/notify/telegram.md`、`docs/notify/architecture.md`、`docs/conventions.md`。測試要求：`rg -n 'telegram/test\.sh|test\.sh' docs scripts tests AGENTS.md README.md` 只剩與本 change 無關的命中，例如 `tests/handoff` 的區段名稱；notify 測試說明的 jq 需求只剩 `test_jsonfile.py`。
- [x] 4.4 完整檢查。測試要求：`bash tests/run_all.sh` 全部通過；`openspec validate port-notify-test-sh-to-python --strict` 通過。

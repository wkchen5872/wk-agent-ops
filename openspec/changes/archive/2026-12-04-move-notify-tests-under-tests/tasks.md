# Tasks

每個 task 依 `docs/agent-protocol.md` §4 執行。這是搬移，不新增、不放寬任何 notify 測試案例。

測試指令縮寫：

- `T-ALL`：`python3 -I -B tests/notify/test_all.py`
- `T-DISC`：`python3 -I -B -m unittest discover -s tests/notify -v`

開始前先在搬移前執行 `python3 -I -B scripts/notify/tests/run.py`，記下單元數與 skip 數作為基準。

## 1. 搬移 notify 測試並修正路徑

- [x] 1.1 依 design D1 以 `git mv scripts/notify/tests tests/notify`，把各檔的 `Path(__file__).resolve().parents[1]` 改為 `Path(__file__).resolve().parents[2] / "scripts" / "notify"`。測試要求：`grep -rn "parents\[1\]" tests/notify` 不再有指向 `scripts/notify` 的用法；除 `test_setup_entry.OfflineTestMenuTest` 外的測試在 `T-DISC` 下通過。
- [x] 1.2 依 design TDD 策略取得 Red：在 `tests/notify/` 下執行 `python3 -I -B -m unittest test_setup_entry.OfflineTestMenuTest -v`。測試要求：exit 非 0，失敗原因是選單執行的路徑仍為 `scripts/notify/tests` 而非 `tests/notify`；記下指令、測試名稱、exit code 與輸出摘要。
- [x] 1.3 依 design D4 將 `scripts/notify/notify_runtime/cli.py` 的 `TESTS` 改為 `parents[3] / "tests" / "notify"`。測試要求：1.2 的測試通過（Green）。

## 2. notify 入口 `test_all.py`

- [x] 2.1 依 design D2 將 `tests/notify/run.py` 改名為 `tests/notify/test_all.py`，執行邏輯包進 `main()` 並只在 `__main__` 執行，docstring 的用法改為新路徑。測試要求：`T-ALL` exit 0，單元數與 skip 數等於搬移前基準；`T-DISC` 通過且輸出中沒有第二次平行執行的摘要行。
- [x] 2.2 刪除 `tests/test_notify.sh`。測試要求：`test -e tests/test_notify.sh` 為假。

## 3. `tests/run_all.sh` 收入 feature 入口

- [x] 3.1 依 design D3 讓 `tests/run_all.sh` 同時執行 `tests/test_*.sh` 與 `tests/*/test_all.py`（`.py` 以 `python3 -I -B` 執行），`SLOW` 中的 `test_notify.sh` 換成 `notify/test_all.py`，並更新檔頭說明。測試要求（`run_all.sh` 無自動測試，以可重播步驟驗收）：`bash tests/run_all.sh` exit 0，摘要含 `ok ... notify/test_all.py`；暫時讓 `tests/notify/test_config.py` 的一個斷言失敗後重跑，摘要列 `FAIL ... notify/test_all.py` 且 exit 1，驗完還原並確認 `git diff tests/notify/test_config.py` 為空。

## 4. 文件與規範

- [x] 4.1 更新引用舊路徑或舊入口的文件：`docs/conventions.md`（§8 指令，並寫下「feature 測試放 `tests/<feature>/`，入口為 `tests/<feature>/test_all.py`」）、`docs/architecture.md`（`tests/` 說明與指令表）、`docs/notify/architecture.md`、`docs/notify/telegram.md`、`scripts/notify/README.md`、`AGENTS.md`（`tests/run_all.sh` 說明）。測試要求：`grep -rIn "scripts/notify/tests\|test_notify\.sh" . --exclude-dir=.git --exclude-dir=archive` 只剩本 change 的 artifact；文件中的新指令照寫可執行。

## 5. 整體驗證

- [x] 5.1 執行完整必要檢查。測試要求：`bash tests/run_all.sh` exit 0；`openspec validate move-notify-tests-under-tests --strict` 通過。

## Workflow follow-up

- 依專案流程審查後，以 `openspec-commit` 封存並提交。

## 驗證紀錄

- 搬移前平行入口：exit 0，225 個單元、0 個失敗、0 個跳過。
- Red：在 `tests/notify/` 執行 `python3 -I -B -m unittest discover -s . -p test_setup_entry.py -k OfflineTestMenuTest -v`。原指令的 `-I` 使目前目錄不在匯入路徑，因此改用同樣隔離模式的 discovery 篩選同一測試。實跑 1 個測試，`test_menu_item_7_runs_only_the_python_suite` 因「預期 `tests/notify`，實際 `scripts/notify/tests`」失敗，exit 1。
- Green：更新選單路徑後重跑同一指令，1 個測試通過，exit 0。
- 平行入口 exit 0，225 個單元及其各自結果與基準完全一致，0 個跳過。標準 discovery exit 0，跑完相同的 428 個測試 ID，輸出沒有平行執行摘要。
- 舊路徑掃描以 `git grep` 檢查版本控制內的現行檔案，排除 OpenSpec 封存，符合項目只有本 change 的規劃紀錄。
- 故障注入：暫時改錯 `test_literal_update_and_prefix_removal` 的預期值，以 `TEST_JOBS=4 HANDOFF_TEST_JOBS=2 NOTIFY_TEST_JOBS=4 bash tests/run_all.sh` 執行。總入口 exit 1，唯一失敗套件為 `notify/test_all.py (exit 1)`，其 225 個單元中只有注入的斷言失敗。還原後 `git diff --exit-code -- tests/notify/test_config.py` 通過。
- 整體驗證：首次同時執行多組驗證時，總入口有一個 Codex 等待時序案例失敗。完成其他驗證並還原故障注入後，以 `TEST_JOBS=4 HANDOFF_TEST_JOBS=4 NOTIFY_TEST_JOBS=4 bash tests/run_all.sh` 重跑，exit 0，23 個套件都列為 ok。change 與 `notify-test-harness` 主規格皆通過 OpenSpec 嚴格驗證。

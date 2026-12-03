# Tasks

範圍依 Work Item D-008：只處理常見情境，失敗時回報清楚、由使用者人工處理。

每個 task 依 `docs/agent-protocol.md` §4 與 design D3 執行。新增或改變的行為，測試先在現行程式上因目標行為失敗，記錄指令、案例名稱與失敗原因，再實作到通過。

測試指令縮寫：

- `T-UNIT`：`bash tests/test_agent_handoff.sh unit`
- `T-HO`：`bash tests/test_agent_handoff.sh mixed`、`notify`、`doctor`

## 1. 前置

- [ ] 1.1 確認 `port-notify-hook-to-python` 已合併到 main，並把本分支 rebase 到 main；確認部署後有 `~/.config/ai-notify/hooks/telegram-notify.py`，`handoff_runtime/notify.py` 的 `notifier()`、`notify()` 與 design Context 相符。測試要求：`openspec validate handoff-call-notify-python --strict` 通過；rebase 後 `T-UNIT`、`T-HO` 全部通過，記錄基準。

## 2. 選擇與呼叫 Python 通知 hook

- [ ] 2.1 新增 `tests/handoff/unit/test_notify.py`，涵蓋 design D3 unit 的六種情況。測試要求：「只有 `.py`」「兩者並存」「`HANDOFF_NOTIFY` 指向 `.py`」在現行程式上失敗並記錄 Red；「只有無標記的 `.sh`」「都沒有」「`HANDOFF_NOTIFY` 指向自訂 `.sh` 且兩個預設 hook 都存在」直接通過。
- [ ] 2.2 依 design D1 修改 `notifier()` 與 `notify()`：`.py` 優先、`sys.executable` 執行、`.sh` 分支不變。修改前先在 `tests/handoff/doctor.sh` 加入「只有 `.py`」案例（`env -u HANDOFF_NOTIFY`，`ok notify` 列出 `telegram-notify.py`）並記錄 Red。測試要求：`test_notify.py` 與該 doctor 案例通過；`T-UNIT`、`bash tests/test_agent_handoff.sh notify` 不變通過。

- [ ] 2.3 依 design D2 修改 `check_notify()`，與 `notify()` 共用標記判斷。測試要求：`tests/handoff/doctor.sh` 新增「只有無標記 `.sh`」案例（`env -u HANDOFF_NOTIFY`，比對升級提示、進度略過與 exit code 0），先失敗並記錄 Red，再實作到通過；2.2 的「只有 `.py`」案例作為回歸仍通過；`bash tests/test_agent_handoff.sh doctor` 全部通過。

## 3. 混合部署驗收

- [ ] 3.1 更新 `tests/handoff/mixed.sh`：`notify_variant` 先刪除 `telegram-notify.py`；新增「只有 `.py`」案例（部署後刪除 `.sh`，`handoff_case` 通過）與 design D3 的「送出邊界」案例（`TELEGRAM_ENABLED=true`、假憑證、`env -u TELEGRAM_DRY_RUN`、假 curl）。測試要求：兩個新增案例在 2.2 之前的程式上失敗（可用 `git stash` 暫存 2.2 的修改重跑記錄 Red），2.2 之後通過；`bash tests/test_agent_handoff.sh mixed` 全部通過。

## 4. 文件與收尾

- [ ] 4.1 更新 `docs/notify/architecture.md` 的 Agent Handoff 段落：handoff 優先執行 `telegram-notify.py`，沒有時才看 `.sh` 的 capability 標記。測試要求：文件提到的檔名與指令和程式一致（人工比對）。
- [ ] 4.2 完整檢查。測試要求：`bash tests/run_all.sh` 全部通過；`openspec validate handoff-call-notify-python --strict` 通過。

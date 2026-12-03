# Proposal

## Why

notify 移植為 Python 的最後一步（共四個 change，見 Work Item D-004）。前三個 change 完成後：

- 宿主、Pi、Codex 檢查器都直接執行 `telegram-notify.py`；
- handoff runtime 也優先執行 `.py`（`handoff-call-notify-python`）。

剩下的過渡層有四個：

- 部署的 `telegram-notify.sh` 轉呼叫；
- 已部署但不再使用的舊 Bash 函式庫 `~/.config/ai-notify/lib/`；
- handoff runtime 為舊版 `.sh` 保留的後備路徑；
- 以 Bash 執行 hook 的黑箱測試 `scripts/notify/telegram/test.sh` 中，屬於 `notify-test-harness` 情境的案例。

移除它們之後，notify 與 handoff 的執行與測試都只需要 Python 3.9。

範圍依 Work Item D-008：這個 repo 只有使用者本人使用，只處理常見情境；失敗時回報清楚，由使用者人工處理。重點是重構正確、通知能正常送達。本 change 的方向已由使用者決定，記錄在 D-009～D-011。

## What Changes

- **notify 部署**：
  - 不再部署 `telegram-notify.sh`，刪除原始碼 `scripts/notify/telegram/forwarder.sh`。
  - 註冊完成後，若全域宿主、Pi extension 與目前 repo 的 Copilot 都沒有舊的 `bash "<…>/telegram-notify.sh"` 指令，才移除已部署的 `hooks/telegram-notify.sh` 與 `~/.config/ai-notify/lib/`。
  - 還有舊指令時保留兩者，列出仍在使用的位置與遷移指令。因此單獨執行 `update copilot-hooks` 不會讓舊的全域指令失效。
  - 有移除舊 `.sh` 時，輸出提醒：其他 repo 的 Copilot hooks 若仍是舊形式，到該 repo 執行 `update copilot-hooks`（D-011）。
  - 註冊、status、uninstall 照舊認得舊的 `bash "<…>/telegram-notify.sh"` 形式，一般註冊照舊把它原地改寫成 Python 形式。
- **handoff runtime**（D-010）：
  - 只使用 `HANDOFF_NOTIFY` 或 `~/.config/ai-notify/hooks/telegram-notify.py`，一律以 `sys.executable` 執行並送出 handoff 事件。
  - 移除 capability 標記判斷、generic Notification 後備，以及 change 3 的 doctor 升級提示。
  - 沒有 `.py` 時不送通知，doctor 沿用「沒有 notifier」的警告。
  - 測試用的假 notifier 改為 Python。
- **測試**（D-009）：
  - 逐一對照 `notify-test-harness` spec 的每個情境與 `scripts/notify/tests/` 的 Python 測試，沒涵蓋的改寫成 Python 測試，再把搬過的案例移出 `test.sh`。`test.sh` 保留沒有 Python 對應的其他群組（使用者於實作時決定）。
  - `update` 選單的「執行離線通知測試」改跑 Python 測試套件與留下的 `test.sh`。
  - 新增 `tests/test_notify.sh`，讓 `tests/run_all.sh` 也會執行兩者。
  - 刪除 handoff 混合部署用的舊版 fixture（`tests/fixtures/notify/telegram-notify-pre-handoff.sh`、`tests/fixtures/notify/lib/`）及其案例。

支援的 AI CLI 工具不變：Claude Code、Codex、Antigravity CLI、Copilot CLI、Pi。Gemini CLI 只做舊項目清理。

驗收條件：

- 全新安裝不會建立 `~/.config/ai-notify/hooks/telegram-notify.sh` 與 `~/.config/ai-notify/lib/`；各宿主、Pi、Codex 檢查器與 handoff 的通知照常送達。
- 從只有 change 2 部署（有轉呼叫與舊 `lib/`）的狀態升級，且註冊後確認沒有本機設定仍使用舊指令時，兩者被移除，並印出其他 repo 的 Copilot 提醒；仍有舊指令或有設定無法判讀時保留兩者，並列出檔案與處理方式。四個 CLI 入口用同一條規則。
- handoff 在只有 `.py` 時送出進度與 attention 通知；沒有 `.py` 時不送、路由不變。
- `notify-test-harness` 的每個 spec 情境都對應到至少一個 Python 測試；這些案例已移出 `test.sh`；`bash tests/run_all.sh` 會執行 notify 的 Python 測試與 `test.sh` 並全部通過。
- 程式、測試與文件中沒有任何地方仍在部署、執行或教人執行 `telegram-notify.sh`。剩下的引用只用於辨識或改寫舊指令、清除過渡檔案、uninstall、負向測試，以及說明 Copilot 遷移。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

- `telegram-notify-hook`：
  - 移除「The shell hook forwards to the Python hook」；
  - 「Host commands are rewritten only after the Python hook runs」不再提轉呼叫；
  - 新增部署後移除過渡檔案的需求。
- `agent-handoff-notifications`：以「Handoff notices go to the Python notification hook」取代混合部署需求。
- `agent-handoff-doctor`：移除 change 3 加入的舊 `.sh` 升級提示。
- `notify-test-harness`：驗證對象從 `test.sh` 改為 notify 的 Python 測試套件，情境不變。

## Impact

- 程式：
  - `scripts/notify/notify_runtime/deploy.py`、`cli.py`（測試選單與提醒）；
  - 刪除 `scripts/notify/telegram/forwarder.sh`；`scripts/notify/telegram/test.sh` 移出已搬到 Python 的案例；
  - `scripts/handoff/handoff_runtime/notify.py`、`checks.py`。
- 測試：
  - `scripts/notify/tests/`：補缺的情境；
  - `tests/test_notify.sh`：新增；
  - `tests/handoff/`：`notify.sh`、`mixed.sh`、`doctor.sh`、`lib.sh`、`fakes/`、`unit/test_notify.py`、`unit/test_finish.py`、`unit/test_role.py`；
  - `tests/fixtures/notify/`。
- 文件：`docs/notify/`、`docs/hooks/*`、`docs/architecture.md`、`scripts/notify/README.md`、`docs/conventions.md` 中提到 `telegram-notify.sh`、`test.sh` 或過渡期的段落。
- 前置：`port-notify-hook-to-python` 與 `handoff-call-notify-python` 都已封存並合併到 main。本 change 的 spec delta 引用它們新增的需求，所以 `openspec validate --strict` 要等前置封存後才能通過（task 1.1）。

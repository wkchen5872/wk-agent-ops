# Design

## Context

- `handoff_runtime/notify.py` 的現況：`notifier()` 回傳 `HANDOFF_NOTIFY` 或 `$HOME/.config/ai-notify/hooks/telegram-notify.sh`。`notify()` 在檔案不存在時直接返回；存在時讀檔，判斷是否有 `# ai-notify-capability: handoff-events` 這一行：
  - 有標記：執行 `bash <n> handoff`，stdin 為 handoff 事件 JSON；
  - 沒有標記：只有 attention 會改送 `bash <n> notification "Agent Handoff"`，內容是 generic Notification，並帶 `NOTIFY_ACTION_REQUIRED=true`；
  - 其他情況不送。
  
  呼叫一律經 `proc.run`，結果的 stdout 原樣轉印，失敗不影響呼叫端。
- 前置 change `port-notify-hook-to-python` 之後：
  - `telegram-notify.py` 是通知 hook 本體，接受 `handoff` 事件。
  - `telegram-notify.sh` 只剩轉呼叫，內容是 `exec python3 "<同目錄>/telegram-notify.py" "$@"`，並保留 capability 標記。
  - 這兩個檔案都由 `deploy_notify_files` 部署。
- 測試：
  - `tests/handoff/notify.sh` 與 unit 測試（`test_finish.py`、`test_role.py`）以 `HANDOFF_NOTIFY=$FAKES/notify.sh` 記錄呼叫；
  - `tests/handoff/mixed.sh` 用實際的 notify 部署與舊版 fixture `tests/fixtures/notify/telegram-notify-pre-handoff.sh` 模擬混合部署。
- `checks.check_notify()`（`handoff-doctor` 的 notify 檢查，`handoff-start` 也會印出它的警告）只看 `notifier()` 的檔案是否存在：存在印 `ok notify notifier <path>`，不存在印 `warn notify`（`tests/handoff/doctor.sh` 驗證後者）。
- handoff runtime 由 `handoff-shim` 以 `python3`（3.9 以上）執行。

## Goals / Non-Goals

**Goals:**

- handoff 在 Python 版 notify 上直接執行 `telegram-notify.py`，不需要 `.sh`。這是第四個 change 刪除轉呼叫的前提。
- 尚未升級的 notify（只有 `.sh`）維持現行行為。
- `HANDOFF_NOTIFY` 測試覆寫與現有測試不需改寫。

**Non-Goals**（依 Work Item D-008）：

- 不處理 rollback 留下 `.py` 的狀態。舊版 installer 不會移除 `.py`，留下的 `.py` 仍可送出通知；若使用者要回到舊版，手動刪除 `.py`。
- 不檢查 `.py` 的版本或內容。`.py` 只會由 Python 版 notify 部署，而它一定支援 handoff 事件。
- 不做 `.py` 執行失敗時退回 `.sh` 的機制。失敗照舊不影響路由。
- 不刪除 `.sh` 的處理路徑。第四個 change 再決定是否一併移除。
- 不改 handoff 事件 JSON、通知內容、類別開關、宿主註冊的 `handoff-route` 指令。

## Decisions

### D1. 選擇通知 hook：`.py` 優先

```python
def notifier() -> str:
    override = os.environ.get("HANDOFF_NOTIFY")
    if override:
        return override
    hooks = os.environ.get("HOME", "") + "/.config/ai-notify/hooks/"
    return hooks + "telegram-notify.py" if os.path.isfile(hooks + "telegram-notify.py") else hooks + "telegram-notify.sh"
```

依副檔名分派：

| 通知 hook | 行為 |
|---|---|
| 以 `.py` 結尾且存在 | 執行 `[sys.executable, n, "handoff"]`，stdin 為 handoff 事件，所有 kind 都送 |
| 其他且存在 | 現行規則（讀 capability 標記、`bash`、generic 後備），程式不變 |
| 不存在 | 不送 |

- **`.py` 視為 capable，不讀標記**：`.py` 只由 Python 版 notify 部署，必定支援 handoff 事件。讀檔找標記只是為了 `.sh` 世代的版本差異。
- **用 `sys.executable`，不寫 `python3`**：handoff runtime 本身就在 3.9 以上的直譯器中執行，不必再經 `PATH` 找一次。child 不帶 `-I`，`telegram-notify.py` 照 notify 端的入口規則，從自身目錄找 `notify_runtime`。
- **`HANDOFF_NOTIFY` 照舊優先**：現有測試指向 `fakes/notify.sh`，結果不變；指向 `.py` 時走 Python 分支，供新測試使用。
- **替代方案（未採用）**：
  - 以 `--capabilities` 詢問 `.py`：每次通知多啟動一個程序，而且 `.py` 一定支援，沒有資訊量。
  - 刪除 `.sh` 路徑：尚未升級的機器會失去 attention 通知，違反「通知正常送達」，留給第四個 change。

### D2. 舊版 notify 的升級提示放在 doctor

Work Item D-004 要求新版 handoff 遇到舊版 notify 時提示升級。提示放在 `check_notify()`，不放在每次通知裡：

- 檢查對象是 `notifier()` 選中的 hook（含 `HANDOFF_NOTIFY`），與 `notify()` 一致。選中的 hook 不是 `.py`、存在、且沒有 capability 標記時，印出 `warn notify notifier <path> does not support handoff events; progress notices are skipped (re-run the notify installer, see /notify-setup)`。判斷標記與 `notify()` 共用同一個函式。
- 其他狀態照舊：`.py` 或有標記的 `.sh` 印 `ok notify notifier <path>`；不存在印現有的警告。
- `warn` 不影響 exit code，`handoff-start` 照舊印出警告後繼續開啟實作者。
- **替代方案（未採用）**：在通知內容附加升級提示——每則 attention 都會重複，且要改通知文字與 notify 端範本。

### D3. 測試

依 `docs/agent-protocol.md` §4，先寫測試看到預期的 Red，再實作。

- **unit（新增 `tests/handoff/unit/test_notify.py`）**：暫存 HOME，以假的 `telegram-notify.py`（把 argv 與 stdin 寫進檔案）與假 `.sh` 驗證：
  - 只有 `.py`：`implement` 與 `attention` 都以 `sys.executable` 執行 `.py`，argv 為 `handoff`，stdin 是事件 JSON（Red：現行程式找不到 `.sh` 就不送）；
  - 兩者並存：只執行 `.py`，`.sh` 沒有被呼叫（Red：現行程式執行 `.sh`）；
  - 只有無標記的 `.sh`：attention 走 generic、implement 不送（現行行為，先通過）；
  - 都沒有：不送；
  - `HANDOFF_NOTIFY` 指向 `.py`：以 Python 執行（Red）；
  - `HANDOFF_NOTIFY` 指向自訂 `.sh`，且兩個預設 hook 都存在：只執行自訂 `.sh`（回歸，現行程式先通過）。
- **doctor（`tests/handoff/doctor.sh`）**：新案例以 `env -u HANDOFF_NOTIFY` 執行，避開 `tests/handoff/lib.sh` helper 預設的覆寫，才能測到預設選擇。
  - 暫存 HOME 只放無標記 `.sh`：`warn notify` 含 `does not support handoff events`、`progress notices are skipped` 與 `/notify-setup`，exit code 為 0（Red：現行印 `ok`；task 2.3）；
  - 只放 `.py`：`ok notify` 列出 `telegram-notify.py`。這個結果由 D1 的 `notifier()` 提供，Red 在 task 2.2 之前記錄，task 2.3 只作回歸；
  - 都沒有時的既有案例不變。
- **mixed（`tests/handoff/mixed.sh`，真實 installer）**：
  - `notify_variant` 在 `old` 與 `rollback` 兩種狀態都先刪除 `telegram-notify.py`，讓 H1、H4、H5 照舊驗證 generic 路徑；
  - H2、H3（兩邊都已更新）照舊以 `handoff_case` 驗證，此時走 `.py`；
  - 新增「只有 `.py`」：部署後刪除 `telegram-notify.sh`，`handoff_case` 必須通過（Red：現行程式什麼都不送）；
  - 「只有 notifier 更新」的既有案例不變（舊 handoff 經 `.sh` 轉呼叫）；
  - **送出邊界**：另一個暫存 HOME 部署 Python 版 notify 後刪除 `.sh`，config 寫入 `TELEGRAM_ENABLED=true`、假 token 與 chat id。路由呼叫不用現有的 `route_real()`（它強制 `TELEGRAM_DRY_RUN=true`），改用同樣參數但 `env -u TELEGRAM_DRY_RUN` 的 helper，`PATH` 前置假 curl（把收到的參數與 stdin 記錄到檔案，回覆 `{"ok":true,"result":{"message_id":1}}`）。以真實 `handoff-route` 路由一筆 `implement`/`done`，確認路由照常完成，且假 curl 收到一次 `sendMessage` 請求、內容含實作完成的文字。Red 與 Green 用同一個可送出的 fixture，差異只在 handoff 是否走到 `.py`。這個案例只證明 handoff 經 `.py` 走到 curl，Telegram 端的行為由前置 change 的測試負責。
- **不改的測試**：`tests/handoff/notify.sh` 與既有 unit 測試仍以 `HANDOFF_NOTIFY=$FAKES/notify.sh` 執行，結果必須不變，作為 `.sh` 分支的回歸檢查。
- **邊界**：所有測試使用暫存 HOME，以 `TELEGRAM_DRY_RUN=true`、假 hook 或假 curl 執行，不連網。

## Risks / Trade-offs

- **rollback 後 handoff 仍走 `.py`**：使用者若用舊版 installer 回退 notify，`.py` 與 `notify_runtime/` 仍在，handoff 會繼續用它們送出。通知照樣送達，只是走新程式。需要完全回退時，手動刪除 `.py`（D-008）。
- **`.py` 存在但損壞**：送不出通知，路由不受影響；這是 notify 端部署的問題，由 notify 的自我檢查與使用者處理。

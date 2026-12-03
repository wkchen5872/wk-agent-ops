# Design

## Context

前置 change 完成後的狀態，以各自的 design 為準，實作前由 task 1.1 核對：

- **notify 部署**（`port-notify-hook-to-python` D1、D6）：
  - `~/.config/ai-notify/hooks/` 放 `telegram-notify.py`、`notify_runtime/`、`codex-wait.py`、`codex-wait-requirements.txt`、`events.tsv`、`templates/`，以及轉呼叫 `telegram-notify.sh`（原始碼 `scripts/notify/telegram/forwarder.sh`，帶 `# ai-notify-capability: handoff-events`）。
  - `deploy_notify_files` 依序做三件事：複製、`--self-check`、換上轉呼叫。
  - 舊 Bash 函式庫 `~/.config/ai-notify/lib/` 不刪。
  - uninstall 依完整部署清單（含 `.sh` 與 `lib/`）處理。
  - `hosts._prefixes()` 認得 `python3 "<…>.py"` 與 `bash "<…>.sh"` 兩種形式；一般註冊把舊形式原地改寫成新形式。
- **handoff runtime**（`handoff-call-notify-python` D1、D2）：
  - `notifier()` 依序選 `HANDOFF_NOTIFY`、`telegram-notify.py`、`telegram-notify.sh`；`.py` 以 `sys.executable` 執行。
  - 其他情況讀 capability 標記：有標記就以 `bash` 執行，沒有就只把 attention 改走 generic Notification。
  - `check_notify()` 對沒有標記的 `.sh` 印出升級提示。
- **測試**：
  - `scripts/notify/telegram/test.sh` 是約 1,700 行的 Bash 黑箱測試，驗證 `notify-test-harness` spec 的 10 個需求、41 個情境。`update` 選單第 7 項會執行它。
  - `scripts/notify/tests/` 是 Python 測試，change 1、2 已新增 hosts、uninstall、settings、authorization wait、payload、render 等測試。
  - `tests/run_all.sh` 只執行 `tests/test_*.sh`，目前不跑 notify 的任何測試。
  - handoff 測試以 `HANDOFF_NOTIFY=$FAKES/notify.sh`（Bash 假 notifier，帶 capability 標記）記錄通知，約 40 處引用。
  - `tests/handoff/mixed.sh` 以舊版 fixture 驗證 generic 後備。

## Goals / Non-Goals

**Goals:**

- notify 與 handoff 的執行路徑不再有 Bash 通知 hook。
- `notify-test-harness` 的每個情境都有 Python 測試驗證，並納入 `tests/run_all.sh`。

**Non-Goals**（依 Work Item D-008）：

- 不自動遷移其他 repo 的 Copilot hooks；只印出提醒並寫進文件（D-011）。
- 不偵測或升級機器上仍在執行的舊版 handoff runtime（change 3 之前）。它會因找不到 `.sh` 而不送通知，由使用者重新安裝 handoff 解決。
- 不移除註冊、status、uninstall 對舊 `bash "<…>.sh"` 形式的辨識。這是遷移與卸載舊項目所必需，成本很低。
- 不改 `events.tsv`、範本、config 格式與通知內容。
- 不把 `tests/handoff/` 或其他 `tests/*.sh` 改寫成 Python。D-009 只處理 notify 的 `test.sh`。

## Decisions

### D1. 部署不再放轉呼叫；全域註冊完成後才移除過渡檔案

`deploy_notify_files` 只剩兩步：

1. 複製（不變，不再含 `forwarder.sh`）；
2. `--self-check`（不變；失敗就回報並停止）。

它不再寫入 `telegram-notify.sh`，也不刪除任何檔案。

移除過渡檔案改由 CLI 在註冊之後執行，四個路徑（install、`update types`、fix-hooks、`update copilot-hooks`）共用同一個判斷：**是否還有本機設定在使用舊指令**。

- **檢查範圍**：
  - 全域宿主設定（Claude、Codex、Antigravity，包括 statusLine）中，以舊前綴 `bash "<hooks>/telegram-notify.sh"` 開頭的 owned 項目，沿用 `hosts._prefixes()` 的辨識；
  - 已安裝的 Pi extension 內容是否仍引用 `telegram-notify.sh`；
  - 目前 repo 的 `.github/hooks/hooks.json` 中舊形式的 owned 項目。
- **沒有任何舊指令**：刪除 `hooks/telegram-notify.sh` 與 `lib/`。有刪掉 `.sh` 時，印出提醒：其他 repo 的 Copilot hooks 若仍是舊形式，到該 repo 執行 `update copilot-hooks`（D-011）。
- **還有舊指令**：保留兩者，逐一列出仍在使用的位置與遷移指令：
  - 全域宿主與 Pi：`install` 或 `fix-hooks`；
  - 目前 repo 的 Copilot：`update copilot-hooks`。
- **無法判讀的設定**：設定檔存在但無法讀取或解析時，視為「無法確認」，保留過渡檔案，列出檔案與原因，請使用者修正後重跑。沿用 `hosts` 既有的讀取與回報方式，例如 `remaining_hosts()` 區分不存在與無法確認。
- 宿主結果是 `not_detected` 本身不影響判斷，因為沒有設定檔就沒有舊指令。`skipped` 或 `failed` 的宿主若仍留著舊指令，就會被檢查範圍抓到。

結果如下：

| 情境 | 結果 |
|---|---|
| 只安裝 Claude Code 的機器執行 install，其他宿主都是 `not_detected`，註冊後檢查範圍內的既有設定都可讀且都沒有舊指令 | 刪除 |
| install 時拒絕註冊 Copilot，目前 repo 仍有舊形式項目 | 保留，並指出 `update copilot-hooks` |
| `update types` 不處理 Copilot，目前 repo 仍有舊形式項目 | 保留，並指出 `update copilot-hooks` |
| 只有舊 Bash 部署時直接執行 `update copilot-hooks` | 保留：全域宿主仍是舊指令，指出 install 或 fix-hooks |
| 接著執行 install（含 Copilot） | 刪除 |
| 全域與 Pi 已是 Python 形式，只剩目前 repo 的舊 Copilot，執行 `update copilot-hooks` | 刪除（移除了最後一筆舊用法） |
| `~/.claude/settings.json` 存在但 JSON 無效 | 保留，指出該檔案與原因 |

- `.sh` 不論內容一律刪除。這個路徑只會由本 repo 部署（D-008）。
- uninstall 的完整部署清單保留 `.sh` 與 `lib/`，用來清理還沒升級的機器。
- **替代方案（未採用）**：
  - 在 `deploy_notify_files` 內刪除——單獨註冊 Copilot 也會走到這一步，會讓全域宿主失去入口（r01/F-01）；
  - 以「每個宿主的註冊結果都是 completed」作為條件——只裝部分宿主的正常機器永遠清不掉，而且看不到目前 repo 的 Copilot（r02/F-06）；
  - 掃描其他 repo 的 Copilot 設定——無從列舉，交給 D-011 的提醒。

### D2. handoff：只執行 Python

```python
def notifier() -> str:
    return os.environ.get("HANDOFF_NOTIFY") or os.environ.get("HOME", "") + "/.config/ai-notify/hooks/telegram-notify.py"

def notify(ctx, kind, verdict, next, detail):
    n = notifier()
    if not os.path.isfile(n):
        return
    r = proc.run([sys.executable, n, "handoff"], input=_compact(dict(ctx, kind=kind, verdict=verdict, next=next, detail=detail)))
    ...  # stdout 照舊轉印
```

- 刪除 `CAPABILITY`、讀檔判斷與 generic 分支。
- `check_notify()` 回到只看檔案是否存在：存在就是 `ok`，不存在就印出既有的警告（指向 `/notify-setup`）。
- `HANDOFF_NOTIFY` 的值一律當成 Python 檔執行。測試的假 notifier 改為 `tests/handoff/fakes/notify.py`：行為與現在的 `notify.sh` 相同，把呼叫記到 `$FAKE_XIRP_DIR/notified` 與 `handoff.jsonl`，exit code 由 `$FAKE_NOTIFY_RC` 決定。所有引用 `fakes/notify.sh` 的地方一併換成新檔。
- `mixed.sh` 刪除舊 fixture 相關案例（只更新 handoff、notifier 回退兩種、只更新 notifier），保留：兩邊都更新（兩種順序）、從未安裝、只有 `.py`、送出邊界，以及宿主註冊指令不變的檢查；新增「只剩 `.sh`、沒有 `.py`」兩個案例，都要求不送、路由照常：
  - 無標記的舊 hook：驗證 generic 路徑消失；
  - **有標記且會記錄呼叫的 shell fixture**：驗證 handoff 根本沒有執行 shell。前置的程式會執行它，所以這個案例能抓到「仍執行 `.sh`」的回歸；只看沒送出則抓不到，因為前置的轉呼叫在沒有 `.py` 時本來就送不出去。刪除 `tests/fixtures/notify/telegram-notify-pre-handoff.sh` 與 `tests/fixtures/notify/lib/`。

### D3. 測試：先對照，只補缺的，把搬過的案例移出 `test.sh`（D-009）

0. **先建立測試入口**（在對照與刪除之前）：
   - 新增 `tests/test_notify.sh`，執行 `python3 -I -B -m unittest discover -s scripts/notify/tests -v`，讓 `tests/run_all.sh` 能發現它；
   - 驗收這個入口本身（新行為）：成功時回傳 0，且輸出有具名案例；用一個暫時放入、必定失敗的測試，確認失敗會傳到 wrapper，並讓 `tests/run_all.sh` 的摘要把 notify 列為失敗，確認後移除；
   - `update` 選單第 7 項改為執行同一組測試（Python 套件與 `test.sh`）。
1. **對照表**：逐一列出 `notify-test-harness` spec 的 41 個情境，各自對應到哪個 Python 測試（檔案與測試名稱）。表放在本 change 的 `coverage.md`，封存時隨 change 保存。
2. **補缺**：
   - 沒有對應的情境，在 `scripts/notify/tests/` 新增 Python 測試；以 `test.sh` 的同一個 fixture 與斷言為準，不另創新斷言。
   - hook 層級的情境（例如 `[BUG-01]` Copilot `sessionEnd`）寫成資料驅動的案例表：事件、payload、環境、預期包含或不包含的字串。執行方式是以暫存 HOME 部署後，用 `sys.executable` 執行 `telegram-notify.py`。
   - `test.sh` 裡不屬於本 spec 情境的案例不搬，留在 `test.sh`。
3. **移出**：對照表沒有缺口、Python 套件全數通過後，從 `test.sh` 刪除已搬到 Python 的案例。`test.sh` 保留其餘群組（Pi、交件單通知、模型標籤、送出紀錄等），它們目前沒有對應的 Python 測試；實作時發現保留 `test.sh` 的需要，由使用者決定（取代原本刪除 `test.sh` 的做法）。
   - `tests/test_notify.sh` 與 `update` 選單第 7 項依序執行 Python 套件與 `test.sh`，任一失敗就以非 0 結束。
4. **對照的驗證方式**：`unittest -k` 篩不到任何測試時仍回傳 0（`Ran 0 tests`、`OK`），只看 exit code 不足以證明有涵蓋。對照表的每一項必須在 `-v` 輸出中看到預期的測試名稱，而且 `Ran` 的數量至少為 1。

**過渡層斷言的退役（與 D1 同一關卡）**：前置 change 有些測試只為了過渡層存在，例如轉呼叫的參數與輸出、capability 標記、全新安裝會建立 `.sh`。task 2.1 移除轉呼叫時，在同一個 task 裡退役或改寫它們：
- 改寫：仍有意義的行為改成直接以 `.py` 驗證（參數、stdin、輸出、exit code）；
- 刪除：只檢查轉呼叫本身的斷言；
- `test.sh` 裡其他仍有效的案例保留到對照完成（task 3.x）。

**Red 的取得**：
- D1、D2 是行為變更，先寫測試，在前置 change 完成後的程式上失敗，再實作。
- 前置已有的行為（自我檢查失敗時保留檔案與宿主指令、`.py` 覆寫優先、進度與 attention 的送出邊界）列為回歸：在前置程式上應該就通過。
- D3 的補缺是把既有、已通過的 Bash 斷言搬成 Python，不是新行為。新測試在現有程式上應直接通過；直接失敗就代表搬錯或發現了真實的回歸，要停下來檢查。
- 為確認新測試確實有效，每個新測試檔至少做一次因果檢查：暫時改壞被測的條件，看到測試失敗後還原。

### D4. 文件

- `docs/notify/`、`docs/hooks/*`、`docs/architecture.md`、`scripts/notify/README.md`：
  - 刪除過渡期轉呼叫的說明，`test.sh` 的說明改為只涵蓋留下的群組；
  - 寫明升級後其他 repo 的 Copilot 要重跑 `update copilot-hooks`；
  - 測試指令改為 Python 套件。
- `docs/conventions.md`：notify 的測試執行方式。

## Risks / Trade-offs

- **還沒遷移的 Copilot repo**：升級後那些 repo 的 Copilot 通知會失效，直到在該 repo 重跑 `update copilot-hooks`。安裝輸出與文件都會提醒（D-011）。
- **舊版 handoff runtime**：若機器上的 handoff 還停在 change 3 之前，升級 notify 後 handoff 不會送通知。重新安裝 handoff 就能解決（`bash scripts/handoff/install.sh`）。
- **對照誤判**：把某個情境誤判為「已涵蓋」，會讓那個行為失去驗證。對照表要寫到具體的測試名稱，交給實作審查核對。

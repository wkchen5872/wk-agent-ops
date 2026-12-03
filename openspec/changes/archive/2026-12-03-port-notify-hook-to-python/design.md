# Design

## Context

動機見 proposal.md 的 Why。以下是決定做法的現況與限制。

- **前置 change 已合併**：`port-notify-installer-to-python` 建立了 `scripts/notify/notify_runtime/`（`cli`、`menu`、`hosts`、`deploy`、`telegram`、`config`、`jsonfile`、`proc`）與入口 `scripts/notify/telegram/setup.py`。本 change 用到的現有介面：
  - `config.Config(path).read()`：以 `bash -c` source config，回傳固定清單 `VALUE_KEYS` 中有設定的 key（繼承呼叫者環境）；`Config.category_value()` 照搬 `config.sh` 的類別規則。
  - `hosts._command(hook, argument, tool)` 產生 `bash "<hook>" <argument> "<tool>"`，`hosts._prefixes()` 產生辨識 owned 項目用的前綴；宿主表是 `Host`／`Event` 資料類別。
  - `deploy.deploy_notify_files(root)` 依 `DEPLOYED_FILES` 複製 `hook.sh`、`lib/*.sh`、`events.tsv`、範本、`codex/wait.py` 到 `~/.config/ai-notify/`。
  - `telegram._call()` 以 curl `--config -` 從 stdin 傳入憑證。
- **hook 的呼叫者**：宿主設定寫入的指令；`pi/ai-notify.ts`（`spawn("bash", [HOOK, event, "Pi"])`）；`codex/wait.py` 的 `send()`（`bash <同目錄>/telegram-notify.sh`）；`scripts/handoff/handoff_runtime/notify.py`（讀 `.sh` 檔找 `# ai-notify-capability: handoff-events`，再 `bash <path> handoff`，第三個 change 才改）。
- **hook 的流程**（`telegram/hook.sh`）：
  1. 保存環境中的 `NOTIFY_LEVEL`、`NOTIFY_AUTHORIZATION_DELAY_SECONDS`、`NOTIFY_AUTHORIZATION_REARM_SECONDS`，source 三個函式庫與 config 檔，再把環境中非空的這三個值還原回去；其他 key 以檔案為準。
  2. 讀 stdin，事件名取 `$1`，沒有時取 payload 的 `hook_event_name`。
  3. 依事件做 Codex 等待檢查器啟動、授權等待清除、Antigravity idle 判斷、Claude Code `permission_prompt` 的 AskUserQuestion 辨識。
  4. 以 `events.tsv` 查出類別、範本與原因標籤，套用類別開關與 `NOTIFY_LEVEL`。
  5. 檢查 Telegram 是否啟用與憑證；計算範本值，包括模型名稱。
  6. 延遲授權：寫 marker 後以背景子 shell `sleep` 到期再判斷；其他事件直接渲染與送出。
  7. 最後經過 `finish_hook`，印出宿主需要的控制回應並 exit 0。
- **jq 的角色**：`_json_str` 有 jq 時用 jq，沒有時用 grep/sed；`_json_query`、Claude 紀錄的讀取、模型名稱、Codex 檢查器的 trigger 都要求 jq，沒有就靜默略過。
- **延遲授權的狀態**：`~/.config/ai-notify/state/<provider>-<session>.pending`，每行一個 `key=value`；鎖是 `<marker>.lock` 目錄。
- **測試**：`test.sh` 以 `bash` 執行 hook 數百次；`test_authorization_wait.py`、`test_codex_wait.py`、`test_settings.py` 把 `hook.sh` 複製成 `telegram-notify.sh` 後以 bash 執行。

## Goals / Non-Goals

**Goals:**

- hook 改為 Python，每個決策都是可直接測試的函式，不再有 jq 與 grep 兩套解析。
- 移除 Bash 實作前，同一組測試斷言對 Bash 與 Python 兩種實作都通過，作為行為不變的證據。
- 升級後各宿主、Pi、Codex 檢查器、舊版 handoff 都能正常送出通知。

**Non-Goals**（範圍依 Work Item D-008：單人使用、只處理常見情境、失敗時回報即可由使用者人工處理）：

- 不改 `events.tsv`、範本、config 檔、授權等待狀態檔的格式，也不改任何通知文字。
- 不改 handoff runtime（第三個 change），不刪 `telegram-notify.sh` 轉呼叫（第四個 change）。
- 不處理極端情境：部署中途失敗的自動復原、升級瞬間正在等待的授權、直譯器版本過舊、權限被改壞、並行競態、自動化的回退程序。這些情況回報錯誤，由使用者人工處理（例如重跑 install 或 fix-hooks）。
- 不統一 hook、安裝流程與 Codex 檢查器在 config 取值上的既有優先序差異（D3）。
- 不改 `fix-hooks` 重建 Codex 預設名稱的既有契約（D5）。

## Decisions

### D1. 部署配置與順序

```
~/.config/ai-notify/hooks/
  telegram-notify.py      hook 入口（原始碼 scripts/notify/telegram/hook.py）
  notify_runtime/         package（原始碼 scripts/notify/notify_runtime/）
  codex-wait.py           Codex 檢查器入口（原始碼 scripts/notify/codex/wait.py，只剩入口）
  telegram-notify.sh      過渡期轉呼叫（D6）
  events.tsv、templates/  不變
```

入口把自己所在目錄插到 `sys.path` 最前面、設定 `sys.dont_write_bytecode = True`，再 import package。原始碼樹中執行時（測試），入口找不到同目錄的 `notify_runtime/` 就改用上一層的 `scripts/notify`，資料檔用 `scripts/notify/telegram/` 下的。

`deploy_notify_files` 依序：

1. 複製 package、兩個入口、`events.tsv`、範本，以及原本就部署的 `codex-wait-requirements.txt`（`ensure_codex_runtime` 用它安裝 websocket-client，順序照舊在部署之後）；
2. 以 `python3 -I -B <hooks>/telegram-notify.py --self-check` 確認 package 可 import、`events.tsv` 可讀；失敗就回報錯誤並停止，不做後續步驟；
3. 把 `telegram-notify.sh` 換成轉呼叫（D6）。

`deploy_notify_files` 只負責部署檔案與自我檢查，不碰任何宿主設定。宿主指令的改寫（D5）與 Pi extension 安裝（D8）照現行分工，由 CLI 呼叫端在部署成功後決定：install、`update types`、fix-hooks 做全域註冊；`update copilot-hooks` 只註冊目前 repo 的 Copilot，Claude、Codex、Antigravity 與 Pi 維持原狀。

部署中途失敗時，回報哪一步失敗，使用者修正後重跑 install 或 fix-hooks。已部署的舊 Bash 函式庫 `~/.config/ai-notify/lib/` 在本 change 不刪，第四個 change 才一併移除。

**uninstall 使用完整的部署清單。** `cli` 的 `_remove_deployed_hook()` 與 `_clear_uninstall_flag()` 改為涵蓋新舊所有部署檔：`telegram-notify.py`、`telegram-notify.sh`、`notify_runtime/`、`codex-wait.py`、`codex-wait-requirements.txt`、`events.tsv`、範本、`lib/`。正常卸載全部移除後再清除停用旗標；依前置規則需要保留部署檔時（例如使用者拒絕移除 Copilot 項目），保留整份清單，所以剩下的指令仍可執行，`TELEGRAM_ENABLED=false` 照前置規則繼續生效。`remove_codex_notify_runtime()` 同樣遵守這個決定：照舊停止檢查器並移除 venv 與狀態，但只在完整卸載時才刪除 `codex-wait.py` 與 `codex-wait-requirements.txt`。

**單獨註冊 Copilot 也先部署。** `update copilot-hooks` 原本只確認舊的 `.sh` 存在就註冊。改為先執行 `deploy_notify_files`（含自我檢查），通過後只註冊目前 repo 的 Copilot，所以只有 Bash 部署的機器執行它時，寫入的 python 形式指令一定可執行；其他宿主的設定不變（它們的舊指令經由轉呼叫照常運作）。部署失敗就回報並不寫入 Copilot 設定。

### D2. Package 結構與依賴方向

在 `notify_runtime/` 新增：

```
  hook.py        hook 主流程：事件判定、開關、組出範本值、選擇送出或延遲（原 hook.sh 主體）
  payload.py     stdin JSON 的欄位取值，語意對齊 _json_str／_json_query
  events.py      events.tsv 查表與 "<prefix>:*" 後備
  render.py      範本選擇、{name} 代換、Telegram Markdown 跳脫、空行規則（原 template.sh）
  authwait.py    延遲授權的 marker、鎖、判定與背景檢查（原 authorization.sh 與 hook.sh 的授權段落）
  transcript.py  Claude Code session 紀錄：未完成的 tool call、tool_result、最後的 model
  model.py       模型名稱的正規化與顯示
  codex_wait.py  原 codex/wait.py 的內容
```

依賴只往下：`hook` → `authwait`、`render`、`events`、`transcript`、`model`、`payload` → `telegram`、`config` → `proc`。`websocket` 只在 `codex_wait` 內 import，所以系統 `python3` 載入 hook 時不需要它。

### D3. config：各呼叫端維持自己的取值規則

| 呼叫端 | 讀取方式 | 優先序 |
|---|---|---|
| 安裝流程 | `Config.read()` | 檔案優先；類別開關用逐行規則 |
| hook | 同一個 `Config.read()` | 見下方 |
| Codex 檢查器 `codex_wait` | 照舊以 `shlex` 自行解析，程式碼不動 | 照舊 |

**hook 的取值。**

- `config.VALUE_KEYS` 加入 hook 需要的 `NOTIFY_AUTHORIZATION_REARM_SECONDS`、`NOTIFY_DELIVERY_LOG`、`NOTIFY_STATE_DIR`。安裝流程多讀到幾個 key 不影響它的行為。
- `BASH_READ` 在 source config 之前先設定 `NOTIFY_STATE_DIR="$HOME/.config/ai-notify/state"`，與 `hook.sh` 先 source `authorization.sh` 的效果相同：config 沒設定時是這個預設值，環境中的同名值不影響結果。
- 讀到的值之上，套用 `hook.sh` 的還原規則：`NOTIFY_LEVEL`、`NOTIFY_AUTHORIZATION_DELAY_SECONDS`、`NOTIFY_AUTHORIZATION_REARM_SECONDS` 在環境中為非空值時，以環境值為準。
- 類別開關用 `Config.category_value()`。

每次 hook 執行會多啟動一次 `bash` 子程序；D9 的延遲量測包含這段時間。

### D4. 事件流程逐段移植，語意以有 jq 的 Bash 版為準

`hook.py` 依 Context 的順序逐段移植。容易走樣的點：

- **欄位取值**：`_json_str` 是 `.a // .b // empty` 加上 `jq -r`：依序取第一個不是 `null`、不是 `false`、存在的值；空字串照樣採用；數字輸出 jq 的文字形式；`true` 輸出 `true`；物件與陣列輸出 JSON 文字。全部不符合時為空字串。`_json_query` 的每個運算式逐一改寫成 Python 取值。
- **清理字元**：session key、模型 ID、tool label、call ID 的 `tr -cd`／`cut -c` 改為相同字元集合的過濾與截斷。
- **事件表**：逐行讀取，取第一個相符的 key；沒有時查 `<prefix>:*`；`handoff:attention` 缺列時的後備照舊。
- **範本**：使用者範本是非空且可讀的檔案才採用；只由空值 placeholder 組成的行會被移除；代換只掃一次；跳脫 `_`、`*`、`` ` ``、`[`；授權範本一律清空 `message` 與 `reason`。
- **送出與紀錄**：`telegram` 新增 hook 用的 `send_message(token, chat_id, text)`：照 `hook.sh` 的參數呼叫 curl（`--max-time 4`、`-X POST`、`parse_mode=Markdown`、`--data-urlencode text=…`，憑證照舊從 stdin 傳入），回傳 curl 的 exit code 與 Telegram 回覆。`NOTIFY_DELIVERY_LOG` 照舊只在 exit 0 且回覆 `"ok":true` 時記 `ok=true` 與 `message_id`，格式與 500 行輪替照舊。安裝流程使用的 `validate_token`、`get_chat_id`、`send_test_message` 不變（10 秒上限）。
- **dry-run**：`TELEGRAM_DRY_RUN=true` 時把訊息印到 stdout，控制回應的輸出規則照舊。

### D5. 宿主指令：Python 形式、一般註冊原地改寫、fix-hooks 重建

`hosts._command` 改為產生 `python3 "<hooks>/telegram-notify.py" <event> "<Tool>"`；`hosts._prefixes` 同時回傳新舊兩種前綴（`python3 "<…>.py" <event>` 與 `bash "<…>.sh" <event>`），用於辨識已註冊、解除註冊、status 與 uninstall 的重新掃描。

| 路徑 | 結果 |
|---|---|
| 一般註冊（install、`update types`、Copilot 註冊） | 舊形式項目的指令字串原地換成新形式，位置與其他欄位不動；Codex `statusMessage` 照既有規則處理：非空的自訂名稱保留，缺少、null、空字串或只有空白時補上預設名稱。已是新形式的照舊 |
| `fix-hooks` | 照既有契約先解除（兩種形式都移除）再註冊，Codex 名稱為預設值 |

- Antigravity statusLine：完全等於舊 owned 指令時換成新指令；是其他指令時照舊保留並回報衝突。
- 改寫屬於內容改變，照前置 change 的規則先備份。
- 改寫後 Codex 會把它視為新 hook，安裝輸出照舊提示到 `/hooks` 檢查。

**為什麼寫 `python3` 而不是直譯器的絕對路徑**：使用者核准的方向是 `python3 …`（Work Item D-003）。絕對路徑在使用者以 pyenv 等工具移除該版本後會失效。宿主找不到 `python3` 時，宿主會回報 hook 執行失敗，由使用者調整 `PATH` 後重跑 fix-hooks。

### D6. 過渡期轉呼叫 `telegram-notify.sh`

部署內容固定為：

```bash
#!/usr/bin/env bash
# ai-notify-capability: handoff-events
# Transition forwarder (port-notify-hook-to-python); removed by remove-notify-sh-forwarder.
command -v python3 >/dev/null 2>&1 || exit 0
exec python3 "$(dirname "$0")/telegram-notify.py" "$@"
```

`exec` 讓 stdin、stdout 與 exit code 原樣傳遞。原始碼放在 `scripts/notify/telegram/forwarder.sh`。

### D7. 延遲授權：格式與鎖照舊，背景檢查改為獨立子程序

- **marker 與鎖照舊**：marker 讀寫格式、`mkdir` 鎖、`pid` 檔、破鎖規則、`auth_decide` 的 same／new 判定、`auth_new_id` 的形式全部照舊。
- **delay 0 與 dry-run 照舊**：delay 為 0 時，判定與送出都在前景完成後才返回（resolved 不送、pending 送 `authorization`、unknown 送 `authorization-unconfirmed`），dry-run 時訊息印在 stdout。delay 大於 0 且 dry-run 時，只寫 marker、不啟動 worker，與 Bash 版相同。
- **背景檢查改為子程序**（delay 大於 0 且非 dry-run）：Bash 版的子 shell 直接繼承前景的變數。Python 版以 `subprocess.Popen([sys.executable, <hook.py>, "--auth-check"], stdin=PIPE, stdout=DEVNULL, stderr=DEVNULL, start_new_session=True)` 啟動 worker，前景把一份 JSON 上下文寫進 stdin 後關閉，不等待 worker。上下文包含：provider、marker 路徑、等待 ID、`delay`；Claude 的 transcript 路徑；與前景相同的範本值（title_suffix、tool、model_suffix、model_family_suffix、project、tag、delay）；送出設定（`TELEGRAM_DRY_RUN`、`TELEGRAM_BOT_TOKEN`、`TELEGRAM_CHAT_ID`、`NOTIFY_DELIVERY_LOG`、state 目錄、event key）。憑證只經 pipe 交給 worker，不出現在 argv 或環境變數；worker 送出時照舊從 curl 的 stdin 傳入。
- **worker 順序與 Bash 版相同**：sleep `delay`；取鎖、讀 marker，ID 不同或已通知就結束；依 provider 判定（Claude 讀 transcript，Antigravity 視為 pending）；resolved 時刪除 marker；否則寫成已通知、解鎖，在鎖外送出 `authorization` 或 `authorization-unconfirmed`。範本的 `time` 取送出當下，`request_tool` 取 marker 的 `tool` 欄位（沒有時為 `a tool`），與 Bash 版相同。
- **`_auth_clear_later`** 改為 `--auth-clear` 子程序，以 argv 傳 marker 與目標 ID。
- **內部旗標**：以 `--` 開頭的第一個參數是內部指令（`--self-check`、`--auth-check`、`--auth-clear`）；宿主事件名稱不以 `--` 開頭。
- worker 啟動失敗或中途結束時，marker 保留到該 session 的回合結束（Stop 清除），與 Bash 版背景子 shell 被終止時相同。

### D8. Codex 檢查器與 Pi

- **Codex 檢查器的時限**：`send()` 照舊等 hook 最多 5 秒；hook 的 curl 上限是 4 秒（D4），所以一般網路變慢時通知仍在檢查器的時限內完成。
- **Codex 檢查器搬位置**：`codex/wait.py` 的內容移到 `notify_runtime/codex_wait.py`，config 讀取不動。`codex/wait.py` 只剩入口，部署為 `hooks/codex-wait.py`，把自己的目錄放進 `sys.path` 後呼叫 `codex_wait.main`。`run` 子程序照舊以 `sys.executable <入口> run` 啟動。`send()` 改為 `[sys.executable, <hooks>/telegram-notify.py, event, "Codex"]`。
- **hook 端組 trigger**：原本以 jq 組 trigger，改為 Python 取同樣的欄位。
- **Pi**：`pi/ai-notify.ts` 的 `HOOK` 改為 `telegram-notify.py`，`spawn("python3", [HOOK, event, "Pi"], …)`；其餘不變。

### D9. 延遲量測

對 `antigravity-statusline`（狀態列，最頻繁）、`codex-stop`、Claude `notification`，以同一台機器、同一份 config 各跑 30 次，比較 Bash 版與 Python 版 hook 的牆鐘時間中位數。Python 版不得較慢；較慢時停止並回報，由使用者決定。

### D10. 測試

- **兩種實作同一組斷言**：`test.sh` 與 `scripts/notify/tests/` 以 `NOTIFY_HOOK_IMPL=bash|python`（task 5.2 前預設 `bash`）選擇被測的 hook 與部署布局，斷言不改。`python` 布局在 task 4.1 之前放完整的舊 `wait.py` 為 `codex-wait.py`，經 `telegram-notify.sh` 轉呼叫回呼 Python hook；task 4.1 之後改為新入口。
- **階段**：任何 task 結束時，`NOTIFY_HOOK_IMPL=bash` 的完整測試都要通過。task 2.x、3.x 只要求該 task 新增的 Python 單元測試通過。task 3.5 是等價檢查點：`NOTIFY_HOOK_IMPL=python` 的完整測試全部通過，之後兩組都要通過；task 5.2 刪除 Bash 後只剩 Python 組。
- **舊版 fixture**：`tests/handoff/mixed.sh` 用的 pre-handoff 舊 hook 需要舊的 `lib/*.sh`，而新部署不再複製它們。task 4.2 切換部署時，同時把這三個檔案複製到 `tests/fixtures/notify/lib/`，`mixed.sh` 覆蓋舊 hook 時一併放入，讓舊 fixture 自足；新部署經轉呼叫的 handoff 通知驗收照舊。
- **新行為**：以下行為先在舊實作上記錄失敗，再實作到通過：
  - 沒有 jq 時辨識 AskUserQuestion、取 transcript 模型、啟動 Codex 檢查器（以只差 jq 的兩個 symlink bin 目錄比較）。舊 Bash 在無 jq 時拿不到 call ID，delay 0 下送出的是 `authorization-unconfirmed`；Red 以「沒有送出 question、沒有模型」判定；
  - 註冊寫入 python 形式、一般註冊原地改寫並保留 Codex 名稱、fix-hooks 重建預設名稱、status 與 uninstall 認得兩種形式；
  - `telegram-notify.sh` 轉呼叫的輸出等於 `.py`，並保留 capability 標記；
  - 自我檢查失敗時不改寫 `.sh` 與宿主指令並回報錯誤（Red 取自已接好 Python 部署、但尚未加入自我檢查的 deploy：自我檢查失敗時仍切換）；
  - 只有 Bash 部署時執行 `update copilot-hooks`，先部署再寫入可執行的 python 形式指令（Red：舊流程直接寫入）；
  - 空白 Codex 名稱在原地改寫時補上預設名稱、非空自訂名稱保留；
  - 正常 uninstall 移除新舊所有部署檔後才清除停用旗標。
- **單元測試**：`test_payload.py` 以 jq 實際輸出為預期值，涵蓋空字串、`null`、`false`、數字、`true`、物件、缺欄位與多個候選 key；`test_authwait.py` 以縮短的 delay 涵蓋 transcript 已完成、未完成、不可讀三種判定、marker 換 ID 時舊 worker 不送出、delay 0 在前景送出、正延遲 dry-run 只寫 marker、到期訊息的 time 與 request_tool；`test_telegram_send.py` 以假 curl 區分 Telegram 接受、拒絕與 curl 失敗三種送出紀錄。
- **測試邊界**：所有測試使用暫存 HOME、`TELEGRAM_DRY_RUN` 或假 curl，不連網，不碰開發者設定。

### D11. 搬遷順序

1. 重新合併 spec（task 1.1）。
2. 測試 helper 與兩種部署布局（task 1.2）。
3. 依模組移植 Python hook，包括 hook 端的 Codex trigger；task 3.5 為等價檢查點。
4. 切換：Codex 檢查器搬位置、部署與轉呼叫、宿主指令、Pi。
5. 量測延遲。
6. 刪除 Bash hook 與函式庫，預設改為 `python`。
7. 文件。

## Risks / Trade-offs

- [宿主執行 hook 時的 `PATH` 找不到 `python3`（例如 GUI 啟動的應用程式使用精簡的 `PATH`）] → 宿主回報 hook 執行失敗、不發通知；文件說明調整 `PATH` 後重跑 fix-hooks。
- [Codex 把改寫後的指令視為新 hook，需要在 `/hooks` 重新信任] → 安裝與 fix-hooks 已輸出提示；文件在升級說明中再寫一次。
- [每次 hook 多一次 `bash` 子程序讀 config] → D9 量測涵蓋。
- [移植時把 jq 的特殊語意寫錯] → 兩種實作跑同一組斷言；`payload.py` 另有對照 jq 輸出的單元測試。

## Migration Plan

**升級**：在 repo 中執行 `python3 scripts/notify/telegram/setup.py install`（保留 Codex 自訂名稱）或 `update fix-hooks`（Codex 名稱重設為預設），完成後在 Codex `/hooks` 重新信任。沒有執行升級的機器照常使用舊的完整 Bash hook。

**回退**：先以本 change 的版本執行 `setup.py uninstall` 移除 python 形式的項目，再 revert 本 change，以 revert 後的版本重新 install（uninstall 會刪除 `TELEGRAM_*` 設定，install 時重新輸入）。其他 repo 的 Copilot `hooks.json` 以 Git 或 `~/.config/ai-notify/backups/` 的備份手動還原。

## Open Questions

（無）

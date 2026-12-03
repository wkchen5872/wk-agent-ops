# Design

## Context

動機見 proposal.md 的 Why。以下是決定做法的現況與限制。

- **前置 change**：`port-notify-installer-to-python`（已通過設計審查，實作中）建立 `scripts/notify/notify_runtime/`，包含 `cli`、`menu`、`hosts`、`deploy`、`telegram`、`config`、`jsonfile`、`proc`。`config` 以 Bash `source` 讀取一般值（繼承呼叫者的環境），類別開關照搬 `config.sh` 的逐行規則；`hosts` 以宿主表產生指令 `bash "<hook>" <event> "<Tool>"`；`telegram` 以 curl `--config -` 從 stdin 傳入憑證。本 change 以該 change 封存後的程式為基礎。
- **hook 的呼叫者**：
  - 各宿主設定寫入的指令；
  - `pi/ai-notify.ts`，以 `spawn("bash", [HOOK, event, "Pi"])` 在背景執行；
  - `codex/wait.py` 的 `send()`，以 `bash <同目錄>/telegram-notify.sh` 執行；
  - `scripts/handoff/handoff_runtime/notify.py`，讀 `.sh` 檔找 `# ai-notify-capability: handoff-events`，再 `bash <path> handoff`（第三個 change 才改）。
- **hook 的流程**（`telegram/hook.sh`）：
  1. 保存環境中的 `NOTIFY_LEVEL`、`NOTIFY_AUTHORIZATION_DELAY_SECONDS`、`NOTIFY_AUTHORIZATION_REARM_SECONDS`，source 三個函式庫與 config 檔，再把環境中非空的這三個值還原回去（環境優先）；其他 key 以檔案為準。
  2. 讀 stdin，事件名取 `$1`，沒有時取 payload 的 `hook_event_name`。
  3. 依事件做 Codex 等待檢查器啟動、授權等待清除、Antigravity idle 判斷、Claude Code `permission_prompt` 的 AskUserQuestion 辨識。
  4. 以 `events.tsv` 查出類別、範本與原因標籤，套用類別開關與 `NOTIFY_LEVEL`。
  5. 檢查 Telegram 是否啟用與憑證；計算範本值，包括模型名稱：payload 的 `model`，或 Claude Code session 紀錄最後一個 assistant 的 model。
  6. 延遲授權：寫 marker 後以背景子程序 `sleep` 到期再判斷；其他事件直接渲染與送出。
  7. 每條路徑最後都經過 `finish_hook`，印出宿主需要的控制回應並 exit 0。
- **jq 的角色**：`_json_str` 有 jq 時用 jq，沒有時用 grep/sed；`_json_query`、Claude 紀錄的讀取、模型名稱、Codex 檢查器的 trigger 都要求 jq，沒有就靜默略過。
- **延遲授權的狀態**：`~/.config/ai-notify/state/<provider>-<session>.pending`，每行一個 `key=value`；鎖是 `<marker>.lock` 目錄，內含持有者的 `pid`；持有者不存在時破鎖。
- **`wait.py`**：在 Codex 專用 venv 中執行，部署為 `hooks/codex-wait.py`。它有自己以 `shlex` 解析的 config 讀取，以 `sys.executable <自己> run` 產生背景檢查器。
- **測試**：`test.sh` 以 `bash "<source hook.sh>"` 或部署後的 `telegram-notify.sh` 執行 hook 數百次；`test_authorization_wait.py`、`test_codex_wait.py`、`test_settings.py` 把 `hook.sh` 複製成 `telegram-notify.sh` 後以 bash 執行；`tests/handoff/mixed.sh` 以舊版 fixture hook 與部署的 hook 驗證混合部署。

## Goals / Non-Goals

**Goals:**

- hook 的每個決策都成為可直接測試的 Python 函式，不再有 jq 與 grep 兩套解析。
- 移除 Bash 實作前，同一組測試斷言對 Bash 與 Python 兩種實作都通過，作為行為不變的證據。
- 升級過程中，任何呼叫者（宿主、Pi、Codex 檢查器、舊版 handoff）都不會失去通知，也不會收到重複通知。

**Non-Goals:**

- 不改 `events.tsv`、範本、config 檔、授權等待狀態檔的格式，也不改任何通知文字。
- 不改 handoff runtime（第三個 change），不刪 `telegram-notify.sh` 轉呼叫（第四個 change）。
- 除 specs 列出的行為外，不改使用者可觀察的行為。沒有 jq 的機器上，原本靜默失效的功能開始正常運作，這是 specs 列出的改變。
- 不統一 hook、安裝流程與 Codex 檢查器在 config 取值上的既有優先序差異（D3）。
- 不改 `fix-hooks` 重建 Codex 預設名稱的既有契約（D5）。

## Decisions

### D1. 部署配置、入口與切換

```
~/.config/ai-notify/hooks/
  releases/<YYYYmmdd-HHMMSS>-<pid>/   一次部署的完整內容（不可變）
    notify_runtime/                   package
    events.tsv、templates/            內建事件表與範本
  current -> releases/<…>             使用中的 release（symlink）
  telegram-notify.py                  固定入口 stub（原始碼 scripts/notify/telegram/hook.py）
  codex-wait.py                       Codex 檢查器入口 stub（原始碼 scripts/notify/codex/wait.py）
  telegram-notify.sh                  過渡期轉呼叫（D6）
```

**入口 stub 與 release 固定。** 兩個入口內容固定，不隨 release 改變。每次執行開始時，入口只解析一次 `current`，取得 release 的實際路徑（`os.path.realpath`），之後把該路徑放到 `sys.path` 最前面、設定 `sys.dont_write_bytecode = True`、import package；`events.tsv` 與範本也從同一個實際路徑讀取。所以一次執行在途中遇到 `current` 切換，仍使用開始時的 release。入口接受內部參數 `--release <path>`，有此參數時改用指定的 release；hook 啟動延遲授權 worker 時會傳入自己的 release（D7），worker 因此與啟動它的 hook 使用同一版程式與範本。原始碼樹中執行時（測試），入口找不到 `current/` 就改用上一層的 `scripts/notify` 與 `scripts/notify/telegram/` 下的資料檔。

**版本過舊時的中立回應。** `hook.py` 只用 Python 2.7 與 3.x 都能 parse 的語法。版本低於 3.9 時不 import package，以與 `hook.sh` 相同的方式辨識事件：`argv[1]`，沒有時取 stdin payload 的 `hook_event_name`，都轉小寫；payload 不是 JSON 物件時視為空。接著輸出與 `finish_hook` 相同的控制回應後 exit 0：

- codex 系列事件印 `{}`；
- `antigravity-stop` 印 `{"decision":"stop"}`；
- `antigravity-statusline` 依 jq 取值規則（D4）取 `agent_state`：值是 `null`、`false`、空字串或不存在時印 `antigravity`，否則印其文字；
- 其他事件不輸出。

**部署順序（deploy 與 hosts 的共同契約）。**

1. **建立 release**：在 `releases/` 下建立新目錄，複製 package、`events.tsv`、範本。沒有任何呼叫者會讀到這個目錄。
2. **自我檢查**：以 `python3 -I -B <hooks>/telegram-notify.py --self-check --release <新目錄>` 確認 package 可 import、`events.tsv` 可讀，exit 0 才算通過。第一次升級時 stub 還不存在，先把 stub 寫到同目錄暫存檔再用它檢查。
3. **切換**：以暫存 symlink 加 `os.replace` 把 `current` 指向新 release，一步完成。
4. **入口**：以 `os.replace` 寫入兩個 stub（內容相同時不寫）。
5. **轉呼叫**：以 `os.replace` 把 `telegram-notify.sh` 換成 D6 的轉呼叫。
6. **宿主與 Pi**：改寫宿主指令（D5），安裝 Pi extension（D8）。
7. **不清理 release**：本 change 不刪除任何 release。每個 release 只有 package、事件表與範本，install 與 fix-hooks 是少數手動操作，累積量很小；任何仍被 hook 或 worker 固定使用的 release 因此一定存在，不需要判斷誰還在讀。uninstall 照前置規則刪除整個 hooks 目錄時一併移除。

**不在本 change 刪除舊 Bash 檔案。** `~/.config/ai-notify/lib/`、hooks 目錄下舊的 `events.tsv` 與 `templates/` 全部保留：升級前開始、升級後才到期的 Bash 授權 worker 仍會讀這些內建範本。它們在第四個 change（`remove-notify-sh-forwarder`）與轉呼叫一起移除。uninstall 照前置規則移除這些檔案。

**每個時點在役的檔案都可執行：**

- 第 1、2 步失敗：`current`、stub、`.sh`、`codex-wait.py`、舊的 `events.tsv` 與範本、`lib/` 都沒動。第一次升級時，舊 Bash hook 與舊 checker 照常運作，包括 Codex PermissionRequest 啟動的 checker；重跑時，使用中的 release 不變，兩種形式的指令都照常執行它。回報失敗，不做第 3 步以後。
- 第 3、4 步之間：舊 Bash hook 照常（它不讀 `current`）；新 release 已就緒。
- 第 4 步完成後：`codex-wait.py` 變成 stub，舊 Bash hook 啟動 checker 時跑的是新 release 的 `codex_wait`，它可以運作。
- 第 6 步跳過某個宿主時，該宿主的舊指令經由第 5 步的轉呼叫執行新 hook。

**寫出新形式指令的前提。** 任何會寫出 `python3 … telegram-notify.py` 的操作（install、`update types`、`fix-hooks`、獨立的 `update copilot-hooks`），都先以 stub 執行 `--self-check`。不通過就不寫，並回報需要先完成安裝。這取代前置 change 中「部署的 hook 檔案存在即可註冊」的檢查。

### D2. Package 結構與依賴方向

在前置 change 的 package 中新增：

```
notify_runtime/
  hook.py        hook 主流程：事件判定、開關、組出範本值、選擇送出或延遲（原 hook.sh 主體）
  payload.py     stdin JSON 的欄位取值，語意對齊 _json_str／_json_query
  events.py      events.tsv 查表與 "<prefix>:*" 後備
  render.py      範本選擇、{name} 代換、Telegram Markdown 跳脫、空行規則（原 template.sh）
  authwait.py    延遲授權的 marker、鎖、判定與背景檢查（原 authorization.sh 與 hook.sh 的授權段落）
  transcript.py  Claude Code session 紀錄：未完成的 tool call、tool_result、最後的 model
  model.py       模型名稱的正規化與顯示
  codex_wait.py  原 codex/wait.py 的內容
```

依賴只往下：`hook` → `authwait`、`render`、`events`、`transcript`、`model`、`payload` → `telegram`、`config` → `proc`。`codex_wait` 只依賴 `config`、`proc` 與標準函式庫；`websocket` 只在 `codex_wait` 內 import，所以系統 `python3` 載入 hook 時不需要它。

### D3. config：各呼叫端維持自己的取值規則

三個呼叫端的既有規則不同，本 change 各自照搬，不統一：

| 呼叫端 | 讀取方式 | 優先序 |
|---|---|---|
| 安裝流程（前置 change） | Bash 載入，key 清單見前置 D6 | 檔案優先；類別開關用逐行規則 |
| hook | 前置 change 的同一個 Bash 載入函式，key 清單由呼叫者傳入 | 見下方 |
| Codex 檢查器 `codex_wait` | 照舊以 `shlex` 自行解析 | 照舊：`TELEGRAM_ENABLED` 與類別環境優先、秒數略過不合法的環境值 |

**hook 的 key 與優先序。** 前置 change 的讀取函式改為接受 key 清單參數。hook 傳入：`TELEGRAM_ENABLED`、`TELEGRAM_BOT_TOKEN`、`TELEGRAM_CHAT_ID`、`TELEGRAM_DRY_RUN`、`NOTIFY_LEVEL`、`NOTIFY_AUTHORIZATION_DELAY_SECONDS`、`NOTIFY_AUTHORIZATION_REARM_SECONDS`、`NOTIFY_DELIVERY_LOG`、`NOTIFY_STATE_DIR`。

- Bash 載入（繼承環境）的結果就是 `hook.sh` source config 後的值：檔案有設定就是檔案值，否則是環境值。
- 接著套用 `hook.sh` 的還原迴圈：`NOTIFY_LEVEL`、`NOTIFY_AUTHORIZATION_DELAY_SECONDS`、`NOTIFY_AUTHORIZATION_REARM_SECONDS` 在環境中為非空值時，以環境值為準。
- 類別開關照舊用前置 change 移植的 `notify_category_value` 規則。
- `NOTIFY_STATE_DIR` 例外：`hook.sh` 先 source `authorization.sh`，它把這個變數設為 `$HOME/.config/ai-notify/state`，覆蓋環境中的同名值，之後才 source config 檔。所以前置 change 的讀取函式改為接受「source 前的初值」參數：hook 讀取時，Bash 在 source config 之前先把 `NOTIFY_STATE_DIR` 設為 `$HOME/.config/ai-notify/state`。結果與 `hook.sh` 相同：config 沒設定就是這個預設值；config 寫 `NOTIFY_STATE_DIR="$NOTIFY_STATE_DIR/custom"` 時展開成 `$HOME/.config/ai-notify/state/custom`；環境中的同名值一律不影響結果。送出紀錄的目錄同樣如此。這讓升級前後的 Bash 與 Python hook 操作同一個 marker 與鎖目錄。
- config 檔不存在時，Bash 載入什麼都不 source：`NOTIFY_STATE_DIR` 為上述預設值，其他 key 全部來自環境，與 `hook.sh` 相同。

**Codex 檢查器不改讀取規則。** 原規劃曾想讓它改用 hook 的讀法，設計審查 hook-r01 F-04 指出這會改變一般寫法下的結果，例如環境 `TELEGRAM_ENABLED=false`、檔案 `true`。`codex_wait` 只搬位置，config 讀取程式碼不動。

每次 hook 執行會多啟動一次 `bash` 子程序。D9 的延遲量測包含這段時間；若量測不達標，改以 Python 解析「只含簡單寫法」的 config，遇到其他寫法才退回 Bash。這是量測後的備案，不在本 change 預先實作。

### D4. 事件流程逐段移植，語意以 Bash 版為準

`hook.py` 依 Context 的順序逐段移植。幾個容易走樣的點逐一照搬：

- **欄位取值以有 jq 的 Bash 路徑為準**：`_json_str` 是 `.a // .b // empty` 加上 `jq -r`。依序取第一個不是 `null`、不是 `false`、存在的值：空字串照樣採用（不會往下找），數字輸出 jq 的文字形式，`true` 輸出 `true`，物件與陣列輸出 jq `-r` 的 JSON 文字。全部不符合時為空字串。`_json_query` 的每個運算式逐一改寫成 Python 取值，`//` 同樣只略過 `null`、`false`。沒有 jq 時的 grep 路徑不作為準則；它只在沒有 jq 的機器上生效，本 change 讓這些機器改為與有 jq 時相同（specs「The hook does not require jq」）。
- **清理字元**：session key、模型 ID、tool label、call ID 的 `tr -cd`／`cut -c` 改為相同字元集合的過濾與截斷。
- **事件表**：`events.tsv` 照舊逐行讀取，取第一個相符的 key；沒有時查 `<prefix>:*`。`handoff:attention` 缺列時的後備照舊。
- **範本**：使用者範本是非空且可讀的檔案才採用；只由空值 placeholder 組成的行會被移除；代換只掃一次，代換進去的值不會再被代換；跳脫 `_`、`*`、`` ` ``、`[`；授權範本一律清空 `message` 與 `reason`。
- **送出與紀錄**：沿用前置 change `telegram` 的 curl 呼叫方式（`--max-time 4`、`parse_mode=Markdown`、`--data-urlencode text=…`）。`NOTIFY_DELIVERY_LOG` 的格式與 500 行輪替照舊。
- **dry-run**：`TELEGRAM_DRY_RUN=true` 時把訊息印到 stdout，控制回應的輸出規則照舊。

### D5. 宿主指令：Python 形式、一般註冊原地改寫、fix-hooks 重建

`hosts` 產生指令的函式改為 `python3 "<hooks>/telegram-notify.py" <event> "<Tool>"`。宿主表中每個 owned 指令的辨識前綴，同時接受新的 `python3 "<…>.py" <event>` 與舊的 `bash "<…>.sh" <event>`，用於辨識已註冊、解除註冊、status 與 uninstall 的重新掃描。

只處理前置 change 判定不跳過、且本次要註冊的檔案：全域宿主照偵測結果；Copilot 只在使用者選擇註冊、或 fix-hooks 時 repo 已有 `hooks.json` 時處理（前置行為）；舊 Gemini 只清理。

| 路徑 | 舊形式項目 | 同一事件已有新形式 | 結果 |
|---|---|---|---|
| 一般註冊（install、`update types`、Copilot 註冊） | 指令字串的前綴原地換成新形式，其他欄位（含 Codex `statusMessage`）與位置不動 | 舊形式項目照左欄原地改寫，同一事件的其他 owned 項目（含已有的新形式）全部移除 | 每個 owned 事件一筆，位於舊項目的位置，保留舊項目的欄位與名稱 |
| `fix-hooks` | 照前置與既有契約先解除（兩種形式都移除）再註冊 | 同左 | 每個 owned 事件一筆新形式，Codex 名稱為預設值 |
| 重跑一般註冊 | 已無舊形式 | — | 不寫入、不備份 |

- Antigravity statusLine：完全等於舊 owned 指令時換成新指令；是其他指令時照舊保留並回報衝突。
- 改寫與移除都屬於內容改變，照前置 change 的規則先備份。
- 不代為信任 Codex hook：改寫後 Codex 會把它視為新 hook，安裝輸出照舊提示到 `/hooks` 檢查。

**為什麼寫 `python3` 而不是直譯器的絕對路徑**：使用者核准的方向是 `python3 …`（Work Item D-003）。寫絕對路徑會在使用者以 pyenv 等工具移除該版本後失效；寫 `python3` 則依賴宿主執行 hook 時的 `PATH` 找得到 3.9 以上的版本。D1 的版本守衛讓「找到舊版」的情況只是不發通知，不會擋住宿主。風險列在下方。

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

- **marker 與鎖照舊**：marker 讀寫格式、`mkdir` 鎖、`pid` 檔、破鎖規則、`auth_decide` 的 same／new 判定、`auth_new_id` 的 `w<epoch>-<pid>-<random>` 形式全部照舊。所以 Bash 版留下的 marker 與鎖，Python 版可以照同樣規則處理；升級瞬間兩種版本的程序並存時（例如 Bash 版的背景檢查仍在 sleep），也遵守同一把鎖。
- **背景檢查改為子程序**：Bash 版的子 shell 直接繼承前景的變數，包括 transcript 路徑與範本值。Python 版以 `subprocess.Popen([sys.executable, <hook.py>, "--release", <本次的 release>, "--auth-check"], stdin=PIPE, stdout=DEVNULL, stderr=DEVNULL, start_new_session=True)` 啟動 worker，前景把一份 JSON 上下文寫進 stdin 後關閉，不等待 worker。這份上下文不寫進 marker，marker 格式維持不變。內容只有：
  - provider、marker 路徑、等待 ID、`delay`；
  - Claude 的 transcript 路徑；
  - 範本值：title_suffix、tool、model_suffix、model_family_suffix、project、tag、delay，與前景計算的完全相同；
  - 送出設定：`TELEGRAM_DRY_RUN`、`TELEGRAM_BOT_TOKEN`、`TELEGRAM_CHAT_ID`、`NOTIFY_DELIVERY_LOG`、state 目錄、event key。

  這些值在等待開始時取得，與 Bash 版子 shell 繼承的時點相同：等待中修改 config，這次等待仍用開始時的值。憑證只經 pipe 交給 worker，不出現在 argv、環境變數或檔案中；worker 送出時照舊從 curl 的 stdin 傳入。上下文不含 message 與 reason，授權範本本來就會清空這兩個值。
- **啟動失敗的處理**：以下情況在前景同步可知，視為無法啟動：序列化後的上下文超過 8 KB、`Popen` 失敗、寫入或關閉 pipe 失敗。處理方式：嘗試取鎖一次、不等待：取得時，只有 marker 的 ID 仍是本次等待才刪除，然後解鎖；鎖已被持有時立即交給 `--auth-clear` 子程序（帶 marker 與本次 ID），由它照 `_auth_clear_later` 的順序等鎖後只刪除本次 ID 的 marker。主 hook 照常輸出中立控制回應並 exit 0。8 KB 遠小於 pipe 緩衝區，寫入不會阻塞，所以主 hook 仍是立即返回，符合授權規格。
- **worker 啟動後才失敗**：worker 在讀完上下文前就結束（例如被系統終止），前景無從得知，marker 會保留到這個 session 的回合結束（Stop 清除），或被帶 request ID 的新等待取代。這與 Bash 版背景子 shell 被終止時的結果相同，本 change 不改變這個既有限制，也不讓主 hook 等待 worker 確認。
- **其他子程序**：`_auth_clear_later` 改為 `--auth-clear` 子程序，以 argv 傳 marker 與目標 ID，順序照舊。delay 為 0 的即時路徑在前景完成，順序同上。
- **內部旗標**：以 `--` 開頭的第一個參數是內部指令；宿主事件名稱沒有以 `--` 開頭的，不會撞名。

### D8. Codex 檢查器與 Pi

- **Codex 檢查器搬位置**：`codex/wait.py` 的內容移到 `notify_runtime/codex_wait.py`，config 讀取不動（D3）。`codex/wait.py` 只剩入口，部署為 `hooks/codex-wait.py`。入口把自己的目錄放進 `sys.path` 後呼叫 `codex_wait.main`。`run` 子程序照舊以 `sys.executable <入口> run` 啟動。`send()` 改為 `[sys.executable, <hooks>/telegram-notify.py, event, "Codex"]`。
- **hook 端組 trigger**：原本以 jq 組 trigger，改為 Python 取同樣的欄位。
- **venv 健康檢查加上版本**：前置 change 的 `ensure_codex_runtime` 原本只檢查 websocket 版本。本 change 加上「venv 的 python 為 3.9 以上」：不符合時刪除並以 `PATH` 上的 `python3` 重建；`PATH` 上的 `python3` 也低於 3.9 時回報「依賴未就緒」，hook 照常略過 Codex 檢查，其他通知不受影響。status 的檢查同樣加上版本。
- **Pi**：`pi/ai-notify.ts` 的 `HOOK` 改為 `telegram-notify.py`，`spawn("python3", [HOOK, event, "Pi"], …)`；其餘的背景執行、吞掉錯誤與 payload 欄位不變。Pi extension 只在 D1 部署順序第 6 步安裝，此時 `.py` 已確認可執行，所以不會出現「新 extension 搭配舊部署」。

### D9. 延遲量測

量測項目：對 `antigravity-statusline`（狀態列，最頻繁）、`codex-stop`、Claude `notification`，以同一台機器、同一份 config 各跑 30 次，比較 Bash 版與 Python 版 hook 的牆鐘時間中位數。Python 版不得較慢；較慢時先採用 D3 的備案再量一次，仍較慢就停止並回報，不交付。結果記錄在 tasks。

### D10. 測試

**階段與通過條件。**

- 任何 task 結束時，`NOTIFY_HOOK_IMPL=bash`（預設值）的完整 `T-SH`、`T-PY` 都必須通過，Bash 實作始終是基準。
- task 2.x 到 3.x 進行中，只要求該 task 新增的 Python 單元測試通過。不要求 `NOTIFY_HOOK_IMPL=python` 的整套測試通過，因為功能還沒接完。
- **測試部署布局**：測試 helper 依 `NOTIFY_HOOK_IMPL` 建立布局，checker 的位置隨階段而定：

  | 階段 | `bash` 布局 | `python` 布局 |
  |---|---|---|
  | task 4.1 之前 | `hook.sh` 複製為 `telegram-notify.sh`、舊 `lib/`、完整的舊 `wait.py` 複製為 `codex-wait.py` | release、`current`、`telegram-notify.py` stub、轉呼叫 `telegram-notify.sh`、完整的舊 `wait.py` 複製為 `codex-wait.py` |
  | task 4.1 之後 | 同上 | release（含 `codex_wait`）、`current`、兩個 stub、轉呼叫 `telegram-notify.sh` |

  task 4.1 之前，舊 `wait.py` 以同目錄的 `telegram-notify.sh` 送出：`bash` 布局中那是完整 Bash hook，`python` 布局中那是轉呼叫，所以兩種布局都經由真實路徑回呼各自的 hook。task 3.5 以這個布局驗收 Codex permission 與 question 的實際送出。task 4.1 改為新 stub 後，`send()` 直接呼叫 `telegram-notify.py`，在 `python` 布局重新驗收。
- **等價檢查點（task 3.5）**：Python hook 的事件流程、範本、授權、transcript、Codex trigger 都完成後，`NOTIFY_HOOK_IMPL=python` 的完整 hook 測試必須與 Bash 一樣全部通過，包括 `test_codex_wait.py` 實際的 permission 與 question 送出案例，記錄兩組結果。之後到 task 5.2 之前的 task 兩組都要通過；5.2 刪除 Bash 後只要求 Python 組。
- 部署、註冊、Pi 相關測試在 task 4.x 改為 Python 形式後，預期值隨之切換。舊的修復驗收（LIFE-UPDATE-03）照舊保留，以 python 形式指令為預期。
- task 5.2 刪除 Bash 後，`NOTIFY_HOOK_IMPL` 只剩 `python`，預設值改為 `python`。

**保留下來的行為：同一組斷言，兩種實作都要通過。** `test.sh` 與 `scripts/notify/tests/` 以 `NOTIFY_HOOK_IMPL=bash|python` 選擇被測的 hook，斷言不改。找不到 Python 模組造成的失敗是接線問題，不算行為 Red。只檢查 `hook.sh` 原始碼字樣的案例（若有）隨 Bash 檔刪除，不改寫成 grep Python 檔。

**新增或改變的行為：測試先在 Bash 實作上因目標行為失敗。**

| 行為 | 在舊實作上的 Red |
|---|---|
| 沒有 jq 時辨識 AskUserQuestion | 固定 `NOTIFY_AUTHORIZATION_DELAY_SECONDS=0` 與可讀、最後一個未完成 tool call 為 AskUserQuestion 的 transcript；Bash hook 在無 jq 目錄下立即送出 authorization，Python 送出 question |
| 沒有 jq 時取 transcript 的模型 | Bash hook 在無 jq 目錄下標題沒有模型 |
| 沒有 jq 時啟動 Codex 檢查器 | 離線 fixture：`TELEGRAM_ENABLED=true`、非 dry-run、假 curl、已部署 checker、venv 位置放一個把 stdin 記錄到檔案的假 python。先在有 jq 的目錄證明 Bash hook 會記錄 trigger，再以只差 jq 的目錄得到「沒有記錄」的 Red |
| 註冊寫入 python 形式；一般註冊原地改寫、保留名稱、同事件去重；fix-hooks 重建為預設名稱的 python 形式；status 與 uninstall 認得兩種形式 | 舊 `hosts` 寫入 bash 形式、把 bash 形式視為已註冊而不改寫、不認得 python 形式。冪等、跳過驗證失敗的檔案、保留無關項目等前置 change 已有的行為是回歸斷言，不要求 Red |
| 授權 worker 帶著開始時的送出設定 | 先接好只傳判定資料的 worker，以「只在 config 設定憑證與 delivery log」的案例斷言恰好一次送出與正確 event key 失敗；等待中修改 config 後仍用開始時的值 |
| worker 無法啟動時移除本次 marker | 以超過 8 KB 的上下文（長 session ID）與 `Popen` 失敗模擬，斷言 marker 被移除、中立回應照常、下一次 start 訊號重新開始等待 |
| 部署順序：建立 release 或自我檢查失敗時回報失敗且在役檔案不變 | 舊部署沒有這些階段，不能直接作為 Red。先接好「只複製、不做自我檢查也不分 release」的最小新 deploy，斷言「回報失敗」與「`current`、stub、`.sh`、`codex-wait.py`、`lib/` 不變」失敗，原因是缺少該階段；再實作。在役檔案仍可執行（Codex Stop 有通知、PermissionRequest 啟動 checker）是回歸斷言 |
| 寫出新形式前的自我檢查（含獨立 `update copilot-hooks`） | 舊 `copilot-hooks` 在只有 Bash 部署時直接寫入，斷言「檔案不變且回報需要先安裝」失敗 |
| `telegram-notify.sh` 轉呼叫 | 以 `codex-stop` 驗收（舊完整 hook 會印 `{}`）：`.sh` 傳遞參數與 stdin，輸出與 exit code 等於 `.py`；`PATH` 沒有 `python3` 時 exit 0 且無輸出（舊完整 hook 仍印 `{}`，可區分）；capability 標記行存在 |
| venv 版本檢查 | 舊健康檢查接受 3.8 建立的假 venv |
| 版本過舊時的中立回應 | 先接好只會呼叫 `hook.main` 的最小入口，以 `runpy.run_path` 把 `sys.version_info` 換成 `(3, 8, 0)`，確認會照常 import 執行，再加入守衛 |

**JSON 取值的對照。** `test_payload.py` 以 jq 實際輸出為預期值，涵蓋空字串、`null`、`false`、數字、`true`、物件、缺欄位與多個候選 key。

**延遲授權 worker。** `test_authwait.py` 以縮短的 delay 涵蓋：

- 判定結果：transcript 已有 tool_result → 不送出；仍未完成 → 一次 authorization；transcript 不可讀 → 一次 authorization-unconfirmed；
- 等待中 marker 被換成新 ID → 舊 worker 不送出；
- 送出很慢（假 curl sleep）時，同一 session 的新訊號在送出期間取鎖成功；
- 重複訊號被吸收。

**升級相容性。** `test_upgrade.py`：

- 以 Bash 版建立的未通知等待，在 Python 版 Stop 時清除；
- 沒有 request ID 的重複訊號判定為同一等待、不送出；
- 存活的 Bash 鎖不被破除；
- Bash 版背景檢查跨越升級後到期，恰好送出一次（由 Bash worker 送出，Python 版不重送）。

**Codex 部署布局。** `test_codex_wait.py` 在部署後的布局中，以與 setup 不同的直譯器建立的 venv，驗收 `probe`、`start → run → send`、`stop` 都找得到入口與 package。

**低版本直譯器**：以 `sys.version_info` 模擬只驗證守衛邏輯；入口檔能否被真正的舊版 parse，在有舊版直譯器時以人工驗收補足，沒有時在結果中註明未驗證。

**測試邊界**：所有測試使用暫存 HOME、`TELEGRAM_DRY_RUN` 或假 curl，不連網，不碰開發者設定。

### D11. 搬遷順序

1. 前置 change 封存後，rebase 到 main，重新合併 spec（task 1.1）。
2. 測試 helper 與兩種部署布局（task 1.2）。
3. 依模組移植 Python hook，包括 hook 端的 Codex trigger；task 3.5 為等價檢查點。
4. 依 D1 的部署順序切換：Codex 檢查器搬位置、release 部署與轉呼叫、宿主指令、Pi。
5. 量測延遲。
6. 刪除 Bash hook 與函式庫，預設改為 `python`。
7. 回退驗收與文件。

## Risks / Trade-offs

- [前置 change 的 spec 有一個情境寫明「註冊的指令與這個 change 之前相同（bash 形式）」，與本 change 衝突；OpenSpec 只能修改主 spec 中已存在的需求] → 本 change 目前以 ADDED requirement 描述新形式。task 1.1 在前置 change 封存並 rebase 後，以實際更新的主 spec 重新合併比對：衝突情境改為 MODIFIED、保留原需求中無關的情境，並檢查 Codex 名稱等其他宿主條文對指令形式的描述與新形式一致，再執行 `openspec validate --strict`。
- [宿主執行 hook 時的 `PATH` 找不到 `python3`，或找到 3.9 以下的版本（例如 GUI 啟動的應用程式使用精簡的 `PATH`）] → 找不到時宿主記錄指令失敗、不發通知；版本過舊時 D1 守衛只輸出中立回應。安裝流程的 status 在本機以 `python3` 檢查一次，文件說明遇到時以 fix-hooks 重新註冊或調整 `PATH`。
- [Codex 把改寫後的指令視為新 hook，需要在 `/hooks` 重新信任] → 安裝與 fix-hooks 已輸出「Review and trust Codex hooks with /hooks」；文件在升級說明中再寫一次。
- [每次 hook 多一次 `bash` 子程序讀 config] → D9 量測涵蓋；D3 有備案。
- [舊 Codex venv 由低於 3.9 的直譯器建立] → D8 的健康檢查加上版本，重建失敗時如實回報未就緒。
- [移植時把 jq 的特殊語意（例如 `//` 對 `false` 的處理、`fromjson?`）寫錯] → 兩種實作跑同一組斷言；`payload.py` 另有對照 jq 輸出的單元測試。
- [升級瞬間 Bash 與 Python 兩版的背景檢查並存] → 共用同一個 marker 格式與鎖（D7），`test_upgrade.py` 驗證。

## Migration Plan

**升級**：在 repo 中執行 `python3 scripts/notify/telegram/setup.py install`（保留 Codex 自訂名稱）或 `update fix-hooks`（Codex 名稱重設為預設）。兩者都依 D1 的順序部署並改寫宿主指令。完成後在 Codex `/hooks` 重新信任。沒有執行升級的機器照常使用舊的完整 Bash hook。

**Copilot 的 `hooks.json` 是 repo 內容**：在某個 repo 中執行 Copilot 註冊或 fix-hooks，會改寫該 repo 的 `.github/hooks/hooks.json`，使用者照常決定是否 commit。回退時這類檔案以該 repo 的 Git 歷史或 `~/.config/ai-notify/backups/` 中的備份還原。

**回退**（單一順序；使用者提供曾選用 Copilot 的 repo 清單）：

1. 備份 config：`cp ~/.config/ai-notify/config ~/ai-notify-config.bak`。uninstall 會刪除 `TELEGRAM_*` key。
2. 在清單中的每個 repo，以 Git 或備份把 `.github/hooks/hooks.json` 還原到升級前的版本（bash 形式）。這些 repo 在這一步之後就呼叫 `telegram-notify.sh`，而它在第 3 步前仍是轉呼叫、可執行。
3. 以本 change 的版本，在任一 repo 中執行 `setup.py uninstall`。它移除全域宿主與目前 repo 的兩種形式項目；目前 repo 的 Copilot 已在第 2 步還原成 bash 形式，也會被移除，之後第 5 步再註冊回來。若有項目未能移除，依前置規則保留整套 Python hook，處理後重跑。
4. revert 本 change。
5. 把第 1 步的備份複製回 `~/.config/ai-notify/config`，以 revert 後的版本（前置 change 的 Python 安裝流程）執行 `python3 scripts/notify/telegram/setup.py install`，沿用既有 token 與 chat ID；在需要的 repo 中選擇註冊 Copilot。它部署完整的 Bash hook 並寫入 `bash` 形式指令。
6. 驗收：所有宿主設定與清單中的 repo 都沒有指向 `telegram-notify.py` 的項目；讀回全域與清單中每個 repo 的 `bash` 形式指令，各以該指令送一次對應事件（`TELEGRAM_DRY_RUN=true`）都有通知輸出；config 的憑證與無關 key 與第 1 步的備份相同；各宿主設定中的無關項目不變。

第 2 步到第 5 步之間，已還原的 repo 呼叫 `telegram-notify.sh`；第 3 步的 uninstall 會刪除它，所以第 3 到第 5 步之間這些 repo 的 Copilot 不發通知，第 5 步重新安裝後恢復。`test_upgrade.py` 以兩個已選用 Copilot 的 repo 驗收每一步之後的引用狀態與最後的通知恢復；第 5 步使用本 change 第一個 commit 的父 commit 中的前置安裝流程（以 `git worktree` 取出到暫存目錄）。

## Open Questions

（無）

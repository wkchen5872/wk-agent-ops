# Design

## Context

動機見 proposal.md 的 Why。以下是決定做法的現況與限制。

- 安裝流程由三個入口組成：`scripts/notify/telegram/install.sh`、`update.sh`、`uninstall.sh`。它們 source `lib/config.sh`、`registry.sh`、`settings.sh`、`runtime.sh`。`hook.sh` 只 source `config.sh`、`template.sh`、`authorization.sh` 的部署副本，不用 `registry.sh`、`settings.sh`、`runtime.sh`。
- `config.sh` 有兩類函式。讀取端（`notify_category_value`、`normalize_notify_level` 等）供 hook 使用；寫入端（`write_config`、`update_config_keys*`、`remove_config_keys_by_prefix`）只供安裝流程使用。
- `~/.config/ai-notify/config` 會被 `hook.sh` 以 `source` 載入，所以內容必須是合法的 Bash。現在寫入用 `printf '%s=%q'`。`codex/wait.py` 以 `shlex.split` 解析同一份檔案。安裝流程的 `read_config` 也用 `source`，等於執行設定檔內容。
- 宿主設定由十幾段 jq 程式修改：Claude Code `~/.claude/settings.json`、舊 Gemini `~/.gemini/settings.json`（只清除）、Codex `~/.codex/hooks.json`、Antigravity `~/.gemini/config/hooks.json` 與 `~/.gemini/antigravity-cli/settings.json`（statusLine）、Copilot `<repo>/.github/hooks/hooks.json`。`_jq_write` 先寫到 `mktemp` 的暫存檔再 `mv`，所以寫完的檔案權限是 0600，symlink 會被一般檔案取代。
- 無效 JSON 的處理不一致：Claude Code 與 Copilot 檔案會被直接改寫成 `{}`（Copilot 為 `{"version":1,"hooks":{}}`），Codex 與 Antigravity 則保留原檔並回報錯誤。
- 自己註冊的項目以指令前綴辨識，例如 `bash "<hook>" codex-stop`。
- 測試：`scripts/notify/telegram/test.sh` 的 registry、Pi registry 與 lifecycle 區段以 `bash -c 'source registry.sh; register_hook …'` 呼叫內部函式，或以 stdin 驅動 `install.sh`、`update.sh`、`uninstall.sh`，並把假 `curl` 放在 `PATH` 前面。`scripts/notify/tests/test_settings.py` 執行 `update.sh`。`tests/handoff/mixed.sh` 與 `pi.sh` source `runtime.sh` 後呼叫 `deploy_notify_files`。另有幾個 `assert_file_contains` 以 grep 檢查 install、update、uninstall 腳本的字樣。
- handoff runtime 已定下 Python 規則（`docs/conventions.md` §8）：3.9、只用標準函式庫、以 `python3 -I -B` 執行、外部 CLI 只經過單一入口、依賴只往下指。

## Goals / Non-Goals

**Goals:**

- 安裝、更新、移除與狀態改由一個 Python package 實作，宿主 JSON 的修改規則寫成可直接測試的 Python 函式。
- 現有 `test.sh` 的斷言不改，只換呼叫方式，用來證明移植前後行為相同。
- 每個 task 結束時，舊 Bash 與新 Python 並存的狀態下，完整測試都通過。

**Non-Goals:**

- 不改 `hook.sh`、`lib/template.sh`、`lib/authorization.sh`、`codex/wait.py`、`pi/ai-notify.ts` 與部署到 `~/.config/ai-notify/` 的檔案清單。
- 不改寫入宿主的 hook 指令（`port-notify-hook-to-python` 才改）。
- 除 specs 列出的行為（不需要 jq、宿主設定檔驗證與備份、部分成功的回報、uninstall 保留部署檔、拒絕寫入含換行的值、Python 版本檢查）與 D7 記錄的寫檔差異外，不改使用者可觀察的行為，包括提示文字、選單與輸出。
- 不處理 symlink 形式的宿主設定檔（現在會被取代成一般檔案，移植後相同）。
- 不把 notify 測試加入 `tests/run_all.sh`。
- 不支援 Windows。

## Decisions

### D1. Python 3.9、只用標準函式庫，沿用 §8 規則

與 handoff 相同。`docs/conventions.md` §8 從「handoff runtime」改為 repo 的 Python 規範，適用範圍列出 `scripts/handoff/handoff_runtime/` 與 `scripts/notify/notify_runtime/`。錯誤類別與 CLI 入口的規則各 package 自訂：notify 用 `NotifyError`。

替代方案：Node。不是每台機器都有，也與 handoff 不一致（Work Item D-001）。

### D2. 單一入口 `scripts/notify/telegram/setup.py`，入口自行檢查版本

```
python3 scripts/notify/telegram/setup.py install
python3 scripts/notify/telegram/setup.py update [token|chat_id|types|notify_level|fix-hooks|copilot-hooks|status]
python3 scripts/notify/telegram/setup.py uninstall
```

入口檔只用舊版 Python 也能 parse 的語法：先檢查 `sys.version_info >= (3, 9)`，不符合就印出 `需要 Python 3.9 以上（目前為 X.Y.Z）` 到 stderr 並 exit 1，不 import package、不碰任何檔案。符合時設定 `sys.dont_write_bytecode = True`（等同 `-B`，repo 裡不產生 `__pycache__`），把 `scripts/notify` 插到 `sys.path` 最前面，再呼叫 `notify_runtime.cli.main(sys.argv[1:])`。使用者照文件以 `python3 …` 執行；入口不依賴 `-I` 也能找到自己的 package。

找不到 `python3` 時，shell 回報找不到指令，安裝不會開始，等於拒絕安裝（Work Item D-002）。

替代方案：

- 保留 `install.sh`、`update.sh`、`uninstall.sh` 當 shim。三支腳本只有開發者與 `/notify-setup` 會呼叫，沒有部署到使用者機器的呼叫者，保留 shim 只會多一層 Bash。不採用。
- 三個獨立入口 `install.py`、`update.py`、`uninstall.py`。版本檢查要寫三份。不採用。

### D3. Package 結構與依賴方向

```
scripts/notify/notify_runtime/
  cli.py        install / update / uninstall 流程與選單（原 install.sh、update.sh、uninstall.sh）
  menu.py       通知類型草稿的編輯、顯示與儲存（原 settings.sh）
  hosts.py      各宿主的註冊、解除註冊與狀態（原 registry.sh）
  deploy.py     部署檔案、Codex 檢查器 runtime（原 runtime.sh）
  telegram.py   Bot API 呼叫（經由 proc 執行 curl）
  config.py     config 檔的讀取、類別值與寫入（D6）
  jsonfile.py   嚴格 JSON 讀取、結構驗證、備份與原子寫入（D4、D5）
  proc.py       唯一執行外部指令的地方（bash 讀 config、curl、git、python3 -m venv、pip）
```

依賴只往下：`cli` → `menu`、`hosts`、`deploy`、`telegram` → `config`、`jsonfile` → `proc`。`hosts` 不 import `cli` 或 `menu`。

`hosts.py` 以一張表描述每個宿主：設定檔路徑、偵測條件、要寫入的事件與指令、辨識前綴、解除註冊方式。指令由同一個函式產生：`bash "<hook>" <event> "<Tool>"`。

### D4. 宿主 JSON：輸出格式對齊 jq，寫入改為同目錄暫存檔

讀取用 `json.load`，保留 key 順序。寫出用 `json.dumps(obj, indent=2, ensure_ascii=False) + "\n"`，與 jq 預設輸出相同（2 格縮排、非 ASCII 原樣輸出、結尾換行）。每段 jq 程式改寫成一個對 dict／list 操作的函式，語意逐條對照原 jq：

- 是否已註冊：在陣列的直接項目與 `.hooks[]` 子項目中找相同指令或相同前綴，規則與原 jq 一致（Claude 比對完整指令或不含工具名的基本指令；Codex 比對完整指令；Antigravity 與 Copilot 比對前綴）。
- 解除註冊：移除前綴相符的直接項目與子項目，移除後變空的群組與空陣列一併刪除。
- Codex `statusMessage`：只補缺少、null 或只有空白的名稱。

原子寫入：在目標檔同一目錄建立暫存檔，寫完先 `chmod` 成 D7 決定的權限，再 `os.replace`。

逐位元組相同的保證只針對 `hosts` 測試明列的 fixture（字串、整數、布林、巢狀物件與陣列）。其他第三方內容以 JSON 意義相同判斷，例如 jq 會把 DEL 字元輸出成 `\u007f`，`json.dumps` 輸出字元本身。

### D5. 宿主設定檔：先驗證、再備份、部分成功分開回報

使用者在 Work Item D-005 核准：寫入任何宿主設定檔前先確認結構合法，並在寫入前備份。

**單位是「檔案」。** 每個宿主設定檔各自驗證、備份、寫入與回報：Claude Code、舊 Gemini、Codex、Antigravity completion（hooks 檔）、Antigravity approval（settings 檔的 statusLine）、Copilot。摘要與 status 的列名照現有 status 的分法，Antigravity 的兩個檔案各占一列。

**驗證。** 依序判斷：

| 檔案狀態 | 註冊（install、repair、Copilot 註冊） | 解除註冊與舊 Gemini 清理 |
|---|---|---|
| 不存在 | 建立並寫入 owned 項目 | 不動作，視為完成 |
| 不是嚴格 JSON | 保留原檔，回報跳過 | 保留原檔，回報跳過 |
| 有寫回會改變值的數字 | 保留原檔，回報跳過 | 保留原檔，回報跳過 |
| 最外層不是物件 | 保留原檔，回報跳過 | 保留原檔，回報跳過 |
| 要編輯的部分型別不對 | 保留原檔，回報跳過 | 保留原檔，回報跳過 |
| 符合 | 照 D4 規則修改 | 照 D4 規則修改 |

- **嚴格 JSON**：`json.loads(text, parse_constant=…)` 遇到 `NaN`、`Infinity`、`-Infinity` 時拋出錯誤。
- **寫回會改變值的數字**：以 `json.loads(text, parse_float=…)` 取得每個小數或指數寫法的原始字串，比較 `Decimal(原字串)` 與 `Decimal(repr(float(原字串)))`，不相等就判定失敗。這擋下 `1e400`（會寫成 `Infinity`，產生不合法 JSON）、`1e-400`（變成 `0.0`）與 `1.00000000000000001`（變成 `1.0`）；`0.25`、`1.50` 這類值相同的寫法照常通過。整數在 Python 中精確，不需檢查。
- **要編輯的部分**：宿主表為每個檔案列出 D4 實際會走訪的路徑與型別，一路檢查到事件陣列裡的項目：Claude、Gemini 的 `hooks` 為物件，`Stop`、`Notification`、`AfterAgent` 為陣列，其中每個項目為物件，項目的 `hooks` 若存在則為陣列且元素為物件；Codex 的 `hooks` 與四個事件同樣檢查到項目與子項目；Antigravity hooks 檔的 `telegram-notify` 為物件、其 `Stop` 為陣列且元素為物件；Antigravity settings 的 `statusLine` 為物件；Copilot 的 `hooks` 為物件，`sessionEnd`、`userPromptSubmitted` 為陣列且元素為物件。欄位不存在都算符合；`command`、`bash` 不是字串的項目視為不屬於我們，原樣保留。

跳過時印出 `ERROR: <file> must contain a valid JSON object with the expected structure; left unchanged.`，其他檔案照常處理。這取代原本 Claude 與 Copilot 把無效檔案改寫成 `{}` 的行為。

**備份。** 一次執行（一個 `setup.py` 程序）建立一個備份目錄 `~/.config/ai-notify/backups/<YYYYmmdd-HHMMSS>-<pid>/`（0700）。某個檔案在這次執行中**第一次**要寫入且內容會改變時，先把原檔複製進去（檔名為原路徑把 `/` 換成 `_`，0600），之後同一次執行對同一檔案的寫入（例如 repair 的先解除再註冊）不再覆蓋這份備份，所以備份一定是執行前的內容。備份失敗（無法建立目錄或寫入）時，該檔案不寫入、原檔不動、回報跳過，既有備份不受影響。內容沒有變就不寫入也不備份；整次執行都沒有成功的備份時不留下目錄（第一份備份失敗而建立的空目錄會被移除）。這次執行有一份備份成功後才清理舊目錄，只保留名稱排序最新的 10 個。新建的檔案沒有原檔，不備份。最後的摘要列出備份路徑。

**部分成功的回報。** 「跳過」的原因有四種：驗證失敗、備份失敗、寫入失敗、使用者拒絕（目前只有 uninstall 時的 Copilot）。規格中「完成修改」的情境都以「未被回報為跳過」為條件。`hosts` 的每個操作回傳每個檔案的結果（完成、跳過與原因、未偵測），`cli` 在流程最後印出「已完成」與「已跳過」兩張清單。跳過的項目不出現在已完成清單。exit code 維持 0，與現在 Antigravity statusLine 衝突時的處理相同。

**uninstall。** 解除註冊完成後，重新掃描本次處理的宿主設定檔與目前 repo 的 Copilot `hooks.json`。每個檔案的掃描結果只有三種：不存在、可讀且沒有 owned 項目、其他（仍有 owned 項目，或無法讀取、不是嚴格 JSON 而無法確認）。只有全部檔案都是前兩種時才刪除部署的 `telegram-notify.sh`、`lib/`、`events.tsv` 與範本。否則保留，列出屬於「其他」的檔案，說明是仍有項目還是無法確認，提示處理後重跑 uninstall。無法確認一律當成可能仍有項目，不刪部署檔。其他清理照常進行：其他宿主的項目、Pi extension、Codex runtime 與狀態、config 的 `TELEGRAM_*` key。當卸載必須保留部署的 hook 時，清除舊 `TELEGRAM_*` 設定並在同一次原子寫入留下 `TELEGRAM_ENABLED=false`。Hook 會載入這個停用值，覆蓋宿主環境中的啟用值，並停止發送。重跑時沒有剩下的項目且 Codex runtime 已停止，就刪除部署檔，成功後再移除停用值。這項調整經第 2 輪實作審查 F-02 後由使用者核准。

uninstall 不再因單一宿主失敗而中止：原本 `uninstall.sh` 在 `set -e` 下，Claude 的 jq 寫入失敗會讓整個流程停在那裡，後面的宿主與部署檔都沒有處理。

替代方案：照搬原行為。會把資料遺失的問題寫進新程式。不採用。

### D6. config：由 Bash 載入取值，寫入用 `shlex.quote`，未改動的行原樣保留

設計審查 r01 F-02 指出，以 Python 逐行解析無法重現 Bash 對舊寫法的解讀（`$'…'`、`foo#bar`、`KEY=`），存檔時可能悄悄改掉使用者沒動的設定。hook 每次觸發都以 Bash `source` 這份檔案，安裝流程不執行它在安全上沒有收穫，所以讀取改為和原安裝流程相同的方式。使用者已同意撤回「不執行設定檔」的要求（Work Item D-006）。

- **讀取一般值**：以 `proc.run` 執行 `bash -c 'source "$1" >/dev/null 2>&1; …'`，**繼承 setup 自己的環境**，對固定的 key 清單（`TELEGRAM_*`、`NOTIFY_LEVEL`、`NOTIFY_AUTHORIZATION_DELAY_SECONDS`）以 `${KEY+set}` 判斷是否設定，以 NUL 分隔輸出名稱與值。這與原本 `read_config` 在 setup 的 shell 中 `source` 的結果相同：檔案有設定（包括空值）就蓋過環境變數，檔案引用環境變數（例如 `"$PREFERRED_LEVEL"`）時得到環境中的值。設計審查 r02 指出 r01 修訂版的 `env -i` 乾淨環境會讓後者讀成空值，所以不用 `env -i`；D-006 核准的是「由 Bash 載入」，乾淨環境只是當時的實作細節。
- **讀取類別開關**：照搬 `config.sh` 的 `_notify_file_value` 逐行規則（最後一個 `KEY=` 行、去掉一層引號、只接受 `true`／`false`）與 `notify_category_value` 的順序（環境變數新 key → 環境變數舊 key → 檔案新 key → 檔案舊 key → 預設）。原安裝流程與 hook 都用這套規則。
- **與 hook 的既有差異不變**：hook 對 `NOTIFY_LEVEL` 等少數 key 讓環境變數優先（`hook.sh` 開頭的還原迴圈），原安裝流程則讓檔案優先。移植照搬安裝流程的優先序，不在這個 change 統一兩者。
- **寫入**：沿用 `update_config_keys_dropping` 的做法。逐行複製，略過要更新或要刪除的 key，原樣保留其他行，最後依序附上新值。值以 `shlex.quote` 輸出，Bash `source` 後得到原值。值含換行或 NUL 時拋出 `NotifyError`，檔案不動：這種值無法逐行保存，`wait.py` 也讀不回來，token 與 chat ID 本來就不含這些字元。在同目錄建立暫存檔、chmod 600、`os.replace`。
- **依前綴刪除**：刪除以該前綴開頭的行，其他行原樣保留，檔案權限維持原狀。

### D7. 兩項允許的寫檔差異

1. **宿主 JSON 檔權限**：原本經由 `mktemp` 寫出，結果一律是 0600。移植後在 `os.replace` 前把暫存檔 `chmod` 成原檔的權限，新建的檔案為 0644 再套用 umask。理由：0600 是 `mktemp` 的副作用，不是刻意設計。測試以實際 mode 驗收。
2. **`remove_config_keys_by_prefix`**：原本用 `sed -i.bak`，前綴會被當成 regex。移植後只比對字面前綴。目前唯一的呼叫者傳入 `TELEGRAM_`，結果相同。

### D8. Telegram API 繼續用 curl，憑證從 stdin 傳入

`telegram.py` 照舊組出 curl 的 `--config -` 內容（`url = "…"`、`data = "chat_id=…"`）從 stdin 傳入，其餘參數放在 argv，經 `proc.run` 執行。token 與 chat ID 的字元檢查不變。

替代方案：`urllib`。各種 Python 發行版的 CA 憑證來源不一（例如 python.org 的 macOS 版需要另外執行 `Install Certificates.command`），可能讓安裝時驗證 token 失敗；curl 用系統的憑證。另外 spec「憑證不出現在命令列」寫的是 curl。不採用。

### D9. Codex 檢查器 runtime 照舊以 `PATH` 上的 `python3` 建立 venv

`ensure_codex_runtime` 照舊以 `PATH` 上的 `python3 -m venv` 建立 `~/.config/ai-notify/runtime/codex-wait`，安裝、驗證 `websocket-client==1.9.0`、失敗訊息與 `stop` 流程都不變。

設計審查 r01 F-05 指出，原本規劃改用 `sys.executable` 會繞過測試放在 `PATH` 首位的假 `python3`，讓測試可能真的執行 pip。照舊使用 `PATH` 上的 `python3`，測試可以繼續以假 `python3` 離線重現建立失敗；setup 本身則由測試以絕對路徑的直譯器（`sys.executable`）啟動，不受假 `python3` 影響。

### D10. 測試

**保留下來的行為：斷言不改，新舊實作都要通過。**

- `test.sh` 新增 helper，以 `python3 -I -B -c` 載入 `notify_runtime` 後呼叫對應函式，取代 `bash -c 'source registry.sh; …'`。函式名稱一一對應原 Bash 函式（`register_hook`、`unregister_hook_codex`、`show_hook_status`、`clear_antigravity_notify_state` 等），因此每個呼叫只改一行。
- install、update、uninstall 照舊以 stdin 驅動，指令換成 `python3 setup.py …`，假 `curl` 仍放在 `PATH` 前面。SEC-ARGV-03（安裝精靈的 curl argv 不含憑證）照搬到新入口。
- 證據是同一組斷言先在 Bash 實作上通過，換成 Python 後仍通過。找不到 Python 模組或函式造成的失敗是接線問題，不算行為 Red，不作為證據。
- 以 grep 檢查 install、update、uninstall 腳本字樣的案例（LIFE-INSTALL-01、LIFE-UPDATE-01、LIFE-UNINSTALL-01 的檔案檢查）隨 Bash 腳本刪除，不改寫成 grep Python 檔。其中「提醒到 Codex `/hooks` 信任」沒有其他覆蓋，改為一個黑箱案例：偵測到 Codex 的 install 輸出含該提醒。
- 其他直接呼叫舊 Bash 的測試在刪除前改到新入口：`test_settings.py` 的 `update.sh`、`registry.sh` 的 `unregister_hook_codex`、`install.sh`、`uninstall.sh` 與 `config.sh` 的 `update_config_key`；`test_codex_wait.py` 的 `update.sh status`；`tests/handoff/mixed.sh` 與 `pi.sh` 的 `deploy_notify_files`。
- `test_settings.py` 以假 `python3` 阻擋 venv 的兩個案例照舊：setup 以 `sys.executable` 的絕對路徑啟動，假 `python3` 只影響 D9 的 venv 建立，所以仍能證明進入建立失敗分支、舊通知仍可用、沒有執行真的 pip。

**新增或改變的行為：測試先在舊 Bash 實作上因目標行為失敗。**

| 行為 | 在舊實作上的 Red |
|---|---|
| Claude、Copilot 語法錯誤時保留原檔 | 舊實作把檔案改寫成 `{}`（Copilot 為預設物件），逐位元組比對失敗 |
| Copilot `hooks.json` 是陣列時回報跳過 | 舊實作 jq 寫入失敗後檔案剛好保留，但沒有「已跳過」的回報，斷言摘要失敗 |
| 非物件、`NaN`、`1e400`、巢狀型別錯誤時回報跳過並繼續其他宿主 | 舊實作改寫、jq 報錯中止或寫出非預期內容，斷言失敗 |
| 寫入前備份、同一次執行保留第一份、備份失敗時跳過、保留最近 10 次 | 舊實作沒有備份目錄 |
| 已完成與已跳過分開回報 | 舊實作沒有跳過清單 |
| uninstall 遇到無效 Claude 檔時仍清除 Codex 並提示重跑 | 舊實作在 `set -e` 下停在 Claude，Codex 項目仍在、沒有重跑提示 |
| uninstall 有剩餘項目時保留部署檔 | 必要斷言；舊實作中途結束，不以此作為 Red |
| 沒有 jq 也能 install、update/status、uninstall | 舊實作印出 `jq is required` |
| 拒絕寫入含換行或 NUL 的值 | 舊實作以 `%q` 寫入 |

版本檢查沒有舊實作可對照：先接好只會執行 `cli.main` 的最小入口，以 `runpy.run_path` 把 `sys.version_info` 換成 `(3, 8, 0)` 執行，確認因為缺少檢查而照常往下執行（Red），再加入檢查（Green）。

`$'…'`、`foo#bar`、`KEY=`、引用環境變數的值的讀取是保留下來的行為：舊實作 `source` 後的結果就是預期值，先以舊 `update.sh` 存檔取得基準，再確認 Python 版結果相同。

**沒有 jq 的驗收在 Python 測試中進行。** `test.sh` 本身以 jq 產生 fixture 與讀回結果，jq 是它的開發依賴，不在無 jq 環境執行。`test_no_jq.py` 由測試當下的 `PATH` 建立兩個暫存 bin 目錄：把每個可執行檔以 symlink 收進來（同名取第一個），一個包含 `jq`、一個不包含，再把同一個假 `curl` 與同一個假 `python3`（讓 Codex runtime 建立離線失敗）放在最前面。兩組使用內容相同的暫存 HOME、repo 與宿主偵測資料，`PATH` 的差別只有 jq。以絕對路徑的直譯器依序執行 `setup.py install`、`update fix-hooks`、`update status`、`uninstall`，比較兩組的 status 輸出與每一步之後各宿主檔案的 JSON 內容；兩組也都要符合預期內容，避免兩組一樣失敗時仍通過。舊實作的 Red 用同樣的 fixture 執行 `install.sh`，預期在產品的 jq 檢查失敗（`jq is required`）。update 選單第 7 項執行 `test.sh`，因此仍需要 jq，文件註明。

**測試邊界**：所有測試使用暫存 HOME 與暫存 repo，不碰開發者的設定，不連網，不安裝 `websocket-client`。

### D11. 搬遷順序：新舊並存，最後一個 task 才刪除 Bash

各 task 依宿主或功能把呼叫端從 Bash 換到 Python，Bash 檔案保留到最後。期間 `install.sh` 仍使用舊 `registry.sh`，兩套實作同時存在但互不呼叫。刪除前，D10 列出的所有測試呼叫端都已改到新入口。最後一個 task 刪除 `install.sh`、`update.sh`、`uninstall.sh`、`registry.sh`、`settings.sh`、`runtime.sh` 與 `config.sh` 的寫入函式，並更新文件與 `/notify-setup`。文件只說明「舊的 Bash 安裝腳本已移除，改用 `setup.py`」，不寫出舊腳本的完整路徑，所以殘留引用的搜尋可以要求零結果。

## Risks / Trade-offs

- [json.dumps 與 jq 的輸出有細微差異，例如 `\u007f` 的跳脫] → 只對明列 fixture 要求逐位元組相同，第三方內容以 JSON 意義判斷（D4）。
- [讀取 config 會執行檔案內容] → 與 hook 及原安裝流程相同；輸出導向 `/dev/null`，只取固定 key（D6）。
- [移除舊 Bash 腳本後，習慣舊指令的人會失效] → 文件與 `/notify-setup` 同一個 task 更新；`scripts/notify/README.md` 說明舊腳本已移除並給出新指令（D11）。
- [D5 是行為變更] → 使用者已在 Work Item D-005 核准。備份目錄會累積在 `~/.config/ai-notify/backups/`，只保留最近 10 次。
- [`sys.version_info` 換掉後執行入口，與真的用舊版執行仍有差距（例如舊版無法 parse 入口檔）] → 入口檔只用 Python 3.0 就有的語法；在 tasks 記錄可重放的人工驗收步驟（有 3.8 以下的直譯器時執行）。

## Migration Plan

1. 開發者改用 `python3 scripts/notify/telegram/setup.py …`。已安裝的機器不需要任何動作：部署的檔案與宿主 hook 指令都不變。
2. 回退：revert 這個 change。部署格式沒有變，舊 Bash 安裝流程可以直接重新使用。

## Open Questions

（無）

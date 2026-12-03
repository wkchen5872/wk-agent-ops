# Provider 擴充指南 — `scripts/notify/`

本目錄存放通知系統的共用基礎設施與各通知管道（Provider）實作：
- **Telegram** 為目前內建的通知管道（`scripts/notify/telegram/`）。
- **Claude Code、Codex、Antigravity CLI、Pi、Copilot CLI** 為宿主端，由 `notify_runtime/hosts.py` 統一註冊。

舊的 Bash 安裝腳本已移除。從 repo 根目錄執行 `python3 scripts/notify/telegram/setup.py install`，
另有 `setup.py update` 與 `setup.py uninstall`。安裝流程需要 Python 3.9 以上與 curl。
離線測試 `test.sh` 和更新選單第 7 項仍需 jq。

> [!TIP]
> **使用者設定與系統架構請見 `docs/notify/`**：
> - 安裝、開關設定、範本與排錯：[docs/notify/telegram.md](../../docs/notify/telegram.md)
> - 系統架構、資料流與 30 秒延遲授權原理：[docs/notify/architecture.md](../../docs/notify/architecture.md)

---

## 如何新增一個通知 Provider

以下以新增 `line`（或 `slack`）為例說明標準實作步驟：

### 1. 建立目錄結構

參考 `scripts/notify/telegram/` 建立以下檔案：

```text
scripts/notify/<provider-name>/
├── hook.sh       # AI CLI 觸發的通知腳本
└── setup.py      # install、update、uninstall
```

### 2. 實作 `hook.sh`

Hook 會接收事件類型 `$1`，並從 `stdin` 讀取 AI CLI 傳入的 JSON payload：

```bash
#!/usr/bin/env bash
# $1 = 正規化或原生的 provider 事件類型
# stdin = AI CLI 傳入的 JSON payload

# 1. 載入共用設定
source ~/.config/ai-notify/config 2>/dev/null || true

# 2. 檢查總開關（例如 LINE_ENABLED）
[[ "${LINE_ENABLED}" != "true" ]] && exit 0

# 3. 從 $1（或 stdin jq fallback）讀取事件類型
# 4. 套用分類開關（NOTIFY_COMPLETION 缺省時沿用 NOTIFY_LEVEL）
# 5. 靜默呼叫外部 API（curl --silent --max-time 4 ... || true）
```

**退出與回傳規則**：
- **永遠以 `exit 0` 結束**（靜默失敗，絕不阻擋 AI CLI 運作）。
- 依宿主規範回傳中立的 JSON stdout（例如 `{}`），**絕不**從通知 hook 回傳核准或繼續執行的決策。
- 非除錯模式下不輸出多餘的 stdout／stderr。

### 3. 設定鍵命名規範

所有存放於 `~/.config/ai-notify/config`（`chmod 600`）的鍵須遵循以下慣例：

| 設定鍵 | 說明 |
|---|---|
| `{PROVIDER}_ENABLED` | `true` / `false` 總開關（例如 `TELEGRAM_ENABLED=true`） |
| `{PROVIDER}_<CREDENTIAL>` | Provider 專屬憑證（例如 `TELEGRAM_BOT_TOKEN`） |
| `NOTIFY_LEVEL` | 共用預設：`all`（預設）或 `attention_required`（僅影響 `NOTIFY_COMPLETION` 的預設值） |

共用分類開關（`NOTIFY_COMPLETION`、`NOTIFY_AUTHORIZATION`、`NOTIFY_USER_INPUT`、`NOTIFY_FAILURE`）、Handoff 進度開關（`NOTIFY_HANDOFF_IMPLEMENT`、`NOTIFY_HANDOFF_REVIEW`、`NOTIFY_HANDOFF_FINISH`）、延遲秒數與範本格式定義，請參閱 [docs/notify/architecture.md](../../docs/notify/architecture.md)。

### 4. 引入共用函式庫

```bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LIB_DIR="${SCRIPT_DIR}/../lib"

source "${LIB_DIR}/config.sh"   # read_config, notify_category_value
```

### 5. 部署路徑與註冊

`setup.py install` 將 `hook.sh` 複製到本機部署路徑，並由 `notify_runtime.hosts` 註冊事件：

```bash
~/.config/ai-notify/hooks/<provider-name>.sh
```

- `register_hook` 會自動處理 Claude Code、偵測到的 Codex 與 Antigravity（含狀態列授權觀察，不覆寫既有自訂 `statusLine.command`）、清理舊版 Gemini 通知項目，並在偵測到 Pi 時安裝 `scripts/notify/pi/ai-notify.ts`。Copilot CLI（`.github/hooks/hooks.json`）則由 `register_hook_copilot` 依使用者同意選裝。
- 宿主的事件對應應統一維護在既有部署的 hook 與 `notify_runtime/hosts.py` 中，不要為了支援特定 CLI 而另開第二個通知目錄。

---

## 測試你的 Hook

```bash
# 測試 Stop 事件
echo '{"hook_event_name":"Stop"}' \
  | CLAUDE_PROJECT_DIR=$(pwd) bash ~/.config/ai-notify/hooks/<provider-name>.sh stop

# 測試 Notification 事件
echo '{"hook_event_name":"Notification","message":"Please approve this action"}' \
  | CLAUDE_PROJECT_DIR=$(pwd) bash ~/.config/ai-notify/hooks/<provider-name>.sh notification
```

交付前請執行完整測試套件：

```bash
bash scripts/notify/telegram/test.sh
python3 -I -B -m unittest discover -s scripts/notify/tests -v
```

> 備註：`test.sh` 中的 `PI-EXT-*` 測試會以 Node 直接載入 `scripts/notify/pi/ai-notify.ts`，須使用支援 TypeScript type stripping 的 Node（22.18+ 或 23.6+）；版本不足時會標示 `Skipped: ... NOT RUN`。

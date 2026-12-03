---
type: Playbook
title: Telegram 通知設定與操作手冊
description: 在 Claude Code、Codex、Antigravity CLI、Pi 與 Copilot CLI 安裝、設定與排查 Telegram 通知。
tags: [telegram, notifications, hooks, codex, antigravity, pi]
generated: { by: Codex/gpt-6.2-sol, at: "2026-12-03T16:20:56+08:00" }
---

# Telegram 通知設定與操作手冊

當 Claude Code、Codex、Antigravity CLI、Pi 或 Copilot CLI 完成任務、等待授權或輸入、或異常停止時，透過本機 Hook 或全域 Extension 發送 Telegram 通知。

- 系統架構、資料流與 30 秒延遲授權原理見 [通知系統架構與整合原理](architecture.md)（[SVG 架構圖](diagrams/notify-architecture.svg)）。

---

## 1. 快速安裝

在此 repo 根目錄操作。安裝、更新、移除與每次觸發的通知 hook 都需要 Python 3.9 以上與 curl，不需要 jq。宿主以 `PATH` 中的 `python3` 執行 hook。選單第 7 項和直接執行 `test.sh` 的離線測試仍需要 jq。

### 方式 A：在 Claude Code 內執行（推薦）

```text
/notify-setup
```

選單中選擇 **setup**，依照終端機互動精靈指引完成設定。

### 方式 B：手動執行安裝精靈

```bash
python3 scripts/notify/telegram/setup.py install
```

安裝精靈會依序引導：
1. 透過 `@BotFather` 建立 Telegram Bot 並驗證 Bot Token。
2. 自動偵測你的 Chat ID。
3. 在繁體中文分組選單選擇通知類型，確認摘要後寫入 `~/.config/ai-notify/config`（`chmod 600`）。
4. 部署共用腳本與 Hook，並為偵測到的 Claude Code、Codex、Antigravity、Pi（已開啟的 Pi 須執行 `/reload`）註冊通知；Copilot CLI（`.github/hooks/hooks.json`）由你決定是否選裝。
5. 發送測試通知確認端到端連線正常。

流程結束時，摘要分別列出已完成與已跳過的工具設定。無效 JSON 或結構不符的設定檔會保留原樣。既有設定有變更時，先備份至 `~/.config/ai-notify/backups/`，保留最近 10 次備份。備份或寫入失敗時，該檔案也會列為跳過。

<details>
<summary>展開查看安裝後產生的檔案與 Hook 位置</summary>

| 項目 | 路徑 |
|---|---|
| 設定與憑證 | `~/.config/ai-notify/config`（`chmod 600`，Token 與 Chat ID 透過 `curl --config -` stdin 傳遞，不出現在 `ps` 清單） |
| 部署的 Hook | `~/.config/ai-notify/hooks/telegram-notify.py` 與同目錄的 `notify_runtime/`；宿主指令為 `python3 "<hooks>/telegram-notify.py" <event> "<tool>"` |
| 事件表 | `~/.config/ai-notify/hooks/events.tsv` |
| 內建／自訂範本 | `~/.config/ai-notify/hooks/templates/`（更新時覆寫）、`~/.config/ai-notify/templates/<name>.md`（使用者覆寫，永不動） |
| Codex 檢查器與隔離環境 | `~/.config/ai-notify/hooks/codex-wait.py`、`~/.config/ai-notify/runtime/codex-wait/` |
| Claude Code Hooks | `~/.claude/settings.json` → `hooks.Stop`、`hooks.Notification` |
| Codex Hooks | `~/.codex/hooks.json` → `Stop`、`PermissionRequest`、問題 `PreToolUse` / `PostToolUse` |
| Antigravity Hooks | `~/.gemini/config/hooks.json` → `telegram-notify.Stop`；`~/.gemini/antigravity-cli/settings.json` → `statusLine` |
| Pi Extension | `${PI_CODING_AGENT_DIR:-~/.pi/agent}/extensions/ai-notify.ts`（見 [Pi Hooks](/docs/hooks/pi-hooks.md)） |
| Copilot CLI Hooks（選裝） | `.github/hooks/hooks.json` → `sessionEnd`、`userPromptSubmitted` |

</details>

---

## 2. Codex 的三態啟用檢查（必讀）

Codex 的指令 Hook 須同時滿足三個獨立狀態才會執行：

1. **Configured**：`~/.codex/hooks.json` 已寫入四個定義。
2. **Trusted**：在 Codex `/hooks` 面板中每個定義顯示 `Trust: Trusted`。
3. **Enabled**：每個 `Hook 1` 核取方塊為 `[x]`（未勾選 `[ ]` 時即使已信任也不會執行）。

安裝或執行 `setup.py update fix-hooks` 後，請**開啟新的 Codex Session**，輸入 `/hooks` 確認以下四個預設名稱皆已信任並勾選：

| 事件 | `/hooks` 顯示名稱（`statusMessage`） |
|---|---|
| `Stop` | `Telegram 完成通知` |
| `PermissionRequest` | `Telegram 操作確認與等待檢查` |
| question `PreToolUse` | `Telegram 同步問題等待檢查` |
| async-question `PostToolUse` | `Telegram 非同步問題通知` |

> `python3 scripts/notify/telegram/setup.py update status` 只能檢查設定是否寫入，無法從外部讀取 Codex 的信任與勾選狀態。

---

## 3. 通知類型與開關設定

執行以下命令開啟互動式分組選單（`h` 看說明、`s` 顯示摘要儲存、`q` 放棄）：

```bash
python3 scripts/notify/telegram/setup.py update types
```

### 四大核心分類開關

| 設定鍵 | 選單名稱 | 說明／預設 |
|---|---|---|
| `NOTIFY_COMPLETION` | 工作結束 | 任務完成；缺省沿用 `NOTIFY_LEVEL`（`all` 為開啟、`attention_required` 為關閉） |
| `NOTIFY_AUTHORIZATION` | 授權要求 | 等你核准工具或越界存取；套用 **30 秒延遲確認**，預設開啟 |
| `NOTIFY_USER_INPUT` | 等待回應 | 等你回答問題或輸入；立即通知，預設開啟 |
| `NOTIFY_FAILURE` | 異常停止 | 工具異常中斷或錯誤；預設開啟 |

### 三大交接迴圈（Agent Handoff）進度開關

| 設定鍵 | 選單名稱 | 預設 | 說明 |
|---|---|---|---|
| `NOTIFY_HANDOFF_IMPLEMENT` | 實作交件 | 開啟 | 實作者完成實作並寫出交件單 |
| `NOTIFY_HANDOFF_REVIEW` | 審查結果 | 開啟 | 審查者提出退回修正或通過結論 |
| `NOTIFY_HANDOFF_FINISH` | 收尾完成 | 開啟 | 收尾角色完成封存、更新文件與 commit |
| （無開關） | 需要你處理 | **強制發送** | 迴圈停下等你介入（`blocked`、輪數上限等），Telegram 啟用時不可關閉 |

> **授權延遲通知（預設 30 秒）**：為避免自動審核（如 Codex `auto_review`）在 5–10 秒內放行造成的誤報，授權等待須持續超過 `NOTIFY_AUTHORIZATION_DELAY_SECONDS`（預設 `30`，設 `0` 為立即）且尚未解除才會通知；同一段連續等待最多通知一次。授權通知只顯示通用工具標籤，絕不轉傳原始命令、參數或對話紀錄。各工具的偵測與限制詳見 [架構手冊](architecture.md#3-各工具整合細節與實測邊界)。

---

## 4. 通知排版與自訂範本

### 內建通知格式

```text
{STATUS_ICON} **{TITLE}** ({SESSION})

🤖 {TOOL_NAME}{MODEL}
📂 {PROJECT_NAME}
⏰ {TIMESTAMP}

{MESSAGE} #{HOOK_EVENT_NAME}
```

- **狀態圖示**：`🟢` Task Complete｜`🟡` Action Required / Waiting for Your Response / Approval Status Unknown｜`🔴` Task Stopped / Waiting for Your Approval｜`🤖` Generic Event。
- **Model 顯示**：自動提取執行當下的模型（如 `🤖 Claude Code (Opus 5.5)`、`🤖 Codex (gpt-6.1-terra)`、`🤖 Pi (gpt-6.1-sol)`）；取不到時不顯示空括號。

### 自訂範本

將與內建檔同名的 Markdown 放入 `~/.config/ai-notify/templates/<name>.md` 即可覆寫（內建名稱：`completion`、`stopped`、`question`、`action-required`、`generic`、`authorization`、`authorization-unconfirmed`、`handoff-implement`、`handoff-review`、`handoff-finish`、`handoff-attention`）。

可用佔位符：`{title_suffix} {tool} {model_suffix} {model_family_suffix} {project} {time} {tag} {message} {reason} {request_tool} {delay}`（交件單另支援 `{agent} {change} {round} {verdict} {commit} {next} {detail}`）。例如不想顯示小版本號時，可將工具行改為 `🤖 {tool}{model_family_suffix}`。

---

## 5. 更新、測試與移除

### 更新設定與腳本

```bash
python3 scripts/notify/telegram/setup.py update              # 互動式更新選單
python3 scripts/notify/telegram/setup.py update status       # 檢查各工具註冊、延遲秒數、範本與 daemon 狀態
python3 scripts/notify/telegram/setup.py update types        # 調整通知分類開關
python3 scripts/notify/telegram/setup.py update token        # 更換 Bot Token
python3 scripts/notify/telegram/setup.py update chat_id      # 更換 Chat ID
python3 scripts/notify/telegram/setup.py update notify_level # 切換 all / attention_required
python3 scripts/notify/telegram/setup.py update fix-hooks    # 重新部署並修復各工具 hooks
python3 scripts/notify/telegram/setup.py update copilot-hooks # 補充註冊專案層級 Copilot hooks
```

一般修復只重建現有的 Copilot 通知項目。Copilot hooks 寫入執行當下所在的 Git repo；要在其他專案啟用 Copilot 通知，先進入該專案目錄，再以 wk-agent-ops 中安裝器的完整路徑執行：`python3 <wk-agent-ops>/scripts/notify/telegram/setup.py update copilot-hooks`。

### 執行測試

```bash
# 自動化測試（dry-run，不需連線 Telegram）：Python 套件，再跑 test.sh 中尚未搬到 Python 的群組
bash tests/test_notify.sh

# 手動 dry-run（僅印出訊息不發送 HTTP）
TELEGRAM_DRY_RUN=true python3 scripts/notify/telegram/hook.py stop "Claude Code" </dev/null
```

### 從 Bash hook 升級

舊版的 hook 是 `telegram-notify.sh` 加上 `~/.config/ai-notify/lib/` 的 Bash 函式庫。在 repo 根目錄擇一執行：

```bash
python3 scripts/notify/telegram/setup.py install            # 保留 Codex hook 的自訂名稱
python3 scripts/notify/telegram/setup.py update fix-hooks   # Codex hook 名稱重設為預設值
```

部署先以 `telegram-notify.py --self-check` 確認新 hook 可執行，通過後才改寫宿主指令；不通過時回報錯誤，舊 hook、`lib/` 與宿主設定都不變。install 把既有的 `bash "…telegram-notify.sh" …` 項目原地改成 `python3` 形式，其他欄位不變。改寫後 Codex 視為新指令，請開新 Session 在 `/hooks` 重新信任並勾選。沒有執行升級的機器照常使用舊的 Bash hook。

註冊完成後（install、`update types`、`update fix-hooks`、`update copilot-hooks` 都一樣），若全域宿主設定、Pi extension 與目前 repo 的 Copilot hooks 都不再執行 `telegram-notify.sh`，就移除舊的 `telegram-notify.sh` 與 `lib/`。仍有設定使用舊指令，或有設定檔無法讀取時，兩者都保留，並逐一列出檔案與處理方式：全域宿主與 Pi 執行 `install` 或 `update fix-hooks`，目前 repo 的 Copilot 執行 `update copilot-hooks`，無法讀取的檔案修正後重跑。

移除之後，**其他 repo** 若仍有舊形式的 Copilot hooks，通知會失效。進入該 repo 的目錄，以 wk-agent-ops 中安裝器的完整路徑執行 `python3 <wk-agent-ops>/scripts/notify/telegram/setup.py update copilot-hooks`，既有的舊項目會原地改寫成 `python3` 形式。安裝輸出會提醒這一點，並印出可直接執行的完整指令。handoff 只執行 `telegram-notify.py`；若 handoff runtime 停在直接呼叫 `.py` 之前的版本，請重新執行 `bash scripts/handoff/install.sh`。

### 移除與回退

```bash
python3 scripts/notify/telegram/setup.py uninstall
# 或在 Claude Code 內執行：/notify-setup → uninstall
```

`setup.py uninstall` 會移除本工具註冊的各 CLI hooks、Pi extension、Codex 檢查器與專用 venv、`TELEGRAM_*` 設定與內建範本；**保留** `~/.config/ai-notify/templates/` 下的使用者自訂範本與無關設定，Copilot 專案設定於確認後移除。確認卸載後，移除程式先以原子寫入清除舊 Telegram 設定並停用通知。寫入失敗時會停止卸載。後續若仍有通知項目、無法確認設定內容，或清理失敗，程式會列出待處理項目，並繼續其他可執行的清理。停用設定保留到完整卸載並確認 hook 已移除。處理問題後重跑同一指令即可完成。若須回退到 Bash hook 版本：先以目前版本執行 `setup.py uninstall` 移除 `python3` 形式的項目，再切換到舊版 commit 重新 `install`（uninstall 會刪除 `TELEGRAM_*` 設定，install 時重新輸入）。其他 repo 的 Copilot `hooks.json` 以 Git 或 `~/.config/ai-notify/backups/` 的備份手動還原。若須回退至支援 `attention_required` 之前的舊版，請先將 `~/.config/ai-notify/config` 中的 `NOTIFY_LEVEL` 改回 `notify_only`。

---

## 6. 常見問題排錯（Troubleshooting）

- **完全沒收到通知**：
  1. 執行 `python3 scripts/notify/telegram/setup.py update status` 確認工具註冊狀態。
  2. 檢查 `~/.config/ai-notify/config` 中 `TELEGRAM_ENABLED=true`，並用 `setup.py update types` 確認分類開關。
  3. 開啟發送紀錄：在 `config` 加入 `NOTIFY_DELIVERY_LOG=true`（記錄於 `~/.config/ai-notify/state/deliveries.log`，僅含時間、事件、狀態與 `message_id`，最多保留 500 行，不含內文與憑證）。若無新行代表開關或註冊未觸發；若 `ok=false` 代表 Telegram API 拒絕或網路失敗（可用 `curl https://api.telegram.org/bot<TOKEN>/getMe` 驗證 Token）。
- **Claude Code 沒觸發**：檢查 `~/.claude/settings.json` 是否包含 `Stop` 與 `Notification` hook；缺少時重跑 `python3 scripts/notify/telegram/setup.py install`。
- **升級後所有工具都沒通知**：宿主以 `PATH` 中的 `python3` 執行 hook。從圖形介面啟動的應用程式可能使用較精簡的 `PATH`；請讓 `python3`（3.9 以上）出現在該 `PATH` 中，再執行 `setup.py update fix-hooks`。
- **Codex 已顯示 `registered` 但沒通知**：開啟新 Codex Session，進 `/hooks` 確認四個通知項目皆為 `Trust: Trusted` 且 `[x] Hook 1` 已勾選。
- **Antigravity 完成有通知，但授權等待沒通知**：執行 `setup.py update fix-hooks` 後看 `status`。若顯示 `Antigravity approval: unavailable (statusLine conflict)`，代表 `~/.gemini/antigravity-cli/settings.json` 已有其他自訂 `statusLine.command`，安裝程式不會覆寫既有設定，請自行決定保留哪一個。

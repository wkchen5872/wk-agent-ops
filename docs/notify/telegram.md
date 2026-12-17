---
type: Playbook
title: Telegram 通知設定與操作手冊
description: 在 Claude Code、Codex、Antigravity CLI、Pi 與 Copilot CLI 安裝、設定與排查 Telegram 通知。
tags: [telegram, notifications, hooks, codex, antigravity, pi]
generated: { by: Codex/GPT-6, at: "2026-12-03T22:52:26+08:00" }
---

# Telegram 通知設定與操作手冊

`ai-notify` 可將工作結束、等待授權、等待回應、異常停止與 Agent Handoff 交件等事件送到 Telegram。支援的事件依宿主而異。

- 系統架構、資料流與 30 秒延遲授權原理見 [通知系統架構與整合原理](architecture.md)（[SVG 架構圖](diagrams/notify-architecture.svg)）。

---

## 1. 快速安裝

在此 repo 根目錄操作。準備 Python 3.9 以上、Bash（讀取本機設定）與 curl（呼叫 Telegram API）。宿主以 `PATH` 中的 `python3` 執行 hook。完整離線測試的需求見 [執行測試](#執行測試)。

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
2. 先在 Telegram 傳一則訊息給 Bot，再按 Enter 自動偵測 Chat ID；偵測不到時可手動輸入。
3. 在繁體中文分組選單選擇通知類型，確認摘要後寫入 `~/.config/ai-notify/config`（`chmod 600`）。
4. 部署共用腳本與 Hook，並為偵測到的 Claude Code、Codex、Antigravity、Pi（已開啟的 Pi 須執行 `/reload`）註冊通知；Copilot CLI（`.github/hooks/hooks.json`）由你決定是否選裝。
5. 安裝器嘗試發送測試通知。確認 Telegram 收到「Telegram Notify Installed!」後，再從欲使用的 AI CLI 觸發一次已啟用的事件，確認宿主 hook 也能送出通知。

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
| Claude Code Hooks | `~/.claude/settings.json` → `hooks.Stop`、`hooks.StopFailure`、`hooks.Notification` |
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

> `python3 scripts/notify/telegram/setup.py update status` 分別列出 `Codex`（Stop、PermissionRequest）、`Codex structured questions` 與 `Codex async questions` 的註冊狀態。信任與勾選狀態須到 Codex 的 `/hooks` 面板確認。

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
| `NOTIFY_USER_INPUT` | 等待回應 | 偵測到等待回應即通知；Codex 同步問題由按需檢查器偵測，預設開啟 |
| `NOTIFY_FAILURE` | 異常停止 | 工具異常中斷或錯誤，包含 Claude Code 因 API 錯誤停下；預設開啟 |

### 交接迴圈（Agent Handoff）進度開關

依交件單的結果分三種，不分階段；通知寫出寫交件單的階段與接手的階段。

| 設定鍵 | 選單名稱 | 預設 | 說明 |
|---|---|---|---|
| `NOTIFY_HANDOFF_NEXT` | 交件單交給下一階段 | 開啟 | `done` 交件單已交給該階段的 `next` |
| `NOTIFY_HANDOFF_FAILURE` | 交件單退回 | 開啟 | `failure` 交件單已退回該階段的 `failure` |
| `NOTIFY_HANDOFF_END` | 交件單迴圈完成 | 開啟 | `done` 交件單的階段 `next` 為 `end`（設計迴圈走到 `end` 改發「需要你處理」） |
| （無開關） | 需要你處理 | 略過分類開關 | 迴圈停下等你介入（`blocked`、輪數上限等），須啟用 Telegram 並設定憑證 |

舊的 `NOTIFY_HANDOFF_IMPLEMENT`、`_REVIEW`、`_FINISH` 已不再有作用；安裝、更新或修復通知 hook 時，設定檔仍有它們會印出警告並指出新名稱（不會自動修改）。

> **授權延遲通知（預設 30 秒）**：持續等待達 `NOTIFY_AUTHORIZATION_DELAY_SECONDS` 才通知。設為 `0` 可取消延遲，仍依宿主可取得的等待訊號判斷。Claude Code 或 Codex 缺少確認等待狀態的證據時，可能發送「Approval Status Unknown」。授權通知只帶通用工具標籤等中繼資料。各工具的判斷與去重方式見 [授權等待檢查](architecture.md#4-授權等待檢查預設-30-秒)。

---

## 4. 通知排版與自訂範本

### 內建通知格式

```text
🟢 **Task Complete**{title_suffix}

🤖 {tool}{model_suffix}
📂 {project}
⏰ {time}

Process finished successfully {tag}
```

- **狀態圖示**：`🟢` Task Complete｜`🟡` Action Required / Waiting for Your Response / Approval Status Unknown｜`🔴` Task Stopped / Waiting for Your Approval｜`🤖` Generic Event。
- **Model 顯示**：使用事件 payload 的模型資訊。Claude Code 缺少該欄位時會查 Session 紀錄。無可用模型時省略括號。上方為內建的 [完成範本](../../scripts/notify/telegram/templates/completion.md)。

### 自訂範本

將與內建檔同名的 Markdown 放入 `~/.config/ai-notify/templates/<name>.md` 即可覆寫（內建名稱：`completion`、`stopped`、`question`、`action-required`、`generic`、`authorization`、`authorization-unconfirmed`、`handoff-next`、`handoff-failure`、`handoff-end`、`handoff-attention`）。舊名稱 `handoff-implement.md`、`handoff-review.md`、`handoff-finish.md` 的自訂範本不再使用，請改名為 `handoff-next.md`、`handoff-failure.md`、`handoff-end.md`；安裝通知 hook 時會警告。

可用佔位符：`{title_suffix} {tool} {model_suffix} {model_family_suffix} {project} {time} {tag} {message} {reason} {request_tool} {delay}`（交件單另支援 `{agent} {change} {round} {stage} {target} {commit} {next} {detail}`；`{target}` 在「迴圈完成」與「需要你處理」為空，舊的 `{verdict}` 不再填入）。例如不想顯示小版本號時，可將工具行改為 `🤖 {tool}{model_family_suffix}`。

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

從 repo 根目錄執行以下指令。也可從 `setup.py update` 選單第 7 項執行同一套 `tests/notify/` 測試。其中 `test_jsonfile.py` 需要 jq，Pi Extension 測試需要支援 TypeScript type stripping 的 Node（沒有時標為 skip），詳見 [維護者指南](../../scripts/notify/README.md#測試你的-hook)。

```bash
# 完整離線套件（不連線 Telegram）
python3 -I -B tests/notify/test_all.py

# 使用暫存 HOME，僅印出 Task Complete 範本
(
  notify_test_home="$(mktemp -d)" || exit 1
  trap 'rm -r -- "$notify_test_home"' EXIT
  printf '%s\n' '{"hook_event_name":"Stop"}' |
    HOME="$notify_test_home" TELEGRAM_DRY_RUN=true NOTIFY_COMPLETION=true \
    python3 scripts/notify/telegram/hook.py stop "Claude Code"
)
```

要用已部署的 hook 測試實際收件，可在 Claude Code 執行 `/notify-setup` → **test**。這會觸發完成通知，需開啟「工作結束」與 Telegram 總開關，並使用有效憑證。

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
  3. 在 `config` 加入 `NOTIFY_DELIVERY_LOG=true`，再觸發一次事件。預設紀錄位於 `~/.config/ai-notify/state/deliveries.log`，保留最近 500 行，記錄時間、事件、範本、`ok` 與 `message_id`。沒有新行時，檢查事件是否走到派送及紀錄是否可寫。若有 `ok=false`，檢查 Telegram 憑證與連線，可用 `setup.py update token` 重新驗證 Bot Token。
- **Claude Code 沒觸發**：檢查 `~/.claude/settings.json` 是否包含 `Stop`、`StopFailure` 與 `Notification` hook；缺少時重跑 `python3 scripts/notify/telegram/setup.py install`。
- **Claude Code 停下卻沒有完成通知**：背景 subagent 或 workflow 還在執行時不發送，等它們結束、Claude Code 完成下一輪後才通知。只剩背景指令或 monitor 時照常通知。
- **升級後所有工具都沒通知**：宿主以 `PATH` 中的 `python3` 執行 hook。從圖形介面啟動的應用程式可能使用較精簡的 `PATH`；請讓 `python3`（3.9 以上）出現在該 `PATH` 中，再執行 `setup.py update fix-hooks`。
- **Codex 已顯示 `registered` 但沒通知**：開啟新 Codex Session，進 `/hooks` 確認四個通知項目皆為 `Trust: Trusted` 且 `[x] Hook 1` 已勾選。
- **Antigravity 完成有通知，但授權等待沒通知**：執行 `setup.py update fix-hooks` 後看 `status`。若顯示 `Antigravity approval: unavailable (statusLine conflict)`，代表 `~/.gemini/antigravity-cli/settings.json` 已有其他自訂 `statusLine.command`，安裝程式不會覆寫既有設定，請自行決定保留哪一個。

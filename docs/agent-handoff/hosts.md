---
type: Reference
title: Session Hosts 詳細行為與疑難排解
description: xirp、herdr、herdr-app 行為細節、階段停下後怎麼繼續與常見問題排錯。
tags: [handoff, hosts, herdr, xirp, troubleshooting]
generated: { by: Codex/GPT-6, at: 2026-12-07T13:57:01+08:00 }
sources:
  - id: xirp-session-create
    resource: /scripts/handoff/handoff_runtime/hosts/xirp.py
    title: Handoff 的 Xirp Session 建立程式碼
---

# Session Hosts 詳細行為與疑難排解

本文件詳細說明三種 Session Host（`xirp`、`herdr`、`herdr-app`）的運作細節、階段停下後怎麼繼續，以及常見問題排除。

---

## 1. Session Hosts 行為細節

交接迴圈支援三種宿主：`xirp`、`herdr`（終端機 TUI）與 `herdr-app`（Herdr 桌面 App）。`handoff-start` 依序取 `--host`、workflow 的 `host`、角色的 `host`、執行指令的 Session 所在的宿主，決定各角色的宿主並記錄於 `loop.yaml`；之後的派送與 `handoff-set` 都只讀 `loop.yaml`（`handoff-finish` 單獨開啟 `closer`，依 `roles.yaml` 決定宿主），不看當下執行指令的 Session。同一條迴圈可混用不同宿主（例如實作者用 `xirp`、審查者的角色設 `host: herdr`）。都沒有宿主時（一般終端機，且沒有任何設定）`handoff-start` 停下並提示 `--host`，不會預設任何宿主；`roles.yaml` 的頂層 `host` 已不使用，有的話會被忽略（`handoff-doctor` 提醒刪除）。若決定的宿主指令不存在或服務未啟動，指令會直接停止，不會自動降級至其他宿主。完整順序見 [Session hosts](README.md#session-hosts工作階段宿主)。

### `herdr`（終端機 TUI）

- **Session 選擇**：若在 herdr pane 內執行指令，沿用該 pane 的 `HERDR_SESSION`；否則依序採用 `roles.yaml` 的 `herdr_session` 或 herdr 預設 session。
- **版面配置（Layout）**：迴圈會在專案所屬的 Workspace 下建立群組（不搶奪焦點）：
  - 使用 `--worktree new` 或 workflow 階段設為 `worktree: new` 時，會以 `<change-id>` 建立連結的 Workspace，並為每個角色開啟獨立 Tab（命名為範本的 `name`）。
  - 在主 worktree 啟動（`--worktree here`）時，直接於專案 Workspace 開啟各角色 Tab。
- **啟動與送出**：透過 `herdr agent start` 帶入模型與 effort 啟動後，以 `herdr agent prompt --wait --until working --until blocked --timeout <ms>` 送出首則提示（`HANDOFF_SUBMIT_TIMEOUT_MS` 預設 `15000`）。若代理尚在啟動而漏接 Enter（`agent_prompt_stalled`），會自動補按一次 Enter（絕不重送全文）。
- **未確認送出（Unconfirmed submissions）**：若遇到逾時等無法確認代理是否已收到訊息的狀況，為避免重複執行同一輪工作，hook 會將提示暫存於 `.agent-handoff/<change-id>/<階段>-unconfirmed.txt` 並發通知給你。在該檔案被刪除前，該角色不會再收到新提示；請檢查 pane 內容、手動貼上（若未收到）並刪除該檔案後繼續。
- **對話框暫停與重試**：遇到資料夾信任或權限確認對話框時，迴圈會保留 pane（標記 `session_<階段>.pending_prompt: true`）。手動回答後，若卡在起始階段的首則提示，重跑 `handoff-start <change-id>`。若卡在 Stop hook 派送，在寫出交件單的 worktree 執行 `python3 ~/.config/wk-workflow/handoff/handoff-route --foreground`。`handoff-finish` 開的 `closer` 停在對話框時，直接在該 pane 回答即可。
- **整合要求**：依角色安裝 `claude`、`codex`、`pi` 或 `antigravity-cli` 的 herdr 整合。執行 `herdr integration install antigravity-cli` 可讓 herdr 回報 Antigravity 的原生 conversation ID。缺少所用整合時，`handoff-doctor` 會發出警告。

### `herdr-app`（Herdr 桌面 App）

`herdr-app` 透過桌面 App 底層的 `herdr-core`（`hc`）運作，與終端機版 `herdr` 為獨立 runtime，兩者 Session 不互通，但可在同一迴圈混用。

- **前置條件**：App 視窗必須開啟，且 `herdr-app` 與 `hc` 指令可用（`hc server status` 與 `herdr-app status` 正常）。App 關閉時所有啟動、替換與清理指令皆會拒絕執行。
- **版面配置與啟動**：每個 worktree 的第一個 `herdr-app` 角色會以 `herdr-app do space.new` 建立 Space（起始 worktree 命名為 `<change-id>`，其他 worktree 命名為 `<change-id> <階段>`），後續同 worktree 角色以 `tab.new --space` 加入。登入 Shell 執行 `--argv`，宿主以 `--task` 帶入首則提示，Antigravity 用 `-i` 接收。接著以 `hc get` 確認啟動，最多等候 `HANDOFF_CREATE_WAIT` 秒。未確認的提示會存為 `<role>-unconfirmed.txt`。
- **傳訊與對話框**：傳訊前 `hc get` 須確認終端機存活、前景程式為該角色工具，且狀態為 `idle`、`done` 或 `working`（Claude Code 與 Codex 工作中收到的輸入會排到該輪結束後處理）；`hc send` 須回傳 `started: true` 才算送達。若狀態為 `blocked`（等待授權／提問），會通知你至對應 Space／Tab 處理，之後在該 worktree 執行 `python3 ~/.config/wk-workflow/handoff/handoff-route --foreground` 重試。
- **清理（Cleanup）**：若 Space 內所有 Tab 與終端機皆屬於本迴圈，清理時會關閉整個 Space（`space.close --confirmed true`）；否則僅關閉迴圈建立的 Tab（`tab.close`）並以 `hc rm` 移除終端機。透過 `--session` 重用的終端機絕不會被關閉。
- **替換角色（`handoff-set --replace`）**：只關閉該角色自己的 Tab（`tab.close`），再以 `hc rm` 移除它的終端機；不關閉 Space，也不動其他角色的 Tab。Space 的最後一個 Tab 關閉時，App 會一併關閉該 Space，之後新角色另開新的 Space。下列情況拒絕且不關閉任何東西、`loop.yaml` 不變：Session 不是迴圈開的（`--session <階段>=<session>` 重用）、App 未開啟、herdr-core 無法回報終端機在跑什麼、終端機前景已換成其他 agent 工具、Tab 內還有迴圈沒開的終端機。Tab 已關但終端機未移除時指令停下並說明 Tab 已關閉，再執行同一個指令即可完成。
- **目前限制**：未確認送出的提示字樣仍會顯示 `herdr did not confirm the prompt to pane …`（將於後續版本調整）。

---

### Antigravity 的 Stop hook

Antigravity 角色只在完全閒置時派送交件單。背景工作仍在執行時，交件單會等到交件者下一次完全閒置。首次派送必須來自該角色的 herdr pane 或 Herdr app terminal。若迴圈記有原生 conversation ID，該 ID 也必須相符。

Herdr app 迴圈以 terminal ID 辨識交件者。迴圈進行中，請維持角色原有的 `agy` conversation，以免同一個 terminal 裡的新 conversation 接手舊交件單。若交件者已關閉，可在該 worktree 執行 `python3 ~/.config/wk-workflow/handoff/handoff-route --foreground` 手動派送。

## 2. 階段停下後怎麼繼續

任何階段寫 `blocked` 之後都沒有重送指令（`handoff-finish` 也不重試）。到那個 Session 請它排除原因後繼續，由它寫新的交件單，hook 照常交接；Session 不在時以 `handoff-set <change-id> <階段> <override> --replace` 換人接手，新角色收到該階段的訊息，`{record}` 是那張 blocked 交件單。設計迴圈不能換人，改以 `handoff-cleanup <change-id> --abandon --yes` 放棄後重新啟動。

`coding-auto-flow` 的收尾階段（範例角色 `closer`）執行 [`openspec-commit` 的本地六步流程](../skills/openspec-commit.md)：完成時寫 `done`，停下時寫 `blocked` 並記錄停點步驟。依停點處理：

| 停點步驟 | 收尾 worktree 狀態 | Change 狀態 | 處理方式 |
|---|---|---|---|
| **1–2. 選定 Change 或工作區檢查** | 乾淨或有未提交變更 | 未封存 | 排除原因並確認 worktree 乾淨後，請收尾 Session 繼續並寫新的交件單 |
| **3. 封存搬移前（如 spec 同步失敗）** | 可能有主規格變更 | 未封存 | 依下方步驟檢查 `openspec/specs` 差異並處理乾淨，再請收尾 Session 繼續 |
| **3–4. 已搬移封存，封存尚未提交** | 有未提交的封存變更 | **已封存** | 手動檢查並提交封存，執行 `doc-updater` 並提交文件變更，最後以 `handoff-cleanup <change-id> --abandon` 結束迴圈 |
| **5. 文件更新停下（無殘留變更）** | 乾淨 | **已封存** | 保留封存 commit；在收尾 worktree 執行 `doc-updater --range <A>..<B>` 更新並提交文件，再執行 `handoff-cleanup <change-id> --abandon` |
| **5. 文件更新停下（有部分變更）** | 有未提交的文件變更 | **已封存** | 保留封存 commit；檢視殘留變更並決定補齊提交或還原確認捨棄的檔案，乾淨後執行 `handoff-cleanup <change-id> --abandon` |
| **6. 文件 commit 失敗** | 有未提交的文件變更 | **已封存** | 檢視並手動提交文件，乾淨後執行 `handoff-cleanup <change-id> --abandon` |

`handoff-finish <change-id>` 另開的 `closer` 不屬於迴圈：它停下時沒有交件單，也不會通知你；依它的回報處理即可。範例 `closer` 的 `instructions` 寫明 Change 已封存時不再封存、回報剩下的步驟。

### 步驟 3 搬移前失敗的檢查方式

在收尾 worktree 根目錄執行 `git status`、`git diff -- openspec/specs` 與 `git diff --cached -- openspec/specs`：
- **僅 spec 同步寫入變更**：確認來源並決定捨棄時，可個別還原追蹤檔案或移除新增檔案。
- **包含你自己後續的編輯**：保留所有變更；若與同步改動同一檔案，檢視 diff 後決定保留或提交方式。
- **來源不明**：先保留現況，待確認來源後再決定提交或捨棄。

執行 `handoff-cleanup <change-id> --abandon` 前，務必確認**所有迴圈 worktree 皆為乾淨狀態**（即使剩餘步驟已手動完成，`--abandon` 仍會將迴圈紀錄標記為放棄）。

---

## 3. 常見問題排錯（Troubleshooting）

- **Agent 停下後沒有任何反應**：
  - Session 是在安裝 hook 之前開啟的；或 Codex 尚未在 `/hooks` 信任 `Agent 交接派送`；或 Agent 沒有寫出交件單；或 Claude Code 的背景 subagent、workflow 仍在執行（結束後會自動派送）；或下一棒角色的宿主未在本機安裝。
  - 請檢查 `.agent-handoff/<change-id>/routing.log`、交件單目錄，並執行 `handoff-doctor <change-id>`。
- **`herdr` 角色卡住不動**：
  - 可能停在資料夾信任或權限對話框。請找到該 pane 並回答對話框，再依[卡住的步驟](#herdr終端機-tui)重試。
- **Xirp 看不到審查者，或實作者回合進行中顯示 `idle`**：
  - Xirp 只列出它開啟的頂層 Session（每個階段的角色）。Agent 在內部呼叫的 Subagent（如 Claude Code 的 Agent tool）與背景指令不會單獨顯示，此時實作者顯示 `idle` 屬正常現象，結束後會自動接續。審查者要等實作者寫出交件單並結束回合後才會開啟。
  - Pi 角色在 Xirp 可能會顯示 `finished` 但實際仍在執行，hook 訊息仍可正常送達。請以交件單與 `routing.log` 為準。
- **Xirp 建立角色 Session 時回報 `worktreePath` 是未知參數**
  - 這表示本機 handoff runtime 仍用舊欄位傳送工作目錄。更新後的 runtime 會用 `placement` 傳送目錄類型 `directory` 和路徑。[^xirp-session-create]
  - 依[交接迴圈指南的安裝與升級步驟](README.md)更新本機 runtime。更新後重新執行啟動操作，確認 Xirp 能在預期的工作目錄開啟角色 Session。
- **提示「`has uncommitted changes`」或「`HEAD … differs`」**：
  - 先提交或清理 worktree 內的未提交變更，再重新寫入一筆交件單。
- **已移除的迴圈 worktree 殘留幾乎空的目錄**（僅含 `.codex/config.toml` 或 `.claude/settings.local.json`）：
  - TokenEconomizer 記住了該 checkout 並寫回設定。於 `wk-agent-ops` 目錄先執行 `python3 -I scripts/user/te-prune-stale-checkouts.py --dry-run` 確認，再去掉 `--dry-run` 執行並刪除該目錄。
- **`handoff-finish` 拒絕執行**：
  - 它只檢查四件事：找得到迴圈、不是任務或設計迴圈、`roles.yaml` 有 `closer`、有 worktree 取出 `feature/<change-id>`。錯誤訊息會指出是哪一項。
- **審查者配額耗盡（Quota exceeded）**：
  - 停止（或等待）審查者後，使用 `handoff-set --replace` 更換模型或工具。若起始 worktree 已有另一個 Pi 角色，Pi 審查者須加上 `--worktree new`：
    ```bash
    handoff-set add-export review pi:openai/gpt-6.2-sol:medium:api --worktree new --replace
    ```
- **Pi 角色被拒絕啟動**：
  - 依錯誤訊息比對 `pi --list-models <model>` 與 `pi auth check --provider <provider> --json`；若缺少 trigger 請重跑 `scripts/handoff/install.sh`；若未信任專案請至主 worktree 的 Pi 執行 `/trust`。

[^xirp-session-create]: [Handoff 的 Xirp Session 建立程式碼](../../scripts/handoff/handoff_runtime/hosts/xirp.py)

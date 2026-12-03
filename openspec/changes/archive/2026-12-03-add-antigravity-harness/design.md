# Design

## Context

動機見 proposal.md 的 Why。2026-12-03 在本機實測 `agy` 1.5.22、herdr 0.9.5、herdr-core（Herdr app）；實測時在
`~/.gemini/config/hooks.json` 暫時加一個只記錄 stdin、工作目錄與環境變數的 Stop hook 群組，完成後已依備份還原。

### 實測結果

| 編號 | 觀察 |
|---|---|
| S-01 | `~/.gemini/config/hooks.json` 的格式是具名群組：`{"<群組>": {"Stop": [{"type": "command", "command": "...", "timeout": N}]}}`。agy 在 session 啟動時載入（log：`loaded N named hooks from M hooks.json file(s)`），新增的群組只對之後開的 session 生效。 |
| S-02 | Stop 的 stdin 是 JSON，包含 `cwd`（session 的工作目錄）、`workspacePaths`、`conversationId`、`modelName`、`fullyIdle`、`terminationReason`、`continuationActive`、`hookEventName: "Stop"`、`transcriptPath`。沒有 `session_id`。 |
| S-03 | hook 程序的工作目錄是 `~/.gemini/config`，不是 session 的工作目錄；`PWD` 也是 `~/.gemini/config`。環境變數帶有 `ANTIGRAVITY_CONVERSATION_ID`，在 Herdr app 裡另有 `HC_TERMINAL_ID`。 |
| S-04 | 要求「在背景執行 `sleep 5` 後回報」時，Stop 觸發兩次：第一次 `fullyIdle: false`（背景工作還在跑），背景工作結束、agent 回報後再一次 `fullyIdle: true`。 |
| S-05 | `modelName` 是當下使用的模型。同一個 conversation 中途切換模型後，第二輪的 `modelName` 隨之改變（`gemini-4-neon-medium` → `gemini-4-hydrogen-medium`）。 |
| S-06 | hook 不輸出任何 stdout 時，agy 照常結束回合，`cli.log` 沒有任何警告。 |
| S-07 | 名稱：herdr `agent start --kind` 接受 `agy`；`hc get` 的 foreground 是 `{"name": "agy", "argv": ["agy"]}`；`herdr integration status` 把 Antigravity 列為 `antigravity-cli`。 |
| S-08 | 使用者在 agy 裡以 `/<skill>` 呼叫 skill（`history.jsonl` 有 `/git-commit-writer`、`/openspec-commit` 等）。`~/.gemini/antigravity-cli/skills` 指向 `~/.agents/skills`，也就是專案 installer 安裝的位置。 |

### 現況

- `harness.py` 的 `Harness` 子類別宣告 `name`、`tool`、`skill_prefix`，實作 `argv`、`check_template`、`check_trigger`；
  `HARNESSES` 是註冊表，`_OVERRIDE` 解析 `--impl`／`--review`。`tests/handoff/unit/test_structure.py` 限制 harness 名稱只能出現在
  `harness.py`、`pi.py`。
- 兩個 herdr host 都把 harness 名稱當成程式名稱：`herdr` 用 `agent start --kind <harness>` 開 agent、用 `agent get` 比對；
  `herdr-app` 的 `_runs` 比對 foreground 的 `name`／`argv`。`herdr.integration_lines` 用 harness 名稱比對 `herdr integration status`。
- `commands/route.py` 的 `main` 從 hook 輸入讀 `cwd`（缺少時依序用 `CLAUDE_PROJECT_DIR`、`PWD`）與 `session_id`。
  routing log 的模型：Xirp 用 session 資料，herdr／herdr-app 用範本模型並標記 `(template)`，Pi 用交件單的 `agent` 區塊。
- `checks.py` 對每個使用中的 harness 檢查 `which <name>` 並印出 `<name> --version`。

## Goals / Non-Goals

**Goals:**
- Antigravity 角色在 `herdr`、`herdr-app` 上與 Claude／Codex 角色走同一條路：開啟、傳訊、Stop hook 派送、cleanup。
- 沿用 host 模組的開啟與傳訊流程及 bash shim。產生命令列時傳入該角色的 worktree 路徑，供 harness 設定單次信任。

**Non-Goals:**
- 不在 agy 的 Stop hook 回傳任何決定（例如 `{"decision": "block"}`），handoff 不影響 agent 是否結束回合。
- 不讀 Antigravity 的 transcript 或 `~/.gemini` 下的 session 資料。

## Decisions

### D1：harness 名稱用 `agy`

harness 名稱與執行檔同名，和 `claude`、`codex`、`pi` 的慣例一致（S-07）。兩個 host 用 harness 名稱比對程式的地方因此不必改。
`tool` 為 `Antigravity`，`skill_prefix` 為 `/`（S-08）。

替代方案：`antigravity`。讀起來直觀，但 herdr 的 `--kind` 與 hc 的 foreground 都是 `agy`，需要在兩個 host 加一層名稱對應，
多出的程式碼只為了換一個設定值。

### D2：啟動命令與範本規則

啟動以 `agy --model <model> --effort <effort>` 帶入角色設定。`effort` 原樣傳給 agy，由 agy 驗證。
兩個宿主皆以 `--settings '{"trustedWorkspaces":["<worktree 實際絕對路徑>"]}'` 只在此次 Session 信任該角色的工作目錄。
這個設定不寫入 Antigravity 的全域設定，也不調整工具的權限與沙箱模式。

herdr 先啟動再傳訊。Herdr app 0.1.18（herdr-core 0.1.23）會把 `--task` 當作最後一個位置參數傳給 agy。
agy 1.5.22 拒絕沒有旗標的位置參數，因此只在 Herdr app 的命令列尾端加入 `-i` 來接收初始提示，由宿主提供 `--task` 原文。
兩項 CLI 用法已在隔離 Session 驗證，包含首次啟動未曾信任的工作目錄。

`Agy.check_template` 在基底規則之外，於 `host` 為 `xirp` 時拋出 `HandoffError`（Xirp 無法啟動 agy）。
因為 `RoleTemplate.host` 已經套用「角色 → 頂層 → `xirp`」的預設，沒寫 host 的範本也會被擋下。

override 格式加入 `agy:<model>:<effort>`，與 `claude`、`codex` 同一條規則。未知 harness 的錯誤訊息列出完整的合法值
`claude`、`codex`、`pi`、`agy`。override 換工具時，既有的 `prompts.retool` 依 `skill_prefix` 改寫 skill 呼叫，
所以從 Codex 換成 `agy` 會把 `$<skill>` 改成 `/<skill>`、名稱開頭的 `codex` 改成 `agy`（`agent-crew-launcher` delta）。

### D3：Stop hook 的登記

`install.sh` 先數 `~/.gemini/config/hooks.json` 所有群組中 command 含 `handoff-route` 的 `Stop` handler：
- 一個或更多：不寫檔，檔案逐位元組不變，印出「Antigravity Stop hook 已登記，未變更」。判斷條件與 doctor 的 `check_trigger` 完全相同，
  所以「doctor 認可」與「installer 不再新增」一致，使用者把群組改名（例如 `my-handoff`）後重跑也不會多出 handler。
  已有兩個以上時同樣不動：那是使用者自己的登記，installer 不替使用者刪除。
- 零個：以 `jq` 把下面這一個 handler **附加**到群組 `agent-handoff` 的 `Stop` 陣列，印出「已登記 Antigravity Stop hook（群組 agent-handoff）」：
  `{"type": "command", "command": <HOOK_CMD>, "timeout": 10}`。`<HOOK_CMD>` 與 Claude／Codex 登記的是同一個值（`install.sh` 的
  `HOOK_CMD="bash \"$HOME_DIR/handoff-route\""`）：`$HOME` 在安裝時已展開，JSON 裡存的是絕對路徑，例如
  `"bash \"/Users/<user>/.config/wk-workflow/handoff/handoff-route\""`，不是字面的 `$HOME`。
  檔案不存在時從 `{}` 開始；群組或它的 `Stop` 陣列不存在時建立。已有同名群組時只附加，不覆寫：群組裡原本的 `Stop` handler 與
  其他事件（例如 `PreInvocation`）都保留。`agent-handoff` 的值或它的 `Stop` 不是預期的物件／陣列時，在寫檔前停止，印出原因並以非零結束，
  不改動檔案。`jq` 會重寫整份檔案，所以其他群組只保證 JSON 值不變（以 `jq -S .` 比對），不保證原本的排版。

若 `hooks.json` 是 symlink，installer 先解析實際目標，再於目標旁寫入暫存檔並取代目標檔，保留原 symlink。
無法解析至現有一般檔案時，回報錯誤並停止，保留原連結。

完成後提示：之前開的 agy session 不會派送（S-01）。

三種初始狀態的結果（與 spec「Registering the Antigravity hook keeps other hook groups」一致）：

| 初始的 handler 數 | 連跑兩次後 | 第一次的輸出 | 第二次的輸出 |
|---|---|---|---|
| 0（沒有 `agent-handoff` 群組，或同名群組裡只有其他 handler） | 1（附加在 `agent-handoff` 的 `Stop`），同名群組原有的 handler 與事件保留 | 已登記 | 已登記，未變更 |
| 1（任何群組名） | 1，檔案逐位元組不變 | 已登記，未變更 | 已登記，未變更 |
| 2 以上 | 不變，檔案逐位元組不變 | 已登記，未變更 | 已登記，未變更 |

routing spec 的「Installer runs twice → 恰一筆」因此限定在原本沒有任何登記的機器。

已知限制：判斷只看 command 是否含 `handoff-route`，不檢查路徑。若某群組裡是指向舊路徑的 handler，installer 不會修正；
這與 Claude／Codex 現行登記的判斷方式相同，不另外處理。

`Agy.check_trigger` 檢查 `hooks.json` 的任一群組的 `Stop` handler 是否有包含 `handoff-route` 的 command；沒有就 `fail harness`，
提示執行 `scripts/handoff/install.sh`。這與 Claude／Codex 的檢查同樣只看「有沒有登記」，不比對群組名稱，使用者自己改過群組名也能通過。

替代方案：沿用 `scripts/workflow/lib.sh` 的 `_register_settings_hook`。它寫的是 Claude 的 `hooks.<Event>[].hooks[]` 結構，
與 agy 的具名群組結構不同，硬套會寫出 agy 讀不懂的檔案。

### D4：route 讀 Antigravity 的 hook 輸入

- worktree：沿用現有的 `cwd` 欄位（S-02）。S-03 顯示 hook 程序的 `PWD` 是 `~/.gemini/config`，所以 agy 一定要靠 `cwd`；
  現有讀法已經先讀 `cwd`，不需要改。
- session：`session_id` 缺少時讀 `conversationId`。這只影響 routing log 的 `native=` 與通知裡的 session。
- 略過：輸入帶有 `fullyIdle` 且值不是 `true` 時，route 不做任何事就結束，不標記交件單（S-04）。agent 背景工作結束後的下一次 Stop
  會帶 `fullyIdle: true`，那次才派送；之後再有 Stop，交件單已標記為處理過，不會重送。這個略過發生在讀取任何交件單之前，
  所以 routing 的通用規則「有新交件單就派送一次」只適用於可派送的 Stop（沒有 `fullyIdle` 或為 `true`）。
  Claude、Codex、Pi 的輸入沒有這個欄位，行為不變。
- 歸屬：`conversationId` 與 `modelName` 只在「可歸屬的 Stop」使用，沿用現有的判斷：不是 `--foreground` 手動執行，
  而且這張交件單還沒有 `.notified`（也就是第一次派送嘗試）。可歸屬時，routing log 的 `native=` 用 `conversationId`、
  `model=` 用 `modelName` 且不加 `(template)` 標記（S-05），通知也用這個 session。不可歸屬時（重試或手動），即使輸入帶有
  這兩個欄位也不使用：log 照現行寫 `session=unknown trigger=<觸發者>`，模型用範本值並加 `(template)` 標記。
  理由：同一個 worktree 的另一個 session B 停下時可能觸發 A 交件單的重試，若採用 B 的輸入，會把 B 的模型記成 A 的。

- 首次派送只由交件者本人觸發：略過未閒置的 Stop 之後，交件者 A 還在背景工作時，同一個 worktree 的另一個 session B 可能先送出
  `fullyIdle: true` 的 Stop。B 也符合「非手動、沒有 `.notified`」，若照舊派送，B 會提早開啟下一個角色，log 還會把 B 記成 A。
  所以對 `agy` 角色寫的交件單，第一次派送嘗試只接受被辨識為該角色 session 的 Stop：
  - 辨識依據：`loop.yaml` 的 `<role>.session` 是 herdr 的 pane ID 或 Herdr app 的 terminal ID（`agent-handoff-hosts`）；
    停下的一方在 herdr 用 `HERDR_ENV=1` 時的 `HERDR_PANE_ID`（herdr 自己的 agy 整合 hook 也靠這兩個變數辨識 pane），
    在 Herdr app 用 `HC_TERMINAL_ID`（S-03 實測在 agy 的 hook 環境中存在）。
  - native session：同一個 pane 或 terminal 可以先後執行不同的 conversation（例如 A 關掉後在同一個 pane 開 B）。所以 `loop.yaml` 有
    `<role>.native_session` 時，Stop 輸入的 `conversationId` 也必須相同；輸入沒有 `conversationId` 視為無法證實。herdr host 依
    `agent-handoff-hosts`「herdr sessions are identified by pane and native session」在 herdr 回報時記錄 native ID（本機 herdr 的 agy
    integration v4 讀取 `conversationId` 回報）；herdr-app host 不記錄。
  - 不同或無法證實（pane／terminal 不同、不在 herdr pane 或 Herdr app terminal 裡、有記錄 native 但輸入的 `conversationId` 不同或缺少）：
    這次 Stop 對這張交件單不做任何事、不標記，也不寫 log。
  - 沒有記錄 native ID 時（herdr-app，或 herdr integration 尚未回報）：pane／terminal 相同即視為交件者。已知限制：使用者若在同一個
    terminal 裡重開 agy 並開新的 conversation，而原交件者還沒送出閒置的 Stop，新 conversation 的 Stop 會被當成交件者。這需要使用者在
    迴圈中途手動換掉角色的 conversation，handoff 無從分辨；文件寫明不要在迴圈進行中重開角色的 agy，要換請用 `handoff-role`。
  - 不受影響：`--foreground` 手動執行，以及第一次派送失敗（已有 `.notified`）之後的重試，照現行任何 Stop 都能觸發。
  - 適用範圍以 harness 宣告的屬性 `waits_until_idle`（`agy` 為真，其他為假）決定，而不是寫死名稱。Claude、Codex、Pi 的 Stop 只在
    真正閒置時才觸發，沒有這個時間差；而且現有 herdr／herdr-app 測試觸發 route 時多半不帶 pane 或 terminal 變數，套用到所有
    harness 會改變既有行為。
  - 交件者若再也沒有閒置的 Stop（例如 session 被關掉），交件單會停在未處理；使用者以 `handoff-route --foreground` 補派送，與現有的
    手動處理方式相同。

以上都依 hook 輸入的欄位、環境變數與 harness 屬性判斷，不寫 harness 名稱，符合 `test_structure.py` 的限制。

替代方案：在 shim 用 `jq` 預先轉換 agy 的輸入。這會讓 shim 依賴 `jq` 並複製 Python 已有的 JSON 讀取，沒有必要。

### D5：stdout 不輸出

route 照現在的方式在背景執行、不輸出任何東西（S-06）。shim 不變。

替代方案：比照 telegram hook 輸出 `{"decision": "stop"}`。實測不需要；而且同一個 Stop 事件上的其他 hook（例如 telegram）
已經可能回傳決定，handoff 再回傳只會多一個互相影響的來源。

### D6：herdr integration 的名稱

`Harness` 新增屬性 `herdr_integration`，預設等於 `name`；`Agy` 設為 `antigravity-cli`（S-07）。`herdr.integration_lines` 改用這個屬性
比對 `herdr integration status`。其他 harness 的名稱與 integration 名稱相同，行為不變。

## 資料流

```text
agy 回合結束
  → Stop hook（~/.gemini/config/hooks.json 群組 agent-handoff）
  → bash handoff-route（shim：讀 stdin → 背景 → exit 0）
  → commands/route.main：
      fullyIdle 存在且不是 true → 結束（不標記）
      cwd → worktree → 最新未處理的交件單
      交件角色 waits_until_idle、第一次嘗試、非手動，且停下者不是該角色的 pane／terminal，
        或已記錄的 native 與輸入的 conversationId 不同／缺少 → 結束（不標記）
      可歸屬：session_id 或 conversationId → native；modelName → log 的模型
  → route.decide → launch.message／open_role → host（herdr: agent start --kind agy；herdr-app: tab.new --argv agy …）
```

## TDD 策略與測試邊界

- **單元（Python，`tests/handoff/unit/`）**：先寫失敗的測試再實作。
  - `test_harness.py`：`agy` 在 `HARNESSES`；`argv`；`agy:<model>:<effort>` override；`host: xirp`（含預設）被拒、`herdr`／`herdr-app` 通過；
    `skill_prefix` 為 `/`；`herdr_integration` 對 `agy` 為 `antigravity-cli`、其他 harness 等於名稱。
  - `test_route_cmd.py`：同一張交件單依序輸入 `fullyIdle` 為 `false → true → true`，第一次不派送、不寫 `.routed`／`.notified`，
    後兩次合計只派送一次；沒有這個欄位的輸入照常派送；可歸屬的 Stop 以 `conversationId` 為 native、`modelName` 寫入 log 且沒有
    `(template)`；第一次派送失敗後由另一個 `conversationId`／`modelName` 的輸入觸發重試，以及 `--foreground` 手動執行，log 與通知都
    不採用輸入的 session 與模型，模型為範本值加 `(template)`；同一張 agy 交件單依序收到 A（terminal `t1`，`false`）→
    B（terminal `t2`，`true`）→ A（`t1`，`true`），B 不派送、不標記、不寫 log，最後由 A 派送一次並記錄 A 的值；沒有 terminal 與 pane
    變數的 `true` Stop 不派送；herdr 角色記錄 native `c-1` 時，同一個 pane 中 `conversationId: c-2` 的 `true` Stop 不派送、不標記、不寫 log，
    沒有 `conversationId` 的 Stop 也不派送，之後 `--foreground` 可補派送；herdr-app 角色沒有記錄 native 時，同一個 terminal 的 Stop 照常派送；
    Claude 角色的交件單由其他 session 先觸發時照現行派送（回歸對照）。
  - `test_structure.py` 不需改；新程式不得在 `harness.py`、`pi.py` 以外寫出 `agy`。
- **黑箱（bash，`tests/handoff/*.sh`）**：
  - `tests/handoff/fakes/agy`：模擬 `--version`，供 doctor 與 host 的假 CLI 使用。
  - `install.sh`／`hookinstall.sh` 區段：hooks.json 不存在；已有手動排版的其他群組（重跑兩次後以 `jq -S .` 比對其他群組的值不變）；
    已有改名為 `my-handoff` 的有效群組（重跑兩次後檔案逐位元組不變、doctor 為 `ok`）；已有兩個有效群組（重跑兩次後逐位元組不變、兩個都在）。
    已有同名 `agent-handoff` 群組，裡面有執行 `my-check.sh` 的 Stop handler 與一個 `PreInvocation` handler：安裝 → 重跑 → 依 Migration Plan
    rollback，安裝後兩個原 handler 都在且多一個 `handoff-route` handler、重跑不變、rollback 後檔案的 JSON 值與安裝前相同；
    `agent-handoff` 的值不是物件時，installer 以非零結束且檔案逐位元組不變。
    零筆或一筆的情況結束時恰有一個含 `handoff-route` 的 Stop handler；每次執行的輸出符合 D3 的表格。
  - `doctor.sh`：Stop hook 未登記 → `fail harness`；`host: xirp` → `fail`；已登記 → `ok`。
  - `happ.sh`：一個 `harness: agy` 的 herdr-app 迴圈，以假的 `hc` 確認開出的 argv 與傳訊。
- **不在自動測試內**：真實 agy 的 Stop hook 與 Herdr app 上的完整迴圈。依 §3「無法自動化」的規則，在 tasks 寫下可重播的驗收步驟
  與預期結果，實作後於 Herdr app 實跑一次並把結果記在 Work Item 或 PR。

## Risks / Trade-offs

- [agy 未來改名或移除 `cwd`、`fullyIdle`、`conversationId`、`modelName`] → 缺 `cwd` 時 route 會用 `~/.gemini/config` 找不到迴圈而不做事，
  不會誤派；doctor 印出 `agy --version`，驗收步驟記錄實測版本，升級後重跑驗收。
- [agy 只在 session 啟動時載入 hooks] → installer 的提示與文件寫明需要開新的 agy session；doctor 無法從外部確認 session 已載入。
- [`--effort` 與模型 ID 內含的等級（如 `gemini-4-neon-high`）同時存在] → handoff 兩者都原樣傳遞，由 agy 決定；驗收步驟以 Stop 輸入的
  `modelName` 確認實際使用的模型。
- [使用者在 `~/.gemini/config/hooks.json` 另有 Stop hook 回傳 `{"decision": "block"}`] → agent 會繼續工作，之後的 Stop 才派送；
  與 Claude／Codex 的其他 Stop hook 互動方式相同，不另外處理。
- 保留多筆 Stop 登記時，重疊的 Stop 可能重複派送同一張交件單。這是[既有已知缺口](../archive/2026-12-03-port-handoff-runtime-to-python/proposal.md)。
  依使用者於 2026-12-03 的決定，本 change 不處理（`codex-add-antigravity-harness-r01/F-01`）。

## Migration Plan

新增功能，沒有遷移。依序執行 `bash scripts/handoff/install.sh`（runtime 與 Stop hook）與各專案的 `scripts/skills/install.sh`（`roles.example.yaml`），
再開新的 agy session。

rollback：`git revert` 後重跑 `install.sh`。`~/.gemini/config/hooks.json` 依當初安裝的輸出決定：
- 輸出「已登記 Antigravity Stop hook（群組 agent-handoff）」：只刪除 `agent-handoff` 群組 `Stop` 陣列中 command 恰為 D3 的 `<HOOK_CMD>`
  （展開後的絕對路徑）的那一個 handler。刪除後 `Stop` 陣列為空才刪掉 `Stop`；群組沒有任何事件才刪掉群組。安裝前就在同名群組裡的
  handler 與其他事件因此都保留。指令（`--arg c` 用雙引號，讓 shell 展開 `$HOME`，得到與安裝時相同的絕對路徑）：

  ```sh
  (
    f="$HOME/.gemini/config/hooks.json"
    if [ -L "$f" ]; then
      f="$(command -p readlink -f -n -- "$f" && printf '.')" || exit 1
      f="${f%.}"
    fi
    [ -f "$f" ] || exit 1
    tmp="$(mktemp "$f.XXXXXX")" || exit 1
    trap 'rm -f "$tmp"' EXIT
    jq --arg c "bash \"$HOME/.config/wk-workflow/handoff/handoff-route\"" '
      .["agent-handoff"].Stop |= map(select(.command != $c))
      | if .["agent-handoff"].Stop == [] then del(.["agent-handoff"].Stop) else . end
      | if .["agent-handoff"] == {} then del(.["agent-handoff"]) else . end
    ' "$f" > "$tmp" && mv "$tmp" "$f"
  )
  ```

- 輸出「已登記，未變更」：installer 沒有寫入任何東西，`hooks.json` 不需處理。安裝前就有的群組與 handler 都保留。

## Open Questions

- **交件單是否記錄寫入者的 conversation ID（方案 B）**：D4 在沒有 native ID 時只能以 pane／terminal 辨識交件者（herdr-app 一律如此），
  同一個 terminal 在迴圈中途重開 agy 換成新 conversation 時無法分辨。若 `handoff-write` 把寫入者的 `ANTIGRAVITY_CONVERSATION_ID`
  寫進交件單，route 便能直接比對 Stop 的 `conversationId`，herdr 與 herdr-app 皆適用（Pi 的 `agent` 區塊已有寫入 `PI_SESSION_ID` 的前例）。
  前提尚未驗證：目前只在 hook 的環境看到這個變數，未確認 agent 執行的指令也拿得到。決定（2026-12-03，使用者）：本 change 不納入；
  agy 實作完成後，於 task 5.2 實機驗收時在 agy 內執行 `echo "$ANTIGRAVITY_CONVERSATION_ID"` 確認前提，再決定是否另開 change
  （需修改 `handoff-write` 與 `agent-handoff-records`）。

## Context

- 專案安裝程式（`scripts/skills/install.sh`）在主 worktree 的 `.agent-handoff/` 建立 `roles.yaml`、`workflows.yaml`、`afk-orchestrator.md`，只在檔案不存在時建立。範例檔隨 Skill 安裝在 `.claude/skills/agent-handoff/` 與 `.agents/skills/agent-handoff/`，不在使用者編輯的檔案旁邊。
- runtime 在 `handoff-start` 與 `handoff-doctor` 讀設定檔時驗證格式，錯誤以例外拒絕（`workflows.parse`、`model.moved_settings_check`、`model.role_prompt_check`）。
- 安裝程式另有三段自己的文字比對（`workflows.yaml` 的 role／prompt 行數、`roles.yaml` 呼叫 `change-review`、review prompt 缺少必要內容），與 runtime 的驗證重複，而且角色的 `prompt` 現在一律被 runtime 拒絕。
- 使用者的決定（2026-12-10）：設定需要修改時安裝照常完成、最後報錯；已不使用的設定只顯示訊息、不改使用者的檔案；範例覆寫時不比對新舊差異；「設定要修改」用與安裝失敗不同的結束碼；可忽略的設定先提醒一個版本再拒絕。
- 參考的慣例：套件管理工具不覆寫使用者的設定檔，把新版預設放在旁邊（pacman 的 `.pacnew`、RPM 的 `.rpmnew`、dpkg 的 `.dpkg-dist`）；安裝工具的失敗狀態只代表安裝本身失敗，設定是否可用由程式啟動時與診斷指令（`brew doctor` 一類）判斷；移除設定前先提醒一個版本。

## Goals / Non-Goals

**Goals:**

- 使用者編輯的三個檔案旁邊，永遠有這一版的範例可對照。
- 「必須修改」與「已不使用」兩種提醒由同一個地方（runtime）判斷，安裝程式只轉述。

**Non-Goals:**

- 不修改、不加註解到使用者的 `roles.yaml`、`workflows.yaml`、`afk-orchestrator.md`。
- 不比對新舊範例，不顯示範例的差異。
- 不檢查 `afk-orchestrator.md` 的內容（它是給角色讀的文字，runtime 不解析）。
- 不改 `handoff-start` 對 `fail` 類錯誤的拒絕行為。

## Decisions

### D1：範例檔每次覆寫到 `.agent-handoff/`

安裝程式把 `template/common/skills/agent-handoff/` 的三個範例檔複製到主 worktree 的 `.agent-handoff/`，檔名不變（`roles.example.yaml`、`workflows.example.yaml`、`afk-orchestrator.example.md`），每次執行都覆寫。`.agent-handoff/` 已被 Git 忽略，所以不會出現在 `git status`。runtime 只讀固定檔名，範例檔不影響迴圈。

Skill 目錄裡的範例檔照舊保留：runtime 的錯誤訊息與文件都指向它們，而且目標 repo 沒有 Git 或沒有主 worktree 時仍然拿得到。

替代方案：只在訊息中指向 Skill 目錄的範例。不採用，因為使用者要的是放在自己檔案旁邊。

### D2：`handoff-doctor --config`

新增一個不需要 change、不檢查宿主與工具的模式：

- 讀主 worktree 的 `roles.yaml` 與 `workflows.yaml`。
- 每個會讓 `handoff-start` 拒絕的問題印一行 `fail config <訊息>`：檔案不存在或讀不到、`workflows.yaml` 格式錯誤、階段指到 `roles.yaml` 沒有的角色、`roles.yaml` 仍有已移走的設定（`max_rounds`、角色的 `trigger`／`worktree`／`prompt`）。訊息沿用 runtime 現有的錯誤文字。
- 每個「已不使用」的設定印一行 `warn config <訊息>`（D3）。
- 沒有問題時印一行 `ok config`。有任何 `fail` 時結束碼 1，否則 0。

runtime 的驗證目前在第一個錯誤就停下。`--config` 依序執行各項驗證，每一項各回報自己的第一個錯誤；同一個檔案的多個格式錯誤要分次修正。不為此改寫解析器。

與 `--host`、change 參數都不能合用。

### D3：「已不使用」的設定是一張表

`model.py` 內一張表，每列是「檔案、設定的位置、訊息」。讀 `roles.yaml` 時符合的列不拒絕，只產生 `warn`。第一列是 `roles.yaml` 最上層的 `host`：目前被拒絕，改為忽略。它原本的用途（選宿主）已有後備：執行 `handoff-start` 的 Session 所在的宿主。

移除設定的規則，之後的 change 都照這個做：

- 忽略它之後迴圈仍能照預設運作的設定：移除的那個版本放進這張表（`warn`），下一個發布版本才從表中拿掉並改為拒絕（`fail`）。
- 需要使用者在別處補上值才能運作的設定（例如 `max_rounds` 要搬到階段的 `max_round`）：直接 `fail`，因為忽略它會讓迴圈在使用者不知情時改變行為。

「下一個版本」由維護者在之後的 change 處理：表中每一列註明加入時的版本，runtime 不自行依版本號或日期切換。最上層的 `host` 已經被拒絕過一個版本，但使用者要它回到提醒，所以從這個版本重新起算。

`warn` 出現在 `handoff-doctor --config` 與一般的 `handoff-doctor`。`handoff-start` 不印、不拒絕。

### D4：安裝程式轉述，設定需要修改時以非零結束

安裝程式完成所有安裝（含 D1 的範例檔）後：

1. 已安裝的 runtime 有 `handoff-doctor` 且支援 `--config` 時，在主 worktree 執行它，照錄 `fail` 與 `warn` 行。
2. 有 `fail`：最後印出必須修改的檔案與對應的範例檔路徑，安裝程式以結束碼 2 結束。結束碼 1 保留給安裝本身失敗，兩者同時發生時為 1。
3. 只有 `warn` 或沒有問題：結束碼 0。
4. runtime 不存在或沒有 `--config`（舊版）：沿用現有的「請升級 runtime」提醒，不檢查設定檔，結束碼不受影響。

判斷 runtime 是否支援 `--config`：執行它；舊版會以用法錯誤結束且不印任何 `config` 行，視為不支援。

移除安裝程式自己的三段比對（`workflows.yaml` 的 prompt 行數、`roles.yaml` 呼叫 `change-review`、review prompt 缺少必要內容）。保留提醒 `github-pr`／`github-issue` 舊名稱的那一段：那是文字內容的提醒，runtime 不判斷。

## Risks / Trade-offs

- 安裝程式以結束碼 2 結束會讓串接它的腳本停下 → 這是使用者要的「卡住」；Skill 與範例檔在結束前已更新，改好設定後重跑即可。要分辨的腳本可以把 2 當成「已安裝」。
- 「先提醒一版再拒絕」靠維護者記得在下一版處理 → 表中每一列註明加入的版本，審查移除設定的 change 時對照。
- 舊 runtime 搭配新安裝程式時不檢查設定檔 → 既有的升級提醒已要求先升級 runtime。
- `--config` 一次只回報每項驗證的第一個錯誤 → 多個格式錯誤要重跑幾次；常見情況是一次升級只有一兩項要改。
- 最上層 `host` 改為忽略後，寫了它的 repo 會改用啟動 Session 的宿主，可能與原本寫的不同 → `warn` 訊息說明這一點與三種指定宿主的方式。

## Migration Plan

1. 升級 runtime（`bash scripts/handoff/install.sh`），再跑專案安裝程式。
2. 安裝程式以結束碼 2 結束時，依 `fail` 行與 `.agent-handoff/*.example.*` 修改設定檔後重跑。
3. 回復：重新安裝舊版 runtime 與舊版專案 Skill；多出來的範例檔可以留著或刪除，舊版不讀它們。

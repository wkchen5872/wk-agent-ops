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

新增一個不需要 change、不檢查宿主與工具的模式。它只做「看檔案內容就能判斷」的檢查，規則與 `handoff-start` 讀這兩個檔案時相同：

1. `workflows.yaml`：存在、讀得到、`workflows.load` 接受。
2. `roles.yaml` 全檔規則，不論角色有沒有被 workflow 指到：存在、讀得到；沒有 `max_rounds`；任何角色都沒有 `trigger` 與 `prompt`；`design_review` 以外的角色沒有 `worktree`。
3. `workflows.yaml` 通過後的 workflow 規則，逐一對每個 workflow 檢查 `handoff-start --workflow <名稱>` 只憑這兩個檔案就會拒絕的事，問題算在 `roles.yaml`：
   - 每個階段（`starter` 除外）指的角色已定義，必要欄位齊全（`harness`、`model`、`effort`、`name` 與該工具要求的欄位），欄位值是 runtime 接受的（`harness`、角色的 `host`、`design_review.worktree` 只能是 `shared`）。
   - 階段之間的組合：同一個 worktree 不能有兩個 Pi 角色（既有規則，`harness.shared_worktree_error`）。兩個 Pi 階段共用 worktree 時報錯；後一個階段設 `worktree: new` 時不報。

各種情況的唯一結果：

| 情況 | 結果 |
|---|---|
| 沒被任何 workflow 指到的角色有 `prompt` 或 `trigger`，或非 `design_review` 的角色有 `worktree` | `fail`（全檔規則） |
| 沒被任何 workflow 指到的角色缺 `model` 或其他必要欄位 | 不報（`handoff-start --role` 開啟它時自己檢查） |
| 被指到的角色缺 `model` | `fail` |
| 兩個 Pi 階段共用 worktree | `fail` |

不做的檢查：角色最後開在哪個宿主（第 3 步不解析宿主）、宿主與工具的指令是否存在、通知。

輸出：

- 每個有問題的檔案印一行 `fail config <訊息>`，內容是該檔案依上面順序找到的第一個問題，訊息沿用 runtime 現有的錯誤文字。所以最多兩行 `fail`；同一個檔案的第二個問題要修好第一個後重跑才看得到。不為此改寫解析器。
- 每個「已不使用」的設定印一行 `warn config <訊息>`（D3）。
- 兩者都沒有時印一行 `ok config`。
- 結束碼：有 `fail config` 行為 1，否則 0。

`--config` 與 change 參數或 `--host` 合用是用法錯誤：非零結束、訊息指出 `--config` 不能與它們合用、不印任何 `config` 行。目前的版本這兩個組合已經非零結束且不印 `config` 行（回歸），但訊息沒有提到 `--config`：`add-export --config` 只印舊的用法，`--config --host xirp` 把 `--config` 當成 change id。訊息指出 `--config` 是新行為，需要 Red。

### D3：「已不使用」的設定是一張表

`model.py` 內一張表，每列是「檔案、設定的位置、訊息」。讀 `roles.yaml` 時符合的列不拒絕，只產生 `warn`。第一列是 `roles.yaml` 最上層的 `host`：目前被拒絕，改為忽略。它原本的用途（選宿主）已有後備：執行 `handoff-start` 的 Session 所在的宿主。

移除設定的規則，之後的 change 都照這個做：

- 忽略它之後迴圈仍能照預設運作的設定：移除的那個版本放進這張表（`warn`），下一個發布版本才從表中拿掉並改為拒絕（`fail`）。
- 需要使用者在別處補上值才能運作的設定（例如 `max_rounds` 要搬到階段的 `max_round`）：直接 `fail`，因為忽略它會讓迴圈在使用者不知情時改變行為。

「下一個版本」由維護者在之後的 change 處理：表中每一列註明加入時的版本，runtime 不自行依版本號或日期切換。最上層的 `host` 已經被拒絕過一個版本，但使用者要它回到提醒，所以從這個版本重新起算。

`warn` 出現在 `handoff-doctor --config` 與一般的 `handoff-doctor`。`handoff-start` 不印、不拒絕。迴圈啟動與 `handoff-start --role` 兩個入口都改為忽略最上層的 `host`；目前兩處各自呼叫 `top_host_check`，既有測試（`test_rolestart_cases`、`test_hostorder_cases`）驗收的是拒絕，要改成驗收新行為。

### D4：安裝程式轉述，設定需要注意時以結束碼 2 結束

安裝程式完成所有安裝（含 D1 的範例檔）後，依下表處理。判斷 runtime 是否支援 `--config`：已安裝的 `handoff_runtime/commands/doctor.py` 是否含有字串 `--config`，與安裝程式現有判斷 runtime 新舊的方式相同，不靠執行結果推測。

| 情況 | 安裝程式的輸出 | 結束碼 |
|---|---|---|
| runtime 不存在或不支援 `--config` | 現有的「請升級 runtime」提醒，加一句「設定檔未檢查」；不執行檢查 | 不變 |
| 檢查結束碼 0 | 照錄 `warn config` 行（沒有就不印） | 不變 |
| 檢查非零且有 `fail config` 行 | 照錄 `fail` 與 `warn` 行，列出要修改的檔案與 `.agent-handoff/` 下對應的範例檔 | 2 |
| 檢查非零但沒有 `fail config` 行（例如 Python 無法啟動） | 原樣印出檢查的輸出，說明設定檔未檢查、請自行執行 `handoff-doctor --config` | 2 |

結束碼 2 的意思是「已安裝，但 handoff 設定需要注意」。結束碼 1 保留給安裝本身失敗，兩者同時發生時為 1。

`WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED=1` 時（`tests/acceptance/drill-worktree` 建立驗收用 worktree 時設定，表示不要動主 worktree 的 `.agent-handoff/`），安裝程式不寫範例檔、也不執行檢查。否則空白的主 checkout 會因缺檔得到結束碼 2，`drill-worktree` 會把剛建好的 worktree 當成安裝失敗移除。

移除安裝程式自己的三段比對（`workflows.yaml` 的 prompt 行數、`roles.yaml` 呼叫 `change-review`、review prompt 缺少必要內容）與它們的測試。保留提醒 `github-pr`／`github-issue` 舊名稱的那一段：那是文字內容的提醒，runtime 不判斷。

## Risks / Trade-offs

- 安裝程式以結束碼 2 結束會讓串接它的腳本停下 → 這是使用者要的「卡住」；Skill 與範例檔在結束前已更新，改好設定後重跑即可。要分辨的腳本可以把 2 當成「已安裝」。
- 「先提醒一版再拒絕」靠維護者記得在下一版處理 → 表中每一列註明加入的版本，審查移除設定的 change 時對照。
- 舊 runtime 搭配新安裝程式時不檢查設定檔 → 既有的升級提醒已要求先升級 runtime。
- `--config` 每個檔案只回報第一個問題 → 同一個檔案有多個問題時要重跑幾次；常見情況是一次升級只有一兩項要改。
- 檢查本身無法執行時也以結束碼 2 結束 → 原樣印出它的輸出，方便定位；這時 handoff 多半本來就不能用。
- 安裝程式檢查設定時，使用者同時在儲存 `roles.yaml` 或 `workflows.yaml` → 兩份檔案可能是不同時點的內容，結果可能不準；存檔完成後重跑 `handoff-doctor --config` 或安裝程式即可，不加鎖。
- 最上層 `host` 改為忽略後，寫了它的 repo 會改用啟動 Session 的宿主，可能與原本寫的不同 → `warn` 訊息說明這一點與三種指定宿主的方式。

## Migration Plan

1. 升級 runtime（`bash scripts/handoff/install.sh`），再跑專案安裝程式。
2. 安裝程式以結束碼 2 結束時，依 `fail` 行與 `.agent-handoff/*.example.*` 修改設定檔後重跑。
3. 回復：重新安裝舊版 runtime 與舊版專案 Skill；多出來的範例檔可以留著或刪除，舊版不讀它們。

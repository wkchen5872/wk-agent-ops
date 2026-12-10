## Why

每個 repo 都會修改自己的 `.agent-handoff/roles.yaml`、`workflows.yaml` 與 `afk-orchestrator.md`，安裝程式因此從不覆寫它們。版本更新後，使用者手邊沒有一份「這一版的預設長什麼樣」可以對照；安裝程式對這些檔案的提醒是幾段各自寫成的文字比對，分不出「不改就不能啟動迴圈」與「只是用不到了」。

## What Changes

- 專案安裝程式每次執行都把三個範例檔寫到主 worktree 的 `.agent-handoff/`，並覆寫舊的：`roles.example.yaml`、`workflows.example.yaml`、`afk-orchestrator.example.md`。使用者自己的三個檔案照舊只在不存在時建立，之後不動。
- `handoff-doctor --config` 只檢查主 worktree 的 `roles.yaml` 與 `workflows.yaml`，不檢查宿主與工具。結果分兩種：`fail`（不改就不能啟動迴圈）與 `warn`（已不使用的設定，可以刪除）。有 `fail` 時結束碼非零。一般的 `handoff-doctor` 也列出同樣的 `warn`。
- 安裝程式在裝完所有東西後執行 `handoff-doctor --config`，照錄它的結果。有 `fail` 時，安裝程式指出範例檔的位置並以結束碼 2 結束（1 仍代表安裝本身失敗）；Skill、規則與範例檔都已更新。檢查本身無法執行時也以 2 結束並原樣印出它的輸出。驗收用的 drill worktree（`WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED=1`）不寫範例檔、不檢查。
- **BREAKING**：安裝程式在設定檔需要修改時以結束碼 2 結束（之前只印警告，結束碼為 0）。
- `roles.yaml` 最上層的 `host` 由「拒絕」改為「忽略並提醒」：它是第一個「已不使用」的設定。
- 移除設定的規則：忽略後仍能運作的設定先提醒一個版本，下一個版本才拒絕；必須在別處補上值的設定直接拒絕。
- 安裝程式不再自己比對 `roles.yaml` 的 review prompt 與 `workflows.yaml` 的 prompt 行數；這些由 `handoff-doctor --config` 回報。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

- `install-profile-cli`: 範例檔每次覆寫到 `.agent-handoff/`；設定檔檢查改由 runtime 執行，需要修改時安裝程式以非零結束；移除兩項自行比對 role prompt 的提醒。
- `agent-handoff-doctor`: 新增 `--config`，以及「已不使用的設定」的 `warn`。
- `agent-handoff-hosts`: `roles.yaml` 最上層的 `host` 改為忽略並提醒。
- `agent-handoff-workflows`: 安裝程式對既有 `workflows.yaml` 的提醒改由 `handoff-doctor --config` 回報。

## Impact

- `scripts/skills/install.sh`、`scripts/handoff/handoff_runtime/`（`commands/doctor.py`、`model.py`）。
- `tests/installer/`、`tests/handoff/`。
- `docs/agent-handoff/configure.md`、`scripts/handoff/README.md`、`README.md` 中安裝與升級的說明。
- runtime 與專案安裝程式要一起升級：舊 runtime 沒有 `--config`，安裝程式此時只提醒升級 runtime，不檢查設定檔。

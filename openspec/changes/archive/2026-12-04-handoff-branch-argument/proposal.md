# Proposal

## Why

handoff 的指令（`handoff-start`、`handoff-cleanup`、`handoff-finish`、`handoff-role`、`handoff-doctor`）只接受 change-id，但使用者手邊通常拿到的是 branch 名稱
（`git branch`、prompt、`agent-start` 的參數）。貼上 `feature/add-agent-start` 目前會被當成非 kebab-case 而拒絕，
必須手動去掉前綴。branch 預設與 change 同名（`opsx-branch <change-id>` 建立 `feature/<change-id>`），
所以可以直接從 branch 名稱得到 change。

## What Changes

- `handoff-start <branch>`：接受完整 branch 名稱 `feature/<change-id>`，或省略前綴的 `<change-id>`。
  去掉開頭的 `feature/` 就是 change-id；其餘檢查（kebab-case、branch 存在、branch 上有該 change）不變。
  `--design` 走同一套解析。
- `handoff-cleanup <branch>`、`handoff-finish <branch>`、`handoff-role <branch> …`、`handoff-doctor [branch]`：同上，接受 `feature/<change-id>` 或 `<change-id>`。
- 只接受 `feature/` 前綴。`fix/`、`session/` 等其他前綴會被拒絕，訊息說明只接受 `feature/<change-id>` 或 change-id。
  handoff 的 start、design、finish、cleanup 內部仍把 branch 固定為 `feature/<change-id>`，不在 `loop.yaml` 記錄 branch。
- 原本的 change-id 寫法完全相容；各種通知與提示裡的指令照舊有效。
- `--help`、`docs/agent-handoff/README.md` 改寫成 `<branch>` 並說明兩種寫法。

不在本次範圍：

- 不從 branch 上的 `openspec/changes/` 推斷 change，因此不支援 branch 名稱與 change 名稱不同的情況。
- 不使用 `add-agent-start` 規劃的 `agent_runtime` branch 解析（它還接受 `fix/`、`session/`，也會建立 branch）。
  本 change 從 `main` 開，與 `add-agent-start` 互不依賴；兩者都會改 `commands/start.py`，後合併的一方處理文字衝突。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `agent-crew-launcher`：上述五個指令的 change 參數可以是 `feature/<change-id>` 或 `<change-id>`，其他前綴拒絕。

## Impact

- 程式：`scripts/handoff/handoff_runtime/commands/` 下 `start.py`、`cleanup.py`、`finish.py`、`role.py`、`doctor.py` 的參數解析，加一個共用的小函式。
- 測試：`tests/handoff/` 新增各指令的參數案例。
- 文件：`docs/agent-handoff/README.md`、各指令的 `--help`。
- 已安裝 handoff 的機器要重跑 `bash scripts/handoff/install.sh` 才會生效。
- 驗收條件：`specs/agent-crew-launcher/spec.md` 的情境通過；`python3 -I -B tests/handoff/test_all.py` 全數通過。

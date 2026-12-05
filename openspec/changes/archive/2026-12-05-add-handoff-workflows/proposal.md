# Proposal

## Why

交接迴圈的流程寫死在程式裡：審查通過後要不要自動收尾靠 `finish.trigger`，輪數上限、審查與收尾用哪個 worktree 則散在 `roles.yaml` 的角色設定中。角色（誰來做）與流程（做完交給誰）混在同一個檔，專案無法用一個名稱選擇流程，也無法設定自己的預設流程。

現有的實作、審查、收尾流程已實際使用並驗證可行。這次只把「流程」從角色設定拆出來變成具名的 workflow，行為維持不變，作為後續（自訂角色、starter 通知、單獨啟動角色）的基礎。

## What Changes

- 新增 workflow 設定：`<main worktree>/.agent-handoff/workflows.yaml`，內含 `default` 與一個以上的 workflow。每個 workflow 有 `start` 與階段（`implement`、`review`、`finish`），每個階段寫 `role`、`next`、`failure`、`max_round`，審查與收尾階段可寫 `worktree`，任一階段可寫 `name` 覆寫角色的 Session 名稱。
- 沒有 `workflows.yaml` 時使用內建的兩個 workflow：`coding-review-flow`（預設，審查通過即結束）與 `coding-auto-flow`（審查通過後自動收尾）。
- `handoff-start <branch> --workflow <名稱>` 選擇 workflow；省略時用 `default`。
- **BREAKING** 移除 `handoff-start --finish ask|auto`，改用 `--workflow`。
- **BREAKING** `roles.yaml` 不再接受頂層 `max_rounds`、角色的 `trigger` 與 `worktree`；遇到時停下並指出要移到 `workflows.yaml` 的哪個位置。
- 階段的 `role` 指向 `roles.yaml` 的任一區段，角色名稱不再限定為 `implement`、`review`、`finish`。
- 路由依迴圈記錄的階段設定決定去向：審查通過時，`next: finish` 開啟收尾，`next: end` 通知使用者迴圈完成。
- 輪數上限改為每個階段的 `max_round`：要交給某階段的輪次超過它的上限時，不交接並通知使用者。
- `handoff-cleanup` 以「迴圈走到 `end`」判斷完成，不再限定 `finish`/`done`。
- 內建 workflow 的 implement 輪數上限是 3，與現在 `roles.yaml` 沒有設定 `max_rounds` 時相同。
- `handoff-doctor` 檢查 `workflows.yaml` 與預設 workflow 用到的角色。
- 升級前已啟動的迴圈（舊格式 `loop.yaml`）照原設定走完。

不在本次範圍，留給後續 Change：

- `blocked` 的去向與 starter 通知。
- `handoff-start --role`、`--prompt`、選填的 branch，以及 `prompt` 改名 `instructions`、內建角色改名。
- `handoff-role` 改名 `handoff-set` 與調整 `max_round`。
- 設計審查迴圈改成 workflow（`--design` 本次不變）。
- `implement`、`review`、`finish` 以外的自訂階段，以及沒有 branch 的 workflow。

驗收條件：

1. 不建立 `workflows.yaml`、只從 `roles.yaml` 刪除搬走的三個設定後，`handoff-start <branch>` 的迴圈行為與現在 `finish.trigger: ask`、`max_rounds` 未設定（3）時相同。原本把 `max_rounds` 設成其他值的專案，要在 `workflows.yaml` 設定才會相同。
2. `--workflow coding-auto-flow` 的行為與現在 `finish.trigger: auto` 相同。
3. 專案的 `workflows.yaml` 可以改 `default`、各階段的角色、`max_round` 與 worktree，並在新啟動的迴圈生效；進行中的迴圈不受影響。
4. 不支援的 workflow 寫法在啟動前被拒絕，不開啟任何 Session。
5. `tests/handoff` 全部通過。

Stop hook 的支援工具不變：Claude Code、Codex、Pi、Antigravity。

## Capabilities

### New Capabilities

- `agent-handoff-workflows`: workflow 設定檔的格式、內建 workflow、選擇與驗證規則，以及迴圈完成的定義。

### Modified Capabilities

- `agent-crew-launcher`: 角色範本不再含 trigger 與 worktree；啟動選項以 `--workflow` 取代 `--finish`；清理改以迴圈走到 `end` 為完成。
- `agent-handoff-routing`: 審查通過的去向與輪數上限改由階段設定決定。
- `agent-handoff-design-loop`: 設計審查迴圈的輪數上限固定為 3，不再讀 `roles.yaml` 的 `max_rounds`。
- `agent-handoff-records`: `loop.yaml` 記錄 workflow 名稱與各階段設定，取代收尾 trigger 與單一輪數上限。

## Impact

- 程式：`scripts/handoff/handoff_runtime/`（新增 workflow 讀取與驗證；`model.py`、`route.py`、`commands/start.py`、`commands/route.py`、`commands/finish.py`、`commands/cleanup.py`、`commands/doctor.py`、`commands/role.py` 中讀 trigger、輪數上限與 worktree 設定的地方）。
- 範本：`template/common/skills/agent-handoff/roles.example.yaml`（刪除搬走的設定）、新增 `workflows.example.yaml`；由 `scripts/skills/install.sh` 安裝到 `.claude/`、`.agents/`。
- 文件：`scripts/handoff/README.md`、`docs/skills/agent-handoff.md`、`docs/workflow/local-development.md` 中提到 `--finish`、`finish.trigger`、`max_rounds` 的段落。
- 測試：`tests/handoff/`。
- 使用者：每個 repo 的 `.agent-handoff/roles.yaml` 要刪除 `max_rounds`、`trigger`、`worktree` 三種設定一次。

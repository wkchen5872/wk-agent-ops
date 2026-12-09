# Proposal

## Why

交件單現在用兩個欄位表達結果：每個階段都有的 `status`（`done`、`blocked`），以及只有 `review` 能填的 `verdict`（`pass`、`changes-required`、`blocked`）。「只有 review 有結論」這個概念把交件單綁在固定的三個階段上，`verdict: blocked` 又與 `status: blocked` 重複。

使用者要讓 workflow 的階段可以自訂名稱與數量（Issue #33）。這是三個依序 change 的第一個：先把交件單改成任何階段都通用的格式，階段本身仍是 `implement`、`review`、`finish`。後續兩個 change 分別把任務文字搬到 workflow、開放自訂階段。

## What Changes

- **BREAKING** 交件單只用一個 `status` 表達結果，三個值各對應一個去向：
  - `done`：做完，往該階段的 `next` 走。
  - `failure`：做完但結果不通過，退回該階段的 `failure`。
  - `blocked`：做不下去，迴圈停下通知。
- **BREAKING** 移除 `verdict` 欄位與 `handoff-write --verdict`。帶 `--verdict` 呼叫時拒絕，訊息寫明改用哪個 `--status`。
- `status: failure` 只有 workflow 設了 `failure` 去向的階段可以交；目前只有 `review`。其他階段交 `failure` 時拒絕。
- **BREAKING** `note` 改為每張交件單必填：一句話說明這一輪做了什麼或為何停下。
- `report` 任何階段都可以附；`status: failure` 時必填。審查通過的交件單不再強制附報告。
- `report` 必須是 worktree 內的檔案：以 `..` 離開 worktree 的路徑與指向 worktree 外的符號連結都拒絕。
- `handoff-cleanup` 歸檔每一張交件單附的報告，不只審查的。
- 升級前寫下的交件單（帶 `verdict`）照固定對應讀取，進行中的迴圈可以走完：`pass` 讀成 `done`，`changes-required` 讀成 `failure`，`status` 或 `verdict` 任一為 `blocked` 讀成 `blocked`。其他 `verdict` 值視為無法判讀，照現在的做法停下。
- 路由、`handoff-finish`、`handoff-cleanup`、`handoff-set` 改讀 `status`；去向與現在相同。
- 內建任務文字、後續輪次的訊息、`agent-handoff` Skill、審查 Skill 的交件說明與 `openspec-commit` 的收尾說明，改寫成新的參數並要求 `--note`。
- 專案 installer 偵測到已安裝的 runtime 仍接受 `--verdict` 時警告，並列出升級指令。

不在本次範圍：

- 階段名稱與數量仍是 `implement`、`review`、`finish`（第三個 change）。
- 任務文字仍在 runtime 內建，後續輪次的訊息仍寫在程式裡（第二個 change）。
- 輪數的算法不變。
- 審查 Skill 的報告與 PR 貼文仍使用 `pass`、`changes-required`、`blocked` 三種審查結論；只有寫交件單時換成 `status`。
- 通知的種類、開關與文字不變。

驗收條件：

1. 以內建的 `coding-auto-flow` 跑一個迴圈：審查交 `failure` 時退回實作者，下一輪審查交 `done` 時開啟收尾，收尾交 `done` 後迴圈完成。通知與 `routing.log` 的動作與升級前相同。
2. `handoff-write --verdict pass` 被拒絕並指出 `--status done`；`--role implement --status failure` 被拒絕；缺 `--note` 被拒絕；`--status failure` 缺 `--report` 被拒絕。皆不寫檔。
3. 升級前寫下、最新一張為 `review`／`done`／`changes-required` 的迴圈，升級後照樣退回實作者；最新為 `review`／`done`／`pass` 的迴圈可以 `handoff-finish` 與 `handoff-cleanup`。
4. 專案 installer 在舊 runtime 上印出警告並正常結束。
5. `tests/run_all.sh` 全部通過。

Stop hook 的支援工具不變：Claude Code、Codex、Pi、Antigravity。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `agent-handoff-records`：交件單的欄位、writer 的檢查、舊交件單的讀法，以及專案 installer 對舊 runtime 的警告。
- `agent-handoff-routing`：路由依 `role` 與 `status` 決定去向。
- `agent-handoff-notifications`：必須通知使用者的情況改以 `status: blocked` 描述。
- `change-review`：迴圈中的審查把結論記成交件單的 `status`。

## Impact

- **Runtime**（`scripts/handoff/handoff_runtime/`）：`model.py`（`Record`）、`route.py`、`commands/write.py`、`commands/route.py`、`commands/finish.py`、`commands/cleanup.py`、`commands/role.py`、`commands/design.py`、`prompts.py`。
- **Skill 範本**（`template/common/skills/`）：`agent-handoff`、`change-impl-review`、`change-design-review`、`openspec-commit`；經 `scripts/skills/install.sh` 安裝到 `.claude/`、`.agents/`。
- **專案 installer**（`scripts/skills/install.sh`）：新增一則 runtime 過舊的警告。
- **測試**：`tests/handoff/`、`tests/installer/`。
- **文件**：`docs/skills/agent-handoff.md`、`docs/agent-handoff/`、`scripts/handoff/README.md`。
- **升級順序**：先升級 runtime（`bash scripts/handoff/install.sh`），再升級各專案 Skill。進行中的迴圈可以走完，但它的角色拿到的是舊參數，第一次寫交件單會被拒絕，再依拒絕訊息改用新參數。

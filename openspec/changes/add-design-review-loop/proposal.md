# Proposal

## Why

實作、審查、收尾的交接迴圈已能自動接力，但建立 Change 之後的設計審查仍靠人工傳話：使用者要在作者 Session 輸入
「請通知 {Reviewer} {SESSION_ID} 進行 Review……直到通過為止」，由作者 Agent 自己傳訊、等報告、再傳訊。
這段來回沒有輪數上限、沒有交件紀錄，需要人工判斷時也沒有一致的停點。`change-design-review` 已支援 handoff loop
的指示，欠缺的只有 runtime 這一側。

## What Changes

- `handoff-start <change-id> --design`：在目前的 checkout（須在 `feature/<change-id>`、乾淨、Change 已 commit）啟動設計審查迴圈。
  不建 worktree、不開作者 Session：**作者就是執行指令的目前 Session**，由宿主環境變數辨識（`HC_TERMINAL_ID`、`HERDR_PANE_ID`、
  `CHIRP_SESSION_ID`），其工具由宿主回報判斷。啟動時替作者寫第 1 筆交件單並立即交給審查者。
- `roles.yaml` 新增 `design_review` 範本（範例為 Codex + `$change-design-review`）；`--review <override>` 與
  `--reviewer-session <id>` 照常可用。
- `loop.yaml` 記錄 `phase: design`。交件單沿用 `implement`（作者）與 `review` 兩種角色，`handoff-write` 與交件單格式不變；
  每輪作者都要先 commit planning artifacts 才交件，hook 沿用乾淨 `HEAD` 檢查。
- 設計迴圈的派送：`changes-required` 傳給作者「依報告修正 artifacts、commit 後交件；需要使用者決定時寫 `blocked`」；
  `blocked` 與達 `max_rounds` 停下並通知；`pass` 預設停下並通知「設計審查通過，實作需你的指示」。
- `--then-impl`：與 `--design` 一起使用，視為使用者事先下的實作指示。`pass` 後 hook 歸檔設計迴圈，並以
  `--worktree here` 在作者的 checkout 啟動實作迴圈。
- `handoff-cleanup <change-id>`：設計迴圈在最新交件單為 `review`/`pass` 時即可清理，歸檔到
  `.agent-handoff/archive/<change-id>/design/`；**不關閉作者 Session、不移除作者的 checkout**，也不關閉以
  `--reviewer-session` 接手的審查者。設計迴圈未清理時，實作迴圈的 `handoff-start` 拒絕啟動並說明原因。
- `handoff-finish` 在設計迴圈中拒絕執行；`handoff-role` 在設計迴圈只接受 `review`。
- `handoff-doctor`：`roles.yaml` 有 `design_review` 時一併檢查；`handoff-start --design` 預檢 `design_review`，
  帶 `--then-impl` 時再預檢三個實作角色。
- 文件：`docs/agent-handoff/`、`roles.example.yaml`、`scripts/handoff/README.md`。

不在範圍內：Pi 作者（Pi 交件單須符合角色範本，作者沒有範本可比對）；未 commit 的快照審查；把設計審查報告發布到 PR；
`--then-impl` 以新 worktree 開實作者（作者的 checkout 占用 `feature/<change-id>`）。

驗收條件：

- 在 Herdr app 的 Claude Code Session 中（位於 `feature/<id>`、乾淨、Change 已 commit）執行 `handoff-start <id> --design`，
  會寫出 `01-implement.yaml` 與 `phase: design` 的 `loop.yaml`，並開出以 `change-design-review` 審查該 commit 的審查者。
- 審查者寫 `changes-required` 後，作者 Session 收到含報告絕對路徑與 `handoff-write` 指令的訊息；作者 commit 並交件後，
  審查者收到第 2 輪的設計審查訊息（含上一輪報告路徑）。
- 作者寫 `blocked` 時迴圈停下並發通知；使用者與作者討論、作者 commit 並寫新交件單後，迴圈接續到審查者。
- 沒有 `--then-impl` 時 `pass` 只發通知，沒有新的 Session；有 `--then-impl` 時設計迴圈歸檔，實作者在作者的 checkout 開啟。
- `handoff-cleanup <id> --yes` 清理設計迴圈後，作者 Session 與作者的 checkout 都還在，紀錄在 `archive/<id>/design/`。
- 不在任何宿主內執行、目前分支不是 `feature/<id>`、worktree 不乾淨、Change 未 commit、`roles.yaml` 沒有 `design_review` 時，
  `--design` 拒絕並說明原因，不寫檔也不開 Session。
- 既有的實作迴圈行為不變，既有測試全部通過。

支援的 AI CLI：作者可為 Claude Code、Codex、Antigravity CLI（Stop hook 觸發，不變）；審查者可為任一既有 harness（含 Pi）。

## Capabilities

### New Capabilities

- `agent-handoff-design-loop`：設計審查迴圈的啟動、作者 Session 接手、設計階段的派送與訊息、`--then-impl` 接續實作、
  設計迴圈的清理與其他指令在設計迴圈中的行為。

### Modified Capabilities

- `agent-crew-launcher`：`Cleanup acts only on a finished, clean loop` 增加設計迴圈的完成條件（最新為 `review`/`pass`）。

## Impact

- 程式：`scripts/handoff/handoff_runtime/`（`commands/start.py`、`commands/route.py`、`route.py`、`commands/cleanup.py`、
  `commands/finish.py`、`commands/role.py`、`checks.py`、`model.py`），新增設計迴圈模組。
- 範本：`template/common/skills/agent-handoff/roles.example.yaml`（新增 `design_review`）。既有專案的 `roles.yaml`
  不會被覆寫，需手動加入該段。
- 測試：`tests/handoff/`（黑箱區段與 `unit/`）。
- 依賴：無新增；Python 3.9 標準函式庫。

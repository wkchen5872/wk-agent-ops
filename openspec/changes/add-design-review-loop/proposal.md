# Proposal

## Why

實作、審查、收尾的交接迴圈已能自動接力，但建立 Change 之後的設計審查仍靠人工傳話：使用者要在作者 Session 輸入
「請通知 {Reviewer} {SESSION_ID} 進行 Review……直到通過為止」，由作者 Agent 自己傳訊、等報告、再傳訊。
這段來回沒有輪數上限、沒有交件紀錄，需要人工判斷時也沒有一致的停點。`change-design-review` 已支援 handoff loop
的指示，欠缺的只有 runtime 這一側。

## What Changes

- `handoff-start <change-id> --design`：在目前的 checkout（須在 `feature/<change-id>`、乾淨、Change 已 commit）啟動設計審查迴圈。
  不建 worktree、不開作者 Session：**作者就是執行指令的目前 Session**，由宿主環境變數辨識（`HC_TERMINAL_ID`、`HERDR_PANE_ID`、
  `CHIRP_SESSION_ID`），工具以宿主回報該 Session 本身的 agent 判斷。啟動時替作者寫第 1 筆交件單並立即交給審查者；
  中途失敗時有明確的重試或回復方式。
- `roles.yaml` 新增 `design_review` 範本（範例為 Codex + `$change-design-review`）。審查者一律在作者的 checkout 工作；
  `--review <override>` 照常可用，`--reviewer-session <id>` 須經宿主確認該 Session 就在作者的 checkout。
- `loop.yaml` 記錄 `phase: design`。交件單沿用 `implement`（作者）與 `review` 兩種角色，`handoff-write` 與交件單格式不變；
  每輪作者都要先 commit planning artifacts 才交件，hook 沿用乾淨 `HEAD` 檢查。
- 設計迴圈的派送：`changes-required` 傳給作者「依報告修正 artifacts、commit 後交件；需要使用者決定時寫 `blocked`」；
  `blocked` 與自動退回達 `max_rounds` 時停下並通知（與實作迴圈相同：blocked 計入輪次，上限只擋自動退回，使用者決定繼續後作者的交件照常送審）；`pass` 停下並通知「設計審查通過，實作需你的指示」，
  附上 `handoff-cleanup <id> --yes` 與 `handoff-start <id> --worktree here` 指令。
- `handoff-cleanup <change-id>`：設計迴圈在最新交件單為 `review`/`done`/`pass` 時即可清理，每次歸檔到新的
  `.agent-handoff/archive/<change-id>/design-NN/`；**不關閉作者 Session、不移除作者的 checkout**，也不關閉以
  `--reviewer-session` 接手的審查者。設計迴圈未清理時，實作迴圈的 `handoff-start` 拒絕啟動並說明原因。
- `handoff-finish` 與 `handoff-role` 在設計迴圈中拒絕執行（換審查者：清理後重開設計迴圈）。
- `handoff-doctor`：`roles.yaml` 有 `design_review` 時一併檢查；`handoff-start --design` 預檢 `design_review`。
- 文件：`docs/agent-handoff/`、`roles.example.yaml`、`scripts/handoff/README.md`。

不在範圍內：pass 後自動接實作迴圈（第 1 輪設計審查後使用者決定移除，需要時另開 Change）；Pi 作者（Pi 交件單須符合角色範本，
作者沒有範本可比對）；獨立審查 worktree；迴圈中更換審查者；未 commit 的快照審查；把設計審查報告發布到 PR。

驗收條件：

- 在 Herdr app 的 Claude Code Session 中（位於 `feature/<id>`、乾淨、Change 已 commit）執行 `handoff-start <id> --design`，
  會寫出 `01-implement.yaml` 與 `phase: design` 的 `loop.yaml`，並開出以 `change-design-review` 審查該 commit 的審查者。
- 審查者寫 `changes-required` 後，作者 Session 收到含報告絕對路徑與 `handoff-write` 指令的訊息；作者 commit 並交件後，
  審查者收到第 2 輪的設計審查訊息（含上一輪報告路徑）。
- 作者寫 `blocked` 時迴圈停下並發通知；使用者與作者討論、作者 commit 並寫新交件單後，迴圈接續到審查者。
- `pass` 只發通知（含後續指令），沒有新的 Session。
- `handoff-cleanup <id> --yes` 清理設計迴圈後，作者 Session 與作者的 checkout 都還在，紀錄在 `archive/<id>/design-01/`；
  同一 Change 再跑一次設計迴圈會歸檔到 `design-02/`，不覆寫前一次。
- 在 Xirp 管理的 Codex Session 執行時，作者被辨識為 `codex`。
- `--reviewer-session` 只接受同一 checkout、宿主回報為審查工具、且不是作者本人的 Session；它在第 1 輪收到的就是設計審查訊息。
- start 的派送與同 checkout 另一個 Session 的 Stop 同時發生時，第 1 輪只交給審查者一次。
- 不在任何宿主內執行、目前分支不是 `feature/<id>`、worktree 不乾淨、Change 未 commit、`roles.yaml` 沒有 `design_review` 時，
  `--design` 拒絕並說明原因，不寫檔也不開 Session。第 1 筆交件單寫入後若開審查者失敗，迴圈保留並可用 `handoff-route --foreground` 重試。
- 既有的實作迴圈行為不變，既有測試全部通過。

支援的 AI CLI：作者可為 Claude Code、Codex、Antigravity CLI（Stop hook 觸發，不變）；審查者可為任一既有 harness（含 Pi）。

## Capabilities

### New Capabilities

- `agent-handoff-design-loop`：設計審查迴圈的啟動與重試、作者 Session 接手、審查者的位置、設計階段的派送、輪次與訊息、
  pass 的停點、設計迴圈的清理與歸檔，以及其他指令在設計迴圈中的行為。

### Modified Capabilities

- `agent-crew-launcher`：啟動、覆寫選項、收尾、清理與 `handoff-role` 的 requirement 標明適用於實作迴圈，並寫出設計迴圈的例外；
  清理的完成條件加入設計迴圈（最新為 `review`/`done`/`pass`）與作者 checkout 的乾淨檢查。
- `agent-handoff-routing`：pass 的派送、finish trigger 與首次開啟審查者標明 phase；設計迴圈的 pass 只通知使用者，審查者一律在作者 checkout。
- `agent-handoff-records`：`loop.yaml` 在設計迴圈記錄 `phase`、adopted 的作者與審查者，不含 finish。

## Impact

- 程式：`scripts/handoff/handoff_runtime/`（`commands/start.py`、`commands/route.py`、`route.py`、`commands/cleanup.py`、
  `commands/finish.py`、`commands/role.py`、`commands/doctor.py`、`checks.py`、`model.py`、`hosts/*.py` 新增 `agent_of`／`cwd_of`），
  新增 `commands/design.py`。
- 範本：`template/common/skills/agent-handoff/roles.example.yaml`（新增 `design_review`）。既有專案的 `roles.yaml`
  不會被覆寫，需手動加入該段。
- 測試：`tests/handoff/`（黑箱區段與 `unit/`）。
- 依賴：無新增；Python 3.9 標準函式庫。

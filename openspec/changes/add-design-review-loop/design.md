# Design

## Context

交接迴圈的 runtime 在 `scripts/handoff/handoff_runtime/`：`commands/start.py` 建 worktree、寫 `loop.yaml`、開實作者；
Stop hook `commands/route.py` 讀最新交件單，經純函式 `route.decide` 決定下一步，再用 `to_reviewer`／`to_implementer`／
`to_finish` 透過 host 開 Session 或傳訊；`commands/cleanup.py` 歸檔紀錄、關閉每個角色有紀錄的 Session、移除主 worktree
以外的 loop worktree。

會影響設計的既有事實：

- `handoff-write` 以 `implement` 交件單的數量計算 `round`（沒有時為 1），而且只接受 `implement`／`review`／`finish` 三種角色。
- 各 host 已能傳訊給「不是迴圈開的 Session」：`exists`／`message` 只檢查該 Session 正在跑 `loop.yaml` 記錄的 harness
  （herdr 另比對 native session），`--reviewer-session` 就是這樣運作。
- `route.run` 依 `HC_TERMINAL_ID`、`HERDR_ENV`+`HERDR_PANE_ID`、`CHIRP_SESSION_ID` 辨識停下的 Session。
- `opsx-branch` 把目前的 checkout 切到 `feature/<id>`，所以規劃階段的 checkout 占用該分支。
- `to_reviewer` 第 2 輪起的訊息與 `to_implementer` 的訊息是寫死的實作審查文字。
- cleanup 會關閉每個有 `session` 的角色，並移除不是主 worktree 的 loop worktree。

## Goals / Non-Goals

**Goals:**

- 作者在自己的 Session 內用一個指令開始設計審查，之後的輪次靠交件單與 hook 接力，停點與實作迴圈一致。
- 最大化重用：交件單格式、`handoff-write`、派送結果（delivered／stop／retry）、通知、host 與 harness 都不改。
- 作者的 Session 與 checkout 不屬於迴圈，任何指令都不關閉、不移除它們。

**Non-Goals:**

- Pi 作者、未 commit 的快照審查、把報告發布到 PR、`--then-impl` 以新 worktree 開實作者。
- 改變實作迴圈任何既有行為。

## Decisions

### D1 — 入口：`handoff-start --design`，設計迴圈另成模組

`start.main` 解析 `--design` 與 `--then-impl` 後交給新的 `commands/design.py`（`start_design`）。`--then-impl` 必須搭配
`--design`；`--worktree`、`--impl`、`--finish` 與 `--design` 同時出現時拒絕（v1 不帶入實作迴圈的 override，
實作迴圈一律讀當時的 `roles.yaml`）。`--review`、`--reviewer-session` 照常套用，對象改成 `design_review`。

替代方案：新的 `handoff-design` 入口。這樣要多一個 shim、installer 項目和文件，使用者已決定不採用。

### D2 — `loop.yaml` 的形狀：沿用三個角色區段

```yaml
change: <id>
phase: design
then_impl: true|false
max_rounds: <roles.yaml 的 max_rounds，預設 3>
implementer:            # 作者
  session: <terminal|pane|xirp id>
  worktree: <目前 checkout>
  adopted: true         # 不是迴圈開的：cleanup 不關、不移除
  herdr_session/native_session: <host 需要時>
reviewer:
  session: <空，或 --reviewer-session>
  worktree:
  adopted: true         # 只在 --reviewer-session 時寫入
finish: {}
implement_template:     # 作者：只有 host 與 harness
  host: herdr-app
  harness: claude
review_template:        # 從 roles.yaml 的 design_review 複製（含 override）
  ...
```

設計審查者寫進 `review_template`，所以 `launch.open_role`、`to_reviewer`、`handoff-role review`、Pi 檢查全部不用改。
`model.Loop` 新增 `phase`（缺少時為 `implement`）與 `then_impl`；`RoleState` 新增 `adopted`。

### D3 — 辨識作者

依序：`HC_TERMINAL_ID` → host `herdr-app`；`HERDR_ENV=1` 且有 `HERDR_PANE_ID` → `herdr`（session 用 `herdr.session_choice`）；
`CHIRP_SESSION_ID` → `xirp`。順序與 `route.run` 一致：在 herdr pane 內繼承到的 `CHIRP_SESSION_ID` 不是這個 agent 的。
harness 的判斷方式：依序以 `claude`、`codex`、`agy` 寫入暫存 loop 檔，呼叫該 host 的 `exists`（與 `_reviewer_native`
同一個做法）。恰好一個成立才採用；都不成立或 host 不回報時拒絕。Pi 不在候選內。
herdr 的 `exists` 順便記下的 `native_session` 會寫進 `implementer.native_session`。

替代方案：用 `CLAUDECODE` 等環境變數猜工具。被否決，因為各工具的變數不一致；而且 host 本來就是傳訊時的判斷依據，
用 host 判斷可以保證之後傳訊的檢查一致。

### D4 — 第 1 輪：start 替作者寫交件單，再就地派送

檢查（分支、乾淨、`git cat-file -e HEAD:openspec/changes/<id>`、沒有既有迴圈、`checks.preflight_or_refuse` 檢查
`design_review`，加上 `--then-impl` 時的三個角色）都通過後，依序執行：

1. 寫 `loop.yaml`。
2. 以 `subprocess` 執行 checkout 內已安裝的 `.agents/skills/agent-handoff/scripts/handoff-write --change <id> --role implement --status done --head HEAD`。
3. 呼叫 `route.route_dir(d, root, manual=True, Stop())`。

這樣 `01-implement.yaml`、`round`、`.routed`、通知、retry 都走原本的程式路徑。

步驟 2 或 3 之前失敗時移除 `loop.yaml`，視同沒有啟動。步驟 3 的派送結果和 hook 一樣記錄與通知；retry 由作者之後的
Stop 或 `handoff-route --foreground` 重試。

替代方案：start 直接開審查者，不寫交件單。被否決，因為之後作者的第一筆交件單會被 `handoff-write` 算成 round 1，
輪次會錯位。

### D5 — 派送：`decide` 只在 pass 分支看 phase；訊息依 phase 選字

`route.decide` 在 `verdict == pass` 時，`loop.phase == "design"` 改走兩個新 Step：

- 沒有 `then_impl`：`STOP`，action 為 `user:design-pass`，訊息為「第 N 輪設計審查通過（commit X）。實作需要你的指示」，
  並列出接下來的指令 `handoff-cleanup <id>`、`handoff-start <id>`。
- 有 `then_impl`：`OPEN_IMPL`。

其他分支（head／乾淨檢查、blocked、round limit、unknown）完全共用。`commands/route.py`：

- `to_reviewer` 的訊息文字由 `_review_text(phase, ...)` 產生。design 版：「設計審查，請以 change-design-review 審查 commit…」。
- `to_implementer` 由 `_repair_text(phase, ...)` 產生。design 版包含報告路徑、「修正 planning artifacts、commit（不要 push）」，
  以及兩行完整指令：`<handoff-write> --change <id> --role implement --status done --head HEAD`，和需要使用者決定時的
  `--status blocked --note "<要使用者決定的事>"`。作者沒有拿過範本 prompt，所以指令要寫完整。
- `OPEN_IMPL` 由新的 `to_impl` 處理：先用 D6 的清理函式（`archive_design`）清掉設計迴圈，再以作者的 worktree 呼叫
  `start` 的 `--worktree here` 流程（in-process，`cwd` 參數化，不依賴 PATH）。清理失敗時 outcome 為 `stop`，迴圈原樣保留；
  清理成功但 start 失敗時也是 `stop`，next 為「排除原因後執行 handoff-start <id> --worktree here」。
  `.routed` 在清理時已隨目錄歸檔，所以 log 與通知要在清理之前寫入：`to_impl` 先寫 log，再清理與啟動，最後通知。
  `to_impl` 的清理**不關閉審查者 Session**：這次 hook 就是由它的 Stop 觸發的背景程序，關掉它的 terminal 或 pane 可能連同
  hook 一起中止。通知會列出審查者 Session，請使用者自行關閉。審查 worktree 若為 `new` 照常移除。

### D6 — 清理：`adopted` 決定保留什麼

`cleanup.py`：

- 完成條件依 phase：design 為最新 `review`/`pass`。
- 收集 Session 時跳過 `adopted: true` 的角色。收集要移除的 worktree 時，跳過 `implementer.worktree`（作者的 checkout）。
- design 迴圈歸檔到 `archive/<id>/design/<worktree name>/`。之後的實作迴圈仍歸檔到 `archive/<id>/<worktree name>/`，不會互相覆蓋。
- 作者 checkout 內的 `.agent-handoff/<id>/` 與主 worktree 一樣在歸檔後刪除。

這段抽成 `archive_design(d, yes=True)`，`handoff-cleanup` 與 `to_impl` 共用。

### D7 — 其他指令

- `start`（非 design）：`git.find_loop_dir` 找到的迴圈若是 `phase: design`，拒絕並建議 `handoff-cleanup <id>`。
  這一步排在建 worktree 之前。
- `finish`：`phase: design` 時拒絕。
- `role`：`phase: design` 時只接受 `review`。replace 時的關閉對 `adopted` 的審查者同樣不關（沿用 D6 的判斷）。
- `doctor`：無參數時，`roles.yaml` 有 `design_review` 就加入檢查；有 change 參數時依 `loop.yaml` 的 phase 檢查
  `review_template`（design 迴圈不檢查 finish）。作者沒有範本可檢查，不列入。
- `checks.preflight` 的 `secs` 接受 `design_review`。`model.loop_key_of("design_review")` 回傳 `""`，
  依現有邏輯不會被當成 review 角色的 loop 區段。

### D8 — 範本

`roles.example.yaml` 新增：

```yaml
design_review:
  worktree: shared
  harness: codex
  model: gpt-6.1-sol
  effort: high
  name: "codex - design-review - {change}"
  prompt: "$change-design-review {change}：這是交接迴圈第 {round} 輪的設計審查，受審版本為 commit {head}。報告存到 .agent-handoff/{change}/reviews/；若有上一輪報告，先讀 {report}。結束時依 agent-handoff Skill 以 {handoff_write} --change {change} --role review 記錄結果（--report 指向該報告）。作者由 handoff hook 通知，你不要自己傳訊。{author}"
```

既有的 `roles.yaml` 不會被覆寫，文件說明要手動加入這一段。

### TDD 策略與測試邊界

- **Unit**（`tests/handoff/unit/`，`python3 -I -B`）：`test_route.py` 測 `decide` 的 design pass 兩條分支，以及其他分支與實作迴圈相同；
  `test_model.py` 測 `phase`、`then_impl`、`adopted` 的預設值；新增 `test_design.py` 測作者辨識（環境變數優先序、harness 恰好一個成立、
  Pi 與無 host 拒絕）、參數組合拒絕、訊息文字含必要欄位（報告路徑、handoff 指令），但不斷言措辭。
- **黑箱**（新增 `tests/handoff/design.sh`，沿用 `fakes/` 的假 `hc`／`herdr`／`xirp` 與 `lib.sh`）：在臨時 repo 走完
  start → 01-implement → 開審查者 → review changes-required → 作者收到訊息 → 第 2 輪 → pass。分別驗證 ask 停下，以及
  `--then-impl` 歸檔並開實作者；cleanup 保留作者的 Session 與 worktree；各種拒絕條件不寫檔。
- 既有區段（`start`、`route`、`cleanup`、`finish`、`role`、`doctor`）必須全部維持綠燈，證明實作迴圈不受影響。
- 真實 host 的端到端行為（Herdr app 中 Claude 作者 + Codex 審查者）沒辦法在 CI 自動化。在 tasks 列出可重播的驗收步驟，
  實作後記錄實際結果。

## Risks / Trade-offs

- **`--then-impl` 是事前授權**：依 `docs/openspec-workflow.md`，重大設計變更會讓先前的批准失效。緩解方式：作者的修正訊息要求
  「需要使用者決定時寫 blocked」，作者遇到決策變更時停下；文件說明 `--then-impl` 只適用於使用者接受「審查通過的版本即可實作」的情況。
- **實作者與作者共用 checkout**（`--then-impl`）：兩個 agent 在同一個 worktree，但作者此時應該是閒置的。要分開的話，
  就不帶 `--then-impl`，改為手動清理後把 checkout 切離 `feature/<id>`，再以預設的 `--worktree new` 啟動。
- **作者 checkout 必須保持乾淨**：作者 Session 的每次 Stop 都會觸發 route；有無關的未提交檔案時，交件會被拒絕。
  這與實作迴圈一致，文件註明。
- **交件單角色名為 `implement`**：紀錄中「implement」代表作者，可能造成誤解。這樣換到的是 `handoff-write` 與格式完全不變；
  `loop.yaml` 的 `phase` 足以辨識。
- **既有 `roles.yaml` 缺少 `design_review`**：start 拒絕並指向範例。不自動補，維持「不覆寫使用者設定」。

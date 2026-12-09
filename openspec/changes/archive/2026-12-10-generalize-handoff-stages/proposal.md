## Why

交接迴圈的 workflow 目前只能有 `implement`、`review` 與選用的 `finish` 三個階段，名稱與走向都寫死在 runtime。使用者想在自己的 repo 定義其他流程，例如 `auto-deployment`（`deployment → log`），做不到：`workflows.yaml` 會拒絕其他階段名稱，交件單、路由、通知與各指令也只認這三個名稱。

這是三個依序 change 的第三個。前兩個已經讓交件單改用單一 `status`（`unify-handoff-record-status`），並把任務文字全部移到設定檔（`move-handoff-task-text-to-config`）。這個 change 拿掉階段名稱與數量的限制。

## What Changes

- workflow 可以有 2 到 N 個階段，名稱自訂。`start` 指定第一個階段，每個階段的 `next` 指定完成後交給誰（另一個階段或 `end`）。
- 階段設了 `failure` 就是關卡：它可以記錄 `failure`，工作退回 `failure` 指定的階段。沒設的階段只能記錄 `done` 或 `blocked`。不新增 `kind` 之類的欄位。
- 輪數以階段計算：一個階段的輪次是它自己寫過幾張交件單。交給某個階段前，若它已經跑滿自己的 `max_round`，迴圈停下通知使用者。
- 交件單的 `--role` 接受 workflow 中的任何階段名稱，檔名為 `NN-<階段>.yaml`。
- 任何非起始階段都可以設 `worktree: new` 擁有自己的 worktree。交接時分支跟著工作移到接手階段的 worktree；移不過去時迴圈停下通知使用者，不繞過。
- **BREAKING** 通知改成依結果分三種：交給下一階段、退回、迴圈完成，通知中寫出階段名稱。開關改為 `NOTIFY_HANDOFF_NEXT`、`NOTIFY_HANDOFF_FAILURE`、`NOTIFY_HANDOFF_END`，範本檔名跟著改。「需要你處理」的通知不變。
- **BREAKING** `handoff-start` 的 `--impl`、`--review` 改為 `--set <階段>=<工具:model:effort>`，`--reviewer-session` 改為 `--session <階段>=<session>`。舊選項拒絕並提示新寫法。
- **BREAKING** `handoff-finish` 改成捷徑：在分支目前所在的 worktree 單獨開啟 `closer` 角色並帶入 change 名稱，等同在那裡執行 `handoff-start --role closer --prompt <change>`。它開的角色不屬於迴圈，不寫交件單，也不觸發通知。範例的 `coding-review-flow` 不再有 `finish` 階段。
- **BREAKING** 移除只有收尾階段才有的機制：獨立 worktree 接管分支的專用流程（由通用的「分支跟著工作走」取代）、`blocked` 後由 `handoff-finish` 重送、檢查 change 是否已封存（改寫在 `closer` 角色的 `instructions`）、已移除的 delivery 設定的檢查。
- `handoff-set` 接受任何階段名稱；`--max-round` 與 `--worktree new` 不再限定特定階段。
- 設計審查迴圈與任務迴圈改用通用的階段規則：設計迴圈是起始階段由 starter 擔任的 workflow；任務迴圈執行 workflow 的全部階段。
- **BREAKING** `loop.yaml` 的區段改以階段名稱命名。升級前啟動的迴圈無法由新版 runtime 繼續，要先完成或清理。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `agent-handoff-workflows`：階段的名稱、數量、可用的鍵與檢查規則；迴圈何時完成；起始階段由 starter 擔任的規則；範例檔。
- `agent-handoff-routing`：依階段的 `next`／`failure` 路由；以階段計算輪數上限；單一的交付流程；分支跟著工作移動。
- `agent-handoff-records`：`--role` 接受任何階段名稱；`failure` 只給設了 `failure` 的階段；輪次的算法；`loop.yaml` 的區段。
- `agent-handoff-notifications`：通知種類與開關改成依結果。
- `agent-crew-launcher`：`handoff-start` 的選項；`handoff-set` 適用任何階段；`handoff-finish` 成為捷徑；`handoff-cleanup` 的完成條件；移除收尾專用機制。
- `agent-handoff-design-loop`：設計迴圈以起始階段判定。
- `agent-handoff-task-loop`：任務迴圈可用的 workflow 與執行的階段。
- `agent-handoff-hosts`：角色以階段名稱識別。
- `agent-handoff-antigravity`：Antigravity 的 override 改用 `--set`。
- `agent-handoff-role-start`：`--role` 不能合併使用的選項清單改成新選項。
- `agent-handoff-pi`：一個 worktree 一個 Pi 角色的規則改以階段表述。
- `telegram-notify-hook`、`notify-message-templates`：交接通知的種類、開關與範本名稱。

## Impact

- Runtime：`scripts/handoff/handoff_runtime/` 幾乎每個檔案。`model.py` 的 `Role` enum 移除；`route.py` 的路由判斷改寫；`commands/route.py` 的三個交付函式合併為一個；`commands/finish.py` 大幅縮小；`worktree.py`、`harness.py`、`launch.py`、`hosts/`、`commands/{start,write,role,cleanup,design,doctor}.py` 改以階段名稱運作。
- 通知：`scripts/notify/`（`events.tsv`、`notify_runtime/hook.py`、`config.py`、範本、`telegram.md`）。
- Skill 範本：`agent-handoff` 的 `workflows.example.yaml`、`SKILL.md`。
- 測試：`tests/handoff/` 大部分測試檔與共用工具；`tests/notify/` 的交接通知測試。
- 文件：`docs/agent-handoff/`、`scripts/handoff/README.md`、`docs/notify/telegram.md`、`AGENTS.md`。
- 升級：runtime、通知 hook 與專案 Skill 一起升級；進行中的迴圈先完成或清理；通知的開關與自訂範本改名一次。

## 驗收條件

1. `workflows.yaml` 定義 `auto-deployment`（`deployment → log → end`，兩個階段各用一個角色）後，`handoff-start <分支> --workflow auto-deployment` 可以啟動；`deployment` 寫出 `NN-deployment.yaml` 後工作交給 `log`，`log` 完成後迴圈結束，使用者依序收到「交給下一階段」與「迴圈完成」兩則通知。
2. `log` 設了 `failure: deployment` 並記錄 `failure` 時，工作退回 `deployment`，使用者收到「退回」通知；`deployment` 已跑滿自己的 `max_round` 時，迴圈停下並通知使用者，不再退回。
3. 沒設 `failure` 的階段以 `--status failure` 寫交件單會被拒絕，不寫檔。
4. 範例的 `coding-auto-flow`、`design-review-flow` 與任務迴圈的交件順序、輪數上限的停點、通知的則數與時機與升級前相同。
5. 階段設 `worktree: new` 時，交接後分支在接手階段的 worktree 上；任一方的 worktree 有未提交的變更時迴圈停下並通知，分支留在原處。
6. `handoff-start --impl …` 與 `--review …` 被拒絕，訊息指出 `--set`。
7. runtime 的程式碼不再以 `implement`、`review`、`finish` 這三個字串決定行為。
8. 用真的 Agent 實際跑完 `auto-deployment` 與 `coding-auto-flow` 各一次。

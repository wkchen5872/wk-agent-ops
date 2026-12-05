# Design

## Context

動機與範圍見 `proposal.md`。這裡只記影響做法的現況：

- 流程寫死在 `handoff_runtime/route.py` 的 `decide()`。它是純函式，輸入交件單、`Loop` 與事實，輸出 `Step`。
- `Loop` 從 `loop.yaml` 讀 `max_rounds` 與 `finish.trigger`；`commands/start.py` 啟動時把 `roles.yaml` 的角色區段複製成 `loop.yaml` 的 `<階段>_template`，之後的指令只讀 `loop.yaml`。
- 審查與收尾的 worktree 模式存在 `review_template.worktree`、`finish_template.worktree`，`commands/route.py`、`commands/finish.py`、`commands/role.py`、`harness.py` 都從這裡讀。
- `kvfile` 只支援兩層、一個 key 一行。`loop.yaml`、`roles.yaml`、交件單都用它。
- 開啟審查者、搬移審查 worktree、收尾接手分支、交接前檢查（`HEAD`、工作區乾淨）、Pi 檢查都以 `implement`、`review`、`finish` 三個階段為前提。

使用者確認的原則：現有流程已驗證可行，行為不能變；出狀況時停下通知，不自動繼續；不為少見情況加規則。

## Goals / Non-Goals

**Goals:**

- 流程設定有自己的檔案與名稱，可以選、可以設專案預設。
- 內建兩個 workflow 的行為分別等於現在的 `finish.trigger: ask` 與 `auto`。
- `decide()` 不再讀 `finish_trigger` 與單一的 `max_rounds`，改讀迴圈記錄的階段設定。
- 寫了引擎跑不了的 workflow，在啟動前被拒絕。

**Non-Goals:**

- 不做通用的階段引擎。階段仍是 `implement`、`review`、`finish`，各階段的開啟方式、worktree 規則與交接前檢查不變。
- 不改交件單格式、`handoff-write`、通知種類、hosts。
- 不改 `handoff-role` 的介面與設計審查迴圈的啟動方式。
- `blocked` 的去向、starter、`--role`、`instructions` 改名都不在這次。

## Decisions

### D1 設定檔是 `workflows.yaml`，三層，由 `workflows.py` 自己解析

檔案結構是 workflow、階段、key 三層。新增 `handoff_runtime/workflows.py`：`_tree` 逐行讀檔，`default: <名稱>` 是頂層值，其餘每個頂層 key 是一個 workflow，其下是 `start` 與各階段的 key。缺冒號、同一個 key 寫兩次、縮排不在該層的行都拒絕，所以檢查看到的就是檔案的全部內容（codex-add-handoff-workflows-r01/F-02）。`roles.yaml`、`loop.yaml`、交件單仍由 `kvfile.KV` 讀；`KV` 只改一處：以最後一個點號拆出 key，讓含點號的角色區段名稱（例如 `codex.impl`）讀得到（r01/F-03）。

`max_round` 限定 1 到 40：一個迴圈最多 99 份兩位數編號的交件單，40 輪實作與審查占 80 份，其餘留給 blocked 與收尾（r03/F-07）。writer 拒絕第 100 份交件單。

不採用的做法：每個 workflow 一個檔（使用者要的是一個檔放多個 workflow）；擴充 `kvfile` 成三層（`roles.yaml`、`loop.yaml`、交件單都用它，改動面太大）。

### D2 內建 workflow 寫在程式裡

內建的兩個 workflow 是 `workflows.py` 裡的一個字串常數，內容與 Skill 的 `workflows.example.yaml` 相同（測試比對）。不新增資料檔：`scripts/handoff/install.sh` 只複製 `handoff_runtime` 底下的 `.py`，放成 YAML 檔就要另外改 installer 與安裝測試。專案 installer 不建立 `.agent-handoff/workflows.yaml`。專案有檔案時整份取代內建，不合併。

內建的角色名稱沿用 `implement`、`review`、`finish`，implement 的 `max_round` 是 3（現在 `roles.yaml` 沒寫 `max_rounds` 時的值，也是 `roles.example.yaml` 的值）。現有的 `roles.yaml` 只要刪掉搬走的設定就能用；原本把 `max_rounds` 改成別的值的專案，要在自己的 `workflows.yaml` 設定。

### D3 驗證只接受引擎跑得了的形狀

`workflows.py` 的驗證規則就是 `specs/agent-handoff-workflows` 的「Only the implement, review, and finish shapes are supported」：三個階段都要有，每個階段只接受列出的 key 與值。finish 階段必須存在，所以 `loop.yaml` 一律有 finish 的 template，現有「啟動時記錄 finish 設定」的規格不用改。不符合就丟 `HandoffError`，訊息寫明 workflow、階段、key 與允許的值。`handoff-start` 與 `handoff-doctor` 用同一個函式。

格式本身是通用的（階段、`next`、`failure`），之後放寬驗證就能支援更多形狀，不必改檔案格式。

### D4 `loop.yaml` 記錄 workflow 名稱與階段設定

啟動時寫入：

```yaml
workflow: coding-review-flow
stage_implement:
  next: review
  max_round: 3
stage_review:
  next: end
  failure: implement
stage_finish:
  next: end
```

階段的 `role` 用來決定複製 `roles.yaml` 的哪個區段到 `<階段>_template`；階段的 `worktree` 與 `name` 在複製時寫進該 template（覆蓋角色的 `name`）。這樣 `commands/route.py`、`finish.py`、`role.py`、`harness.py` 讀 `<階段>_template.worktree` 的程式不用改。

`Loop` 新增 `stages`（階段名稱對應 `next`、`failure`、`max_round`），移除 `finish_trigger` 與 `max_rounds` 欄位。

### D5 舊的 `loop.yaml` 讀成等價的階段設定

`loop.yaml` 沒有 `workflow` 時，`Loop.from_kv` 依舊 key 產生階段設定：`max_rounds`（缺少時 3）是 implement 的 `max_round`；`finish.trigger: auto` 是 review 的 `next: finish`，否則 `end`；這是固定的對應，不是猜測，讓升級前啟動的迴圈可以走完。

設計審查迴圈（`phase: design`）的輪數上限固定為 3，寫在 `commands/design.py`，仍以 `max_rounds: 3` 存進它的 `loop.yaml`，所以走同一條讀取路徑。

### D6 `decide()` 的改動限於兩處

- 審查通過：`review` 的 `next` 是 `finish` 時回 `OPEN_FINISH`；是 `end` 時回 `STOP`，action 用新的 `user:pass-end`，訊息說明迴圈完成並給 `handoff-finish` 與 `handoff-cleanup` 指令。設計審查迴圈的分支不變。
- 輪數上限：交給 implement 前比較「交件單 round + 1」與 implement 的 `max_round`；交給 review 前比較「交件單 round」與 review 的 `max_round`（沒寫就不比較）。finish 沒有輪數上限。超過就 `STOP`，action 沿用 `user:round-limit`。現有的非整數處理（`user:invalid-max-rounds`、`user:invalid-round`）保留。

這個比較與現在的 `round >= max_rounds` 對 implement 是同一件事，所以內建 workflow 的行為不變。

### D7 「迴圈完成」是一個純函式

`route.py` 新增 `complete(record, loop)`：最新交件單是審查通過、review 的 `next` 是 `end`，且 `loop.yaml` 沒有記錄收尾 Session；或是 `finish`/`done`。`commands/cleanup.py` 用它取代現在對 `finish`/`done` 的判斷。設計審查迴圈維持原本的判斷。

審查通過後若已用 `handoff-finish` 開啟收尾、收尾還沒寫交件單（`loop.yaml` 已記錄 `finish.session`），迴圈不算完成：一般清理拒絕並說明收尾 Session 仍在進行，直到收尾寫出交件單或使用 `--abandon`（codex-add-handoff-workflows-r01/F-01）。改動前 cleanup 在這個狀態本來就會拒絕，這是維持既有保護。

### D8 `roles.yaml` 的舊設定一律拒絕

`model.py` 現有 `legacy_delivery_check`。在同一處新增搬走設定的檢查：頂層 `max_rounds`、任一角色區段（`design_review` 除外）的 `trigger` 或 `worktree`。訊息寫明 key 與新的位置。`handoff-start`、`handoff-doctor`、`handoff-role` 讀 `roles.yaml` 時都經過它。只檢查 `roles.yaml`，不檢查 `loop.yaml`。

不採用「靜默忽略」：`trigger: auto` 被忽略會讓使用者以為會自動收尾。

### D9 TDD 策略與測試邊界

- 單元測試（`tests/handoff/test_*.py`，不開行程）：`workflows.py` 的解析與驗證；`Loop.from_kv` 的新舊格式；`decide()` 與 `complete()` 的每個分支。
- 案例測試（`tests/handoff/test_*_cases.py`，以 `tests/handoff/fakes/` 的假 CLI 黑箱執行）：`handoff-start` 的 `--workflow`、預設、拒絕情況與 `loop.yaml` 內容；路由的審查通過兩種去向與輪數上限；`handoff-finish` 沒有 finish 階段；`handoff-cleanup` 在審查通過後清理；`handoff-doctor` 的 workflow 檢查。
- 現有測試中用 `finish.trigger`、`--finish`、`roles.yaml` 的 `max_rounds` 或角色 `worktree` 建立情境的，改成用 workflow 建立同一個情境，斷言不放寬。
- 每個 task 先寫會失敗的測試再實作。task 邊界跑 `python3 -I -B tests/handoff/test_all.py`，提交前跑 `tests/run_all.sh`。
- 不測文件與 Skill 的文字內容。

## Risks / Trade-offs

- [現有測試大量以舊設定建立情境，改動面大] → 先改共用測試工具 `tests/handoff/handoffcases.py`、`loopfixture.py` 產生設定的地方，再逐區段修正。
- [使用者升級後 `handoff-start` 因 `roles.yaml` 舊設定被拒絕] → 訊息直接寫出要刪的 key 與新位置；README 有升級步驟。這是一次性的手動修改。
- [開發這個 Change 的迴圈本身跑在已安裝的舊 runtime 上] → 實作期間不執行 `scripts/handoff/install.sh`，測試只用 repo 內的程式與假 CLI。合併後由使用者重新安裝。
- [設計審查迴圈的輪數上限從 `roles.yaml` 的值變成固定 3] → 寫在規格與 README。要更多輪時手動改該迴圈的 `loop.yaml`，與現在調整上限的方式相同。
- [收尾 Session 已由宿主開啟，但沒有記錄進 `loop.yaml`] → 少見的雙重失敗，依使用者原則不加鎖或標記，遇到就停下人工處理（codex-add-handoff-workflows-r01/F-01 殘留，r04）。兩條已知路徑：開啟後寫 `finish.session` 失敗（`handoff-finish` 仍回報開啟）；宿主建立了 Session 但隨後查不到（`handoff-finish` 回報失敗）。這時 `loop.yaml` 不知道有收尾在跑，重跑 `handoff-finish`、Stop hook 重試會再開一個收尾 Session，`handoff-cleanup` 也可能移除收尾仍在用的 worktree。人工復原：發現 `handoff-finish` 或 hook 回報錯誤時，先用宿主指令查看並關閉殘留的收尾 Session（Xirp：`xirp session list`、`xirp session delete <id> --yes`；herdr 與 Herdr app 在對應的 workspace／tab 關閉），再重跑 `handoff-finish` 或執行 `handoff-cleanup`。
- [`coding-review-flow` 的 finish 階段沒有任何 `next` 指向它] → 這是刻意的：它只由 `handoff-finish` 開啟。第一版三個階段都必須存在；「沒有 finish 的 workflow」等有實際需要再放寬。

## Migration Plan

1. 合併後執行 `scripts/handoff/install.sh` 與 `scripts/skills/install.sh`。
2. 每個 repo 的 `.agent-handoff/roles.yaml` 刪除頂層 `max_rounds`、`finish` 的 `trigger`、`review` 與 `finish` 的 `worktree`。
3. 原本用 `trigger: auto` 或 `--finish auto` 的，改用 `--workflow coding-auto-flow`，或複製 `workflows.example.yaml` 後把 `default` 改成它。
4. 原本用 `worktree: new`，或 `max_rounds` 不是 3 的，複製 `workflows.example.yaml` 到 `.agent-handoff/workflows.yaml` 後修改。

升級前啟動的迴圈不需處理。要退回時重新安裝前一版 runtime，並還原 `roles.yaml` 的三個設定。

# Design

## Context

交接迴圈的 runtime 在 `scripts/handoff/handoff_runtime/`：`commands/start.py` 建 worktree、寫 `loop.yaml`、開實作者；
Stop hook `commands/route.py` 讀最新交件單，經純函式 `route.decide` 決定下一步，再用 `to_reviewer`／`to_implementer`／
`to_finish` 透過 host 開 Session 或傳訊；`commands/cleanup.py` 歸檔紀錄、關閉每個角色有紀錄的 Session、移除主 worktree
以外的 loop worktree。

會影響設計的既有事實：

- `handoff-write` 以 `implement` 交件單的數量計算 `round`（`blocked` 也算，沒有時為 1），只接受 `implement`／`review`／`finish`。
  實作迴圈的文件已寫明 blocked 後的交件「計入 `max_rounds`」。
- host 的 `exists` 檢查能力不一致：Herdr app（`hc get` 的 foreground agent）與 herdr（`agent get`）會比對 harness；
  **Xirp 的 `exists` 只看 `xirp session get` 的退出碼**，不比對工具（設計審查 `codex-design-r01/F-03`）。
  Xirp 的 session JSON 有 `currentAgent` 與 `worktreePath`；`hc get --json` 有 `cwd`。
- `route.run` 依 `HC_TERMINAL_ID`、`HERDR_ENV`+`HERDR_PANE_ID`、`CHIRP_SESSION_ID` 辨識停下的 Session。
- `opsx-branch` 把目前的 checkout 切到 `feature/<id>`，所以規劃階段的 checkout 占用該分支，實作迴圈的預設 `--worktree new` 會被拒絕。
- `to_reviewer` 第 2 輪起的訊息與 `to_implementer` 的訊息是寫死的實作審查文字；`reviewer.worktree` 為空時以停下的 worktree 為準。
- cleanup 關閉每個有 `session` 的角色、移除不是主 worktree 的 loop worktree，歸檔以 `cp -R` 合併到固定路徑。

## Goals / Non-Goals

**Goals:**

- 作者在自己的 Session 內用一個指令開始設計審查，之後的輪次靠交件單與 hook 接力，停點與實作迴圈一致。
- 最大化重用：交件單格式、`handoff-write`、派送結果（delivered／stop／retry）、通知、輪次規則、host 與 harness 都不改。
- 作者的 Session 與 checkout 不屬於迴圈，設計迴圈的任何指令都不關閉、不移除它們。

**Non-Goals:**

- pass 後自動接實作迴圈（第 1 輪審查後由使用者決定移除 `--then-impl`；需要時另開 Change）。
- Pi 作者、獨立審查 worktree、迴圈中更換審查者（`handoff-role`）、未 commit 的快照審查、把報告發布到 PR。
- 改變實作迴圈任何既有行為。

## Decisions

### D1 — 入口：`handoff-start --design`，設計迴圈另成模組

`start.main` 解析 `--design` 後交給新的 `commands/design.py`（`start_design`）。與 `--design` 同時出現的 `--worktree`、`--impl`、
`--finish` 在寫入任何檔案前拒絕；`--review`、`--reviewer-session` 套用到 `design_review`。

替代方案：新的 `handoff-design` 入口。這樣要多一個 shim、installer 項目和文件，使用者已決定不採用。

### D2 — `loop.yaml` 的形狀：沿用角色區段，不含 finish

```yaml
change: <id>
phase: design
max_rounds: <roles.yaml 的 max_rounds，預設 3>
implementer:            # 作者
  session: <terminal|pane|xirp id>
  worktree: <作者 checkout>
  adopted: true         # 不是迴圈開的：cleanup 不關
  herdr_session/native_session: <host 需要時>
reviewer:
  session: <空，或 --reviewer-session>
  worktree: <作者 checkout>   # 一律寫入，不靠「空值＝停下的 worktree」
  adopted: true               # 只在 --reviewer-session 時
implement_template:     # 作者：只有 host 與 harness
  host: herdr-app
  harness: claude
review_template:        # 從 roles.yaml 的 design_review 複製（含 override），worktree 必為 shared
  ...
```

設計審查者寫進 `review_template`，所以 `launch.open_role`、`to_reviewer`、Pi 檢查都不用改。`model.Loop` 新增 `phase`
（缺少時為 `implement`）；`RoleState` 新增 `adopted`。沒有 `finish` 區段與 `finish_template`。

### D3 — 辨識作者：以 host 回報 Session 本身的 agent

host 的順序：`HC_TERMINAL_ID` → `herdr-app`；`HERDR_ENV=1` 且有 `HERDR_PANE_ID` → `herdr`（session 用 `herdr.session_choice`）；
`CHIRP_SESSION_ID` → `xirp`。與 `route.run` 一致：herdr pane 內繼承到的 `CHIRP_SESSION_ID` 不是這個 agent 的。

工具的判斷（新增 `hosts/<host>.agent_of(session) -> Optional[str]`，回傳 harness 名稱，無法判斷時為 `None`）：

- `herdr-app`：`hc get --json <term>` 的 foreground agent，沿用 `_runs` 的對照（`claude-code`→`claude` 等）。
- `herdr`：`agent get` 回報的 agent，沿用 `_agent_get` 的對照；同時取得 `native_session`。
- `xirp`：`xirp session get --json` 的 `currentAgent`（`claude`、`codex`）。

結果不是 `claude`、`codex`、`agy` 之一（含 `pi`、未回報、查詢失敗）時拒絕並列出回報值。不再用「三種候選各呼叫一次 `exists`」，
因為 Xirp 的 `exists` 不比對工具，會讓三個候選都成立（F-03）。

替代方案：用 `CLAUDECODE` 等環境變數猜工具。被否決，因為各工具的變數不一致；host 回報也是之後傳訊時比對的依據。

### D4 — 審查者一律在作者的 checkout

`design_review.worktree` 只接受 `shared`（或省略）。`--reviewer-session` 依序檢查（r02 F-04）：不是作者本人的 Session（同 host 且 ID 相同即拒絕）；
以 D3 的 `agent_of(session)` 確認宿主回報的 agent 等於 `design_review.harness`（不用 `exists`，因為 Xirp 的 `exists` 不比對工具；
未回報也拒絕）；再以 `hosts/<host>.cwd_of(session)` 確認工作目錄等於作者 checkout（`realpath` 比較）：Herdr app 用 `hc get` 的 `cwd`、Xirp 用
`worktreePath`；herdr 若 `pane`／`agent get` 不回報目錄，`cwd_of` 回傳 `None`，該 host 的 `--reviewer-session` 一律拒絕
（task 2.3 先確認 herdr 的實際欄位）。這樣審查者的報告與交件單一定寫在作者 checkout，原迴圈找得到（F-04）。

設計迴圈不支援 `handoff-role`。要換審查者時，執行 `handoff-cleanup <id> --abandon --yes` 後重新 `--design`。這樣就不需要處理
舊 adopted Session 的遲到交件與新 Session 的所有權（F-04）。

### D5 — 第 1 輪：start 替作者寫交件單，再就地派送

檢查（分支、乾淨、`git cat-file -e HEAD:openspec/changes/<id>`、任何 worktree 都沒有該 Change 的迴圈、`design_review` 存在且為
`shared`、`checks.preflight_or_refuse` 檢查 `design_review`、作者辨識、`--reviewer-session` 檢查）都通過後，依序執行：

1. 寫 `loop.yaml`。
2. 以 `subprocess` 執行 checkout 內已安裝的 `.agents/skills/agent-handoff/scripts/handoff-write --change <id> --role implement --status done --head HEAD`。
3. 呼叫 `commands.route.route_dir_locked(d, root, manual=True, Stop())`（見下方的鎖；start 已持有鎖，不經會再取鎖的 `route_dir`）。

部分成功的處理（F-06）：

- 步驟 1–2 失敗（含 `handoff-write` 非零結束）：刪除 `.agent-handoff/<id>/` 內本次寫的 `loop.yaml` 與可能已寫的交件單，
  回到沒有啟動的狀態，可直接重跑。
- 步驟 2 成功之後：迴圈保留。步驟 3 的 delivered／stop／retry 與 hook 相同：retry 不寫 `.routed`、發一則注意通知，由
  `handoff-route --foreground` 或作者之後的 Stop 重試；`to_reviewer` 已有「開啟後無法記錄」與「未確認送達」的停點，
  不會重開第二個審查者。
- 重跑 `--design`：D5 的「沒有既有迴圈」檢查會拒絕，訊息提示 `handoff-route --foreground` 與 `handoff-cleanup <id> --abandon`。
- start 與 Stop 重疊（r02 F-06）：作者自己的 Stop 在指令結束後才發生，但同一 checkout 的其他 Session 可能同時觸發 hook，
  現行 `route_dir` 是「讀 `.routed` → 派送 → 寫 `.routed`」，沒有互斥。新增 `worktree.loop_lock(checkout, change)`：
  對 `<checkout>/.agent-handoff/.<change>.lock` 取 `fcntl.flock(LOCK_EX)`（阻塞等待）。鎖檔放在迴圈目錄**外**、永不刪除，
  所以移除並重建迴圈目錄不會換掉鎖（r03 F-01：刪掉再建的同名鎖檔是不同的 inode，舊鎖擋不住）。
  - 拆成兩個入口（r04）：`route_dir_locked(d, ...)` 是現行 `route_dir` 的本體，假設呼叫端已持鎖，開頭先確認 `loop.yaml` 仍存在，
    不存在就返回，存在才讀 `.routed`／`.notified`；`route_dir(d, ...)` 只做「取鎖 → `route_dir_locked` → 釋放」。
    Stop hook 與 `handoff-route --foreground` 經 `run` 呼叫 `route_dir`；design start 已持鎖，直接呼叫 `route_dir_locked`。
    `flock` 綁在開檔描述上，同一程序對同一檔案再開一次取鎖會等待自己，所以不允許巢狀取鎖。
    後到者等前者結束後看到已處理就返回；前者若為 retry（不寫 `.routed`），後到者照常重試一次，與既有 retry 語義相同。
  - design start 從「檢查沒有既有迴圈」到步驟 3 結束都持有作者 checkout 的鎖；cleanup 從讀取 `loop.yaml` 到刪除迴圈目錄都持有它。
    因此 `--abandon` 會等進行中的派送結束，審查者已記入 `loop.yaml` 時照常關閉。
  - 開啟前標記（r05）：`to_reviewer` 在呼叫 host 開啟審查者**之前**，先以 `worktree.loop_set` 寫入 `reviewer.opening: true`；
    寫入失敗就不開啟，outcome 為 retry。**只有** host 回報開啟成功且 `reviewer.session` 已寫入後才清除標記（r06）。
    其他結果（FAILED、UNCONFIRMED、寫入失敗）一律保留標記，通知使用者到宿主確認。記帳上與 retry 相同（r07）：交件單**不寫入 `.routed`**，
    注意通知以 `.notified` 只發一次，所以交件單在使用者處理前一直是待處理的。理由是 host 的 FAILED
    無法區分「確定沒開」與「已送出建立請求、回讀逾時」（Xirp 兩者都回傳 FAILED）。
    標記還在、`reviewer.session` 為空時，`to_reviewer` 不呼叫 host 的 open，以同樣的 retry 記帳返回（`.notified` 已有，不再通知），
    所以 Stop 與手動重試都不會開出第二個審查者，也不會讓交件單被跳過。使用者確認後的恢復（通知與文件寫出完整步驟）：
    - 確定沒開：刪除 `reviewer.opening`，再 `handoff-route --foreground`，恰好開出一個審查者並送出這一輪。
    - 已經開了（已收到首則 prompt）：**依序**把交件單檔名加入 `.routed`、把 Session 寫入 `reviewer.session`、刪除 `reviewer.opening`（r08）。
      先寫 `.routed`，所以任一步之間進來的 Stop 或前景執行都會先看到這筆已處理而返回，不會重送首輪；之後該 Session 寫的 review
      交件單是新的一筆，照常派送。
      之後只處理這個已記錄的 Session，不重送這一輪；它寫的 review 交件單照常派送。
    - 已經開了但不要它：在宿主關閉它，再依「確定沒開」處理。清除失敗只會留下多餘的標記。代價是：設計迴圈開啟審查者失敗時
    不會自動重試，要使用者確認。cleanup（含 `--abandon`）在 `reviewer.opening` 為 true 且 `reviewer.session` 為空時拒絕執行，
    不歸檔、不刪迴圈。訊息列出 `routing.log` 中可找到的 `reviewer:opened-unrecorded:<sid>`（沒有就說明無法得知 Session ID），
    並提示兩種處理：把 Session 寫入 `reviewer.session` 後重跑（cleanup 會關閉它），或到宿主確認並關閉可能開著的審查者後，
    刪除 `reviewer.opening` 再重跑。判斷只靠 `loop.yaml` 中先寫入的標記，不依賴日誌是否寫成功；標記只會讓清理多擋一次，不會漏掉已開啟的審查者。
    實作迴圈不使用這個標記，其清理行為不變。舊的派送在清理或重開後取得鎖時，
    只會看到迴圈已不存在，或看到新迴圈已處理過的狀態。
  - 實作迴圈的 `route_dir` 與 cleanup 同樣使用各 worktree 的鎖，只把可能重疊的操作序列化，不改變單一操作的結果；
    Pi trigger 走同一個 `route_dir`。鎖檔在被忽略的 `.agent-handoff/` 內。

替代方案：start 直接開審查者，不寫交件單。被否決，因為之後作者的第一筆交件單會被 `handoff-write` 算成 round 1，
輪次會錯位。

### D6 — 派送：`decide` 只在 pass 分支看 phase；訊息依 phase 選字

`route.decide` 在 `verdict == pass` 且 `loop.phase == "design"` 時回傳 `STOP`，action 為 `user:design-pass`。
detail 為「第 N 輪設計審查通過（commit X）。實作需要你的指示」；next 為
「handoff-cleanup <id> --yes，再在 <作者 checkout> 執行 handoff-start <id> --worktree here」（F-06：作者 checkout 仍占用分支，預設的
`new` 會被拒絕）。其他分支（head／乾淨檢查、blocked、round limit、unknown）完全共用。

輪次（F-05）：沿用 writer 的規則，round 為作者交件數，`blocked` 計入；上限只在 `changes-required` 時檢查。規格的兩個情境
（有無 blocked）是驗收對照；文件說明 blocked 會占用一輪，必要時提高 `max_rounds`。

`max_rounds` 的語義（r02 F-05）：與實作迴圈相同，只限制 `changes-required` 的**自動退回**；使用者在上限停點決定繼續時，
作者寫的 `implement`/`done`（例如 r3 blocked 後的 r4）照常送審，訊息標第 4 輪；該次審查若再退回，因 4 ≥ 3 仍停給使用者。
規格的三個輪次情境（無 blocked、一次 blocked、上限後繼續）是驗收對照。

`commands/route.py`：

- `to_reviewer` 的訊息由 `_review_text(phase, ...)` 產生，**所有傳訊路徑都用它**，包括 `--reviewer-session` 在第 1 輪收到的訊息
  （現行程式碼裡，已開啟的審查者不論輪次都走同一個傳訊分支，r02 F-04）。design 版：「設計審查，請以 change-design-review 審查 commit…」，
  並列出報告目錄與 handoff-write 指令。
- `to_implementer` 由 `_repair_text(phase, ...)` 產生。design 版包含報告路徑、「修正 planning artifacts、commit（不要 push）」，
  以及兩行完整指令：`<handoff-write> --change <id> --role implement --status done --head HEAD`，和需要使用者決定時的
  `--status blocked --note "<要使用者決定的事>"`。作者沒有拿過範本 prompt，所以指令要寫完整。

### D7 — 清理：`adopted` 決定保留什麼；每次歸檔一個新目錄

`cleanup.py`：

- 完成條件依 phase：design 為最新 `review` 且 `status: done`、`verdict: pass`（F-01）。
- 乾淨檢查涵蓋要移除的 worktree 與作者 checkout（作者 checkout 不乾淨時拒絕，避免刪掉 change 目錄時與未提交工作混在一起）。
- 收集 Session 時跳過 `adopted: true` 的角色；不移除作者 checkout（設計迴圈沒有其他 worktree）。
- 作者 checkout 內只移除迴圈寫入、內容仍與寫入時相同的 `.pi/settings.json`（既有的 `owned_file` 規則），
  使用者原有或改過的設定保留（r02 F-01）。
- 順序（r02 F-01）：持有鎖 → 完成條件與乾淨檢查 → 移除迴圈擁有的 Pi 設定 → 選定並記錄歸檔目錄 → 複製紀錄 → 關閉審查者 → 刪除迴圈目錄。
  Pi 設定刪除失敗時以非零結束並列出檔案，其餘都不做；不用會吞掉錯誤的 `harness.cleanup_files`，改用新的
  `harness.remove_owned_files(...)`，刪除失敗時拋出 `HandoffError`（`cleanup_files` 的既有呼叫端不變）。
- 歸檔目的地為 `archive/<id>/design-NN/<worktree name>/`，`NN` 從 01 起取第一個不存在的編號（`os.mkdir`，已存在就取下一號），
  不與既有歸檔合併（F-07）。選定後先寫入 `loop.yaml` 的 `archive: design-NN` 再複製；重跑時讀到這個值就沿用同一目錄，
  所以關閉審查者失敗後重跑不會產生第二份歸檔。實作迴圈的歸檔路徑不變。
- 歸檔完成後刪除作者 checkout 內的 `.agent-handoff/<id>/`。
- 保留承諾只涵蓋設計迴圈。之後以 `--worktree here` 在 linked worktree 啟動的實作迴圈，清理時依既有規則移除該 worktree
  （分支保留）；文件註明這一點（F-07）。

### D8 — 其他指令

- `start`（非 design）：任一 worktree 找到該 Change 的 `phase: design` 迴圈時拒絕，並建議 `handoff-cleanup <id>`。
  檢查用新的 `git.find_any_loop(change)`（`find_loop_dir` 依 `implementer.worktree` 回到作者 checkout，同樣可用）；這一步排在建 worktree 之前。
- `finish`：`phase: design` 時拒絕。
- `role`：`phase: design` 時拒絕所有角色，不改檔、不開關 Session。
- `doctor`：無參數時，`roles.yaml` 有 `design_review` 就加入檢查；有 change 參數時依 `loop.yaml` 的 phase 只檢查 `review_template`。
- `checks.preflight` 的 `secs` 接受 `design_review`。`model.loop_key_of("design_review")` 回傳 `""`，
  依現有邏輯不會被當成 review 角色的 loop 區段。

### D9 — 範本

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

- **Unit**（`tests/handoff/unit/`，`python3 -I -B`）：`test_route.py` 測 `decide` 的 design pass 分支與 next 指令，以及其他分支與實作迴圈相同；
  `test_model.py` 測 `phase`、`adopted` 的預設值；新增 `test_design.py` 測作者辨識（環境變數優先序；各 host 的 `agent_of`
  以**現行 adapter 的 CLI 回應**重播，Xirp 以真實欄位 `currentAgent` 驗證，不在假 host 加入現行 adapter 沒有的比對）、
  `cwd_of` 不符或不回報時拒絕、參數組合拒絕、訊息含必要欄位（報告路徑、handoff 指令），但不斷言措辭。
- **黑箱**（新增 `tests/handoff/design.sh`，沿用 `fakes/` 的假 `hc`／`herdr`／`xirp` 與 `lib.sh`）：在臨時 repo 走完
  start → 01-implement → 開審查者 → changes-required → 作者收到訊息 → 第 2 輪 → pass 通知；有無 blocked 的輪次對照；
  start 的部分成功與重跑；cleanup 保留作者 Session 與 checkout、`design-01`／`design-02` 不互相覆寫；各拒絕條件不寫檔。
- 既有區段（`start`、`route`、`cleanup`、`finish`、`role`、`doctor`）必須全部維持綠燈，證明實作迴圈不受影響。
- 真實 host 的端到端行為無法在 CI 自動化，tasks 列出可重播的驗收步驟，實作後記錄實際結果。

## Risks / Trade-offs

- **pass 後要手動開始實作**：比自動接續多一個步驟，但授權、版本對應與部分失敗都交給使用者當下判斷，runtime 不需要猜。
- **實作者與作者共用 checkout**（照通知的 `--worktree here`）：兩個 agent 在同一個 worktree，作者此時應該是閒置的。要分開的話，
  清理後把 checkout 切離 `feature/<id>`，再以預設的 `--worktree new` 啟動。
- **作者 checkout 必須保持乾淨**：作者 Session 的每次 Stop 都會觸發 route；有無關的未提交檔案時，交件會被拒絕。與實作迴圈一致，文件註明。
- **blocked 占用輪次、上限只擋自動退回**：與實作迴圈相同的規則。`max_rounds: 3` 遇到一次 blocked，自動流程最多送出兩次審查；
  在上限停下後由使用者決定是否讓作者繼續交件，之後的送審輪號會超過 `max_rounds`。保持一致，不另立規則。
- **派送加鎖**：`route_dir` 的鎖也作用於實作迴圈。阻塞的鎖只在兩個 hook 同時處理同一迴圈時等待；hook 本來就在背景執行，不會拖慢 agent。
- **交件單角色名為 `implement`**：紀錄中「implement」代表作者，可能造成誤解。這樣換到的是 `handoff-write` 與格式完全不變；
  `loop.yaml` 的 `phase` 足以辨識。
- **既有 `roles.yaml` 缺少 `design_review`**：start 拒絕並指向範例。不自動補，維持「不覆寫使用者設定」。
- **herdr 的 `--reviewer-session`**：若 herdr 不回報 pane 目錄，這個組合不可用，只能讓迴圈開新的審查者。

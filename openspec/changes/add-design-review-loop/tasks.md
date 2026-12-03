# Tasks

## 1. 設計迴圈的資料與派送決策

- [ ] 1.1 `model.py`：`Loop` 新增 `phase`（缺少時為 `implement`）；`RoleState` 新增 `adopted`（design D2）。
  `route.decide` 在 `phase: design` 的 `pass` 回傳 `STOP user:design-pass`，next 含 `handoff-cleanup <id> --yes` 與
  `handoff-start <id> --worktree here`（design D6）；其他分支不分 phase。
  - 測試要求：先寫失敗測試（`unit/test_model.py`、`unit/test_route.py`）：舊的 `loop.yaml` 讀成 `implement`、`adopted` 預設 false；
    design 迴圈的 pass 得到 `user:design-pass` 且 next 含兩個指令；design 迴圈的 blocked、round limit、unclean head、
    `review/blocked` 帶 `pass` 與實作迴圈得到相同的 Decision；實作迴圈的 pass 仍依 `finish.trigger`。

## 2. 啟動設計迴圈

- [ ] 2.1 各 host 新增 `agent_of(session)`（design D3）：Herdr app 讀 `hc get` 的 foreground agent、herdr 讀 `agent get`（並取得 native session）、
  Xirp 讀 `xirp session get --json` 的 `currentAgent`；`commands/design.py` 依環境變數選 host，結果須為 `claude`、`codex`、`agy` 之一。
  - 測試要求：先寫失敗測試（`unit/test_design.py`）：以現行 adapter 對應的 CLI 回應重播（假 `xirp` 只回傳真實欄位，不加入候選比對）：
    Xirp `currentAgent: codex` → `codex`；Xirp 查詢失敗、`currentAgent` 缺少或為 `pi` → 拒絕並列出回報值；
    `HC_TERMINAL_ID` 優先於 `CHIRP_SESSION_ID`；`HERDR_ENV=1` 但沒有 pane 時不視為 herdr；沒有任何 host 時拒絕。
- [ ] 2.2 `start.main` 解析 `--design` 並交給 `start_design`（design D1、D5）：拒絕 `--worktree`／`--impl`／`--finish`；
  依序檢查分支、乾淨、`HEAD` 有 Change、任何 worktree 都沒有該 Change 的迴圈、`design_review` 存在且為 `shared`、preflight、作者辨識。
  通過後寫 `loop.yaml`（D2 的形狀，`reviewer.worktree` 寫入作者 checkout），執行 checkout 內的 `handoff-write`，再以
  `route_dir_locked(..., manual=True)` 派送（start 持鎖，design D5）；步驟 1–2 失敗時刪除本次寫入的檔案。`--help` 列出新選項。
  - 測試要求：先寫失敗的黑箱測試（新增 `tests/handoff/design.sh`，接進 `tests/test_agent_handoff.sh`）：在假 `hc` 的 terminal 內執行
    → `loop.yaml` 有 `phase: design`、作者 terminal、`adopted: true`、`review_template`、沒有 finish；`01-implement.yaml` 的 head 等於 `HEAD`；
    假 `herdr-app` 在作者 checkout 開出審查者，prompt 含 `change-design-review`、commit 與報告目錄。每個拒絕條件（無 host、錯誤分支、未提交、
    Change 未 commit、缺 `design_review`、`design_review.worktree: new`、已有迴圈、`--design --worktree here`、`--design --impl …`）
    各一案，皆不留下 `.agent-handoff/<id>/` 的檔案、不呼叫假 host 的 open。
  - 部分成功：假 `handoff-write` 失敗 → 沒有殘留檔案，修正後重跑成功並從 round 1 開始；假 host open 失敗 → `01-implement.yaml` 保留且未寫入
    `.routed`，通知一則；重跑 `--design` 拒絕並列出 `handoff-route --foreground` 與 `--abandon`；刪除 `reviewer.opening` 後 `handoff-route --foreground` 重試恰好開出一個審查者。
- [ ] 2.4 新增 `worktree.loop_lock(checkout, change)`（`<checkout>/.agent-handoff/.<change>.lock`，不隨迴圈刪除）；`route_dir` 整段持有它，
  取得後先確認 `loop.yaml` 仍存在，鎖內才讀 `.routed`／`.notified`；design start 與 cleanup 也持有同一把鎖（design D5、D7）。
  - 測試要求：先寫失敗測試（`unit/test_route_cmd.py`）：兩個執行緒對同一迴圈呼叫 `route_dir`，替身 host 的 open 在第一個呼叫內同步阻塞，
    讓第二個在前者寫 `.routed` 前進入 → 修改前 open 被呼叫兩次（Red），修改後恰一次、`.routed` 只有一行；實作迴圈中第一個呼叫傳訊給審查者失敗（retry）時，
    第二個呼叫再試一次（設計迴圈的開啟失敗改由下方的開啟標記處理）。替身 host 的 open 阻塞在「已開始開啟、尚未記錄 Session」時執行 `cleanup --abandon --yes` →
    cleanup 等到審查者記入後才關閉它並歸檔，替身 host 沒有留下未關閉的 Session；派送等鎖期間迴圈被清理並以同一 Change 重開 →
    舊派送不寫入新迴圈的檔案。以真實 `flock` 與替身 host 從 `handoff-start --design` 端到端執行 → 指令在 10 秒內結束、第 1 輪恰派送一次
    （修改前若 start 呼叫會取鎖的 `route_dir` 則逾時，作為 Red）；替身 host 確認開啟但 `loop.yaml` 寫入失敗（`reviewer:opened-unrecorded`）後
    執行 `cleanup --abandon --yes` → 非零結束、列出該 Session、沒有歸檔也沒有刪除迴圈；把 Session 寫入 `reviewer.session` 後重跑 → 關閉該 Session 並完成清理。
    `reviewer.session` 與 `routing.log` 同時寫入失敗（替身讓兩者回傳權限錯誤）→ `reviewer.opening` 仍為 true，`cleanup --abandon --yes` 非零結束、
    說明無法得知 Session ID、迴圈保留；刪除 `reviewer.opening` 後重跑 → 完成清理。`reviewer.opening` 寫入失敗 → 沒有呼叫 host 的 open、outcome 為 retry；
    正常開啟並記錄後，`reviewer.opening` 已清除、cleanup 照常關閉審查者。替身 host 開啟回傳 FAILED → 標記保留、交件單不在 `.routed`、通知一則；
    之後的 Stop 與 `handoff-route --foreground` 都不呼叫 open、不再通知、交件單仍不在 `.routed`；替身 Xirp「建立成功、回讀逾時、之後查得到 Session」→ 標記保留，
    依恢復步驟（先把交件單加入 `.routed`，再寫入 `reviewer.session`，最後刪除標記），並在每兩步之間各插入一次 `route_dir` → 都不傳訊、不開啟；完成後 → 前景執行不再開啟或傳訊，該 Session 寫的 review 交件單派送給作者，
    cleanup 只關閉這一個，沒有第二個 Session；確定沒開的對照：同一筆 `01-implement.yaml` 在刪除標記後 `handoff-route --foreground`
    恰好開出一個審查者並寫入 `.routed`。雙重寫入失敗的復原：先以替身宿主關閉該審查者、再刪除標記，cleanup 完成。
    既有 `route.sh`、`pi.sh`、`cleanup.sh` 全部通過。
- [ ] 2.3 `--reviewer-session`（design D4）：拒絕作者本人的 Session；以 `agent_of` 核對宿主回報的 agent 等於 `design_review.harness`；
  各 host 新增 `cwd_of(session)`（Herdr app 讀 `hc get` 的 `cwd`、Xirp 讀 `worktreePath`；herdr 先查明 `herdr pane`／`agent get` 是否回報目錄，
  沒有就回傳 `None`）；目錄與作者 checkout 不同或無法判斷時拒絕。
  - 測試要求：先寫失敗測試：審查工具為 Codex 時，作者 checkout 內的 Claude Session、未回報 agent 的 Session、作者本人的 Session（Xirp 與 Herdr app 各一）
    → 拒絕、不寫檔；Herdr app terminal 的 `cwd` 是其他 worktree → 拒絕並列出兩個目錄；同 checkout 的另一個 Codex Session →
    接受，第 1 輪訊息含 `change-design-review`、commit、報告目錄與 handoff-write 指令，之後在作者 checkout 寫的 review 交件單由 hook 派送給作者；
    `cwd_of` 回傳 `None` 的 host → 拒絕。

## 3. 設計迴圈的訊息與輪次

- [ ] 3.1 `commands/route.py`：`to_reviewer` 第 2 輪起的訊息與 `to_implementer` 的訊息依 phase 產生（design D6）；
  design 版的修正訊息含報告絕對路徑，以及 `implement`/`done` 與 `blocked --note` 兩個完整的 `handoff-write` 指令。
  - 測試要求：先寫失敗測試（`unit/test_route_cmd.py` 與 `design.sh`）：changes-required 後作者收到的訊息含報告絕對路徑、handoff-write 路徑、
    `--role implement` 與 `--status blocked`；`--reviewer-session` 第 1 輪與第 2 次審查的訊息都含 `change-design-review`，第 2 次另含上一份報告路徑。只斷言欄位存在，不斷言措辭。
    實作迴圈的訊息與修改前逐字相同（以既有 `route.sh` 為準）。
  - 輪次對照（`design.sh`，`max_rounds: 3`，交件單以已安裝的 writer 寫入）：無 blocked → 審查訊息為第 1、2、3 輪，第三次 changes-required 後停下；
    r1 changes-required → 作者 blocked（r2）→ 通知含 note、審查者未收到訊息 → 作者 done（r3）→ 審查者收到第 3 輪 → changes-required 後停下（共兩次審查）；
    `max_rounds: 4` 同一序列 → 第 3 輪 changes-required 後作者收到修正訊息；`max_rounds: 3`，r1、r2 都退回 → 作者 blocked（r3）→ 停下 →
    作者 done（r4）→ 審查者收到第 4 輪（第三次審查）→ changes-required 後停下、作者未收到訊息。

## 4. 清理

- [ ] 4.1 `cleanup.py`（design D7）：design 迴圈的完成條件為最新 `review`/`done`/`pass`；乾淨檢查涵蓋作者 checkout；跳過 `adopted` 角色的 Session；
  不移除作者 checkout；歸檔到新的 `archive/<id>/design-NN/`；歸檔後刪除作者 checkout 內的 `.agent-handoff/<id>/`。
  - 測試要求：先寫失敗測試（`unit/test_cleanup.py`、`design.sh`）：最新為 changes-required，或 `review/blocked` 帶 `pass` → 拒絕；
    作者 checkout 有未提交檔案 → 拒絕、沒有歸檔、沒有關閉 Session；pass 後 `--yes`：作者在 linked worktree 時 worktree 仍在、
    作者 terminal 未被關閉、審查者 terminal 被關閉、紀錄在 `design-01/`；`--reviewer-session` 的審查者不關；
    同一 Change 第二次設計迴圈清理後 `design-01/` 逐位元組不變、`design-02/` 有自己的 `01-implement.yaml` 與報告；
    Pi 審查者：linked 作者 checkout 中，第一次設計迴圈清理後迴圈寫的 `.pi/settings.json` 已移除，第二次以不同 Pi model 啟動成功並在清理後同樣移除；
    迴圈前就存在或被使用者改過的 `.pi/settings.json` 保留；迴圈擁有的設定無法刪除（目錄設為唯讀）→ 非零結束並列出檔案、
    沒有歸檔、沒有關閉 Session、迴圈保留，恢復權限後重跑成功；歸檔後關閉審查者失敗 → 重跑沿用 `loop.yaml` 記錄的 `design-01/`、
    沒有 `design-02/`；`--abandon --yes` 只關閉迴圈開的審查者；
    實作迴圈的清理結果與修改前相同。

## 5. 其他指令在設計迴圈中的行為

- [ ] 5.1 `start`（非 design）遇到 design 迴圈時拒絕並建議 `handoff-cleanup`；`finish` 拒絕；`role` 拒絕所有角色；
  `doctor` 無參數時檢查 `design_review`，有 change 時依 phase 只檢查 review（design D8）。
  - 測試要求：先寫失敗測試（`unit/test_start.py`、`test_finish.py`、`test_role.py`，`doctor.sh`）：上述每個行為一案，且 `loop.yaml` 不變、
    沒有開關 Session；沒有 `design_review` 的 `roles.yaml` 時 doctor 的輸出與修改前相同。

## 6. 範本與文件

- [ ] 6.1 `roles.example.yaml` 新增 `design_review`（design D9），並說明既有 `roles.yaml` 要手動加入；
  `docs/agent-handoff/README.md` 新增「設計審查迴圈」一節（指令、流程、blocked 占用輪次、pass 後的 cleanup 與 `--worktree here`、
  換審查者要重開迴圈、實作迴圈清理會移除 linked worktree）；`architecture.md` 的派送表加上 design phase；
  `configure.md` 說明 `design_review` 與 `loop.yaml` 的 `phase`／`adopted`；`scripts/handoff/README.md` 加上 `commands/design.py` 與 host 的
  `agent_of`／`cwd_of`。文件依 `docs/okf-conventions.md` 撰寫；流程圖若需更新，用 SVG 放在 `docs/agent-handoff/diagrams/`。
  - 測試要求：非行為變更；執行 `bash tests/test_agent_handoff.sh skill` 與文件連結檢查，並以 `handoff-doctor` 讀取新範本，結果為 `ok role design_review`。

## 7. 驗收

- [ ] 7.1 執行完整測試 `bash tests/run_all.sh`，以及 `openspec validate add-design-review-loop --strict`。
  - 測試要求：全部通過。
- [ ] 7.2 真實環境驗收（無法自動化：需要真實的 Herdr app、Xirp、Claude Code 與 Codex）。先執行 `bash scripts/handoff/install.sh`、
  `bash scripts/skills/install.sh`，並在 `roles.yaml` 加入 `design_review`。用一個測試用的 Change 依序確認，並在 Work Item 記錄實際結果：
  1. 在 Herdr app 的 Claude Session（`feature/<id>`、乾淨）請作者執行 `handoff-start <id> --design` → 在同一 checkout 開出 Codex 審查者，開始設計審查。
  2. 審查回 changes-required → Claude Session 收到含報告路徑與兩個指令的訊息，修正、commit 並交件 → Codex 收到下一輪。
  3. 讓作者以 blocked 停下 → 收到 Telegram「需要你處理」；回覆決定後作者交件 → 迴圈接續，輪號依 blocked 計入。
  4. pass → 只收到通知，內容含 cleanup 與 `--worktree here` 指令；執行 `handoff-cleanup <id> --yes` → Claude Session 與 checkout 仍在、
     Codex tab 已關閉、紀錄在 `archive/<id>/design-01/`。
  5. 在 Xirp 管理的 Codex Session 重做步驟 1 → `loop.yaml` 記錄 host `xirp`、harness `codex`。

# Tasks

## 1. 設計迴圈的資料與派送決策

- [ ] 1.1 `model.py`：`Loop` 新增 `phase`（缺少時為 `implement`）與 `then_impl`（`true` 才成立）；`RoleState` 新增 `adopted`（design D2）。
  `route.decide` 在 `phase: design` 的 `pass` 改走 `STOP user:design-pass`（沒有 `then_impl`）或新的 `Step.OPEN_IMPL`（design D5）；
  其他分支不分 phase。
  - 測試要求：先寫失敗測試（`unit/test_model.py`、`unit/test_route.py`）：舊的 `loop.yaml` 讀成 `implement`；
    design 迴圈的 pass 在有、無 `then_impl` 時各得預期的 Step 與 action；design 迴圈的 blocked、round limit、unclean head
    與實作迴圈得到相同的 Decision；實作迴圈的 pass 仍依 `finish.trigger`。

## 2. 啟動設計迴圈

- [ ] 2.1 新增 `commands/design.py` 的作者辨識（design D3）：從環境變數決定 host 與 session，以 host 的 `exists` 從
  `claude`、`codex`、`agy` 中找出恰好一個 harness；herdr 的 native session 一起取得。
  - 測試要求：先寫失敗測試（`unit/test_design.py`，用假 host 模組）：`HC_TERMINAL_ID` 優先於 `CHIRP_SESSION_ID`；
    `HERDR_ENV=1` 但沒有 pane 時不視為 herdr；沒有任何 host 時拒絕；兩個 harness 同時成立或都不成立時拒絕；harness 不會是 `pi`。
- [ ] 2.2 `start.main` 解析 `--design`、`--then-impl` 並交給 `start_design`（design D1、D4）：拒絕不合法的參數組合；
  依序檢查分支、乾淨、`HEAD` 有 Change、沒有既有迴圈、`roles.yaml` 有 `design_review`、preflight（加上 `--then-impl` 時含三個角色）。
  通過後寫 `loop.yaml`（D2 的形狀，`--review` 套到 `design_review`，`--reviewer-session` 寫入 `adopted`），執行 checkout 內的
  `handoff-write`，再以 `route_dir(..., manual=True)` 派送。寫交件單或派送前失敗時移除 `loop.yaml`。`--help` 列出新選項。
  - 測試要求：先寫失敗的黑箱測試（新增 `tests/handoff/design.sh`，接進 `tests/test_agent_handoff.sh`）：在假 `hc` 的 terminal 內執行
    → `loop.yaml` 有 `phase: design`、作者 terminal、`adopted: true`、從 `design_review` 複製的 `review_template`；
    `01-implement.yaml` 的 head 等於 `HEAD`；假 `herdr-app` 開出審查者，prompt 含 `change-design-review`、commit 與報告目錄；
    使用 `--reviewer-session` 時改為傳訊，不開新的 Session。每個拒絕條件（無 host、錯誤分支、未提交、Change 未 commit、
    缺 `design_review`、已有迴圈、`--design --worktree new`、單獨 `--then-impl`）各一案，皆不寫 `.agent-handoff/<id>/`、不呼叫假 host 的 open。

## 3. 設計迴圈的訊息

- [ ] 3.1 `commands/route.py`：`to_reviewer` 第 2 輪起的訊息與 `to_implementer` 的訊息依 phase 產生（design D5）；
  design 版的修正訊息含報告絕對路徑，以及 `implement`/`done` 與 `blocked --note` 兩個完整的 `handoff-write` 指令。
  - 測試要求：先寫失敗測試（`unit/test_route_cmd.py` 與 `design.sh`）：檢查 changes-required 後作者收到的訊息包含報告的絕對路徑和
    handoff-write 的路徑，也包含 `--role implement`、`--status blocked`；第 2 輪審查者的訊息含 `change-design-review` 與第 1 輪報告路徑。
    只斷言這些欄位存在，不斷言措辭。實作迴圈的訊息與修改前逐字相同（以既有 `route.sh` 為準）。
  - 黑箱另測：作者寫 `blocked` → 通知含 note、審查者沒有收到訊息；作者再 commit 並寫 `done` → 審查者收到第 3 輪；
    達 `max_rounds` 時停下。

## 4. 清理與 `--then-impl`

- [ ] 4.1 `cleanup.py`：完成條件依 phase；跳過 `adopted` 角色的 Session 與作者的 worktree；design 迴圈歸檔到 `archive/<id>/design/`；
  抽出 `archive_design` 供 hook 共用（design D6）。
  - 測試要求：先寫失敗測試（`unit/test_cleanup.py`、`cleanup.sh` 或 `design.sh`）：design 迴圈最新為 changes-required 時拒絕；
    pass 後 `--yes`：作者在 linked worktree 時 worktree 仍在、作者的 terminal 沒有被關閉、審查者 terminal 有被關閉、紀錄在
    `archive/<id>/design/`；`--reviewer-session` 的審查者不關；實作迴圈的清理結果與修改前相同。
- [ ] 4.2 `to_impl`（design D5）：先寫 routing log，再以 `archive_design` 清理（不關閉觸發的審查者），以 `--worktree here` 的流程
  在作者的 checkout 啟動實作迴圈，最後通知；任一步失敗都是 `stop`，並附上原因與下一步要執行的指令。
  - 測試要求：先寫失敗的黑箱測試（`design.sh`）：`--then-impl` 的 pass → 設計紀錄已歸檔、作者 checkout 有實作迴圈的 `loop.yaml`、
    假 host 開出實作者、審查者 terminal 未被關閉且出現在通知裡；實作的 preflight 失敗時 → 設計迴圈已歸檔、
    通知含 `handoff-start <id> --worktree here`、沒有開出實作者。

## 5. 其他指令在設計迴圈中的行為

- [ ] 5.1 `start`（非 design）遇到 design 迴圈時拒絕並建議 `handoff-cleanup`；`finish` 拒絕；`role` 只接受 `review`，
  replace 時不關閉 `adopted` 的審查者；`doctor` 無參數時檢查 `design_review`，有 change 時依 phase 選擇要檢查的角色（design D7）。
  - 測試要求：先寫失敗測試（`unit/test_start.py`、`test_finish.py`、`test_role.py`，`doctor.sh`）：上述每個行為一案；
    沒有 `design_review` 的 `roles.yaml` 時 doctor 的輸出與修改前相同。

## 6. 範本與文件

- [ ] 6.1 `roles.example.yaml` 新增 `design_review`（design D8），並說明既有 `roles.yaml` 要手動加入；
  `docs/agent-handoff/README.md` 新增「設計審查迴圈」一節（指令、流程、`--then-impl` 的授權含義、清理）；`architecture.md` 的派送表加上 design phase；
  `configure.md` 說明 `design_review` 與 `loop.yaml` 的 `phase`／`adopted`；`scripts/handoff/README.md` 加上 `commands/design.py` 的位置。
  文件依 `docs/okf-conventions.md` 撰寫；流程圖若需更新，用 SVG 放在 `docs/agent-handoff/diagrams/`。
  - 測試要求：非行為變更；執行 `bash tests/test_agent_handoff.sh skill`（範本可被解析）與文件連結檢查，並以 `handoff-doctor` 讀取新範本，結果為 `ok role design_review`。

## 7. 驗收

- [ ] 7.1 執行完整測試 `bash tests/run_all.sh`，以及 `openspec validate add-design-review-loop --strict`。
  - 測試要求：全部通過。
- [ ] 7.2 真實環境驗收（無法自動化：需要真實的 Herdr app、Claude Code 與 Codex）。先執行 `bash scripts/handoff/install.sh`、
  `bash scripts/skills/install.sh`，並在 `roles.yaml` 加入 `design_review`。用一個測試用的 Change 依序確認以下結果，並在 Work Item 記錄實際結果：
  1. 在 Herdr app 的 Claude Session（`feature/<id>`、乾淨）請作者執行 `handoff-start <id> --design` → 開出 Codex 審查者 tab，開始設計審查。
  2. 審查回 changes-required → Claude Session 收到含報告路徑的訊息，修正、commit 並交件 → Codex 收到第 2 輪。
  3. 讓作者以 blocked 停下 → 收到 Telegram「需要你處理」；回覆決定後作者交件 → 迴圈接續。
  4. pass（沒有 `--then-impl`）→ 只收到通知；執行 `handoff-cleanup <id> --yes` → Claude Session 仍在、Codex tab 已關閉。
  5. 另一次帶 `--then-impl` → pass 後設計紀錄已歸檔，實作者在同一 checkout 開啟並開始 `openspec-apply-change`。

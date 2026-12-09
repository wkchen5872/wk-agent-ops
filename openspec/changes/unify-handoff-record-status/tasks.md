# Tasks

每個 task 依 `docs/agent-protocol.md` §4 執行：先寫會失敗的測試並記錄 Red，再實作到通過。「測試要求」寫明該 task 的 focused test；每個 task 結束時 `python3 -I -B tests/handoff/test_all.py` 必須通過。

## 1. 讀取端同時讀懂新舊格式

- [x] 1.1 `model.Record` 移除 `verdict` 欄位並依 design D2 讀出單一 `status`；同一個 task 內把所有讀結果的程式改用它：`route.decide()`（design D4）、`commands/route.py`、`commands/finish.py`、`commands/cleanup.py`、`commands/role.py`（`handoff-set` 顯示的最新交件單狀態改成 `role/status`）。測試要求：Red 用直接放進迴圈目錄的新格式交件單取得（`test_model.py`、`test_route.py` 的 `review`/`failure`、`review`/`done`、`blocked`；`test_finish_cases.py`、`test_cleanup_cases.py`、`test_set_cases.py` 各一例新格式的通過或退回）。舊格式三列對應、`status: blocked` 搭配 `verdict: pass`、未知 verdict 仍停在 `user:unknown-record` 且不可收尾與清理，列為相容性回歸（現在就通過，不算 Red）。
- [x] 1.2 找上一輪報告時只看 `review` 交件單，並跳過沒有 `report` 的（design D5）。測試要求：`tests/handoff/test_route_cmd.py` 加三例：較新的審查沒有報告時取較舊那張的報告；沒有任何審查附報告時不列上一輪報告；`implement` 交件單附的報告不被選為上一輪報告。
- [x] 1.3 `handoff-cleanup` 歸檔每一張交件單附的報告（design D9）。測試要求：`test_cleanup_cases.py` 加一例：`finish` 交件單附一份在迴圈目錄以外、worktree 以內的檔案，清理後歸檔中有內容相同的檔案；先確認現在的程式漏掉它（Red）。

## 2. writer 與 runtime 內的文字

- [x] 2.1 `commands/write.py` 套用 design D3 的規則並更新 `USAGE`。同一個 task 內改掉 runtime 自己會產生或要求角色執行的 `handoff-write` 呼叫：`commands/design.py` 替作者寫第 1 輪交件單時帶 note；`prompts.py` 的內建任務與 `commands/route.py` 的後續訊息（含設計退回訊息的 done 與 blocked 兩條指令）改成新參數，範例帶 `--note`，審查相關文字說明結論對應的 `--status`，移除 `--verdict`（design D6）。並把 `tests/handoff/handoffcases.py`、`loopfixture.py` 及各 case 檔寫交件單的呼叫改成新參數。測試要求：`test_write_cases.py` 涵蓋 `specs/agent-handoff-records` 中 writer 的每個情境，包含以 `..` 離開 worktree 的路徑與指向 worktree 外的符號連結都被拒絕且不寫檔、worktree 內的絕對路徑被接受並存成相對路徑、舊呼叫 `--status blocked --verdict pass` 與 `--status done --verdict blocked` 的拒絕訊息都指向 `--status blocked`（拒絕的情境斷言結束碼、未寫檔與訊息中的參數名稱）。`test_design_cases.py` 斷言 `01-implement.yaml` 有非空的 `note`；`test_design_52`、`test_design_53` 改成從真實的設計退回訊息擷取完整指令並在含空格的 checkout 執行，不由 fixture 補參數：done 指令寫出帶 note 的第三張交件單，blocked 指令寫出第四張。全部 handoff 測試通過。
- [x] 2.2 更新 `scripts/handoff/README.md` 中交件單寫入、歸檔與 `handoff-set` 的段落。非行為變更。測試要求：`tests/test_python_lint.sh` 通過，文件中的指令與 `handoff-write --help` 一致。

## 3. Skill 範本

- [x] 3.1 更新 `template/common/skills/agent-handoff/SKILL.md`：指令格式、各角色何時寫、欄位表與範例改成單一 `status`、必填 `note`、選填 `report`。測試要求：依 `docs/conventions.md` 第 7 節確認觸發條件與常見路徑仍成立；`python3 -I -B tests/handoff/test_all.py skill` 通過。
- [x] 3.2 更新 `change-impl-review/references/handoff-delivery.md`、同一個 Skill 的 `references/examples.md`（迴圈輪次 pass 的範例：報告仍標 pass，交件單用 `--status done`、`--report` 與 `--note`）、`change-design-review` 的迴圈交付說明與 `openspec-commit/SKILL.md` 的收尾交件說明（design D6）。非行為變更。測試要求：`python3 -I -B tests/repo/test_all.py` 與 `python3 -I -B tests/openspec-commit/test_all.py` 通過。
- [x] 3.3 執行 `bash scripts/skills/install.sh` 安裝到 `.claude/`、`.agents/`。測試要求：`.claude/` 與 `.agents/` 兩份 Skill 副本內容相同；`python3 -I -B tests/installer/test_all.py installed_sync` 通過。

## 4. 專案 installer 的警告

- [x] 4.1 `scripts/skills/install.sh` 的 runtime 檢查加入「writer 仍接受 `--verdict`」的分支（design D7）。測試要求：`tests/installer/` 新增案例，涵蓋 `specs/agent-handoff-records` 該 requirement 的三個情境（舊 runtime 警告且結束碼 0、新 runtime 無警告、沒有 runtime 無警告）。

## 5. 文件

- [x] 5.1 更新 `docs/skills/agent-handoff.md`、`docs/agent-handoff/README.md`（含升級段落：順序、進行中迴圈第一次寫交件單會被拒絕、回退前先清理）、`architecture.md` 的去向表、`configure.md`，以及 `docs/agent-handoff/diagrams/agent-handoff-loop.svg` 中的 `verdict` 字樣。測試要求：依 `docs/okf-conventions.md` 檢查；文件中的每個 `handoff-write` 範例實際執行可被接受。

## 6. 整合驗收

- [x] 6.1 執行 `tests/run_all.sh`。測試要求：全部通過，輸出記入 Work Item 或 PR。
- [x] 6.2 實際迴圈驗收（無法自動化：要確認真的 Agent 照新文字寫出正確的交件單）。步驟：升級 runtime 與本 repo 的 Skill 後，在 drill worktree 以 `handoff-start <branch> --workflow coding-auto-flow` 跑一個小 change，從 Agent Session 啟動，並讓第一輪審查不通過。預期結果：`02-review.yaml` 為 `status: failure` 且有 `report` 與 `note`、沒有 `verdict`，實作者收到修正訊息；下一輪審查為 `status: done`，收尾自動開啟並寫出 `finish`/`done`；每張交件單都有 `note`；`routing.log` 的動作名稱與升級前相同。通知以「從有 starter 的 Agent Session 啟動、三個進度通知開關都開啟、兩輪都成功交付」為前提，逐張交件單核對：兩張 `implement`/`done` 各產生一則實作交件通知，`review`/`failure` 一則審查退回，`review`/`done` 一則審查通過，`finish`/`done` 一則收尾完成，都送給使用者；迴圈完成時 starter 另收到一則報告。測試要求：把實際結果與各交件單內容記入 Work Item 或 PR。
- [x] 6.3 設計迴圈驗收。步驟：以 `--workflow design-review-flow` 對一個小 change 跑到審查通過。預期結果：使用者收到通過通知，作者 Session 收到一則報告，沒有任何角色被要求繼續。測試要求：結果記入 Work Item 或 PR。
- [x] 6.4 舊迴圈驗收。步驟：在 drill worktree 放一個最新交件單為舊格式 `review`/`done`/`changes-required` 的迴圈，執行 `handoff-route --foreground`。預期結果：實作者收到修正訊息。測試要求：結果記入 Work Item 或 PR。

## Workflow follow-up

- 設計審查通過並取得使用者的實作授權後才開始 task 1。
- 實作審查通過、使用者完成最後驗收後，以 `openspec-commit` 封存。
- 封存後在 Issue #33 留言記錄進度（需使用者授權）。
- 接著開第二個 change：把任務文字搬到 workflow。

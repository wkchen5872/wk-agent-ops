# Tasks

每個 task 依 `docs/agent-protocol.md` §4 執行：先寫會失敗的測試並記錄 Red，再實作到通過。「測試要求」寫明該 task 的 focused test；每個 task 結束時 `python3 -I -B tests/handoff/test_all.py` 必須通過。

## 1. 讀取端同時讀懂新舊格式

- [ ] 1.1 `model.Record` 移除 `verdict` 欄位，`from_kv` 依 design D2 把舊交件單讀成單一 `status`。測試要求：`tests/handoff/test_model.py` 新增新格式三種 `status` 各一例與舊格式三列對應各一例，`python3 -I -B tests/handoff/test_all.py unit` 通過。
- [ ] 1.2 `route.decide()` 改依 `role` 與 `status` 判斷（design D4），檢查順序不變。測試要求：`tests/handoff/test_route.py` 以新格式的 `review`/`failure`、`review`/`done`、任一角色 `blocked` 各一例驗證步驟，既有以舊格式寫的案例仍通過。
- [ ] 1.3 `commands/finish.py`、`commands/cleanup.py`、`commands/role.py` 改經 `Record` 讀結果，`handoff-set` 顯示的最新交件單狀態改成 `role/status`。測試要求：`test_finish_cases.py`、`test_cleanup_cases.py`、`test_set_cases.py` 各加一例，把舊格式的交件單檔案直接放進迴圈目錄，驗證通過的審查可收尾與清理、`changes-required` 的審查會交付修正輪。
- [ ] 1.4 找上一輪報告時跳過沒有 `report` 的審查交件單（design D5）。測試要求：`tests/handoff/test_route_cmd.py` 加兩例：較新的審查沒有報告時取較舊那張的報告；沒有任何審查附報告時不列上一輪報告。

## 2. writer 與 runtime 內的文字

- [ ] 2.1 `commands/write.py` 套用 design D3 的規則，並更新 `USAGE`。同一個 task 內把 `tests/handoff/handoffcases.py`、`loopfixture.py` 及各 case 檔寫交件單的呼叫改成新參數。測試要求：`test_write_cases.py` 涵蓋 `specs/agent-handoff-records` 中 writer 的每個情境（拒絕的情境斷言結束碼、未寫檔與訊息中的參數名稱），全部 handoff 測試通過。
- [ ] 2.2 `commands/design.py` 替作者寫第 1 輪交件單時帶 note。測試要求：`test_design_cases.py` 既有的設計啟動案例通過，並斷言 `01-implement.yaml` 有非空的 `note`。
- [ ] 2.3 `prompts.py` 的內建任務與 `commands/route.py` 的後續訊息改成新參數（design D6）：範例帶 `--note`，審查相關文字說明結論對應的 `--status`，移除 `--verdict`。測試要求：`test_prompts.py`、`test_route_cmd.py` 既有案例通過；不新增比對文字的斷言。
- [ ] 2.4 更新 `scripts/handoff/README.md` 中交件單寫入與 `handoff-set` 的段落。測試要求：`tests/test_python_lint.sh` 通過，文件中的指令與 `handoff-write --help` 一致。

## 3. Skill 範本

- [ ] 3.1 更新 `template/common/skills/agent-handoff/SKILL.md`：指令格式、各角色何時寫、欄位表與範例改成單一 `status`、必填 `note`、選填 `report`。測試要求：依 `docs/conventions.md` 第 7 節確認觸發條件與常見路徑仍成立；`python3 -I -B tests/handoff/test_all.py skill` 通過。
- [ ] 3.2 更新 `change-impl-review/references/handoff-delivery.md`、`change-design-review` 的迴圈交付說明與 `openspec-commit/SKILL.md` 的收尾交件說明（design D6）。測試要求：`python3 -I -B tests/repo/test_all.py` 與 `python3 -I -B tests/openspec-commit/test_all.py` 通過。
- [ ] 3.3 執行 `bash scripts/skills/install.sh` 安裝到 `.claude/`、`.agents/`。測試要求：`python3 -I -B tests/installer/test_all.py installed_sync` 通過。

## 4. 專案 installer 的警告

- [ ] 4.1 `scripts/skills/install.sh` 的 runtime 檢查加入「writer 仍接受 `--verdict`」的分支（design D7）。測試要求：`tests/installer/` 新增案例，涵蓋 `specs/agent-handoff-records` 該 requirement 的三個情境（舊 runtime 警告且結束碼 0、新 runtime 無警告、沒有 runtime 無警告）。

## 5. 文件

- [ ] 5.1 更新 `docs/skills/agent-handoff.md`、`docs/agent-handoff/README.md`（含升級段落：順序、進行中迴圈第一次寫交件單會被拒絕、回退前先清理）、`architecture.md` 的去向表、`configure.md`，以及 `docs/agent-handoff/diagrams/agent-handoff-loop.svg` 中的 `verdict` 字樣。測試要求：依 `docs/okf-conventions.md` 檢查；文件中的每個 `handoff-write` 範例實際執行可被接受。

## 6. 整合驗收

- [ ] 6.1 執行 `tests/run_all.sh`。測試要求：全部通過，輸出記入 Work Item 或 PR。
- [ ] 6.2 實際迴圈驗收（無法自動化：要確認真的 Agent 照新文字寫出正確的交件單）。步驟：升級 runtime 與本 repo 的 Skill 後，在 drill worktree 以 `handoff-start <branch> --workflow coding-auto-flow` 跑一個小 change，並讓第一輪審查不通過。預期結果：`02-review.yaml` 為 `status: failure` 且有 `report` 與 `note`、沒有 `verdict`，實作者收到修正訊息；下一輪審查為 `status: done`，收尾自動開啟並寫出 `finish`/`done`；每張交件單都有 `note`；通知與 `routing.log` 的動作名稱與升級前相同。測試要求：把實際結果與各交件單內容記入 Work Item 或 PR。
- [ ] 6.3 舊迴圈驗收。步驟：在 drill worktree 放一個最新交件單為舊格式 `review`/`done`/`changes-required` 的迴圈，執行 `handoff-route --foreground`。預期結果：實作者收到修正訊息。測試要求：結果記入 Work Item 或 PR。

## Workflow follow-up

- 設計審查通過並取得使用者的實作授權後才開始 task 1。
- 實作審查通過、使用者完成最後驗收後，以 `openspec-commit` 封存。
- 封存後在 Issue #33 留言記錄進度（需使用者授權）。
- 接著開第二個 change：把任務文字搬到 workflow。

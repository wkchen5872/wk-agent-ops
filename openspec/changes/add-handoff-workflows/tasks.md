# Tasks

實作期間不要執行 `scripts/handoff/install.sh`：這個迴圈跑在已安裝的 runtime 上。測試只用 repo 內的程式與 `tests/handoff/fakes/`。

## 1. Workflow 設定的讀取與驗證

- [x] 1.1 新增 `handoff_runtime/workflows.py`：讀取 `<main>/.agent-handoff/workflows.yaml`，沒有時用寫在模組裡的內建設定（design D2）；回傳 `default` 與各 workflow 的 `start`、階段設定。測試要求：`tests/handoff/test_workflows.py` 先寫失敗的單元測試，涵蓋沒有檔案用內建、專案檔整份取代內建、`default` 指向不存在的 workflow；`python3 -I -B tests/handoff/test_all.py unit` 通過（`test_workflows.py` 屬於 `unit` 區段）。
- [x] 1.2 在 `workflows.py` 加入驗證（design D3）：缺少或多出階段、該階段不接受的 key（例如 `finish.max_round`、`implement.failure`、`blocked`）、不允許的值、缺少 `implement.max_round`、`max_round` 不是 1 到 9999 的整數（含 `review.max_round: 0`）、階段的 `role` 不在 `roles.yaml`，各丟出寫明 workflow、階段、key 的 `HandoffError`。測試要求：同一檔先為每種拒絕情況寫失敗的測試，並有一個測試確認兩個內建 workflow 通過驗證；`python3 -I -B tests/handoff/test_all.py unit` 通過（`test_workflows.py` 屬於 `unit` 區段）。

## 2. 啟動時選擇 workflow

- [x] 2.1 `Loop` 改記錄階段設定（design D4、D5）：新增 `stages`，移除 `finish_trigger` 與 `max_rounds` 欄位，`route.decide()` 改讀階段設定但行為不變；沒有 `workflow` 的 `loop.yaml` 讀成等價設定。測試要求：`tests/handoff/test_model.py` 先寫新舊兩種 `loop.yaml` 的失敗測試；`tests/handoff/test_route.py` 既有案例改用新的 `Loop` 建立且斷言不變；`python3 -I -B tests/handoff/test_all.py unit` 通過。
- [x] 2.2 `handoff-start` 接受 `--workflow`、省略時用 `default`，把 workflow 名稱、階段設定寫進 `loop.yaml`，依階段的 `role` 複製角色範本，並把階段的 `worktree`、`name` 寫進該 template；移除 `--finish`（拒絕並指向 `--workflow`）；`--design` 與 `--workflow` 同時出現時拒絕；`roles.yaml` 的 `max_rounds`、角色 `trigger`、`worktree` 被拒絕（design D8，`handoff-role` 讀 `roles.yaml` 時相同）；設計審查迴圈的輪數上限固定為 3。同一個 task 內更新 `tests/handoff/handoffcases.py`、`loopfixture.py` 與受影響的案例，改用 workflow 建立原本的情境。測試要求：`tests/handoff/test_start_cases.py` 先寫失敗的案例，涵蓋預設 workflow、指定 workflow、未知 workflow、`--finish` 被拒絕、三種舊設定被拒絕、自訂角色名稱、階段覆寫 `name`、`loop.yaml` 的內容；`python3 -I -B tests/handoff/test_all.py` 全部通過。

## 3. 路由依階段設定

- [x] 3.1 審查通過依 review 的 `next`：`finish` 開啟收尾，`end` 通知迴圈完成並給 `handoff-finish`（有 finish 階段時）與 `handoff-cleanup` 指令（design D6）。測試要求：`tests/handoff/test_route.py` 與 `test_route_cases.py` 先寫兩種去向與舊 `loop.yaml`（`finish.trigger: auto`）的失敗測試；`python3 -I -B tests/handoff/test_all.py route unit` 通過。
- [x] 3.2 輪數上限依階段的 `max_round`（design D6）：交給 implement 與交給 review 前各自比較，超過時通知使用者不交接。測試要求：`tests/handoff/test_route.py` 先寫失敗的測試，涵蓋內建上限 3 的第 2、3 輪審查退回（第 2 輪交回實作、第 3 輪停下）、review 上限超過、review 沒有 `max_round`、舊 `loop.yaml` 的 `max_rounds`；`python3 -I -B tests/handoff/test_all.py route unit` 通過。

## 4. 收尾與清理

- [x] 4.1 `coding-review-flow` 審查通過後可以用 `handoff-finish` 手動收尾，收尾完成後迴圈仍是完成狀態。測試要求：這是既有行為的回歸案例，不當成 Red；`tests/handoff/test_finish_cases.py` 以新格式的 `loop.yaml` 建立情境並通過；`python3 -I -B tests/handoff/test_all.py finish` 通過。
- [x] 4.2 `handoff-cleanup` 以 `route.complete()` 判斷完成（design D7）。測試要求：`tests/handoff/test_route.py` 先寫 `complete()` 的失敗單元測試；`tests/handoff/test_cleanup_cases.py` 先寫「`coding-review-flow` 審查通過後可清理」與「`coding-auto-flow` 審查通過後拒絕」的失敗案例；`python3 -I -B tests/handoff/test_all.py cleanup unit` 通過。

## 5. Doctor

- [x] 5.1 `handoff-doctor` 不帶 change id 時驗證 `workflows.yaml` 並檢查預設 workflow 各階段的角色；帶 change id 時檢查該迴圈記錄的角色；`roles.yaml` 的舊設定回報 `fail`。測試要求：`tests/handoff/test_doctor_cases.py` 先寫失敗的案例，涵蓋不支援的 workflow（訊息與 `handoff-start` 相同）、自訂角色名稱、`max_rounds` 舊設定；`python3 -I -B tests/handoff/test_all.py doctor` 通過。

## 6. 範本與文件

- [x] 6.1 `template/common/skills/agent-handoff/` 新增 `workflows.example.yaml`（內容與 `workflows.py` 的內建設定相同），`roles.example.yaml` 刪除 `max_rounds`、`trigger`、`worktree`；執行 `bash scripts/skills/install.sh` 更新 `.claude/`、`.agents/`。測試要求：新增一個比對範例檔與內建設定相同的測試；`python3 -I -B tests/installer/test_all.py installed_sync` 與 `python3 -I -B tests/handoff/test_all.py skill` 通過。
- [x] 6.2 更新 `scripts/handoff/README.md`、`docs/skills/agent-handoff.md`、`docs/workflow/local-development.md`、`AGENTS.md` 中提到 `--finish`、`finish.trigger`、`max_rounds`、角色 `worktree` 的段落，加入 `workflows.yaml` 的說明與升級步驟（design 的 Migration Plan）。測試要求：非行為變更；以 `grep -rn -e '--finish' -e 'finish.trigger' -e 'max_rounds' scripts/handoff/README.md docs AGENTS.md` 確認只剩升級步驟與設計審查迴圈的說明，並確認文件內的連結可開啟。

## 7. 整體檢查

- [x] 7.1 執行 `tests/run_all.sh` 與 `openspec validate add-handoff-workflows --strict`，全部通過。測試要求：兩個指令的結束碼都是 0，輸出附在交件單或審查報告可查到的位置。

## Workflow follow-up

- 審查通過後由收尾角色以 `openspec-commit` 封存。
- 合併後依 design 的 Migration Plan 重新安裝 runtime 並修改本 repo 的 `.agent-handoff/roles.yaml`。

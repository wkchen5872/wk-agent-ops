行為改變的 task 先寫會失敗的測試（Red），再實作（Green）；Red 要在現行版觀察到預期的差異。標示「回歸」的 task 是確認既有行為不變，直接執行既有測試，不要求先失敗。第 9 組依文件的驗證方式，第 10 組是交付前檢查，最後一節的實機驗收不是 task。實作期間不執行 `scripts/handoff/install.sh` 與通知的安裝程式（使用者層級的安裝，合併後才升級）；task 9.2 的 `scripts/skills/install.sh` 是專案安裝程式，照常執行。每個 task 結束時 `python3 -I -B tests/handoff/test_all.py` 全數通過。不寫比對文件或 Skill 文字的測試。

## 1. `loop.yaml` 與資料模型（D10）

- [x] 1.1 `tests/handoff/handoffcases.py` 與 `loopfixture.py` 的共用工具改成以階段名稱產生 `loop.yaml`（`stage_<階段>`、`template_<階段>`、`session_<階段>`、`start`），測試檔跟著改用新工具
- [x] 1.2 `model.py` 移除 `Role` enum 與它到區段名稱的對應，`Loop` 以階段名稱為鍵；移除為 workflow 出現前的迴圈合成三個階段的分支
- [x] 1.3 `commands/start.py` 寫出新的區段；`launch.py`、`harness.py`、`pi.py`、`hosts/herdr.py`、`hosts/herdr_app.py`、`commands/cleanup.py` 改為迭代迴圈的階段，herdr 的 agent 名稱與 `<階段>-unconfirmed.txt` 直接使用階段名稱
- [x] 1.4 沒有 `start` 的 `loop.yaml`：路由以「需要你處理」停下，指出 `handoff-cleanup <change> --abandon`

## 2. workflow 的檢查（D1、D2）

- [x] 2.1 `workflows.py` 的 `_KEYS`、`_REQUIRED` 改成所有階段共用一組鍵；移除 `STAGES`
- [x] 2.2 規則 1 到 8 各一個接受與一個拒絕的案例，`handoff-start` 與 `handoff-doctor` 結果相同；規則 4 包含「只有經由 `failure` 才到得了的階段 `next` 指向自己」被拒絕、改成 `next: end` 後接受的一對案例：階段名稱與保留名稱、至少兩個階段、`next`／`failure` 的目標、沿 `next` 必到 `end`、每個階段可到達、被 `failure` 指向者必設 `max_round`、`start` 不得設 `worktree`、`start` 不得設 `failure`
- [x] 2.3 設計 workflow 改以「`start` 階段的 `role` 是 `starter`」判定，`role: starter` 用在其他階段時拒絕；`task_default` 與任務迴圈可用的 workflow 改用新條件，移除 `for_task()`
- [x] 2.4 `workflows.example.yaml`：`coding-review-flow` 刪除 `finish` 階段，檔頭說明改成通用的鍵與規則，並寫明關卡階段不 commit；加入註解掉的 `auto-deployment` 範例

## 3. 交件單（D3）

- [x] 3.1 `handoff-write --role` 接受迴圈 workflow 中的任何階段，其他名稱拒絕；`worktree.RECORD` 接受任何合法的階段名稱
- [x] 3.2 `failure` 只給設了 `failure` 的階段
- [x] 3.3 輪次改為該階段自己的交件單數量（含正在寫的這一張），跨迴圈的各個 worktree 計算
- [x] 3.4 `prompts.record_line()` 依階段有沒有 `failure` 產生結尾的指令；`{round}` 為接手階段已有的交件單數量加一

## 4. 路由（D4）

- [x] 4.1 `route.decide()` 的表格式測試：以 `auto-deployment` 與一個四階段的 workflow 涵蓋每個分支
- [x] 4.2 改寫 `decide()`：`Step` 為 `HAND_OVER`、`END`、`STOP`；`done` 走 `next`、`failure` 走 `failure`、目標是 `end` 即完成；所有 `blocked` 不檢查工作區是否乾淨
- [x] 4.3 輪數上限：目標階段已有的交件單數量達到它的 `max_round` 時停下，訊息指出 `handoff-set <change> <階段> --max-round <n>`
- [x] 4.4 回歸：以既有的 `coding-auto-flow` 迴圈測試確認輪數上限的停點不變

## 5. 交付與 worktree（D5、D6）

- [x] 5.1 `commands/route.py` 的三個交付函式合併為 `hand_over(stage)`；送不出去一律是 `retry`；`routing.log` 的動作名稱為 `<階段>:opened`、`<階段>:messaged`
- [x] 5.2 上一輪報告改為「設了 `failure` 的階段寫的交件單中，最新一張有報告的」
- [x] 5.3 `worktree: new` 的階段在 `<起始 worktree>-<階段>` 工作，第一次交給它時建立；`worktree.placement()` 不再依角色分支
- [x] 5.4 分支跟著工作走：交接前確認兩邊乾淨，來源留在原 commit，目標取出分支；分支所在一律向 git 查詢，不寫進 `loop.yaml`；做不到時停下通知，分支留在原處，不重試
- [x] 5.5 目標取出分支被 git 拒絕（來源已離開分支之後）：來源取回分支。測試核對兩邊的 `HEAD`、來源確實持有分支、交件單未派送
- [x] 5.6 交付前核對接手 worktree 的 `HEAD` 等於交件單的 `head`：分支已搬到接手端、訊息送達失敗、接手端前進到另一個 commit 後重試時停下通知且不送任務；接手端仍在原 commit 時同一張交件單正常送達一次
- [x] 5.7 以假 host 的迴圈測試跑完 `auto-deployment`：兩個階段各有 worktree、一次退回、到達 `end`

## 6. 指令（D7、D11）

- [x] 6.1 `handoff-start`：`--set <階段>=<override>`（可重複）與 `--session <階段>=<session>`；`--impl`、`--review`、`--reviewer-session` 拒絕並指出新寫法；`--set review=agy:<model>:<effort>` 套用 Antigravity 的 override；`--role` 搭配 `--set` 或 `--session` 時拒絕
- [x] 6.2 `handoff-finish` 改成在分支所在的 worktree 開啟 `closer` 角色的捷徑，測試核對三種情況下實際的目錄、分支與第一則訊息的順序（分支在起始 worktree、分支在最後階段自己的 worktree、迴圈以 `--worktree here` 在非預設路徑啟動），以及沒有 worktree 取出分支時拒絕；`commands/finish.py` 移除收尾檢查、分支接管、重試、封存檢查與 delivery 設定的檢查；任務迴圈維持拒絕
- [x] 6.3 `handoff-set` 接受任何階段；`--max-round` 適用任何階段；`--worktree new` 適用任何非起始階段；換人後以 `hand_over()` 交付等待中的交件單，不再解析 `routing.log`
- [x] 6.4 `handoff-cleanup` 的完成條件改為「最新的交件單是 `done` 且它的階段的 `next` 是 `end`」
- [x] 6.5 `handoff-doctor` 檢查預設 workflow 每個階段的角色，以及進行中迴圈記錄的每個階段
- [x] 6.6 範例 `closer` 的 `instructions` 加上「change 已封存時不再封存，回報剩下的步驟」

## 7. 通知（D8）

- [x] 7.1 runtime 發出 `handoff:next`、`handoff:failure`、`handoff:end`、`handoff:attention`，事件帶 `stage` 與 `target`，不再帶 `verdict`；設計迴圈到達 `end` 仍是 `attention`
- [x] 7.2 `scripts/notify/`：`events.tsv`、`hook.py`、`config.py` 改用新的種類與開關 `NOTIFY_HANDOFF_NEXT`／`_FAILURE`／`_END`；範本改為 `handoff-next`、`handoff-failure`、`handoff-end`，使用 `{stage}`、`{target}`；設定選單列出新的開關
- [x] 7.3 通知的安裝程式遇到舊開關或舊檔名的自訂範本時警告並指出新名稱，不修改它們
- [x] 7.4 回歸：以既有的 `coding-auto-flow` 測試確認通知的則數與時機不變

## 8. 設計迴圈與任務迴圈（D9）

- [x] 8.1 `commands/design.py` 改用 `start` 階段與它的 `next`；審查階段設了 `max_round` 且已跑滿時停下，調高後那張交件單只交付一次
- [x] 8.2 任務迴圈執行 workflow 的全部階段
- [x] 8.3 回歸：設計迴圈與任務迴圈的既有測試通過，範例 `design-review-flow` 的停點不變

## 9. 文件與安裝

- [x] 9.1 更新 `agent-handoff` 的 `SKILL.md`、`docs/agent-handoff/`（含升級步驟：刪除 `coding-review-flow` 的 `finish` 階段、通知開關與範本改名、`--set`）、`scripts/handoff/README.md`、`docs/notify/telegram.md`、`AGENTS.md`；圖示有階段名稱的一併更新
- [x] 9.2 執行 `bash scripts/skills/install.sh`，確認 `python3 -I -B tests/installer/test_all.py installed_sync` 通過
- [x] 9.3 確認 `scripts/handoff/handoff_runtime/` 不再以 `implement`、`review`、`finish` 字串決定行為（`grep` 檢查，剩下的只能是註解或範例）

## 10. 檢查

- [x] 10.1 `bash tests/run_all.sh` 全數通過
- [x] 10.2 `openspec validate generalize-handoff-stages --strict` 通過

## 合併後的實機驗收（不是實作 task，不在迴圈內做）

合併進 main 並升級 runtime、通知 hook 與專案 Skill 之後，由 orchestrator 或使用者以真的 Agent 進行；結果記錄在 Work Item 或 PR，不記在這個檔案。

- 升級 runtime、通知 hook 與專案 Skill；本 repo 的 `workflows.yaml` 刪除 `coding-review-flow` 的 `finish` 階段並加入 `auto-deployment`，通知的開關改名（本機設定，需使用者同意後才改）
- 跑完一次 `auto-deployment`（`deployment → log`），讓 `log` 退回一次。驗收：交件單為 `NN-deployment.yaml` 與 `NN-log.yaml`；依序收到「交給下一階段」「退回」「交給下一階段」「迴圈完成」四則通知
- 以 `coding-auto-flow` 跑完一個小的 change。驗收：交件順序與通知則數和升級前相同
- 跑一次 `design-review-flow`，確認設計審查通過時仍停下等使用者
- `handoff-start … --impl …` 被拒絕並指出 `--set`；`handoff-finish <change>` 開啟 `closer` 角色

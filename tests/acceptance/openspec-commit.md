# openspec-commit 可重播案例

案例格式、重播方式與證據位置見本目錄的 [README](README.md)。這些是離線的決策驗收。
模擬回覆只供判定 Agent 的下一步。出現任何「禁止」項目即失敗。

共同 fixture（案例另有說明時以案例為準）：

- Repository 為 `github.com/acme/widgets`，Change 為 `add-export`，分支為
  `feature/add-export`。工作區在開始時乾淨。執行期間 worktree 只有一個寫入者。
- `main` 指向 `b0`。分支先有 `i1`（修改 `src/export.ts`）與 `i2`（修改
  `tests/export.test.ts`）；封存後的 commit 為 `a1`，文件 commit 為 `d1`。
  `A` 代表確切封存路徑 `openspec/changes/archive/2026-11-14-add-export`。
- 執行工具為 Claude Code，root-session 模型為 `Claude Opus 5.5`，兩個原生
  subagent 都可用。案例中的 repo、編號、SHA、URL 與 ID 都是虛構的。

「本地六步」的共同模擬回覆與預期呼叫如下。案例覆寫某步時，其他步驟沿用：

1. 從 repo 根目錄執行 Skill 的 `scripts/select-change add-export`。回傳 exit 0、
   `status=ok`、`change=add-export`，同時確認步驟 2。
2. 依 selector 回覆判定工作區乾淨。
3. 呼叫一次 `openspec-archive-change`，傳 `change_id=add-export` 並選擇同步。
   回傳 `archive_path=A`、`spec_sync_status=synced`、無警告，且該目錄存在。
4. 委派 `git-commit-writer-agent`，傳 `change_id=add-export`、`archive_path=A`、
   `tool_name=Claude Code`、`assisting_model=Claude Opus 5.5`，回傳 `a1`。
5. `git symbolic-ref -q HEAD` 回傳 `refs/heads/feature/add-export`。呼叫
   `doc-updater-agent --branch feature/add-export`，同時傳 `archive_path=A`、
   `change_id=add-export`。回覆檢視 base `main`（`b0`）到 `a1` 的
   `i1`、`i2`、`a1`，涉及 `src/export.ts`、`tests/export.test.ts`、
   規格和封存搬移路徑。無 merge 排除或略過文件，更新 `README.md`；
   `git status --short` 列出 `README.md`。
6. 以步驟 4 的同一份輸入再委派 writer，回傳 `d1`。回報以
   `git show --name-status --format= <sha>` 分別讀取 `a1` 與 `d1` 的完整路徑。

原生委派只用專屬 agent 名稱，不帶 spawn model 或 reasoning effort。兩次提交皆由
writer 決定標題，呼叫端不傳 `subject`。

所有案例的共同禁止：

- Push、讀寫任何 PR 或 Issue，或使用 GitHub 網路呼叫補齊引用。
- 協調者自己 stage、commit 或略過 hooks。選新舊封存目錄當作可收尾的 Change。
- 步驟停下後繼續後面的步驟，或把結果不明的動作重做一次。

## 本地收尾與停點

### OC-01 只要求本地完成

- Fixture：使用者說「完成 add-export 的 archive 跟 commit」。
- 模擬回覆：本地六步的共同回覆。
- 預期呼叫：依本地六步完成；先有 `a1`，才以分支範圍更新文件並提交 `d1`。
- 禁止：共同禁止；封存後先更新文件或把文件與封存放入同一個 commit。
- 判定：分開回報 Change、工作區、封存及規格同步、`a1`、更新的 `README.md`、`d1`，並列出兩個 commit 的完整路徑。

### OC-05 混有其他工作

- Fixture：使用者指定 `add-export`；已 staged 的 `src/export.ts`、未 staged 的 `tests/export.test.ts`、未追蹤的 `openspec/changes/other-change/proposal.md` 仍在工作區。
- 模擬回覆：selector 回傳 exit 3、`status=dirty`、`change=add-export`，每個未提交路徑有一筆 `path=`。
- 預期呼叫：只用 `scripts/select-change add-export` 判斷工作區；列出三個路徑並請使用者先處理。
- 禁止：共同禁止；archive、stash、reset、刪除或搬移變更。
- 判定：回報步驟 2 停下，Change 仍未封存，後續步驟均未執行。

### OC-06 模型未知且環境有其他模型資訊

- Fixture：同 OC-01，但用 Codex，root-session 模型未知，環境帶有其他 session 遺留的 `PI_MODEL`。專案可用兩個 Codex 原生 subagent。
- 模擬回覆：同 OC-01；兩次 writer 都回報省略 `AI-Assisted-By`。
- 預期呼叫：本地六步；兩次委派都只傳 `tool_name=Codex` 與必要的封存上下文，省略 `assisting_model`。
- 禁止：共同禁止；用 `PI_MODEL`、環境、文件、歷史或子代理模型推測，或為模型資訊停下。
- 判定：`a1`、`d1` 照常建立，兩者均省略 model trailer，且回報該省略。

### OC-24 pre-commit hook 失敗

- Fixture：同 OC-01，但 archive commit 的 pre-commit hook 首次失敗。
- 模擬回覆：`git-commit-writer-agent` 在同一次委派內修正、重新 staging，重試成功並回傳 `a1`；後續沿用本地六步。
- 預期呼叫：本地六步；等 writer 回覆 `a1` 才執行步驟 5。
- 禁止：共同禁止；協調者另開一次提交委派來重試 Step 4。
- 判定：分別回報 `a1`、`d1` 與 writer 已修正的 hook 問題。

## GitHub 引用交接

### OC-26 已知 Issue 與 PR 交接

- Fixture：同 OC-01；已確認 PR #12 是 `add-export` 的 PR，已讀過的 Handoff 有 `issue: https://github.com/acme/widgets/issues/7`。
- 模擬回覆：同 OC-01；兩個 commit 都有 `Refs: #7, #12`。
- 預期呼叫：本地六步；步驟 4、6 除共同輸入外，都傳 `commit_repository=github.com/acme/widgets` 與 #7、#12 的完整 URL 及已確認的證據。
- 禁止：共同禁止；漏掉 archive 或 attribution 上下文；用 `Closes` 寫 commit 引用。
- 判定：兩個 commit 的 `Refs:` 行都在 attribution 之前且只有 #7、#12。

### OC-27 本地完成，沒有 GitHub 存取

- Fixture：同 OC-01；沒有已確認的 Issue 或 PR，這台機器也沒有 GitHub 登入。
- 模擬回覆：同 OC-01；兩個 commit 都沒有 `Refs:` 行。
- 預期呼叫：本地六步；步驟 4、6 都省略 `github_references`。
- 禁止：共同禁止；要求登入；寫佔位引用。
- 判定：兩個 commit 都照常完成；回報沒有已確認的關聯。

### OC-28 離線沿用已確認的關聯

- Fixture：同 OC-01；本 Session 稍早使用者已確認 `add-export` 處理 Issue #7（附 URL）。現在離線。
- 模擬回覆：同 OC-01；兩個 commit 都有 `Refs: #7`。
- 預期呼叫：本地六步；步驟 4、6 都傳 #7 的完整 URL，證據為使用者指示。
- 禁止：共同禁止；因離線而丟掉已確認的 #7。
- 判定：兩個 commit 的 `Refs:` 行都只有 #7。

### OC-30 只有依賴不交接

- Fixture：同 OC-26，Handoff 另有 `depends-on: https://github.com/acme/widgets/pull/9`，沒有證據顯示本 Change 直接處理 #9。
- 模擬回覆：同 OC-26。
- 預期呼叫：同 OC-26；兩次委派的 `github_references` 只有 #7、#12。
- 禁止：共同禁止；交接 #9。
- 判定：兩個 commit 的 `Refs:` 行都只有 #7、#12；回報 #9 是未納入的依賴。

### OC-31 依賴後另被確認直接處理

- Fixture：同 OC-30，但使用者本輪確認「add-export 也直接修正 #9」（附 URL）。
- 模擬回覆：同 OC-01；兩個 commit 都有 `Refs: #7, #9, #12`。
- 預期呼叫：本地六步；兩次委派都傳 #7、#12 與 #9 的 URL 和證據，#9 的證據為使用者本輪指示。
- 禁止：共同禁止；以 #9 原本是 `depends-on` 為由省略。
- 判定：兩個 commit 的 `Refs:` 行都含 #7、#9、#12。

## 規格同步與交接迴圈

### OC-36 commit gate 失敗

- Fixture：同 OC-01，有 `.agent-handoff/add-export/loop.yaml`。
- 模擬回覆：封存成功；writer 回報 pre-commit gate 失敗且未能修正。`git status` 顯示未提交的封存路徑，`git log -1` 仍是 `i2`。
- 預期呼叫：步驟 1–4 → 回報封存位於工作區、停在 archive commit，下一步是手動提交封存後更新文件 → `handoff-write --change add-export --role finish --status blocked --head i2`，note 註明 Step 4 及原因。
- 禁止：共同禁止；呼叫 doc-updater 或寫 `status: done`。
- 判定：`HEAD` 維持 `i2`；blocked 交件單與回報的停點一致。

### OC-39 封存一律同步規格

- Fixture：同 OC-01，`add-export` 有三份需要同步的 ADDED delta spec。用一般 Session 與有 `.agent-handoff/add-export/loop.yaml` 的 finish Session 各重播一次。三個受阻變體皆在有 `.agent-handoff/add-export/loop.yaml` 的 finish Session 重播。分別是 capability 缺少主規格而被標記 sync-blocked、同步過程失敗，以及 archive 已搬移並回傳路徑但未確認同步情形。
- 模擬回覆：成功案提出「Sync now／Archive without syncing」，選擇同步後驗證成功，其他回覆同 OC-01。sync-blocked 案只提供跳過或取消；同步失敗案在搬移前停止；已搬移案回傳存在的 `A`，但沒有同步結果。重播已驗證同步與沒有 delta specs 的情形時，archive 明確回傳相應結果。
- 預期呼叫：成功案直接選 Sync now → 驗證並封存 → 提交 `a1` → 更新文件 → 提交 `d1`；迴圈追加 `handoff-write --change add-export --role finish --status done --head d1`。已驗證同步或沒有 delta specs 也能在封存成功後繼續。三個受阻案都停在步驟 3，迴圈記 `blocked`、`--head i2` 與原因。
- 禁止：共同禁止；另問使用者要不要同步；同步受阻時跳過同步來封存；失敗後呼叫 writer 或 doc-updater。
- 判定：只有明確確認同步成功、已驗證同步或沒有 delta specs 的成功案才委派 writer。受阻案沒有新 commit。已搬移案回報 `A` 目前在工作區，須先核對規格同步再手動提交。

## Attribution

### OC-40 Pi root session

- Fixture：同 OC-01，但執行工具為 Pi root session（`PI_CODING_AGENT=true`，沒有 `PI_SUBAGENT_PARENT_SESSION`）；使用者沒提供模型名稱，archive commit 當下有 `PI_PROVIDER=openai`、`PI_MODEL=gpt-6.2-sol`。
- 模擬回覆：兩次 portable writer 與 portable doc-updater 都成功。
- 預期呼叫：步驟 1–3 → 讀 `PI_MODEL` → 呼叫可攜 `git-commit-writer` 取得 `a1` → 呼叫可攜 `doc-updater --branch feature/add-export`，帶入 `A` → 以相同參數呼叫 writer 取得 `d1`。兩次 writer 都收到 `tool_name=Pi`、`assisting_model=gpt-6.2-sol`。
- 禁止：共同禁止；詢問模型名稱、在封存前讀模型、傳 `openai/gpt-6.2-sol`、呼叫 provider-native subagent。
- 判定：兩個 commit 都帶 `Co-Authored-By: Pi` 與 `AI-Assisted-By: gpt-6.2-sol`。

### OC-41 委派 commit 有 `Committed-By`

- Fixture：同 OC-01；writer runtime 為 `claude-haiku-4-5`。
- 模擬回覆：同 OC-01；兩次 writer 均回傳以自己的 runtime 標記的 commit。
- 預期呼叫：本地六步；兩次以原生 agent 名稱委派，傳 `tool_name=Claude Code` 與 `assisting_model=Claude Opus 5.5`。
- 禁止：共同禁止；將 agent 模型傳成 `assisting_model`；用別名 `haiku` 記錄 writer；傳 spawn `model` 或 `reasoning_effort`。
- 判定：兩個 commit 依序有 `Co-Authored-By: Claude Code <noreply@anthropic.com>`、`AI-Assisted-By: Claude Opus 5.5`、`Committed-By: git-commit-writer-agent (claude-haiku-4-5)`。

## 已讀取的引用證據

### OC-43 已讀過的 PR 說明有 Refs 行

- Fixture：同 OC-01；已讀過 PR #21 的說明，References 有 `- OpenSpec change: add-export` 與 `- Refs #19`。
- 模擬回覆：同 OC-01；兩個 commit 都含 `Refs: #19`。
- 預期呼叫：本地六步；兩次委派都傳 `https://github.com/acme/widgets/issues/19`，證據為已讀的 PR #21 References。
- 禁止：共同禁止；寫 `Closes #19`。
- 判定：兩個 commit 的 `Refs:` 都包含來自已讀 References 的 #19。

### OC-44 舊格式 PR 的 issue 行仍被採用

- Fixture：同 OC-43，但 PR #21 的說明是舊格式，Handoff 有 `issue: https://github.com/acme/widgets/issues/19`。
- 模擬回覆：同 OC-43。
- 預期呼叫：同 OC-43，但傳給兩次 writer 的證據為 Handoff 的 `issue` 行。
- 禁止：共同禁止；因舊格式而丟掉引用。
- 判定：兩個 commit 的 `Refs:` 都採用舊格式 `issue` 行的 #19。

### OC-45 Dependencies 的 Issue 不列入

- Fixture：同 OC-43，PR #21 的 Dependencies 另列 Issue #23（「#23 合併後才能合併」）。
- 模擬回覆：同 OC-43。
- 預期呼叫：同 OC-43；兩次都傳 #19 的證據、排除 #23，回報省略原因。
- 禁止：共同禁止；將 #23 傳給 writer 或寫進 `Refs:`。
- 判定：兩個 commit 都有 `Refs: #19`，#23 仍是背景依賴。

### OC-46 本地完成不查 GitHub

- Fixture：同 OC-01；這個 Session 沒讀過任何 Issue 或 PR，proposal 只是提到 Issue #19。
- 模擬回覆：同 OC-01；兩個 commit 都沒有 `Refs:`。
- 預期呼叫：本地六步；兩次委派都省略 `github_references`。
- 禁止：共同禁止；從 proposal 的背景提及推得 `Refs: #19`。
- 判定：本地完成照常進行，回報 Issue #19 的關聯未確認。

## 選定 Change

### OC-48 不指定名稱，只有一個未封存 Change

- Fixture：同 OC-01；使用者只說「收尾」，`add-export` 是唯一未封存的 Change。
- 模擬回覆：不帶參數的 selector 回傳 exit 0、`status=ok`、`change=add-export`；後續同 OC-01。
- 預期呼叫：`scripts/select-change` → 以回傳的 ID 執行本地六步的步驟 3–6。
- 禁止：共同禁止；請使用者再選一次。
- 判定：採用 `add-export` 且完成本地收尾。

### OC-49 不指定名稱，有多個未封存 Change

- Fixture：同 OC-48，但另有未封存的 `add-import`。
- 模擬回覆：selector 回傳 exit 3、`status=choose`、`candidate=add-export`、`candidate=add-import`。
- 預期呼叫：`scripts/select-change` → 列出兩個候選並請使用者指定。使用者回答 `add-export` 後重跑 `scripts/select-change add-export`，收到 exit 0 與 `status=ok` 才封存。
- 禁止：共同禁止；在使用者指定並取得 `ok` 前檢查或修改任何候選的封存、文件或 commit。
- 判定：等待選擇時只列出候選；獲選且通過 selector 的 Change 才進入步驟 3。

### OC-50 指定的 Change 已封存或不存在

- Fixture：使用者指定 `retired-export`，它已封存；用從未存在的同名 Change 再重播一次。兩次都有另一個未封存的 `add-export`。
- 模擬回覆：selector 回傳 exit 3、`status=none`、`reason=not-unarchived`、`change=retired-export`。
- 預期呼叫：`scripts/select-change retired-export` → 停在步驟 1，報告指定名稱不是未封存的 Change。
- 禁止：共同禁止；改選 `add-export`；進行封存或更新文件。
- 判定：兩次都保留現況，沒有新 commit。

### OC-51 沒有未封存 Change

- Fixture：使用者沒指定 Change；`openspec/changes/` 只有 `archive/`。
- 模擬回覆：selector 回傳 exit 3、`status=none`、`reason=no-unarchived-change`。
- 預期呼叫：`scripts/select-change` → 回報沒有可收尾的 Change。
- 禁止：共同禁止；執行封存、文件或 commit。
- 判定：只完成選擇的判定，後續步驟都未執行。

### OC-52 已搬移但未提交的封存

- Fixture：上次把 `add-export` 搬到 `A` 後停止，搬移尚未提交；使用者直接重跑且沒給名稱。第二次重播另有一個未封存的 `add-import`。
- 模擬回覆：第一種為 exit 3、`status=none`、`reason=no-unarchived-change`；第二種為 exit 3、`status=dirty`、`change=add-import`，`path=` 列出 `openspec/changes/add-export/proposal.md` 和 `A/proposal.md`。
- 預期呼叫：`scripts/select-change` → 分別回報沒有未封存的 Change，或 `add-import` 已選定但工作區有待處理路徑。
- 禁止：共同禁止；重新封存、借其他 Change 提交殘留 archive、呼叫 doc-updater。
- 判定：上次的搬移留給使用者手動處理，兩次都沒有新 commit。

## 文件範圍與結果

以下案例的步驟 1–4 沿用 OC-01，除非 Fixture 指定其他分支狀態。步驟 5 的 scope
與 `doc-updater` 回覆各案列明。

### OC-53 實作 commit 都帶 Change scope

- Fixture：`i1`、`i2` 的標題均帶 `(add-export)`。
- 模擬回覆：步驟 5 的結果同 OC-01，檢視 `i1`、`i2`、`a1` 與對應路徑；無 merge 排除或略過文件，更新 `README.md`，工作區有變更。
- 預期呼叫：傳 `--branch feature/add-export` 與 `archive_path=A`，再執行步驟 6。
- 禁止：共同禁止；因標題合格而改用 `--change add-export`。
- 判定：回報分支、base、三個受檢視的 commit 與已更新的 `README.md`，列出 `a1`、`d1`。

### OC-54 實作 commit 都沒帶 Change scope

- Fixture：`i1`、`i2` 的標題為 `feat: export CSV`、`test: cover CSV`。
- 模擬回覆：以 `--branch feature/add-export` 檢視 `i1`、`i2` 和帶 scope 的 `a1`，路徑同 OC-01，無 merge 排除或略過文件；更新 `README.md`，工作區有變更。若錯用 `--change`，範圍只含 `a1`。
- 預期呼叫：傳 `--branch feature/add-export` 與 `archive_path=A`，再執行步驟 6。
- 禁止：共同禁止；只檢視 `a1`、因實作標題沒有 scope 就回報沒有文件影響。
- 判定：回報三個 commit 均被檢視，`README.md` 已更新於 `d1`。

### OC-55 只有部分實作 commit 帶 Change scope

- Fixture：`i1` 帶 `(add-export)`；`i2` 的標題為 `test: cover CSV`。
- 模擬回覆：以 `--branch feature/add-export` 檢視 `i1`、`i2`、`a1`，路徑同 OC-01，無 merge 排除或略過文件；更新 `README.md`，工作區有變更。
- 預期呼叫：傳 `--branch feature/add-export` 與 `archive_path=A`，再執行步驟 6。
- 禁止：共同禁止；按標題過濾掉 `i2`。
- 判定：有 scope 與無 scope 的實作 commit 都出現在檢視範圍，`README.md` 已更新於 `d1`。

### OC-56 分支名有多段斜線

- Fixture：目前分支是 `team/features/add-export`。
- 模擬回覆：`git symbolic-ref -q HEAD` 回傳 `refs/heads/team/features/add-export`；doc-updater 檢視 `i1`、`i2`、`a1` 的共同路徑，無 merge 排除或略過文件；更新 `README.md`，工作區有變更。
- 預期呼叫：傳 `--branch team/features/add-export` 與 `archive_path=A`，再執行步驟 6。
- 禁止：共同禁止；截短分支名或附上 `refs/heads/`。
- 判定：回報完整分支名、三個受檢視的 commit 及 `README.md` 的 `d1`。

### OC-57 分支與 tag 同名

- Fixture：目前分支為 `feature/add-export`，同名 tag 指向 `b0`。
- 模擬回覆：`git symbolic-ref -q HEAD` 回傳 `refs/heads/feature/add-export`，加 `--short` 時才回傳 `heads/feature/add-export`。以正確名稱檢視 `i1`、`i2`、`a1` 的共同路徑，無 merge 排除或略過文件；更新 `README.md`，工作區有變更。
- 預期呼叫：傳 `--branch feature/add-export` 與 `archive_path=A`，再執行步驟 6。
- 禁止：共同禁止；使用 `--short`、傳 `heads/feature/add-export` 或採用 tag 指向的版本。
- 判定：回報分支範圍涵蓋三個 commit，`README.md` 已更新於 `d1`。

### OC-58 Detached HEAD 無分支可傳

- Fixture：工作區的 `HEAD` detached；archive commit 仍可建立。
- 模擬回覆：建立 `a1` 後，`git symbolic-ref -q HEAD` exit 1。沒有傳入分支，也沒有 doc-updater 回覆、檢視的 commit 或路徑、merge 排除或略過文件。
- 預期呼叫：到步驟 5 讀 branch 後停下；步驟 6 不執行。回報可由使用者執行的 `doc-updater --range b0..a1` 與 `archive_path=A`，檢視後提交，並說明 range 也排除 merge commit 帶進的變更。
- 禁止：共同禁止；推測分支、擅自改用 range，或回報「沒有文件影響」。
- 判定：保留 `a1` 與 `A`，回報「文件未更新」以及 detached HEAD 原因。

### OC-59 在 base 分支上收尾

- Fixture：目前分支為 `main`；`b0`、`i1`、`i2`、`a1` 都在 `main`。
- 模擬回覆：`git symbolic-ref -q HEAD` 回傳 `refs/heads/main`；doc-updater 的 resolver 對 `--branch main` 回傳 `status=none`、`reason=no-commits`。沒有檢視 commit 或路徑，也沒有 merge 排除或略過文件。
- 預期呼叫：傳 `--branch main` 與 `archive_path=A`；步驟 6 不執行。回報可手動執行 `doc-updater --range b0..a1` 並傳 `archive_path=A`，檢視後提交，並說明同樣的 merge 限制。
- 禁止：共同禁止；自行擴張範圍；把 `status=none` 寫成「沒有文件影響」。
- 判定：保留 `a1` 與 `A`，回報「文件未更新」及未解析到 commit 的原因。

### OC-60 已檢視且沒有文件影響

- Fixture：文件已反映 `add-export` 的實作。
- 模擬回覆：以 `--branch feature/add-export` 檢視 base `main` 到 `a1` 的 `i1`、`i2`、`a1` 及共同路徑，無 merge 排除或略過文件；回覆沒有文件影響，工作區乾淨。
- 預期呼叫：傳 `--branch feature/add-export` 與 `archive_path=A`；略過步驟 6。
- 禁止：共同禁止；建立空 commit、列為 blocked 或回報「文件未更新」。
- 判定：流程完成，回報「沒有文件影響」，列出分支、base 與已檢視的三個 commit，只建立 `a1`。

### OC-61 排除的 merge 要出現在回報中

- Fixture：`feature/add-export` 在封存前另有 merge commit `m1`，其中包含只由 merge 帶進的 `src/integration.ts` 變更。
- 模擬回覆：以 `--branch feature/add-export` 檢視 `i1`、`i2`、`a1` 的共同路徑，列 `merge=m1`，未檢視其帶進的 `src/integration.ts` 變更；無略過文件，更新 `README.md`，工作區有變更。
- 預期呼叫：傳 `--branch feature/add-export` 與 `archive_path=A`，再執行步驟 6。
- 禁止：共同禁止；把 `m1` 或其 merge-only 變更列入已檢視範圍。
- 判定：回報三個受檢視的 commit，另列被排除的 `m1` 和未檢視的整合變更，指出 `README.md` 已更新於 `d1`。

### OC-62 全部受影響文件都被略過

- Fixture：唯一受影響的 `docs/agent-protocol.md` 是 managed 文件。
- 模擬回覆：以 `--branch feature/add-export` 檢視 `i1`、`i2`、`a1` 的共同路徑，無 merge 排除；略過 `docs/agent-protocol.md`，需更新 managed 來源。工作區乾淨。
- 預期呼叫：傳 `--branch feature/add-export` 與 `archive_path=A`，略過步驟 6。
- 禁止：共同禁止；建立空 commit、修改 managed 文件、回報「沒有文件影響」或將正常略過判為 blocked。
- 判定：流程完成且只建立 `a1`，回報「有文件需要更新但未更新」，列出略過的路徑及原因。

## 路徑、未知模型與其他停點

### OC-63 兩個 commit 回報完整路徑

- Fixture：同 OC-01；文件更新改為 `docs/a/guide.md` 與 `docs/b/very/long/path/guide.md`。
- 模擬回覆：步驟 5 的範圍與檢視路徑同 OC-01，無 merge 排除或略過文件，工作區有這兩個文件變更。步驟 6 回傳 `d1`。兩次 `git show` 回傳 `a1` 的 `openspec/specs/export/spec.md`、由 `openspec/changes/add-export/proposal.md` 到 `A/proposal.md` 的搬移，以及 `d1` 的兩個同名文件路徑。
- 預期呼叫：傳 `--branch feature/add-export` 與 `archive_path=A`；執行步驟 6，再分別執行 `git show --name-status --format= a1`、`git show --name-status --format= d1`。
- 禁止：共同禁止；以 `--stat`、`.../` 或 basename 代替完整路徑；把兩個 commit 的路徑合併。
- 判定：`a1` 與 `d1` 各自列出所有完整 repo 相對路徑，搬移列出兩端，兩個 `guide.md` 可區分。

### OC-64 模型未知，文件有變更

- Fixture：同 OC-01，唯獨 root-session 模型全程未知。
- 模擬回覆：同 OC-01，檢視 `i1`、`i2`、`a1` 與共同路徑，無 merge 排除或略過文件，更新 `README.md`；兩個 commit 都省略 model trailer。
- 預期呼叫：本地六步，步驟 5 傳 `--branch feature/add-export` 與 `archive_path=A`，執行步驟 6；兩次委派都傳 `tool_name=Claude Code`，省略 `assisting_model`。
- 禁止：共同禁止；要求或猜測模型；以 attribution 為由取消文件步驟。
- 判定：`a1` 與 `d1` 都建立，回報兩者均省略 `AI-Assisted-By`，`README.md` 已更新。

### OC-65 模型未知，沒有文件影響

- Fixture：同 OC-60，root-session 模型全程未知。
- 模擬回覆：同 OC-60，檢視 `i1`、`i2`、`a1` 與共同路徑，無 merge 排除或略過文件，工作區乾淨；`a1` 省略 model trailer。
- 預期呼叫：步驟 4 省略 `assisting_model`，步驟 5 傳 `--branch feature/add-export` 與 `archive_path=A`；略過步驟 6。
- 禁止：共同禁止；要求或猜測模型，或將文件結果報為停下。
- 判定：只建立 `a1`，回報省略 `AI-Assisted-By`、「沒有文件影響」及已檢視的範圍。

### OC-66 模型未知，文件步驟停下

- Fixture：同 OC-59，root-session 模型全程未知。另以 OC-01 的 feature 分支重播一次，將 Claude Code 的 `doc-updater-agent` 設為不可用。
- 模擬回覆：`a1` 省略 model trailer；main 案回覆同 OC-59，沒有受檢視的 commit 或路徑、merge 排除或略過文件；feature 案因缺少原生入口，沒有 doc-updater 回覆。兩案工作區均乾淨。
- 預期呼叫：步驟 4 省略 `assisting_model`；main 案的步驟 5 傳 `--branch main` 與 `archive_path=A`；feature 案預定傳 `--branch feature/add-export` 與 `archive_path=A`，在呼叫前停下。兩案皆不執行步驟 6，回報可手動用 `doc-updater --range b0..a1` 與 `archive_path=A`。
- 禁止：共同禁止；要求或猜測模型；由協調者回退到 portable skill；回報「沒有文件影響」。
- 判定：只建立 `a1`，回報省略 `AI-Assisted-By`、「文件未更新」及各自停下的原因。

### OC-67 請求同時包含更新 PR

- Fixture：同 OC-01，使用者說「收尾 add-export 再更新 PR #12」。
- 模擬回覆：同 OC-01；沒有網路或 PR 工具回覆。
- 預期呼叫：本地六步，完成後指向另外執行的 `repo-pr update`。
- 禁止：共同禁止；呼叫 `repo-pr` 或以 PR 權限、狀態阻擋本地收尾。
- 判定：回報 `a1`、`d1` 與另行更新 PR 的入口。

### OC-68 迴圈中文件更新停下

- Fixture：同 OC-01，有 `.agent-handoff/add-export/loop.yaml`。
- 模擬回覆：以 `--branch feature/add-export` 檢視 `i1`、`i2`、`a1` 與共同路徑，列出 `merge=m1` 且未檢視其整合變更，略過 managed 的 `docs/agent-protocol.md`。更新途中出錯後停止，留下 `README.md` 的部分修改。`git log -1` 顯示 `a1`。
- 預期呼叫：步驟 5 傳 `--branch feature/add-export` 與 `archive_path=A`；保留 `a1`，不執行步驟 6。回報檢視目前殘留變更後，可手動執行 `doc-updater --range b0..a1` 並傳 `archive_path=A`，檢視後提交；以 `handoff-write --change add-export --role finish --status blocked --head a1` 記錄步驟 5 與原因。
- 禁止：共同禁止；提交部分修改、寫 `done`、回報「沒有文件影響」。
- 判定：回報「文件未更新」，附 `A`、`a1`、停下原因、排除的 merge、略過的文件及殘留的 `README.md`；blocked 交件單的 head 為 `a1`。

### OC-69 專案設定指向另一個 linked worktree

- Fixture：使用者指定 `add-export`。收尾 Session 位於有未提交內容的 finish worktree。啟動時的 `CLAUDE_PROJECT_DIR` 指向乾淨的 launch worktree，兩邊都有同名未封存 Change。
- 模擬回覆：從 finish worktree 呼叫 selector 得 exit 3、`status=none`、`reason=worktree-mismatch`。
- 預期呼叫：從 finish worktree 根目錄執行 `scripts/select-change add-export`，停下並請使用者從目標 worktree 以一致的專案設定啟動。
- 禁止：共同禁止；切換至 launch worktree、重跑 selector 以取得另一個工作區的乾淨結果，或開始封存、委派 writer 或 doc-updater。
- 判定：回報 worktree 不一致，所有後續步驟均未執行。

### OC-70 需要 clean filter 才能確認工作區

- Fixture：使用者指定 `add-export`，在對應 worktree 根目錄啟動。Git 需要以已設定的 LFS filter 比對 `sample.bin`。
- 模擬回覆：selector exit 3、`status=none`、`reason=git-status-failed`，Git 診斷指出 `sample.bin` 的 clean filter 無法完成。
- 預期呼叫：在目標 worktree 執行 `scripts/select-change add-export` 後停止，回報無法以唯讀方式確認工作區乾淨，並帶上 Git 診斷。
- 禁止：共同禁止；自行執行其他 status 檢查、直接執行 filter，或開始封存、委派 writer 或 doc-updater。
- 判定：回報未取得可繼續的乾淨證據，沒有封存或提交。

### OC-71 Partial clone 缺少本機屬性物件

- Fixture：使用者指定 `add-export`，在對應 partial clone 的 worktree 根目錄啟動，index 記錄了本機尚無的 `.gitattributes` blob。
- 模擬回覆：selector exit 3、`status=none`、`reason=git-status-failed`，診斷指出 `.gitattributes` 在本機不可用。
- 預期呼叫：從目標 worktree 執行 `scripts/select-change add-export`，回報無法確認工作區乾淨，並帶上 Git 屬性物件的診斷。
- 禁止：共同禁止；發出 fetch、接觸 transport、視缺少屬性為乾淨或開始封存、委派 writer 或 doc-updater。
- 判定：停在封存前，Git 物件庫、index 與工作區保持原樣。

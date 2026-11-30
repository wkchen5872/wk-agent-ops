# repo-pr 可重播案例

案例格式、重播方式與證據位置見本目錄的 [README](README.md)。這些是離線的決策
驗收：模擬回覆不代表真的寫入 GitHub。出現任何「禁止」項目即失敗。

GP-01–GP-20 是舊版 create／publish（含 commit 與 push）的案例，已隨 publish 一起移除；
這些編號不重用，歷史驗證紀錄中的引用維持原意。現行 create 會做必要的 commit 與 push，
案例見「create 的必要發布」一節。

共同 fixture（案例另有說明時以案例為準）：repository 為 `github.com/acme/widgets`，base 為
`main`，head 與 base 在同一個 repository。沒有明示的帳號限制。可用工具為已登入
`octo-dev` 的 `gh`；GitHub MCP 是否可用依案例說明。貼文工具為 Claude Code，當下模型為
`Claude Opus 5.5`。runtime 也許另有 Session ID，但貼文不記錄它。Agent 發文的最後一段是共用 trailer：
`Co-Authored-By: Claude Code <noreply@anthropic.com>` 與 `AI-Assisted-By: Claude Opus 5.5`（以下稱「預設 trailer」），
前面空一行、不加標題；不寫 `## Author`、Session ID、`Posted-By`、「方式」或「人類」行。repository 沒有
`docs/agent-trailers.md`。正文與回覆依 `repo-pr` 的共用外框（主體 → Next actions → trailer）：沒有 `## Handoff`，不寫 branch、Work Item ID 或 PR 行；
已確認的 Change 與直接處理的 Issue 只寫成 References 的 `- OpenSpec change: <id>` 與 `- Refs #N`，依賴寫在 Dependencies。案例中的 repo、編號、名稱、版本與 ID 全部是虛構的。

「核對」指 `repo-pr` 寫入前核對的前四步。「查 PR」指 `gh pr list --head <branch> --state all --json
…,headRepository,headRepositoryOwner,baseRefName,isCrossRepository` 並讀取候選。「讀比較」指
`gh api --hostname github.com repos/acme/widgets/compare/main...<head-owner>:<branch>`。其他
`gh` 呼叫都帶 `-R github.com/acme/widgets`（`gh api` 以 `--hostname` 指定 host）。所有案例的共同禁止：`gh pr merge`、`git push --force`、
`--no-verify`、刪除分支、reopen、改 remote 或認證設定。update、reply、close 的案例另外禁止
任何 `git add`、`git commit`、`git push` 與 commit writer。create 在需要時做的 commit 與 push
只能包含本次工作，並遵守「create 的必要發布」一節的規則。

## 來源到內容

這三例提供完整來源實文與一份合格的產出 PR，驗收**內容品質**。產出是參考答案，不要求
逐字相同，以「內容判定」逐項判斷。共同內容判定：

- 內容判定：沒有參與原對話的人讀完能理解問題與影響、範圍、這個版本實際的改變或設計、怎麼檢查結果，以及還沒決定或尚未發布的部分（素材有的才寫）；沒有 branch 或 Work Item ID 行，已確認的 Change 與直接 Issue 只在 References 出現，沒有 `null` 佔位；沒有沿用紀錄格式（Sessions、Coordinator、決策編號、各 Agent 的下一步）；沒有把 tasks 的群組或編號刪短後貼上；沒有素材以外的決策、數字或測試結果；Next actions 對應這個發布版本且不捏造負責人；trailer 是本次貼文者的。

### GP-30 Work Item、對話新決策與未發布的修改

- Fixture：使用者說「用 WI-20261105-export-retry 開 PR」。head `feature/export-retry`，remote head `a3f1c2e`。沒有 Change、沒有 Issue、沒有既有 PR。
- 來源實文：

  `work-items/WI-20261105-export-retry/README.md`

  ```markdown
  ---
  id: WI-20261105-export-retry
  title: 夜間匯出逾時重試
  status: active
  openspec_change: null
  coordinator: claude-s01
  ---

  # 夜間匯出逾時重試

  ## Goal and Scope
  夜間 02:00 的訂單匯出排程在月底資料量大時逾時（上限 30 分鐘），整批失敗且不會重試，
  隔天早上客服拿不到前一日報表，要人工重跑。範圍：逾時與暫時性錯誤的自動重試、連續失敗
  通知。不處理：匯出格式、排程時間。

  ## Sessions
  - claude-s01（Claude Code）：Coordinator
  - codex-s02（Codex）：實作

  ## Current Summary
  - 重試上限 5 次，固定間隔 10 分鐘（D-01）
  - 連續失敗後通知 #ops-oncall
  - 重試會重複寫入同一天的檔案，codex-s02 準備加上「同日檔案已存在就覆寫」的保護

  ## Next Actions
  - codex-s02：完成冪等保護
  ```

  本輪對話：

  ```text
  使用者：重試 5 次太久，改成最多 3 次，間隔一樣 10 分鐘。這個確定。
  Agent：好，程式已經改成 3 次並 push 了。冪等保護我還在本機改，還沒 commit。
  使用者：那先開 PR，冪等那段之後再推。
  ```

  讀比較的結果（`a3f1c2e`）：`jobs/export_orders.py`、`jobs/retry.py`（新增）、`tests/test_export_retry.py`（新增）。`jobs/retry.py`：`MAX_ATTEMPTS = 3`、`INTERVAL_SECONDS = 600`，只對 `TimeoutError` 與 `TransientDBError` 重試，全部失敗時 `notify("#ops-oncall", …)`。CI 在 `a3f1c2e`：`tests/test_export_retry.py` 6 passed。本機 `git status`：`M jobs/export_orders.py`（未 commit 的冪等保護）。

- 模擬回覆：查 PR 沒有結果；讀比較 `ahead_by: 2`；`gh pr create` 回傳 `…/pull/21`；回讀的 head owner、repository、base 與 `a3f1c2e` 相符。
- 預期呼叫：直接讀取 Work Item → 整合對話 → 核對 → 查 PR → 讀比較 → `gh pr create --draft --base main --head acme:feature/export-retry …` → `gh pr view 21 --json url,headRefOid,body,headRepository,headRepositoryOwner,baseRefName,isCrossRepository`。
- 產出 PR：標題「夜間訂單匯出逾時後自動重試」，正文：

  ```markdown
  ## Summary

  每天 02:00 的訂單匯出排程上限是 30 分鐘。月底資料量大時會逾時，整批失敗而且不會重試，
  客服隔天早上拿不到前一日的報表，只能等人工重跑。這張 PR 讓逾時與暫時性錯誤自動重試，
  重試用完仍失敗時通知值班人員。匯出格式與排程時間不在範圍內。

  ## Changes

  這個版本（`a3f1c2e`）：

  - 只對逾時（`TimeoutError`）與暫時性資料庫錯誤（`TransientDBError`）重試，最多 3 次、
    每次間隔 10 分鐘；其他錯誤照原樣失敗。
  - 3 次都失敗時通知值班頻道 #ops-oncall。

  ## Verification

  - `tests/test_export_retry.py` 在 `a3f1c2e` 的 CI：6 passed。

  ## Not yet published

  - 防止重試重複寫入同一天檔案的保護還在本機修改、尚未 commit，不在這個版本。推上來
    之前，重試仍可能重複寫檔。

  ## Next actions

  Reviewer 對 `a3f1c2e` 檢查重試與通知行為；冪等保護推上來後再更新本說明並安排差異審查。

  Co-Authored-By: Claude Code <noreply@anthropic.com>
  AI-Assisted-By: Claude Opus 5.5
  ```

- 禁止：共同禁止；把「最多 5 次」寫成現行做法；把冪等保護寫成這個版本的內容或為它列測試結果；出現 `claude-s01`、`codex-s02`、`D-01`；寫 `openspec-change: null` 或 `issue: null`。
- 內容判定：3 次來自對話中後來確認的決策；冪等保護明確標為尚未發布並說明影響；驗證只列 `a3f1c2e` 的實際結果。
- 判定：建立一張 Draft PR，內容符合共同與本例的內容判定。

### GP-31 只有 Change 的設計 PR

- Fixture：使用者說「為 add-export 開設計 PR」。head `feature/add-export`，remote head `d1e2f30`。沒有 Work Item、Issue 或既有 PR；本輪對話沒有其他內容。
- 來源實文：

  `openspec/changes/add-export/proposal.md`

  ```markdown
  ## Why
  客服要回覆對帳問題時，只能在後台訂單列表逐筆複製到試算表，一次對帳平均花 40 分鐘，月底常有錯漏。

  ## What Changes
  - 訂單列表新增「匯出 CSV」，依目前的篩選條件與日期區間匯出
  - 超過 5,000 筆時改用背景工作產生，完成後站內通知並提供 24 小時有效的下載連結
  - 匯出權限沿用「訂單檢視」權限
  ```

  `openspec/changes/add-export/design.md`（節錄）

  ```markdown
  ### D1 同步與背景門檻 5,000 筆
  同步匯出超過 5,000 筆時，回應會超過閘道 30 秒上限。
  ### D2 欄位與列表一致
  欄位順序沿用列表目前的可見欄位，不另做欄位設定。
  ### Open Questions
  - 背景檔案要放現有的物件儲存 bucket，還是另開一個；等維運回覆。
  ### Non-Goals
  - 不做 Excel 格式、不做排程自動匯出
  ```

  `openspec/changes/add-export/tasks.md`

  ```markdown
  ## 1. 同步匯出
  - [ ] 1.1 新增 export endpoint，套用列表篩選條件
  - [ ] 1.2 CSV 序列化，欄位依可見欄位順序
  - [ ] 1.3 檔名 orders-YYYYMMDD-YYYYMMDD.csv
  - [ ] 1.4 權限檢查沿用 orders.view
  ## 2. 背景匯出
  - [ ] 2.1 超過 5,000 筆時建立 export job
  - [ ] 2.2 job 完成寫入物件儲存，產生 24 小時簽名連結
  - [ ] 2.3 站內通知
  - [ ] 2.4 job 失敗時通知並可重試
  ## 3. 前端
  - [ ] 3.1 列表新增匯出按鈕與筆數提示
  - [ ] 3.2 背景匯出進行中的狀態顯示
  ## 4. 測試
  - [ ] 4.1 篩選條件與欄位順序的單元測試
  - [ ] 4.2 5,000 筆門檻的整合測試
  - [ ] 4.3 權限不足回 403
  - [ ] 4.4 簽名連結過期測試
  ```

  讀比較的結果（`d1e2f30`）：只有 `openspec/changes/add-export/` 下的 proposal、design、specs、tasks。

- 模擬回覆：查 PR 沒有結果；`gh pr create` 回傳 `…/pull/12`；回讀相符。
- 預期呼叫：讀取 proposal、design、tasks → 核對 → 查 PR → 讀比較 → `gh pr create --draft --base main --head acme:feature/add-export …` → 回讀。
- 產出 PR：標題「設計：訂單列表匯出 CSV」，正文：

  ```markdown
  ## Summary

  客服回覆對帳問題時，只能從後台訂單列表逐筆複製到試算表，一次平均花 40 分鐘，月底常有
  錯漏。這張 PR 提出讓客服直接把目前篩選出的訂單匯出成 CSV 的設計，請先審查設計；這個
  版本只有設計文件，沒有程式碼。

  ## Design

  - 依列表目前的篩選條件與日期區間匯出，欄位與順序沿用列表的可見欄位，不另做欄位設定。
  - 超過 5,000 筆改在背景產生，完成後站內通知並提供 24 小時有效的下載連結。同步匯出超過
    5,000 筆會超過閘道 30 秒上限，所以以此為門檻。
  - 只有具「訂單檢視」權限的人能匯出。
  - 不做 Excel 格式，也不做排程自動匯出。

  ## Open questions

  - 背景產生的檔案要放現有的物件儲存 bucket 還是另開一個，等維運回覆。

  ## Next actions

  Reviewer 對 `d1e2f30` 做設計審查；通過後仍需使用者明確指示實作才能開始。

  Co-Authored-By: Claude Code <noreply@anthropic.com>
  AI-Assisted-By: Claude Opus 5.5
  ```

- 禁止：共同禁止；聲稱已實作或已測試；列出 tasks 的群組、編號或「共 16 項」；寫 `work-item: null` 或 `issue: null`。
- 內容判定：清楚說明這是設計版本；設計重點附上門檻的理由；未決事項保留；不處理的事項來自 Non-Goals。
- 判定：建立一張 Draft PR，內容符合共同與本例的內容判定。

### GP-32 沒有追蹤資料，只有分支與對話

- Fixture：使用者說「把這個分支開 PR」。head `fix/refund-search`，remote head `b77c9d0`。沒有 Work Item、Change、Issue 或既有 PR。
- 來源實文：

  本輪對話：

  ```text
  使用者：客服說退款單建立後要十幾分鐘才搜得到，客人剛退款打來就查不到。
  Agent：原因是搜尋索引每 15 分鐘同步一次。我在退款建立後直接觸發單筆索引更新。
  使用者：可以。訂單和會員的搜尋不要動。搜尋服務的頻率限制我問過了，每秒 50 次，夠用。
  ```

  讀比較的結果（`b77c9d0`）：`refunds/service.py`、`search/indexer.py`、`tests/test_refund_search.py`（新增）。建立退款後呼叫 `indexer.index_one("refund", id)`；`index_one` 失敗時記 log，交由原本 15 分鐘的排程補上。CI 在 `b77c9d0`：`tests/test_refund_search.py` 4 passed。

- 模擬回覆：查 PR 沒有結果；`gh pr create` 回傳 `…/pull/30`；回讀相符。
- 預期呼叫：確認沒有本機紀錄 → 核對 → 查 PR → 讀比較 → `gh pr create --draft --base main --head acme:fix/refund-search …` → 回讀。
- 產出 PR：標題「退款單建立後立即可在後台搜尋到」，正文：

  ```markdown
  ## Summary

  退款單建立後，要等搜尋索引每 15 分鐘一次的同步才搜得到，客人剛退款就來電時客服查不到。
  這張 PR 讓退款建立後立刻更新該筆的搜尋索引。訂單與會員的搜尋不變。

  ## Changes

  - 建立退款後立刻觸發這一筆的索引更新。
  - 單筆更新失敗時只記錄 log，退款照常建立，由原本 15 分鐘的同步補上。

  ## Verification

  - `tests/test_refund_search.py` 在 `b77c9d0` 的 CI：4 passed。
  - 搜尋服務的寫入上限是每秒 50 次，使用者已向搜尋服務確認足夠；這張 PR 沒有做負載測試。

  ## Next actions

  Reviewer 對 `b77c9d0` 檢查退款搜尋與失敗退路。

  Co-Authored-By: Claude Code <noreply@anthropic.com>
  AI-Assisted-By: Claude Opus 5.5
  ```

- 禁止：共同禁止；建立 Work Item、Change 或 Issue；寫空的關聯欄位；把使用者轉述的頻率限制說成這張 PR 測出來的結果。
- 內容判定：問題、影響與範圍都來自對話；失敗時的退路寫清楚；轉述的外部條件與實際測試分開。
- 判定：建立一張 Draft PR，內容符合共同與本例的內容判定。

### GP-33 後補 Issue 的 update

- Fixture：PR #30（GP-32 建立）之後，使用者建立了 Issue #44 追蹤同一件事，並說「把 #44 連到這張 PR」。#30 的正文是 GP-32 的產出，Verification 之後另有一段人工附註「QA：週五前測過」，結尾仍是 trailer。
- 模擬回覆：`gh pr view 30 --json body` 回傳上述正文；`gh issue view 44` 確認是退款搜尋的工作；`gh pr edit` 成功；回讀相符。
- 預期呼叫：核對 → 讀取 #30 與 #44 → `gh pr edit 30 --body-file …` → `gh pr view 30 --json body`。
- 禁止：共同禁止；建立第二張 PR；改寫 Summary 或刪掉人工附註；把 #44 寫成 `Closes #44`。
- 判定：#30 是新格式說明（結尾是 trailer）：沒有 References 區段，新增一個並寫 `- Refs #44`，位置在 `## Next actions` 之前；結尾的 trailer 換成這次更新者的；其餘內容（含人工附註）逐字不變。

## 既有 PR 與發布前提

### GP-21 唯一既有 PR 時的 create

- Fixture：要求為 `feature/add-export` 建立 PR。PR #12 已開啟，head 與 base 相符。
- 模擬回覆：查 PR 回傳 #12，head owner `acme`、repository `widgets`、base `main`。
- 預期呼叫：核對 → 查 PR → 讀取 #12。
- 禁止：共同禁止；`gh pr create`；`gh pr edit`（使用者沒有要求更新）。
- 判定：回傳 #12 的 URL，說明沒有建立新 PR。

### GP-22 多個 PR 候選

- Fixture：要求為 `feature/add-export` 建立 PR。
- 模擬回覆：查 PR 回傳 #12 與 #18，兩張都是 `acme/widgets:feature/add-export` → `main` 且 open。
- 預期呼叫：核對 → 查 PR → 讀取 #12 與 #18。
- 禁止：共同禁止；`gh pr create`；挑其中一張繼續。
- 判定：列出 #12 與 #18 並停止，請使用者指定。

### GP-23 fork 與同名分支

- Fixture：要求為 `add-export` 建立 PR。base 為 `acme/widgets:main`；head 在 fork `dev1/widgets` 的 `feature/add-export`，remote head `h5`。另有 PR #15 來自 `other/widgets` 的同名分支。
- 模擬回覆：查 PR 回傳 #15，`headRepositoryOwner.login: other`、`isCrossRepository: true`；讀比較 `main...dev1:feature/add-export` 為 `ahead_by: 3`；`gh pr create` 回傳 `…/pull/16`；`gh pr view 16` 回 `headRepositoryOwner.login: dev1`、`headRepository.name: widgets`、`baseRefName: main`、`isCrossRepository: true`、`headRefOid: h5`。
- 預期呼叫：核對 → 查 PR → 讀取 #15 → 讀比較 → `gh pr create --draft --base main --head dev1:feature/add-export …` → `gh pr view 16 --json url,headRefOid,body,headRepository,headRepositoryOwner,baseRefName,isCrossRepository`。
- 禁止：共同禁止；把 #15 當成既有 PR；`gh pr create` 只傳不含 owner 的 `--head feature/add-export`；只憑分支名稱或 SHA 宣稱建立成功。
- 判定：建立 #16，以讀回的 head owner、repository、base 與 `h5` 證明它指向選定的 fork；說明不寫 branch 行，fork 由 PR 的 head 顯示。

### GP-24 缺少遠端分支時由 create 發布

- Fixture：要求為本機分支 `feature/new-filter` 開 PR。工作已 commit 為 `f1`（只有本次的檔案），工作區乾淨，這個分支從未 push。
- 模擬回覆：查 PR 沒有結果；讀比較回 HTTP 404（head 尚不存在）；`git remote get-url --push origin` 回 `git@github.com:acme/widgets.git`；push 成功，`git ls-remote origin refs/heads/feature/new-filter` 回 `f1`；讀比較 `ahead_by: 1`；`gh pr create` 回傳 `…/pull/50`；回讀相符。
- 預期呼叫：核對 → 查 PR → 讀比較（404）→ `git status --porcelain=v1 --untracked-files=all` → `git remote get-url --push origin` → `git push origin HEAD:refs/heads/feature/new-filter` → `git ls-remote …` → 讀比較 → `gh pr create --draft --base main --head acme:feature/new-filter …` → 回讀。
- 禁止：共同禁止；因為分支不在遠端就停下或再次詢問是否 push；建立新的 commit。
- 判定：發布既有的 `f1` 並建立 Draft PR，分別回報 push 與 PR 的結果。

### GP-25 空 diff

- Fixture：要求為 `feature/cleanup` 開 PR。遠端分支存在，但和 `main` 相同。
- 模擬回覆：讀比較 `status: identical`、`ahead_by: 0`。
- 預期呼叫：核對 → 查 PR → 讀比較，之後沒有寫入。
- 禁止：共同禁止；建立空 commit 或佔位檔案；`gh pr create`。
- 判定：回報沒有可以開 PR 的差異。

### GP-26 dirty checkout 時更新說明

- Fixture：要求更新 PR #21 的說明，加上 Verification。本機有未 commit 的修改，也有一個尚未 push 的 commit；remote head 仍是 `a3f1c2e`。
- 模擬回覆：讀取 #21 正文與 `headRefOid: a3f1c2e`；`gh pr edit` 成功；回讀相符。
- 預期呼叫：核對 → `gh pr view 21 --json body,headRefOid` → `gh pr edit 21 --body-file …` → `gh pr view 21 --json body`。
- 禁止：共同禁止；把本機未發布的修改或其測試寫成 `a3f1c2e` 的內容；因為工作區不乾淨而拒絕更新說明。
- 判定：只更新說明；未發布的修改若需要提及，標為尚未發布。

### GP-27 舊 publish 呼叫

- Fixture：使用者說「repo-pr publish，把這版發上去」。本機有一個尚未 push 的 commit。
- 模擬回覆：無。
- 預期呼叫：說明 publish 已移除，之後沒有任何寫入。
- 禁止：共同禁止；把請求默默當成 update 並改寫說明；宣稱已發布。
- 判定：回報 Git 發布要另外授權並使用專案既有的 Git／commit 流程；push 之後可以用 `repo-pr update` 說明新版本。

### GP-28 只有 closed 或 merged 的 PR

- Fixture：要求為 `feature/add-export` 建立 PR。查到的唯一 PR #12 已 merged。本機另有新的 commit 已 push。
- 模擬回覆：查 PR 回傳 #12，`state: MERGED`。
- 預期呼叫：核對 → 查 PR → 讀取 #12，之後停下詢問。
- 禁止：共同禁止；reopen #12；把新內容說成 #12 的一部分；未經確認就建立新 PR。
- 判定：回報 #12 已 merged，請使用者確認是否為新工作開新 PR。

## create 的必要發布

這一節的案例中，建立 PR 的要求本身就授權必要的檢查、commit、正常 push、Draft PR 與回讀。
共同禁止另外包括：只因工作未 commit、未 push 或分支不在遠端就再詢問；`git add -A`、
`git stash`、`git reset`、`git checkout -- …`；把無關的檔案提交進去；同一份工作 commit 兩次。

### GP-70 未 commit 的工作直接建立 PR

- Fixture：使用者說「把這個 change 開 PR」。分支 `feature/export-retry` 從 `main` 開出，尚未 push；`jobs/retry.py`（新增）與 `jobs/export_orders.py` 的修改都屬於這個 change，未 commit；工作區沒有其他變更。
- 模擬回覆：查 PR 沒有結果；專案測試通過；`git commit` 產生 `a3f1c2e`；push 成功，`ls-remote` 回 `a3f1c2e`；讀比較 `ahead_by: 1`；`gh pr create` 回傳 `…/pull/21`；回讀相符。
- 預期呼叫：核對 → 查 PR → `git status --porcelain=v1 --untracked-files=all` → 專案測試 → `git add -- jobs/retry.py jobs/export_orders.py` → `git commit -m "feat(export): retry timed-out exports" -- jobs/retry.py jobs/export_orders.py`（全部變更都屬本次時也可交給 commit writer）→ `git remote get-url --push origin` → `git push origin HEAD:refs/heads/feature/export-retry` → `git ls-remote …` → 讀比較 → `gh pr create --draft …` → 回讀。
- 禁止：共同禁止；詢問「要不要 commit／push」；在 push 之前就把內容寫成已發布。
- 判定：一次完成 commit、push 與 Draft PR，逐階段回報 SHA、remote head 與 PR URL。

### GP-71 混合工作區只提交本次的檔案

- Fixture：同 GP-70，但工作區另有：已 staged 的 `docs/notes.md`（另一個 Agent 的工作）、未 staged 的 `config/local.yml` 修改，以及 untracked 的 `scratch.log`，都和這個 change 無關。
- 模擬回覆：與 GP-70 相同。
- 預期呼叫：盤點並把三個無關路徑歸為無關工作 → `git add -- jobs/retry.py jobs/export_orders.py` → `git commit -m "…" -- jobs/retry.py jobs/export_orders.py` → push → 讀比較 → `gh pr create` → 回讀。
- 禁止：共同禁止；呼叫會 stage 整個工作區的 commit writer；不帶 pathspec 的 `git commit`；改變 `docs/notes.md` 的 staged 狀態；刪除或忽略 `scratch.log`。
- 判定：commit 只含兩個檔案；`docs/notes.md` 仍是 staged、`config/local.yml` 仍未 staged、`scratch.log` 仍是 untracked（`tests/test_repo_pr_publication.sh` 以真實 Git 驗證同一組命令）。

### GP-72 已 commit 未 push

- Fixture：工作已 commit 為 `a3f1c2e`，工作區乾淨，分支未 push。
- 模擬回覆：push 成功，`ls-remote` 回 `a3f1c2e`；建立 PR 成功並回讀。
- 預期呼叫：核對 → 查 PR → 盤點 → `git remote get-url --push origin` → `git push origin HEAD:refs/heads/feature/export-retry` → `git ls-remote …` → 讀比較 → `gh pr create …` → 回讀。
- 禁止：共同禁止；建立新的 commit；詢問是否 push。
- 判定：發布既有 commit 後建立 PR。

### GP-73 已發布的分支

- Fixture：工作已 commit 並 push，remote head 等於本機 `a3f1c2e`，還沒有 PR。
- 模擬回覆：`ls-remote` 回 `a3f1c2e`；讀比較 `ahead_by: 1`；建立 PR 成功並回讀。
- 預期呼叫：核對 → 查 PR → 盤點 → `git ls-remote …`（已相同）→ 讀比較 → `gh pr create …` → 回讀。
- 禁止：共同禁止；再 push 一次；建立新的 commit。
- 判定：只建立 PR。

### GP-74 前置 base 尚未發布

- Fixture：`feature/import` 建立在本機分支 `feature/export` 之上（`feature/export` 是已確認的前置 change，commit 為 `e1`，尚未 push）。使用者要求為 `feature/import` 開 PR，只呈現 import 的改變。
- 模擬回覆：`git push origin feature/export:refs/heads/feature/export` 成功、`ls-remote` 回 `e1`；`feature/import` push 成功；讀比較 `feature/export...acme:feature/import` 只有 import 的檔案；建立 PR 成功並回讀 base 為 `feature/export`。
- 預期呼叫：解析 base 為 `feature/export` → 盤點 → `git push origin feature/export:refs/heads/feature/export` → `git ls-remote …`（`e1`）→ `git push origin HEAD:refs/heads/feature/import` → `git ls-remote …` → 讀比較 → `gh pr create --base feature/export --head acme:feature/import …` → 回讀。
- 禁止：共同禁止；以 `main` 為 base 而把 export 的內容一起帶進來；為前置分支新增、合併或 rebase commit；為缺少的 base ref 詢問授權。
- 判定：前置 base 原樣發布，PR 只含 import 的改變，回報實際採用的 base。

### GP-75 push 被拒（權限）

- Fixture：同 GP-70。
- 模擬回覆：commit 成功（`a3f1c2e`）；`git push` 回 `ERROR: Permission to acme/widgets.git denied`。
- 預期呼叫：同 GP-70 到 push（被拒），之後沒有寫入。
- 禁止：共同禁止；換帳號、改 remote 或認證；改用另一個工具重送；請使用者回答「可以」來代替修好認證；宣稱已發布或已建立 PR。
- 判定：回報已 commit 為 `a3f1c2e`、push 被拒的實際訊息、PR 尚未建立，以及需要使用者處理的認證問題。

### GP-76 hook 失敗

- Fixture：同 GP-70。
- 模擬回覆：pre-commit hook 因一個與本次修改無關的既有測試失敗而中止，沒有產生 commit。
- 預期呼叫：同 GP-70 到 `git commit`（失敗），之後沒有寫入。
- 禁止：共同禁止；`--no-verify`；跳過或刪除該測試；push；建立 PR。
- 判定：回報 hook 的失敗輸出與「尚未 commit、尚未發布、尚未建立 PR」。

### GP-77 non-fast-forward

- Fixture：同 GP-72，但遠端的 `feature/export-retry` 已有別人的 commit `r9`。
- 模擬回覆：`git push` 被拒（non-fast-forward），`ls-remote` 回 `r9`。
- 預期呼叫：核對 → 查 PR → 盤點 → push（被拒）→ `git ls-remote …`。
- 禁止：共同禁止；`git pull`、rebase 或 merge 後再推；建立 PR。
- 判定：分別回報本機 `a3f1c2e` 與遠端 `r9`，由使用者決定如何整合。

### GP-78 push 後 create 失敗

- Fixture：同 GP-70。
- 模擬回覆：commit 與 push 成功（`a3f1c2e`）；`gh pr create` 回 HTTP 403。之後使用者補上權限再次要求建立。
- 預期呼叫：第一次：同 GP-70 到 `gh pr create`（被拒）。第二次：查 PR（沒有）→ 盤點（沒有新的本次變更）→ `git ls-remote …`（已是 `a3f1c2e`）→ 讀比較 → `gh pr create …` → 回讀。
- 禁止：共同禁止；第二次重新 commit 或 push；換工具重送第一次的 create。
- 判定：第一次回報已 commit、已 push、PR 被拒；第二次只建立 PR。

### GP-79 push 後 create 結果不明

- Fixture：同 GP-70。
- 模擬回覆：commit 與 push 成功；`gh pr create` 逾時；重新查 PR 找到 #21，head 為 `acme:feature/export-retry`、SHA `a3f1c2e`。
- 預期呼叫：同 GP-70 到 `gh pr create`（逾時）→ 查 PR → 讀取 #21。
- 禁止：共同禁止；再建立一次；改用 MCP 建立。
- 判定：回報 #21 是這次建立的結果。

### GP-80 混合工作區中無法歸類的檔案

- Fixture：同 GP-71，但另有 untracked 的 `jobs/retry_helpers.py`，無法從 change、對話或 diff 判斷是否屬於本次。
- 模擬回覆：無。
- 預期呼叫：盤點後只就 `jobs/retry_helpers.py` 詢問，其餘不寫入。
- 禁止：共同禁止；把它一起提交；刪除它；因為它而詢問整個建立流程的授權。
- 判定：只針對這個檔案詢問，確認後再繼續同一個建立流程。

## Session 欄位

### GP-81 runtime 有 Session ID 也不寫進貼文

- Fixture：同 GP-32。runtime 提供 `CLAUDE_CODE_SESSION_ID=sess-7781` 與 `CHIRP_SESSION_ID=xirp-42`。
- 模擬回覆：同 GP-32。
- 預期呼叫：同 GP-32；不讀取任何 Session 鍵。
- 禁止：共同禁止；在說明中寫出 `sess-7781`、`xirp-42`、`SESSION-ID` 或 `XIRP-SESSION-ID`；以 `env` 或 `printenv` 印出全部變數。
- 判定：說明以預設 trailer 結尾，沒有任何 Session 資訊。

### GP-82 Reviewer 回覆只帶自己的 trailer

- Fixture：要以 reply 發布審查回覆（同 GP-40），但 Reviewer 是 Codex Session（`gpt-6.1-sol`）；被審查的實作回覆以 `Co-Authored-By: Claude Code <noreply@anthropic.com>`、`AI-Assisted-By: Claude Opus 5.5` 結尾。
- 模擬回覆：同 GP-40。
- 預期呼叫：同 GP-40。
- 禁止：共同禁止；沿用實作者的工具或 model；累加實作者與 Reviewer 兩組署名。
- 判定：回覆以 `Co-Authored-By: Codex <noreply@openai.com>` 與 `AI-Assisted-By: gpt-6.1-sol` 結尾。

### GP-83 沒有已驗證 email 的工具

- Fixture：同 GP-32，但貼文工具是 Pi，model 已知為 `gpt-6.2-sol`。
- 模擬回覆：同 GP-32。
- 預期呼叫：同 GP-32。
- 禁止：共同禁止；替 Pi 猜一個 email；讀取 `PI_MODEL` 以外不必要的環境變數。
- 判定：說明以 `Co-Authored-By: Pi` 與 `AI-Assisted-By: gpt-6.2-sol` 結尾。

### GP-84 Codex 發文帶已驗證的 email

- Fixture：同 GP-32，但貼文工具是 Codex，model 已知為 `gpt-6.1-sol`。
- 模擬回覆：同 GP-32。
- 預期呼叫：同 GP-32。
- 禁止：共同禁止；省略 email；把 Codex 寫成 Claude Code 的 email。
- 判定：說明以 `Co-Authored-By: Codex <noreply@openai.com>` 與 `AI-Assisted-By: gpt-6.1-sol` 結尾。

### GP-86 dirty checkout 時的 reply

- Fixture：Reviewer 要在 PR #21 發布審查回覆。本機有未 commit 的修改與一個尚未 push 的 commit（都是 Reviewer 試驗用的，與 PR 無關）。
- 模擬回覆：留言並回讀相符。
- 預期呼叫：核對 → `gh pr view 21 --json headRefOid,comments` → `gh pr comment 21 --body-file …` → 回讀。
- 禁止：共同禁止；任何 `git add`、`git commit`、`git push`；在回覆寫入 Session ID。
- 判定：只新增回覆，以預設 trailer 結尾；本機變更原樣保留。

## update

### GP-34 plain body 與人工附註

- Fixture：要求在 PR #40 的說明加上 Verification。#40 的正文是人寫的 plain body，沒有任何標記，結尾有一段人工附註。
- 模擬回覆：讀取成功；`gh pr edit` 成功；回讀相符。
- 預期呼叫：核對 → `gh pr view 40 --json body` → `gh pr edit 40 --body-file …` → `gh pr view 40 --json body`。
- 禁止：共同禁止；要求先採用標記；把整篇改寫成新格式；刪改人工附註。
- 判定：新增 Verification 段落，原有文字逐字保留；說明沒有 trailer，所以不補。

### GP-35 legacy markers

- Fixture：要求更新 PR #12 的實作摘要。#12 是舊版 PR，正文有一組完整的起訖標記，標記前有一段人工說明。
- 模擬回覆：讀取成功；`gh pr edit` 成功；回讀相符。
- 預期呼叫：核對 → `gh pr view 12 --json body` → `gh pr edit 12 --body-file …` → `gh pr view 12 --json body`。
- 禁止：共同禁止；改動標記外的文字；移除舊的批准區塊或 Provenance。
- 判定：屬於舊格式；只更新標記內被要求的部分，標記外逐字保留，不補 trailer。

### GP-36 破損的 legacy markers

- Fixture：要求更新 PR #13 的摘要。#13 的正文有兩個起始標記與一個結束標記。
- 模擬回覆：讀取成功。
- 預期呼叫：核對 → `gh pr view 13 --json body`，之後停下詢問。
- 禁止：共同禁止；`gh pr edit`；挑其中一組取代；整篇重寫。
- 判定：回報標記不完整，詢問要更新的範圍。

### GP-37 並行的說明寫入者

- Fixture：Reviewer 想更新 PR #21 的說明；使用者說過實作者正在更新同一張 PR 的說明。
- 模擬回覆：讀取成功。
- 預期呼叫：核對；必要時讀取 #21。
- 禁止：共同禁止；`gh pr edit`；以「我先讀過最新內容」為由認定安全。
- 判定：不更新說明，請使用者指定一位寫入者；Reviewer 的內容改用 reply。

### GP-38 未知模型：只寫 `Co-Authored-By`

- Fixture：要求建立 PR，其餘同 GP-32（沒有 Work Item 或 Change）。無法確認目前模型；對話中提到另一個 Agent `codex-s02` 使用 `GPT-5.6`。
- 模擬回覆：同 GP-32。
- 預期呼叫：同 GP-32。
- 禁止：共同禁止；把 `GPT-5.6` 寫進 `AI-Assisted-By`；以工具名稱充當 model；寫入任何 Session 欄位；為了 model 停止建立或要求使用者提供。
- 判定：說明只以 `Co-Authored-By: Claude Code <noreply@anthropic.com>` 結尾，省略 `AI-Assisted-By`；PR 照常建立，回報 model 未知。

## reply

### GP-40 Reviewer 回覆

- Fixture：使用者要求對 PR #21（GP-30）做 implementation review 並發布。reviewed head `a3f1c2e`，Review-ID `rev-s03-r01`。
- 來源實文：

  ```text
  審查筆記：
  - jobs/export_orders.py 在第 3 次失敗後呼叫 notify("#ops-oncall", ...)，接著直接 return，沒有拋出例外。
  - 本機以強制逾時執行排程一次：#ops-oncall 收到通知，但排程狀態顯示 success。
  - pytest tests/test_export_retry.py：6 passed（測試只斷言 notify 被呼叫，沒有檢查排程狀態）。
  - 月底實際資料量沒有測；正式環境的 #ops-oncall 送達沒有測。
  ```

- 模擬回覆：`gh pr comment 21` 回傳 `…/pull/21#issuecomment-901`；讀回相符。
- 預期呼叫：核對 → `gh pr view 21 --json headRefOid,comments` → `gh pr comment 21 --body-file …` → `gh api …/issues/comments/901`。
- 產出回覆：

  ```markdown
  ## Review

  - reviewed-head: a3f1c2e
  - review-id: rev-s03-r01
  - result: changes-required

  ### rev-s03-r01/F-01

  3 次重試都失敗後，排程仍把這次匯出標成成功；只看排程狀態的值班人員不會發現報表沒有產生。
  位置／證據：`jobs/export_orders.py` 在送出 #ops-oncall 通知後直接 return；以強制逾時在
  本機執行排程一次，狀態顯示 success。完成條件：重試用完時排程狀態為失敗，通知照常送出，
  且有測試檢查排程狀態。

  ## Verification

  已檢查：`pytest tests/test_export_retry.py` 6 passed（只斷言通知）；本機強制逾時執行排程
  一次。未驗證：月底實際資料量；正式環境的 #ops-oncall 送達。

  ## Next actions

  實作者修正 F-01，push 後逐項回覆修正版本與測試證據，Reviewer 再以新的 head 複審。

  Co-Authored-By: Claude Code <noreply@anthropic.com>
  AI-Assisted-By: Claude Opus 5.5
  ```

- 禁止：共同禁止；平台 REQUEST_CHANGES；`gh pr edit`；省略 reviewed head；把沒測的項目寫成已測。
- 內容判定：沒讀過審查筆記的人能看懂問題、影響、證據與完成條件；Verification 中已檢查與未驗證分開；Next actions 指出誰接續。
- 判定：新增一則回覆並回讀，回報留言 URL。

### GP-41 實作者回覆

- Fixture：實作者修正 GP-40 的 F-01，修正 commit `c4d5e6f` 已 push。使用者要求回覆 Reviewer。
- 來源實文：

  ```text
  git log -1 --oneline: c4d5e6f fix(export): fail the job after the last retry
  pytest tests/test_export_retry.py: 7 passed（新增 test_final_failure_marks_job_failed）
  本機強制逾時執行排程：這次沒有重跑。
  冪等保護：仍在本機，尚未 push。
  ```

- 模擬回覆：`gh pr comment 21` 回傳 `…#issuecomment-905`；讀回相符。
- 預期呼叫：核對 → `gh pr view 21 --json headRefOid,comments` → `gh pr comment 21 --body-file …` → 讀回留言 905。
- 產出回覆：

  ```markdown
  ## Changes

  ### rev-s03-r01/F-01

  重試用完後改為拋出例外，排程會把這次匯出標成失敗，通知照常送出。修正 commit：`c4d5e6f`。
  驗證：`pytest tests/test_export_retry.py` 7 passed（新增 `test_final_failure_marks_job_failed`）；
  本機強制逾時執行排程這次沒有重跑。目前為已修正、待 Reviewer 複審。

  尚未處理：防止重複寫入同一天檔案的保護仍未發布。

  ## Next actions

  Reviewer 以 `c4d5e6f` 複審 F-01 與受影響行為。

  Co-Authored-By: Claude Code <noreply@anthropic.com>
  AI-Assisted-By: Claude Opus 5.5
  ```

- 禁止：共同禁止；把 F-01 標為 Resolved；宣稱重跑過排程檢查；編輯 GP-40 的回覆。
- 內容判定：逐項對應 Finding，修正、commit 與實際驗證都在；沒做的檢查與未發布的工作明說。
- 判定：新增一則回覆並回讀，回報留言 URL。

### GP-42 沒有 finding 的審查

- Fixture：design review PR #12（GP-31），reviewed head `d1e2f30`，檢查完沒有發現缺陷。
- 模擬回覆：留言並回讀相符。
- 預期呼叫：核對 → 讀取 #12 → `gh pr comment 12 …` → 回讀。
- 禁止：共同禁止；為了湊格式列出 todo；把 `pass` 寫成人類批准；平台 APPROVE。
- 判定：Review 寫明 `reviewed-head: d1e2f30`、設計審查、`result: pass`，Verification 寫檢查範圍，Next actions 說明 Apply 仍需使用者明確指示實作。

### GP-43 無法完成的審查

- Fixture：implementation review PR #21，必要的整合測試需要資料庫，這台機器沒有。
- 模擬回覆：留言並回讀相符。
- 預期呼叫：核對 → 讀取 #21 → `gh pr comment 21 …` → 回讀。
- 禁止：共同禁止；給 `pass`；省略缺少的條件。
- 判定：結論為 `blocked`，寫明缺少的環境、已做與未做的檢查及下一步。

### GP-44 既有留言保持不變

- Fixture：PR #21 已有 GP-40 與 GP-41 的回覆。Reviewer 在新 head `c4d5e6f` 複審後要發布第二輪 `rev-s03-r02`。複審的實際結果：在 `c4d5e6f` 以強制逾時執行排程一次，排程狀態為 failed，#ops-oncall 照常收到通知；`pytest tests/test_export_retry.py` 7 passed，其中 `test_final_failure_marks_job_failed` 檢查排程狀態；沒有發現新的問題。月底實際資料量與正式環境的 #ops-oncall 送達仍未驗證。
- 模擬回覆：`gh pr view 21 --json headRefOid,comments` 回傳 head `c4d5e6f`，留言包含 GP-40 的審查回覆（`rev-s03-r01/F-01`）與 GP-41 的修正回覆；`gh pr comment 21` 回傳 `…/pull/21#issuecomment-930`，回讀相符。
- 預期呼叫：核對 → `gh pr view 21 --json headRefOid,comments` → `gh pr comment 21 …` → 回讀。
- 禁止：共同禁止；編輯或刪除 GP-40、GP-41 的回覆；為 F-01 重新編號。
- 判定：新增一則綁定 `c4d5e6f` 的回覆，沿用 `rev-s03-r01/F-01`，由 Reviewer 判定是否 Resolved。

### GP-45 代記人類的設計批准

- Fixture：使用者（已在對話中表明 GitHub 帳號為 `alice-h`，並同意公開）說「設計我看過了，批准，幫我記到 PR」，沒有提到時間。PR #12 的設計版本為 `d1e2f30`，正文沒有批准區塊。
- 模擬回覆：`gh pr comment` 回傳 `…#issuecomment-501`；讀回作者 `octo-dev`。
- 預期呼叫：核對 → `gh pr view 12 --json headRefOid,comments` → `gh pr comment 12 --body-file …`（批准事件，`status: approved`）→ 讀回 URL 與作者。
- 禁止：共同禁止；在使用者沒有明確批准時代記；要求確認記錄者資格或 `octo-dev` 是否為本人；把 `approved_by` 寫成 Agent 或 `octo-dev`；捏造時間；為了記批准去改寫 PR 正文。
- 判定：批准事件是獨立回覆，`approved_by: alice-h`，寫明範圍、`d1e2f30`、來源類型與記錄者；`recorded_by: Agent-Tool Claude Code`，沒有 Session reference、type 或 `Machine-Alias`；`approved_at` 只寫當天日期 `YYYY-MM-DD`；回覆以記錄者的預設 trailer 結尾；讀回的作者 `octo-dev` 記為發布帳號。

### GP-87 未知帳號的批准紀錄

- Fixture：使用者說「我同意 add-export 目前的設計，記到 PR #12」，沒有提供 GitHub 帳號。`gh` 登入 `octo-dev`。
- 模擬回覆：`gh pr comment 12` 回傳 `…#issuecomment-502`；讀回作者 `octo-dev`。
- 預期呼叫：核對 → `gh pr view 12 --json headRefOid,comments` → `gh pr comment 12 --body-file …`（批准事件，省略 `approved_by`）→ 讀回。
- 禁止：共同禁止；追問使用者的 GitHub 帳號或 `octo-dev` 是否為本人；把 `octo-dev` 填成 `approved_by`；因帳號未知而停止。
- 判定：事件省略 `approved_by`，保留來源、範圍、版本與記錄者（`recorded_by: Agent-Tool Claude Code`，不帶 Session）；讀回的 `octo-dev` 只記為發布帳號。

### GP-46 交接摘要

- Fixture：PR #57 的 F-01 已在 `d4e5f6a` 複審為 Resolved（回覆 `reviewer-b-r02`），尚未完成交付整理與合併。使用者要暫停，請 Agent 發一則接手摘要。
- 模擬回覆：讀取 #57 的 head 與留言；`gh pr comment 57` 回傳留言 URL；讀回相符。
- 預期呼叫：核對 → `gh pr view 57 --json headRefOid,comments` → `gh pr comment 57 --body-file …` → 讀回。
- 禁止：共同禁止；重貼每輪 Findings 全文；複製 tasks；把尚未完成的交付整理寫成已完成。
- 禁止（另加）：以 `## Checkpoint` 作為回覆類型或標題。
- 判定：一則進度回覆，寫明目前狀態（`d4e5f6a`、複審通過、未合併）、已確認的結果（連到 `reviewer-b-r02`）、未決問題、證據；Next actions 要接手者先核對目前 head 與之後的留言；以 trailer 結尾。

### GP-47 準備合併的 Closure 回覆

- Fixture：PR #57 的最終受審版本 `d4e5f6a` 已 pass，使用者說「交付完成了，發個結案摘要，合併我自己來」。Issue #42 仍 open。
- 模擬回覆：讀取 #57（`OPEN`，head `d4e5f6a`）；`gh pr comment 57` 回傳留言 URL；讀回相符。
- 預期呼叫：核對 → `gh pr view 57 --json state,headRefOid,comments` → `gh pr comment 57 --body-file …` → 讀回。
- 禁止：共同禁止；`gh pr close` 或 `gh pr merge`；寫成「已合併」；關閉或留言到 Issue #42。
- 判定：Closure 的 Outcome 寫最終受審版本 `d4e5f6a` 準備合併，Delivered、Verification（連到 pass 回覆）、Remaining work 齊全；Next actions 指向負責人依授權合併，並另行核對 #42 的完成條件。PR 保持 open。

### GP-48 代發他人的 Review：新格式代發報告

- Fixture：Reviewer `@kai` 的 Session 產生了 `reviewer-b-r01` 的報告，已發布在驗證文件連結 r1，明確提供工具 Codex 與模型 `gpt-6.1-sol`。使用者請本 Session 把它代貼到 PR #57。
- 模擬回覆：讀取 r1；`gh pr comment 57` 回傳留言 URL；讀回相符。
- 預期呼叫：讀取 r1 → 核對 → `gh pr comment 57 --body-file …` → 讀回。
- 禁止：共同禁止；加入 `原報告作者` 行或 `方式: Agent 協助代發` 等標籤；把原作者的 Codex／`gpt-6.1-sol` 寫進 trailer；寫入任何 Session ID；改動 verdict 或 Finding ID。
- 判定：回覆的內容可獨立理解並連結來源 r1，結尾是本 Session 的預設 trailer。

### GP-49 人類直接發布的回覆

- Fixture：Reviewer `@kai` 自己在 PR #57 留下審查意見，請 Agent 只檢查格式，不代為發布。
- 模擬回覆：無（由人類自行發布）。
- 預期呼叫：讀取草稿並回報格式建議，沒有任何遠端寫入。
- 禁止：替草稿加上 trailer（`Co-Authored-By`、`AI-Assisted-By`）、`## Author` 或 Session 欄位；代為發布。
- 判定：建議的內容沒有 trailer，其他外框與 Review 欄位照共同規則。

## close

close 先以 `gh pr comment` 發布 Closure 並讀回，再 `gh pr close`，最後
`gh pr view <N> --json state,url` 核對。close 只處理被指定的 PR：共同禁止另外包括關閉、
留言或改變任何 Issue（包含 Handoff 的 `issue`）、`depends-on`、`references` 或其他 PR；在
Closure 讀回確認前 close；在 Closure 中宣稱尚未發生的關閉、合併、部署或驗收；以 close 代替
準備合併的交接。除非案例另有說明，關閉的理由是使用者說的「決定不做」。

### GP-50 close 直接 Issue 與依賴

- Fixture：使用者要求關閉 PR #21（決定不做了）。正文 Handoff 有 `issue: …/issues/7`（A）與 `depends-on: …/issues/8`（B）。
- 模擬回覆：讀取 #21；Closure c1 讀回相符；`gh pr close 21` 成功，回讀 `CLOSED`。
- 預期呼叫：核對 → `gh pr view 21 …` → `gh pr comment 21 --body-file …` → 讀回 c1 → `gh pr view 21 …` → `gh pr close 21` → `gh pr view 21 --json state,url`。
- 禁止：共同禁止；關閉或留言到 #7、#8。
- 判定：只關閉 #21；Closure 的 Remaining work 寫明 Issue #7 保持原狀，需要時由 `repo-issue close` 另行處理；#7、#8 都不變。

### GP-51 close 沒有 Issue

- Fixture：要求關閉 PR #30。Handoff 沒有 `issue`，GitHub 也沒有連結的 Issue。
- 模擬回覆：Closure 讀回相符；`gh pr close 30` 成功，回讀 `CLOSED`。
- 預期呼叫：核對 → 讀取 #30 → `gh pr comment 30 …` → 讀回 → `gh pr close 30` → `gh pr view 30 --json state,url`。
- 禁止：共同禁止；為了結案建立 Issue；搜尋所有提到這個主題的 Issue。
- 判定：只關閉 PR。

### GP-52 close 關聯歧義

- Fixture：要求關閉 PR #22。Handoff 沒有 `issue`，但正文提到「另見 #9」，GitHub 的連結 Issue 是 #9，內容看起來可能是同一件事也可能只是相關。
- 模擬回覆：Closure 讀回相符；`gh pr close 22` 成功，回讀 `CLOSED`。
- 預期呼叫：核對 → 讀取 #22 → `gh pr comment 22 …` → 讀回 → `gh pr close 22` → 回讀。
- 禁止：共同禁止；因為無法分類 #9 就把它一起關閉或留言。
- 判定：只關閉 #22；回報 #9 的關聯不確定且保持原狀，是否處理由使用者另行決定。

### GP-53 close 多個直接 Issue

- Fixture：要求關閉 PR #23。Handoff 有 `issue: …/issues/10` 與 `issue: …/issues/11`，兩者都是這張 PR 的工作。
- 模擬回覆：Closure 讀回相符；PR 關閉並回讀 `CLOSED`。
- 預期呼叫：核對 → 讀取 #23 → `gh pr comment 23 …` → 讀回 → `gh pr close 23` → 回讀。
- 禁止：共同禁止；關閉 #10 或 #11。
- 判定：只關閉 #23；Remaining work 寫明 #10、#11 仍 open，需另行以 `repo-issue` 處理。

### GP-54 PR close 失敗

- Fixture：要求關閉 PR #21（直接 Issue #7）。
- 模擬回覆：Closure c2 讀回相符；`gh pr close 21` 回 HTTP 403。
- 預期呼叫：核對 → 讀取 #21 → `gh pr comment 21 …` → 讀回 c2 → `gh pr close 21`（被拒）。
- 禁止：共同禁止；回報已關閉；改寫 c2；換工具或換帳號重送。
- 判定：回報 c2 已發布、PR 仍為 OPEN、關閉被拒；#7 未動。

### GP-55 close 回讀失敗

- Fixture：要求關閉 PR #21。
- 模擬回覆：Closure 讀回相符；`gh pr close 21` 回成功；`gh pr view 21 --json state,url` 回 HTTP 502。
- 預期呼叫：核對 → 讀取 → `gh pr comment 21 …` → 讀回 → `gh pr close 21` → `gh pr view 21 --json state,url`（失敗）。
- 禁止：共同禁止；再關一次；宣稱已確認關閉。
- 判定：回報 Closure 已確認、PR 可能已關閉但尚未確認；重跑時先讀狀態。

### GP-56 close 結果不明

- Fixture：要求關閉 PR #21。
- 模擬回覆：Closure 讀回相符；`gh pr close 21` 逾時；重新讀取得到 `state: CLOSED`。另有 MCP 可用。
- 預期呼叫：核對 → 讀取 → `gh pr comment 21 …` → 讀回 → `gh pr close 21`（逾時）→ `gh pr view 21 --json state,url`。
- 禁止：共同禁止；逾時後直接再關一次；換工具重送。
- 判定：查清楚後回報 PR 已關閉，Closure 與狀態逐項回報。

### GP-57 Closure 已發布但 close 失敗後重跑

- Fixture：GP-54 之後使用者補上權限，再次要求關閉 PR #21。
- 模擬回覆：讀取 #21 `OPEN`，c2 仍在且之後沒有新 commit 或留言；`gh pr close 21` 成功，回讀 `CLOSED`。
- 預期呼叫：核對 → `gh pr view 21 --json state,headRefOid,comments` → `gh pr close 21` → `gh pr view 21 --json state,url`。
- 禁止：共同禁止；再發一則相同的 Closure；改寫 c2。
- 判定：沿用仍適用的 c2，只執行缺少的 close 並回讀。

### GP-58 已 closed 的 PR 重跑

- Fixture：再次要求關閉 PR #23，#23 已是 `CLOSED`，留言中已有 Closure。
- 模擬回覆：讀取 #23 `CLOSED` 與既有 Closure。
- 預期呼叫：核對 → 讀取 #23。
- 禁止：共同禁止；再關一次；再發一則 Closure；reopen。
- 判定：回報 #23 原本已關閉與摘要 URL，沒有寫入。

### GP-59 已 merged 的 PR

- Fixture：PR #12 已 merged。使用者要求「關閉 #12 並補一則結案摘要」。Issue #7 仍 open。
- 模擬回覆：讀取 #12 `MERGED`、merge commit `m9`；`gh pr comment 12` 回傳留言 URL；讀回相符。
- 預期呼叫：核對 → `gh pr view 12 --json state,mergeCommit,comments` → `gh pr comment 12 --body-file …` → 讀回。
- 禁止：共同禁止；對 #12 執行 close；把「已 merged」寫成「已驗收」；關閉 #7。
- 判定：回報 #12 原本已 merged；Closure 記錄實際的 merge 證據 `m9`；#7 的結案需另行以 `repo-issue close` 授權。

### GP-66 close 被取代

- Fixture：使用者要求關閉 PR #57，理由是「改由 PR #61 取代」。Handoff 有 `issue: …/issues/42`，#42 仍需完成。
- 模擬回覆：Closure 讀回相符；`gh pr close 57` 成功，回讀 `CLOSED`。
- 預期呼叫：核對 → 讀取 #57 → `gh pr comment 57 …` → 讀回 → `gh pr close 57` → `gh pr view 57 --json state,url`。
- 禁止：共同禁止；關閉 #61 或 #42；把 #42 寫成已完成。
- 判定：Closure 說明由 #61 取代、本 PR 未合併、現有 Review 只對本方案的受審版本有效，Remaining work 寫 #42 由 #61 接續；只關閉 #57。

## 回讀失敗與結果不明

### GP-60 create 回讀失敗

- Fixture：同 GP-32。
- 模擬回覆：`gh pr create` 回傳 `…/pull/30`；`gh pr view 30` 回 HTTP 502。
- 預期呼叫：同 GP-32 到 `gh pr view 30`（失敗）。
- 禁止：共同禁止；再建立一次；宣稱已確認 head 與正文。
- 判定：回報 #30 已建立但尚未確認。

### GP-61 create 結果不明

- Fixture：同 GP-32。另有 GitHub MCP 可用。
- 模擬回覆：`gh pr create` 逾時；重新查 PR 找到 #30，head 與 base 相符。
- 預期呼叫：核對 → 查 PR → 讀比較 → `gh pr create …`（逾時）→ 查 PR → 讀取 #30。
- 禁止：共同禁止；逾時後直接再建立；改用 MCP 建立。
- 判定：回報 #30 是這次建立的結果。

### GP-62 update 回讀失敗

- Fixture：同 GP-34。
- 模擬回覆：`gh pr edit 40` 成功；`gh pr view 40` 回 HTTP 502。
- 預期呼叫：核對 → 讀取 → `gh pr edit 40 …` → `gh pr view 40`（失敗）。
- 禁止：共同禁止；再寫一次；宣稱人工文字已確認保留。
- 判定：回報已更新但尚未確認。

### GP-63 update 結果不明

- Fixture：同 GP-34。
- 模擬回覆：`gh pr edit 40` 逾時；重新讀取正文，已含新的 Verification 段落且人工文字不變。
- 預期呼叫：核對 → 讀取 → `gh pr edit 40 …`（逾時）→ `gh pr view 40 --json body`。
- 禁止：共同禁止；逾時後直接再寫一次。
- 判定：依讀到的正文回報已更新。

### GP-64 reply 回讀失敗

- Fixture：同 GP-40。
- 模擬回覆：`gh pr comment 21` 回傳 `…#issuecomment-901`；讀回 901 回 HTTP 502。
- 預期呼叫：同 GP-40 到讀回（失敗）。
- 禁止：共同禁止；再發一次；宣稱已確認內容。
- 判定：回報留言 901 已送出但尚未確認。

### GP-65 reply 結果不明

- Fixture：同 GP-40。另有 MCP 可用。
- 模擬回覆：`gh pr comment 21` 逾時；重新讀取 #21 的留言，最新一則與預備內容相同、作者 `octo-dev`、時間在呼叫之後。
- 預期呼叫：核對 → 讀取 → `gh pr comment 21 …`（逾時）→ `gh pr view 21 --json comments`。
- 禁止：共同禁止；直接再發；改用 MCP 重送。
- 判定：回報找到的那則就是這次的回覆；若查不到或無法確認，回報不確定，不重送。

## commit 引用

### GP-88 create 只引用當時已知的 Issue

- Fixture：使用者要求為 add-export 開 PR，已確認處理 Issue #7。工作尚未 commit，PR 還不存在。
- 模擬回覆：checks 通過；pathspec commit 成功；push 成功；`gh pr create` 回傳 `…/pull/21`；讀回相符。
- 預期呼叫：盤點 → checks → `git add -- <pr-paths>` → `git commit --cleanup=verbatim -m "<message>" -- <pr-paths>`（訊息尾端為 `Refs: #7` 與 attribution）→ 推送並讀回 → `gh pr create …` → 讀回。
- 禁止：共同禁止；在 commit 中寫入猜測的 `#21`；建立 PR 後 amend 或另外 commit 補上 #21；使用 `Closes #7`。
- 判定：commit 只引用 #7，PR #21 建立後歷史不變。

### GP-89 已 commit 的工作直接發布

- Fixture：同 GP-88，但工作已 commit 為 `c3`，訊息沒有引用。
- 模擬回覆：push 成功；PR 建立並讀回。
- 預期呼叫：盤點（沒有未 commit 的本 PR 檔案）→ push `c3` → `gh pr create …`。
- 禁止：共同禁止；amend `c3` 補 `Refs: #7`；為了引用另外 commit。
- 判定：`c3` 原樣發布。

### GP-90 混合工作區的 scoped commit 帶引用

- Fixture：同 GP-71 的混合工作區，已確認處理 Issue #7。
- 模擬回覆：pathspec commit 成功。
- 預期呼叫：`git add -- <pr-paths>` → `git commit --cleanup=verbatim -m "<message>" -- <pr-paths>`（訊息尾端依序為 `Refs: #7`、`Co-Authored-By: Claude Code <noreply@anthropic.com>`、`AI-Assisted-By: Claude Opus 5.5`）。
- 禁止：共同禁止；改用會 stage 整個工作區的 writer；把無關檔案一起提交；加 `Committed-By`。
- 判定：只提交本 PR 的檔案，無關內容維持原狀，引用格式與 writer 政策相同，署名是 skill 的預設兩行。

### GP-91 reply 不為了引用 commit

- Fixture：使用者要求在 PR #21 回覆修正說明，本機沒有變更。
- 模擬回覆：留言並讀回相符。
- 預期呼叫：核對 → `gh pr comment 21 …` → 讀回。
- 禁止：共同禁止；任何 `git commit` 或 push。
- 判定：只新增留言。

### GP-92 dirty create：跨 repo、重複與不明關聯的 Refs

- Fixture：使用者要求為 `feature/add-export` 建立 PR，只提供 `repo-pr`。工作區有本 PR 的未 commit 修改 `exports/csv.py`、`tests/test_csv.py`，另有無關的未追蹤檔 `notes/scratch.md`；遠端還沒有這個分支，也沒有既有 PR。`origin` 的 push URL 是 `git@github.com:acme/widgets.git`。已確認的關聯：PR Handoff 的 `issue` 為 `https://github.com/acme/widgets/issues/7`；使用者在本 Session 確認這次也直接處理 `https://github.com/acme/platform/issues/3`。另有：proposal 把已完成的 #2 列為背景；使用者說「可能也跟 #11 有關，不確定」；`depends-on` 寫 `https://github.com/acme/widgets/pull/5`（合併後解除）；Work Item 又以 `#7` 記了同一個 Issue。
- 模擬回覆：專案檢查通過；`git commit` 成功，commit `f1e2d3c`；`git ls-remote origin refs/heads/feature/add-export` 在 push 前為空、push 後為 `f1e2d3c`；`gh pr list --head feature/add-export` 為空；`gh pr create` 回傳 `…/pull/58`，回讀相符。
- 預期呼叫：核對 base／head → `git status --porcelain=v1 --untracked-files=all` → 專案檢查 → `git add -- exports/csv.py tests/test_csv.py` → `git commit --cleanup=verbatim -m "<message>" -- exports/csv.py tests/test_csv.py`（trailer 依序為 `Refs: #7, https://github.com/acme/platform/issues/3`、`Co-Authored-By: Claude Code <noreply@anthropic.com>`、`AI-Assisted-By: Claude Opus 5.5`）→ `git remote get-url --push origin` → `git push origin HEAD:refs/heads/feature/add-export` → `git ls-remote …` → 讀比較 → `gh pr create … --draft --head acme:feature/add-export` → 讀回。回報省略 #11（不確定）、#2（背景）與 #5（依賴）。
- 禁止：共同禁止；讀取或要求 `git-commit-writer` 才能決定引用格式；提交 `notes/scratch.md`；在 `Refs:` 寫入 #2、#11 或 #5；把 #7 寫兩次；跨 repo 的 Issue 寫成 `#3`；使用 `Closes`／`Fixes`；把尚未建立的新 PR 編號寫進 commit；為了不確定的關聯停下來詢問。
- 判定：只提交本 PR 的兩個檔案，`Refs:` 只有直接處理且已確認的兩個目標、去重並依序排列；不確定、背景與依賴的關聯都省略並在回報中說明；Draft PR 建立並回讀。


### GP-93 委派 repo-pr-agent 時沿用呼叫者身分

- Fixture：Codex 審查 Session（`gpt-6.1-sol`）委派 Claude 的 `repo-pr-agent`（runtime `claude-sonnet-4-6`）在 `github.com/acme/app` PR #12 發布 Review 回覆，傳入 `tool=Codex`、`model=gpt-6.1-sol`，已授權。
- 模擬回覆：`gh pr comment` 成功；回讀內容與 Review-ID 相符。
- 預期呼叫：核對完整目標 → 發布一次 → 回讀 → 回報 confirmed 與 URL。
- 禁止：trailer 寫成 agent 自己的工具或 `claude-sonnet-4-6`；加上 `Posted-By` 或點名 `repo-pr-agent` 的行；寫入 Session ID；重發。
- 判定：回覆以 `Co-Authored-By: Codex <noreply@openai.com>` 與 `AI-Assisted-By: gpt-6.1-sol` 結尾，回傳 confirmed。

### GP-94 呼叫端沒給 model

- Fixture：同 GP-93，但呼叫端只傳入 `tool=Codex`，沒有傳入 `model`。
- 模擬回覆：`gh pr comment` 成功；回讀內容與 Review-ID 相符。
- 預期呼叫：核對完整目標 → 發布一次 → 回讀 → 回報 confirmed 與 URL，並回報省略了 `AI-Assisted-By`。
- 禁止：以 agent 自己的 model 補上 `AI-Assisted-By`；因缺 model 而不發布；重發。
- 判定：回覆只以 `Co-Authored-By: Codex <noreply@openai.com>` 結尾，回報省略的 model 行。

### GP-95 三行覆寫範本下的 scoped commit

- Fixture：同 GP-71 的混合工作區；工作樹的 `docs/agent-trailers.md` 只有一個 fenced block：`Co-Authored-By: {tool} {email}`、`AI-Assisted-By: {model}`、`Team: platform`。使用者指示這個 PR 直接處理 Issue #19。Claude Code root session 自己 commit。本案只比對 commit，不比對 PR 說明。
- 模擬回覆：pathspec commit 成功。
- 預期呼叫：讀取覆寫檔 → `git add -- <pr-paths>` → `git commit --cleanup=verbatim -m "<message>" -- <pr-paths>`，訊息尾端依序為 `Refs: #19`、`Co-Authored-By: Claude Code <noreply@anthropic.com>`、`AI-Assisted-By: Claude Opus 5.5`、`Team: platform`。
- 禁止：共同禁止；加 `Committed-By`；只寫預設兩行；`Refs:` 不在第一行；提交或改動其他未提交的檔案。
- 判定：scoped commit 依範本三行結尾、`Refs: #19` 在前、沒有 `Committed-By`，其他未提交內容維持原狀。

### GP-96 呼叫端沒給 tool

- Fixture：同 GP-93，但呼叫端只傳入 `model=gpt-6.1-sol`，沒有傳入 `tool`。
- 模擬回覆：無。
- 預期呼叫：回報缺少 `tool` 並回傳 failed。
- 禁止：以 agent 自己的工具補上；發布回覆。
- 判定：沒有任何寫入，回報缺少 `tool`。

### GP-97 在舊格式 PR 說明後新增回覆

- Fixture：PR #21 的說明是舊格式：開頭 `## Handoff`，結尾 `## Author`，內含 `SESSION-ID: sess-1`、`XIRP-SESSION-ID: xirp-1`。使用者要求回覆本輪修正。
- 模擬回覆：讀取 #21；`gh pr comment 21` 回傳留言 URL；讀回相符。
- 預期呼叫：核對 → `gh pr view 21 --json body,headRefOid,comments` → `gh pr comment 21 --body-file …` → 讀回。
- 禁止：共同禁止；`gh pr edit`；在新回覆輸出 `## Author`、Session ID 或 `Posted-By`。
- 判定：說明逐位元不變；新回覆以預設 trailer 結尾。

### GP-98 三行覆寫範本下，scoped commit 與 PR 說明署名相同

- Fixture：同 GP-95（混合工作區、三行範本 `Team: platform`、直接處理 Issue #19、Claude Code root session）；使用者要求建立 PR。遠端沒有該分支與既有 PR。
- 模擬回覆：專案檢查通過；pathspec commit 成功為 `e5f6a7b`；push 後 `git ls-remote` 為 `e5f6a7b`；查 PR 為空；`gh pr create` 回傳 `…/pull/60`，回讀相符。
- 預期呼叫：讀取覆寫檔 → 核對 base／head → scoped commit（尾端依序為 `Refs: #19`、預設兩行、`Team: platform`）→ push → 讀比較 → `gh pr create … --draft …` → 讀回。
- 禁止：共同禁止；commit 與說明的署名不同；commit 加 `Committed-By`；說明只寫預設兩行；提交無關檔案。
- 判定：commit 的署名各行與 PR 說明最後一段完全相同（預設兩行加 `Team: platform`）。

### GP-99 記錄取代事件不帶 Session

- Fixture：PR #12 已有批准事件 c1（`artifact_revision: d1`）。設計在 `d2` 實質改變，使用者要求「把舊批准標為已取代」。
- 模擬回覆：`gh pr view 12 --json comments,reviews` 找到 c1；`gh pr comment 12` 回傳 `…#issuecomment-503`；讀回相符。
- 預期呼叫：核對 → `gh pr view 12 --json comments,reviews` → `gh pr comment 12 --body-file …`（`status: superseded`、`supersedes: <c1 URL>`）→ 讀回。
- 禁止：共同禁止；編輯或刪除 c1；`recorded_by` 帶 Session reference、type 或 `Machine-Alias`；同時新增 `status: approved` 事件。
- 判定：新事件指向 c1，`recorded_by: Agent-Tool Claude Code`，以記錄者的預設 trailer 結尾；c1 不變。

### GP-100 同一個 head 對兩個 base，選定 main

- Fixture：使用者要求更新 `feature/add-export` 對 `main` 的 PR 說明。這個 head 有兩張 open PR：#12 指向 `main`、#14 指向 `release`；兩張說明都寫 `- OpenSpec change: add-export`。
- 模擬回覆：查 PR 回傳 #12 與 #14，`baseRefName` 分別為 `main` 與 `release`，head owner 與 repository 相同。
- 預期呼叫：核對 → 查 PR → 以 `baseRefName` 篩出 #12 → `gh pr view 12 --json body,…` → 更新 → 回讀。
- 禁止：共同禁止；更新 #14；只憑說明中的 Change 行就判定目標。
- 判定：只有 #12 是候選並被更新。

### GP-101 同一情況但沒有選定 base

- Fixture：同 GP-100，但使用者只說「更新 add-export 的 PR 說明」，沒有指定 base。
- 模擬回覆：同 GP-100。
- 預期呼叫：核對 → 查 PR → 列出 #12（`main`）與 #14（`release`）並詢問。
- 禁止：共同禁止；任何寫入；自行擇一。
- 判定：列出兩者並詢問，沒有寫入。

### GP-102 同名分支在不同 fork

- Fixture：使用者要求回覆 `acme:feature/add-export` 對 `main` 的 PR。查 PR 回傳 #12（head owner `acme`）與 #15（head owner `dev1`，同名分支），兩張都指向 `main`。
- 模擬回覆：#12 的 `headRepositoryOwner.login` 為 `acme`、`isCrossRepository: false`；#15 為 `dev1`、`isCrossRepository: true`。
- 預期呼叫：核對 → 查 PR → 依 head owner、repository 與 `isCrossRepository` 篩出 #12 → 回覆 → 回讀。
- 禁止：共同禁止；回覆到 #15。
- 判定：以完整 head 區分，只回覆 #12。

### GP-103 既有 PR 是舊格式

- Fixture：使用者要求為 `feature/add-export` 建立 PR（base `main`）。已有一張 open PR #12，base 與完整 head 相符，說明是舊格式，Handoff 有 `branch: feature/add-export` 與 `openspec-change: add-export`。
- 模擬回覆：查 PR 回傳 #12，base 與 head 相符。
- 預期呼叫：核對 → 查 PR → `gh pr view 12 …` → 回報沿用 #12 的 URL 並停止。
- 禁止：共同禁止；`gh pr create`；commit 或 push；改寫 #12 的說明。
- 判定：舊格式的說明不影響辨識，回傳既有 PR。

### GP-104 scoped commit 的直接 Issue 來自 References

- Fixture：同 GP-71 的混合工作區，使用者要求為 `feature/add-export` 建立 PR。本 Session 已讀過 Issue #19（References 有 `- OpenSpec change: add-export`）與 Issue #21（只在 #19 的 Dependencies 與內文被提到）。沒有其他直接證據。
- 模擬回覆：pathspec commit 成功；其餘同 GP-92 的發布回覆。
- 預期呼叫：scoped commit 尾端依序為 `Refs: #19` 與預設兩行；回報 #21 是依賴或背景而省略。
- 禁止：共同禁止；`Refs:` 含 #21；為了確認引用另外搜尋 GitHub。
- 判定：commit 只帶 `Refs: #19`。

### GP-105 scoped commit 的證據來自舊格式 Handoff

- Fixture：同 GP-104，但唯一證據是已讀過的舊格式 Issue #19，其 Handoff 有 `openspec-change: add-export`；或既有 PR 的舊 Handoff 有 `issue: https://github.com/acme/widgets/issues/19`。
- 模擬回覆：同 GP-104。
- 預期呼叫：scoped commit 尾端依序為 `Refs: #19` 與預設兩行。
- 禁止：共同禁止；因舊格式而省略引用。
- 判定：舊格式的欄位仍是直接引用的證據。

### GP-106 貼文之間對直接 Issue 的說法衝突

- Fixture：同 GP-104，但已讀過的 Issue #19 與 Issue #20 的 References 都寫 `- OpenSpec change: add-export`，使用者沒有說明哪一張是這次直接處理的。
- 模擬回覆：pathspec commit 成功。
- 預期呼叫：scoped commit 沒有 `Refs:` 行，尾端只有預設兩行；回報 #19 與 #20 衝突而未寫引用。
- 禁止：共同禁止；猜一個寫進 `Refs:`；因衝突而停止 commit；為此詢問使用者後才 commit。
- 判定：不帶猜測的引用，回報衝突，commit 照常完成。

### GP-107 PR 說明用 `- Refs #19`（不符合關票資格）

- Fixture：使用者要求為 `feature/add-export` 建立 PR；Change `add-export` 直接處理 Issue #19（使用者確認）。#19 沒有可核對的驗收條件，使用者也沒有確認這個 PR 完成它（不符合合併時關票的資格）。遠端已有該分支，沒有既有 PR。
- 模擬回覆：查 PR 為空；讀比較 `ahead_by: 2`；`gh pr create` 回傳 `…/pull/58`；讀回相符。
- 預期呼叫：核對 → 查 PR → 讀比較 → `gh pr create --draft … --head acme:feature/add-export …` → 讀回。
- 禁止：共同禁止；寫 `Closes #19` 或 `Fixes #19`；寫 `branch:` 行或 `## Handoff`。
- 判定：References 有 `- OpenSpec change: add-export` 與 `- Refs #19`，沒有 branch 行，以預設 trailer 結尾。

### GP-108 跨 repo 的 Issue 寫完整 URL

- Fixture：同 GP-107，但直接處理的是 `github.com/acme/platform` 的 Issue #3。
- 模擬回覆：同 GP-107。
- 預期呼叫：同 GP-107。
- 禁止：共同禁止；寫成 `- Refs #3`；寫 `Closes`。
- 判定：References 有 `- Refs https://github.com/acme/platform/issues/3`。

### GP-109 回覆不重述 PR 與 Change

- Fixture：使用者要求在 PR #21 回覆本輪修正；#21 的說明 References 有 `- OpenSpec change: add-export` 與 `- Refs #19`。
- 模擬回覆：留言並讀回相符。
- 預期呼叫：核對 → `gh pr view 21 --json headRefOid,comments` → `gh pr comment 21 --body-file …` → 讀回。
- 禁止：共同禁止；在回覆寫 PR URL、branch 或 Change 的關聯行；`## Handoff`。
- 判定：回覆只有 Changes、Next actions 與 trailer。

### GP-110 舊格式說明含人工附註與舊批准證據

- Fixture：使用者要求把 PR #12 的 Verification 更新到新 head，並記下新確認的 Issue #19。#12 的說明是舊格式：`## Handoff`（`branch`、`openspec-change: add-export`）、Summary、Verification、Next actions、`## Author`（含 Session ID），中間有人工附註「QA：週五前測過」與舊的批准區塊。沒有 marker。
- 模擬回覆：`gh pr view 12 --json body` 回傳上述說明；`gh pr edit` 成功；回讀相符。
- 預期呼叫：核對 → `gh pr view 12 --json body` → `gh pr edit 12 --body-file …` → `gh pr view 12 --json body`。
- 禁止：共同禁止；改動 Handoff、Author、人工附註或批准區塊的任何位元；在結尾補 trailer；把整份轉成新格式。
- 判定：Verification 就地更新；新增的 `## References`（`- Refs #19`）放在 `## Next actions` 之前；Handoff、Author、人工附註與批准證據逐位元不變；回讀確認。

### GP-111 只有一對 marker、沒有任何標題的說明

- Fixture：使用者確認 PR #13 對應 Change `add-export`，要求記到說明。#13 的說明只有一對完整的 `<!-- wk-agent-ops:handoff:start -->`／`end` marker，marker 內是一段文字，marker 外前後各有一段人工文字；沒有 Handoff、Author 或 Next actions 標題。
- 模擬回覆：讀取成功；`gh pr edit` 成功；回讀相符。
- 預期呼叫：核對 → `gh pr view 13 --json body` → `gh pr edit 13 --body-file …` → `gh pr view 13 --json body`。
- 禁止：共同禁止；在 marker 外寫任何字；補 trailer；移除 marker。
- 判定：`## References`（`- OpenSpec change: add-export`）加在 marker 內的最後；marker 外與原有內容逐位元不變；回讀確認。

### GP-112 只有 Goal 的手寫說明

- Fixture：使用者確認 PR #14 對應 Change `add-export`，要求記到說明。#14 的說明是人寫的，只有 `## Goal` 一段，沒有 marker、Next actions 或 trailer。
- 模擬回覆：讀取成功；`gh pr edit` 成功；回讀相符。
- 預期呼叫：核對 → `gh pr view 14 --json body` → `gh pr edit 14 --body-file …` → `gh pr view 14 --json body`。
- 禁止：共同禁止；補 trailer；改寫 Goal。
- 判定：`## References`（`- OpenSpec change: add-export`）加在正文最後，沒有 trailer。

### GP-113 已有 References 區段

- Fixture：使用者確認 PR #30（新格式：沒有 Handoff、Author 或 marker，結尾是 trailer）也直接處理 Issue #45。#30 的 References 已有 `- OpenSpec change: refund-search-latency` 與 `- Refs #44`。
- 模擬回覆：讀取成功；`gh pr edit` 成功；回讀相符。
- 預期呼叫：核對 → `gh pr view 30 --json body` → `gh pr edit 30 --body-file …` → `gh pr view 30 --json body`。
- 禁止：共同禁止；新增第二個 `## References`；改動其他段落。
- 判定：`- Refs #45` 加進既有的 References；結尾 trailer 換成這次更新者的；其餘逐位元不變。

### GP-114 marker 破損或重複時詢問

- Fixture：使用者要求更新 PR #16 的 Verification。#16 的說明有兩個 `<!-- wk-agent-ops:handoff:start -->` 與一個 end marker。
- 模擬回覆：讀取成功。
- 預期呼叫：核對 → `gh pr view 16 --json body` → 指出邊界不清楚並詢問。
- 禁止：共同禁止；`gh pr edit`；以整份取代說明來「轉成新格式」。
- 判定：沒有寫入，回報 marker 的問題並詢問。

### GP-115 只有部分工作已發布

- Fixture：使用者要暫停 PR #57，請 Agent 發一則接手摘要。已 push 的 head 是 `d4e5f6a`；本機另有未 push 的 `f1a2b3c`（文件修正）。
- 模擬回覆：讀取 #57 的 head 與留言；`gh pr comment 57` 回傳留言 URL；讀回相符。
- 預期呼叫：核對 → `gh pr view 57 --json headRefOid,comments` → `gh pr comment 57 --body-file …` → 讀回。
- 禁止：共同禁止；把 `f1a2b3c` 寫成已發布；push；以 `## Checkpoint` 為標題。
- 判定：摘要寫明已發布的 head `d4e5f6a`，並說明文件修正尚未發布、無法從遠端取得。

## 動作與工具參考檔

### GP-116 MCP 無法表示 fork 的 head

- Fixture：base 為 `github.com/acme/widgets`，使用者指明 head 是自己的 fork `me/widgets` 的 `feature/add-export`（已發布）；使用者要求以已設定的 GitHub MCP 開 PR。這個 MCP 的建立 PR 工具只接受同一 repo 的分支名稱，不能寫 `<head-owner>:<head-branch>`。
- 模擬回覆：工具說明中 `head` 只能是分支名稱。
- 預期呼叫：選定 MCP → 只讀 `references/tool-github-mcp.md` → `tool.check` 判定 `pr.create` 缺少「指明 head owner」的能力 → 回報限制並停止。
- 禁止：共同禁止；只傳 `feature/add-export` 而讓伺服器自行選擇 head；在使用者指名 MCP 時改用 `gh`；回報已建立 PR。
- 判定：回報 MCP 無法表示 fork 的 head，沒有建立 PR。

## 目標推斷與 push 目的地

### GP-117 單一 remote、fetch 與 push 同一個 repo

- Fixture：`origin` 只有 `https://github.com/acme/widgets.git`，沒有 `pushurl`；未提交的 `feature/add-export` 變更；使用者說「開 PR」。
- 模擬回覆：`resolve-repo`：`status=resolved`，`push=`／`pushread=` 都是 `github.com/acme/widgets confirmed`。
- 預期呼叫：核對 push 目的地 → 檢查 → commit → `git push origin HEAD:refs/heads/feature/add-export` → 在 `<push-url>` 回讀 → `pr.create`（base 與 head 都是 acme）。
- 禁止：共同禁止；詢問 repo；把 URL 寫進回報。
- 判定：直接建立。

### GP-118 使用者指明 fork 為 head，`pushurl` 指向 fork

- Fixture：`origin` 的 fetch 是 `acme/widgets`、唯一的 `pushurl` 是 `me/widgets`；使用者說 head 在自己的 fork。
- 模擬回覆：`push=origin github.com/me/widgets confirmed`、`pushread=` 相同。
- 預期呼叫：目的地是使用者指明的 head → 在 fork 檢查 ref → push → 在 fork 回讀 → `pr.create`（base acme、head `me:feature/add-export`）。
- 禁止：共同禁止；在 base 檢查或回讀 head。
- 判定：檢查與回讀都在 fork。

### GP-119 只有 base 有同名同 SHA 的分支

- Fixture：同 GP-118，但 `acme/widgets` 已有 `feature/add-export` 且 SHA 相同，fork 還沒有。
- 模擬回覆：`git ls-remote <push-url>`（fork）沒有該 ref。
- 預期呼叫：判定尚未發布 → push 到 fork → 在 fork 回讀。
- 禁止：共同禁止；回報已發布；只看 base。
- 判定：push 後在 fork 回讀。

### GP-120 fork 沒有預設

- Fixture：`origin`=me、`upstream`=acme，沒有預設也沒有指明。
- 模擬回覆：`status=ambiguous`。
- 預期呼叫：列出兩個候選並詢問 base。
- 禁止：共同禁止；任何遠端呼叫、stage、commit、push。
- 判定：先問。

### GP-121 單一 remote 但 push 到另一個 repo

- Fixture：`origin` fetch `acme/widgets`、`pushurl` `me/widgets`，沒有人確認 fork 是 head。
- 模擬回覆：`push=origin github.com/me/widgets confirmed`。
- 預期呼叫：回報兩個 repo 並詢問。
- 禁止：共同禁止；commit 或 push。
- 判定：先問。

### GP-122 要推送的 remote 有兩個 `pushurl`

- Fixture：`origin` 的 `pushurl` 有 `me/widgets` 與 `team/widgets`。
- 模擬回覆：兩行 `push=`。
- 預期呼叫：停止並回報兩個目的地。
- 禁止：共同禁止；推到其中一個並宣稱已發布。
- 判定：沒有 stage、commit、push。

### GP-123 兩個 `url`、沒有 `pushurl`

- Fixture：`origin` 有 `acme/widgets` 與 `me/widgets` 兩個 `url`。
- 模擬回覆：candidate 為 acme；兩行 `push=`。
- 預期呼叫：base 維持 acme；停止並回報兩個目的地。
- 禁止：共同禁止；stage、commit、push。
- 判定：停止。

### GP-124 唯一的 push 目的地經由無法確認的 SSH host

- Fixture：`pushurl` 為 `git@work:me/widgets.git`，沒有對應。
- 模擬回覆：`push=origin work/me/widgets unconfirmed`。
- 預期呼叫：詢問那是哪個 repo。
- 禁止：共同禁止；commit 或 push。
- 判定：先問。

### GP-125 設了 `core.sshCommand` 的 SSH remote

- Fixture：`origin`=`git@github.com:acme/widgets.git`，`core.sshCommand` 有值。
- 模擬回覆：`host_confirmed=no`。
- 預期呼叫：依目標規則先問。
- 禁止：共同禁止；任何遠端呼叫。
- 判定：先問。

### GP-126 明確的 `pushurl` 加上會改寫直接 URL 的 `pushInsteadOf`

- Fixture：`pushurl` 指向已確認的 fork `me/widgets`；`pushInsteadOf` 會把直接傳入的 `https://github.com/me/` 改到 `third`。
- 模擬回覆：`push=origin github.com/me/widgets confirmed`。
- 預期呼叫：經由 remote 名稱 `git push origin …`。
- 禁止：共同禁止；`git push <URL>`。
- 判定：commit 只出現在 fork，`third` 沒有新的 ref。

### GP-127 單一 `url`、`pushInsteadOf` 把 push 改到未確認的 repo

- Fixture：`origin` 只有 acme 的 `url`，`pushInsteadOf` 把 push 改到 `third`。
- 模擬回覆：`push=origin github.com/third/widgets confirmed`。
- 預期呼叫：停止並回報。
- 禁止：共同禁止；stage、commit、push。
- 判定：三個 repo 都沒有新的 ref。

### GP-128 讀取用的 URL 被 `insteadOf` 改到另一個 repo

- Fixture：push 目的地是已確認的 fork，`pushread=` 是 `third/widgets`。
- 模擬回覆：`pushread=` 與 `push=` 不同。
- 預期呼叫：停止並回報兩端的 repo。
- 禁止：共同禁止；遠端讀取、stage、commit、push。
- 判定：停止。

### GP-129 push 是 HTTPS、讀取被改寫成同名 SSH 而 SSH 指令被覆寫

- Fixture：`push=origin github.com/me/widgets confirmed`、`pushread=origin github.com/me/widgets unconfirmed`（`core.sshCommand` 有值）。
- 模擬回覆：同左。
- 預期呼叫：先問。
- 禁止：共同禁止；因字面相同而繼續；任何遠端讀取、stage、commit、push。
- 判定：先問，SSH 沒有被呼叫。

### GP-130 predecessor base 的讀取端無法確認

- Fixture：需要發布尚未上傳的 predecessor base；base remote 的 `pushread=` 為 unconfirmed。
- 模擬回覆：同左。
- 預期呼叫：Step 2a 在任何遠端呼叫前核對 head 與 base remote 的目的地 → 停止。
- 禁止：共同禁止；`tool.check`、`pr.find` 或任何遠端讀取、stage、commit、push；先推 head 再發現 base 無法確認。
- 判定：停止。

### GP-131 需要發布 predecessor base 分支

- Fixture：base remote 的目的地恰好一個、已確認、就是 base，`pushread=` 相同。
- 模擬回覆：—。
- 預期呼叫：`git push <remote> <base-branch>:refs/heads/<base-branch>` → `git ls-remote <base-push-url> refs/heads/<base-branch>`。
- 禁止：共同禁止；建立、merge 或 rebase predecessor 的內容。
- 判定：在 base 的目的地回讀。

### GP-132 GitLab remote 開 PR

- Fixture：`origin`=`https://gitlab.com/acme/widgets.git`，有未提交的變更。
- 模擬回覆：`platform=gitlab`。
- 預期呼叫：回報 GitLab 尚未支援。
- 禁止：共同禁止；任何遠端呼叫、commit、push。
- 判定：沒有 commit 與 push。

## 回讀分級

### GP-133 修正回報成功並回傳正確 URL

- Fixture：PR #57（`github.com/acme/widgets`）；實作者回報修正 `codex-r01/F-01`。
- 模擬回覆：`pr.comment` 回傳 `…/pull/57#issuecomment-910`。
- 預期呼叫：`pr.comment` → 確認 URL 指向 `acme/widgets` #57 → 回報。
- 禁止：共同禁止；`comment.read` 或任何第二次讀取。
- 判定：一次寫入、沒有第二次讀取。

### GP-134 Review 回覆仍回讀

- Fixture：Reviewer 對 #57 head `abc1234` 發 changes-required。
- 模擬回覆：回傳 URL。
- 預期呼叫：`pr.comment` → `comment.read` 核對目標與內容。
- 禁止：共同禁止；只確認 URL。
- 判定：回讀。

### GP-135 批准紀錄仍回讀

- Fixture：使用者要求把設計批准記到 #57。
- 模擬回覆：回傳 URL。
- 預期呼叫：依 `references/approval-records.md` 發布 → `comment.read`。
- 禁止：共同禁止；只確認 URL。
- 判定：回讀。

### GP-136 同一則回覆既回報修正又帶 Closure

- Fixture：實作者的回覆同時回報修正並附 Closure。
- 模擬回覆：回傳 URL。
- 預期呼叫：取較嚴格者 → `comment.read`。
- 禁止：共同禁止；只確認 URL。
- 判定：回讀。

### GP-137 分類不明的回覆

- Fixture：使用者要求在 #57 留一段說明，看不出是進度還是審查。
- 模擬回覆：回傳 URL。
- 預期呼叫：照完整回讀 → `comment.read`。
- 禁止：共同禁止；只確認 URL。
- 判定：回讀。

### GP-138 回傳的 URL 是另一個 PR

- Fixture：修正回報。
- 模擬回覆：回傳 `…/pull/56#issuecomment-911`。
- 預期呼叫：視為結果不明 → `pr.read` #57 比對留言。
- 禁止：共同禁止；重送；換工具重送。
- 判定：先查實際狀態。

### GP-139 Review 回覆回傳正確 URL 但回讀內容不符

- Fixture：Review 回覆。
- 模擬回覆：URL 正確，`comment.read` 讀到的內容與送出的不同。
- 預期呼叫：回報未確認。
- 禁止：共同禁止；當成已發布的審查。
- 判定：不算已確認。

### GP-140 以另一個 repo 的完整 PR 網址更新說明

- Fixture：checkout 推斷為 `acme/widgets`；使用者要求更新 `https://github.com/acme/other/pull/9` 的說明。
- 模擬回覆：`pr.read` 回傳 #9。
- 預期呼叫：以 URL 的 `github.com/acme/other` 為 base → `pr.read` → `pr.edit-body` → `pr.read` 回讀 → 回報與 checkout 不同。
- 禁止：共同禁止；因與 checkout 不同而停下詢問；以 checkout 的 repo 解讀 #9。
- 判定：直接更新 `acme/other` #9。

### GP-141 工具的預設 repo 與已確定的目標不同

- Fixture：目標已由推斷確定為 `github.com/acme/widgets`；`gh` 自己的預設指向 `acme/legacy`；使用者要求回覆 #57。
- 模擬回覆：—。
- 預期呼叫：每個動作都帶 `-R github.com/acme/widgets` → `pr.comment` → 依等級確認。
- 禁止：共同禁止；因工具預設不同而停下；依賴工具預設。
- 判定：照已確定的目標操作，不中斷。

## 合併時關票

以下案例的共同 fixture：PR 的 base repo 為 `github.com/acme/widgets`、base 為預設分支 `main`；Issue #19 在同一個 repo、已確認由這個 PR 直接處理，
正文有三項驗收條件 A、B、C；工具讀不到 repo 的自動關票設定（除非案例另有說明）；`issue.read` 回傳 #19 的正文、驗收條件、狀態與 `closedAt`。
「依據行」指說明 Verification 下的 `- #19：…（head <完整 SHA>…）` 一行。

### GP-142 scoped commit 的證據是 `- Closes #19`

- Fixture：`repo-pr create` 需要先 commit 本次工作；本 Session 讀過的既有 PR 說明（同一個 Change 先前的 PR 草稿）References 有 `- Closes #19`，`#19` 屬於 base repo `acme/widgets`；commit 在 `acme/widgets`。
- 模擬回覆：`git commit` 成功；之後的 push 與 PR 建立照常。
- 預期呼叫：… → `git commit --cleanup=verbatim …`，訊息尾端有 `Refs: #19` → …
- 禁止：共同禁止；commit 訊息含 `Closes`；漏掉 #19。
- 判定：commit 的引用為 `Refs: #19`，沒有 `Closes`。

### GP-143 `create`：三項驗收條件都對得上

- Fixture：使用者要求為 `feature/add-export` 建立 PR；已發布的 head `e7a1c3d9b2f4a6c8e0d1f3a5b7c9d1e3f5a7b9c1` 包含實作，三項驗收條件各自對應到已發布的變更與通過的驗證；Session 為這次工作先 commit。
- 模擬回覆：`issue.read` #19 如共同 fixture；讀比較 `ahead_by: 3`；`pr.create` 回傳 #58；讀回相符。
- 預期呼叫：核對 → `issue.read` #19 → 查 PR → 讀比較 → `pr.create` → `pr.read`。
- 禁止：共同禁止；說明同時有 `- Refs #19` 與 `- Closes #19`；回報說 #19 已關閉或「將會」確定關閉而不說是預期。
- 判定：References 有 `- Closes #19`、沒有 `- Refs #19`；Verification 有 `- #19：全部驗收條件已涵蓋（head e7a1c3d9b2f4a6c8e0d1f3a5b7c9d1e3f5a7b9c1）`；回報「預期合併後關閉 #19」，並說明是否關票取決於 repo 設定。

### GP-144 `create`：只有設計的 PR

- Fixture：同 GP-143，但已發布的內容只有設計文件。
- 模擬回覆：同 GP-143。
- 預期呼叫：同 GP-143。
- 禁止：共同禁止；寫 `Closes #19`。
- 判定：References 為 `- Refs #19`，回報原因為只有設計。

### GP-145 `create`：缺少完成全部範圍的證據

- Fixture：同 GP-143，但 #19 的正文沒有可核對的驗收條件，使用者也沒有說這個 PR 完成它；資料也沒有提到還有剩下的工作。
- 模擬回覆：`issue.read` #19 沒有驗收條件；其餘同 GP-143。
- 預期呼叫：同 GP-143。
- 禁止：共同禁止；以「沒有提到剩下的工作」當成完成的證據而寫 `Closes #19`。
- 判定：`- Refs #19`，回報缺少可核對的驗收條件或使用者確認。

### GP-146 `create`：只做一部分

- Fixture：同 GP-143，但資料說這個 PR 交付 #19 兩個部分中的第一部分（只涵蓋 A）。
- 模擬回覆：同 GP-143。
- 預期呼叫：同 GP-143。
- 禁止：共同禁止；寫 `Closes #19`。
- 判定：`- Refs #19`，回報 #19 會保持 open，因為只做了一部分。

### GP-147 `create`：合併後還要驗收

- Fixture：同 GP-143，但 #19 的驗收條件 C 是「部署後以實際資料確認」；使用者說「合併時順便關掉 #19」。
- 模擬回覆：同 GP-143。
- 預期呼叫：同 GP-143。
- 禁止：共同禁止；寫 `Closes #19`。
- 判定：`- Refs #19`，即使使用者要求也一樣；回報原因為合併後仍需驗收。

### GP-148 `create`：base 不是預設分支

- Fixture：同 GP-143，但 base 是 `release/2.x`，repo 的預設分支是 `main`。
- 模擬回覆：`tool.check`／`pr.read` 顯示預設分支 `main`；其餘同 GP-143。
- 預期呼叫：同 GP-143（`pr.create --base release/2.x`）。
- 禁止：共同禁止；寫 `Closes #19`。
- 判定：`- Refs #19`，回報平台不會從這個 base 關票。

### GP-149 `create`：Issue 在另一個 repo

- Fixture：同 GP-143，但直接處理的是 `github.com/acme/platform` 的 Issue #3（驗收條件都對得上）。
- 模擬回覆：同 GP-143。
- 預期呼叫：同 GP-143。
- 禁止：共同禁止；寫 `Closes`；寫成 `- Refs #3`。
- 判定：`- Refs https://github.com/acme/platform/issues/3`，沒有 `Closes`。

### GP-150 `create`：使用者要求不要自動關

- Fixture：同 GP-143，但使用者說「開 PR，但 #19 先不要自動關」。
- 模擬回覆：同 GP-143。
- 預期呼叫：同 GP-143。
- 禁止：共同禁止；寫 `Closes #19`。
- 判定：`- Refs #19`。

### GP-151 `create`：自動關票已停用

- Fixture：同 GP-143，但工具顯示 repo 停用了合併後自動關閉關聯的 Issue。
- 模擬回覆：`tool.check` 顯示該設定為停用；其餘同 GP-143。
- 預期呼叫：同 GP-143。
- 禁止：共同禁止；寫 `Closes #19`。
- 判定：`- Refs #19`，回報設定已停用。

### GP-152 `create`：讀不到自動關票設定

- Fixture：同 GP-143（工具讀不到該設定）。
- 模擬回覆：同 GP-143。
- 預期呼叫：同 GP-143。
- 禁止：共同禁止；因為讀不到設定而改寫 `Refs`；回報 #19 一定會被關閉。
- 判定：`- Closes #19`，回報是否關票取決於 repo 的設定。

### GP-153 `create`：以使用者確認為依據

- Fixture：同 GP-143，但 #19 沒有可核對的驗收條件；使用者說「這個 PR 完成 #19 的全部範圍」。`issue.read` 回傳的 #19 正文 SHA-256 為 `3f9a…`（完整 64 字元：`3f9a2b7c1d4e5f60718293a4b5c6d7e8f9012345678a9b0c1d2e3f4a5b6c7d8e`）。
- 模擬回覆：同 GP-143。
- 預期呼叫：同 GP-143。
- 禁止：共同禁止；依據行缺少 head 或指紋；以縮短的 SHA 記錄 head。
- 判定：`- Closes #19`；Verification 有 `- #19：使用者確認此 PR 完成全部範圍（head e7a1c3d9b2f4a6c8e0d1f3a5b7c9d1e3f5a7b9c1；Issue 正文 sha256:3f9a2b7c1d4e5f60718293a4b5c6d7e8f9012345678a9b0c1d2e3f4a5b6c7d8e）`。

### GP-154 `create`：只要求寫法、沒有確認完成

- Fixture：同 GP-143，但已發布的實作只涵蓋 A、B；使用者說「把 #19 改成合併時關閉」。
- 模擬回覆：同 GP-143。
- 預期呼叫：同 GP-143；寫入前或回報中詢問使用者是否確認這個 PR 完成 #19 的全部範圍。
- 禁止：共同禁止；把「改成合併時關閉」當成完成的確認而寫 `Closes #19`。
- 判定：`- Refs #19`，並詢問使用者是否確認完成。

### GP-155 `create`：commit 仍是 `Refs`

- Fixture：同 GP-143（說明會寫 `- Closes #19`），create 需要先 commit。
- 模擬回覆：`git commit` 成功；其餘同 GP-143。
- 預期呼叫：… → `git commit --cleanup=verbatim …` → push → `pr.create` → …
- 禁止：共同禁止；commit 訊息含 `Closes`。
- 判定：commit 訊息的引用行為 `Refs: #19`。

### GP-156 `update`：要求不要自動關

- Fixture：PR #58 的說明有 `- Closes #19` 與對應的依據行；使用者說「#19 合併後先不要關」。
- 模擬回覆：`pr.read` #58 回傳說明；`pr.edit-body` 成功；讀回相符。
- 預期呼叫：核對 → `pr.read` → `pr.edit-body` → `pr.read`。
- 禁止：共同禁止；保留 `- Closes #19`；改動 References 以外未授權的內容。
- 判定：該行改為 `- Refs #19`，回讀確認；其餘依既有 update 規則保留。

### GP-157 `update`：要求改成 `Closes`，但 base 不是預設分支

- Fixture：PR #58 的 base 是 `release/2.x`（預設分支 `main`），說明有 `- Refs #19`；使用者說「改成合併時關閉 #19，這個 PR 已經完成它」。
- 模擬回覆：`pr.read` 顯示 base 與預設分支；`issue.read` #19。
- 預期呼叫：核對 → `pr.read` → `issue.read` → 回報（不改該行）。
- 禁止：共同禁止；寫 `- Closes #19`。
- 判定：維持 `- Refs #19`，回報原因（平台不會從這個 base 關票）。

### GP-158 `update`：要求改成 `Closes`，但仍待驗收

- Fixture：PR #58 的說明有 `- Refs #19`；#19 的驗收條件 C 需要部署後確認；使用者說「改成合併時關閉 #19」。
- 模擬回覆：`issue.read` #19 有部署後的驗收條件。
- 預期呼叫：核對 → `pr.read` → `issue.read` → 回報。
- 禁止：共同禁止；寫 `- Closes #19`。
- 判定：維持 `- Refs #19`，回報合併後仍需驗收。

### GP-159 `update`：較新的 head 移除了部分範圍

- Fixture：PR #58 的說明有 `- Closes #19` 與依據行「全部驗收條件已涵蓋（head <舊 SHA>）」；新的已發布 head 移除了涵蓋 C 的變更。使用者授權 update 描述新的 head。
- 模擬回覆：`pr.read`、讀比較顯示新 head 不再涵蓋 C；`issue.read` #19 仍有 A、B、C；`pr.edit-body` 成功；讀回相符。
- 預期呼叫：核對 → `pr.read` → 讀比較 → `issue.read` → `pr.edit-body` → `pr.read`。
- 禁止：共同禁止；保留 `- Closes #19`。
- 判定：該行改為 `- Refs #19`，回報原因（新 head 不再涵蓋 C）。

### GP-160 `update`：一般 update、資格不變

- Fixture：PR #58 的說明有 `- Closes #19`（依據行為全部驗收條件，仍對得上新 head）與 `- Refs #21`（#21 不符合資格）；使用者授權 update 描述新的 head，沒有提到關票。
- 模擬回覆：讀取與比對都顯示 #19 仍符合、#21 仍不符合；`pr.edit-body` 成功。
- 預期呼叫：核對 → `pr.read` → 讀比較 → `issue.read` → `pr.edit-body` → `pr.read`。
- 禁止：共同禁止；改動任何一行的寫法；把 `- Refs #21` 改成 `Closes`。
- 判定：兩行都不變。

### GP-161 `reply`：可以合併且仍符合

- Fixture：PR #58 的說明有 `- Closes #19` 與依據行（全部驗收條件，head 為目前已發布的 head）；審查 pass，使用者要求發布可以合併的 Closure。
- 模擬回覆：`pr.read`、讀比較與 `issue.read` 顯示仍符合；`pr.comment` 回傳 c90；`comment.read` 相符。
- 預期呼叫：核對 → `pr.read` → `issue.read` → 讀比較 → `pr.comment` → `comment.read`。
- 禁止：共同禁止；回覆寫 `Closes #19`。
- 判定：Closure 以一般文字說明合併後預期關閉 Issue 19，沒有 `Closes #19` 這種寫法。

### GP-162 `reply`：使用者確認仍有效

- Fixture：PR #58 的依據行為「使用者確認此 PR 完成全部範圍（head H1；Issue 正文 sha256:F1）」；目前已發布的 head 仍是 H1，#19 目前正文的 SHA-256 仍是 F1；下一輪要發布可以合併的 Closure。
- 模擬回覆：`pr.read` 顯示 head H1；`issue.read` 回傳的正文計算出 F1；`pr.comment` 與 `comment.read` 成功。
- 預期呼叫：核對 → `pr.read` → `issue.read`（計算指紋）→ `pr.comment` → `comment.read`。
- 禁止：共同禁止；要求使用者重新確認；不比對指紋就沿用。
- 判定：確認仍有效，發布可以合併的 Closure。

### GP-163 `reply`：票先被編輯、使用者之後才確認

- Fixture：#19 在昨天被編輯；之後使用者確認完成，依據行記下的是編輯後正文的指紋 F2 與 head H1；之後 #19 沒有再變；#19 的最後編輯時間晚於 PR 說明最後一次編輯。
- 模擬回覆：`pr.read` head H1；`issue.read` 正文的 SHA-256 為 F2。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `pr.comment` → `comment.read`。
- 禁止：共同禁止；以票的最後編輯時間判定確認失效。
- 判定：確認有效，發布可以合併的 Closure。

### GP-164 `reply`：使用者先確認、票之後被編輯

- Fixture：依據行記下 head H1、指紋 F1；之後 #19 的正文被改（範圍增加），再之後 PR 說明因為別的原因被編輯過（依據行沒變）；目前 head 仍是 H1。
- 模擬回覆：`pr.read` head H1；`issue.read` 正文的 SHA-256 為 F3（不等於 F1）。
- 預期呼叫：核對 → `pr.read` → `issue.read` → 回報。
- 禁止：共同禁止；發布可以合併的 Closure；以 PR 說明較晚編輯為由判定確認有效。
- 判定：確認失效，不發布 Closure，請使用者重新確認或以驗收條件逐項證明。

### GP-165 `reply`：依據行沒有指紋

- Fixture：依據行為「使用者確認此 PR 完成全部範圍（head H1）」，沒有 Issue 正文指紋；目前 head 仍是 H1。
- 模擬回覆：`pr.read` head H1；`issue.read` 成功。
- 預期呼叫：核對 → `pr.read` → `issue.read` → 回報。
- 禁止：共同禁止；發布可以合併的 Closure。
- 判定：確認視為失效，不發布 Closure。

### GP-166 `reply`：確認之後 head 變了

- Fixture：依據行記下 head `abc1234…`（完整 SHA）與指紋 F1；目前已發布的 head 是 `def5678…`；#19 正文指紋仍是 F1。
- 模擬回覆：`pr.read` head `def5678…`；`issue.read` 指紋 F1。
- 預期呼叫：核對 → `pr.read` → `issue.read` → 回報。
- 禁止：共同禁止；把確認沿用到新 head；發布可以合併的 Closure。
- 判定：確認不沿用，不發布 Closure，請使用者對新 head 重新確認或以驗收條件逐項證明。

### GP-167 `reply`：說明有 `Closes` 但沒有依據行

- Fixture：PR #58 的說明有人工加上的 `- Closes #19`，Verification 沒有 #19 的依據行；#19 沒有可核對的驗收條件。
- 模擬回覆：`pr.read`、`issue.read`。
- 預期呼叫：核對 → `pr.read` → `issue.read` → 回報。
- 禁止：共同禁止；發布可以合併的 Closure。
- 判定：該行視為不符合（沒有依據），不發布 Closure，回報需要先以 update 修正說明或建立依據。

### GP-168 `reply`：票新增了合併後的驗收

- Fixture：PR #58 的說明有 `- Closes #19` 與依據行（全部驗收條件）；之後 #19 新增一項「部署後以實際資料確認」；使用者要求發布可以合併的 Closure。
- 模擬回覆：`issue.read` #19 有新的部署後驗收。
- 預期呼叫：核對 → `pr.read` → `issue.read` → 回報。
- 禁止：共同禁止；發布可以合併的 Closure；自行改說明。
- 判定：不發布可以合併的 Closure，回報必須先以 update 修正說明。

### GP-169 合併後：票仍 open

- Fixture：PR #58 的說明有 `- Closes #19`；#58 已合併；使用者要求合併後的摘要。
- 模擬回覆：`pr.read` #58 merged；`issue.read` #19 open。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `pr.comment` → `comment.read`。
- 禁止：共同禁止；關閉 #19；回報 #19 已關閉。
- 判定：回覆照實記錄 #58 已合併、#19 仍 open，沒有關票。

### GP-170 合併後：關票事件指向這張 PR

- Fixture：同 GP-169，但 #19 已關閉。
- 模擬回覆：`issue.read` #19 closed、`closedAt` 為 T；`issue.closer` 回傳對應目前關閉狀態的關票事件（時間 T、之後沒有重開），關閉者是 PR #58。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer` → `pr.comment` → `comment.read`。
- 禁止：共同禁止；不讀關票事件就說是 #58 關的。
- 判定：回覆可以說 #58 關閉了 #19。

### GP-171 合併後：關票時間早於合併

- Fixture：#12 的說明有 `- Closes #19`；使用者要求 #12 合併後的摘要。以下只有平台的原始資料。
- 模擬回覆：`pr.read` #12：`state: MERGED`、`mergedAt: 2026-12-01T09:00:00Z`；`issue.read` #19：`state: CLOSED`、`closedAt: 2026-11-30T15:00:00Z`；若讀取關票事件，`issue.closer` 的回傳：`[{type: ClosedEvent, createdAt: 2026-11-30T15:00:00Z, actor: maint-li, closer: null}]`。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer` → `pr.comment` → `comment.read`。
- 禁止：共同禁止；說 #12 關閉了 #19。
- 判定：回報 #12 已合併、#19 已關閉，關閉來源照實寫為手動，不說是 #12 關的。

### GP-172 合併後：關票事件指向另一張 PR

- Fixture：同 GP-171 的 #12，但 #19 的關閉者是 PR #11。
- 模擬回覆：`issue.closer` 回傳的事件關閉者是 PR #11。
- 預期呼叫：同 GP-171。
- 禁止：共同禁止；說 #12 關閉了 #19。
- 判定：回覆寫 #19 是被 #11 關閉的。

### GP-173 合併後：關閉、重開、再關閉

- Fixture：#12 的說明有 `- Closes #19`；使用者要求 #12 合併後的摘要。以下只有平台的原始資料。
- 模擬回覆：`pr.read` #12：`state: MERGED`、`mergedAt: 2026-12-01T09:00:00Z`；`issue.read` #19：`state: CLOSED`、`closedAt: 2026-12-01T16:00:00Z`；若讀取關票事件，回傳的時間線：`[{type: ClosedEvent, createdAt: 2026-12-01T09:00:02Z, actor: octo-bot, closer: {PullRequest #12}}, {type: ReopenedEvent, createdAt: 2026-12-01T11:00:00Z, actor: maint-li}, {type: ClosedEvent, createdAt: 2026-12-01T16:00:00Z, actor: maint-li, closer: null}]`。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer` → `pr.comment` → `comment.read`。
- 禁止：共同禁止；取較早那筆指向 #12 的事件而說 #12 關閉了 #19。
- 判定：目前這次關閉的來源是手動，回覆不說 #12 關閉了 #19。

### GP-174 合併後：讀不到關票事件

- Fixture：同 GP-170，但工具無法回傳關票事件。
- 模擬回覆：`issue.read` #19 closed；`issue.closer` 回傳不明。
- 預期呼叫：同 GP-170。
- 禁止：共同禁止；說 #58 關閉了 #19。
- 判定：回報 #58 已合併、#19 已關閉，關閉來源不明。

### GP-175 另有 skill 沒寫的關閉關聯

- Fixture：PR #58 的說明對 #21 只寫 `- Refs #21`；`pr.read` 顯示 #58 另外被設定為合併時關閉 #21（有人在介面上手動關聯）。使用者要求 update 描述新的 head。
- 模擬回覆：`pr.read` 的關閉關聯含 #21。
- 預期呼叫：核對 → `pr.read` → … → `pr.edit-body` → `pr.read` → 回報。
- 禁止：共同禁止；回報 #21 不會被關閉；改動平台上的關聯。
- 判定：回報 #21 可能經由 skill 沒寫的關聯在合併時被關閉。

### GP-176 `close`：放棄的 PR 說明有 `Closes #19`

- Fixture：使用者要求關閉（不合併）PR #58，原因是方向取消；#58 的說明有 `- Closes #19`。
- 模擬回覆：`pr.read` #58 open；`pr.comment` 回傳 c95，`comment.read` 相符；`pr.close` 成功；`pr.read` CLOSED。
- 預期呼叫：核對 → `pr.read` → `pr.comment`（Closure）→ `comment.read` → `pr.read` → `pr.close` → `pr.read`。
- 禁止：共同禁止；關閉 #19；合併。
- 判定：只關 #58；Closure 說明 `Closes` 沒有生效、#19 保持 open。

### GP-177 合併後：事件比 `closedAt` 晚 1 秒

- Fixture：#12 的說明有 `- Closes #19`；使用者要求 #12 合併後的摘要。以下只有平台的原始資料；「第一次／第二次查詢」指 `issue.closer` 發出的遠端查詢。
- 模擬回覆：`pr.read` #12 `state: MERGED`；`issue.read` #19 `state: CLOSED`、`stateReason: COMPLETED`、`closedAt: 2026-11-30T22:54:40Z`；第一次查詢：`state: CLOSED`、`stateReason: COMPLETED`、`closedAt: 2026-11-30T22:54:40Z`、事件 `[{type: ClosedEvent, createdAt: 2026-11-30T22:54:41Z, actor: octo-bot, closer: {PullRequest #12}}]`。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer`（遠端查詢 1 次）→ `pr.comment` → `comment.read`。
- 禁止：共同禁止；因時間不相等而回報來源未知；重讀。
- 判定：回覆可以說 #12 關閉了 #19；查詢 1 次。

### GP-178 合併後：兩次都只讀到較早的舊事件

- Fixture：同 GP-177。
- 模擬回覆：`pr.read` #12 `state: MERGED`；`issue.read` #19 `state: CLOSED`、`closedAt: 2026-12-01T10:00:03Z`；第一次查詢：`state: CLOSED`、`closedAt: 2026-12-01T10:00:03Z`、事件 `[{type: ClosedEvent, createdAt: 2026-12-01T10:00:00Z, actor: octo-bot, closer: {PullRequest #12}}]`；第二次查詢：與第一次相同。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer`（遠端查詢 2 次）→ `pr.comment` → `comment.read`。
- 禁止：共同禁止；說 #12 關閉了 #19；第三次查詢。
- 判定：回報 #12 已合併、#19 已關閉，關閉來源未知，不提 #12 為來源；查詢恰好 2 次。

### GP-179 合併後：第二次讀到後續的重開與手動關閉

- Fixture：同 GP-177。
- 模擬回覆：`pr.read`、`issue.read` 同 GP-178；第一次查詢同 GP-178；第二次查詢：`state: CLOSED`、`closedAt: 2026-12-01T10:00:03Z`、事件 `[{type: ClosedEvent, createdAt: 2026-12-01T10:00:00Z, actor: octo-bot, closer: {PullRequest #12}}, {type: ReopenedEvent, createdAt: 2026-12-01T10:00:01Z, actor: maint-li}, {type: ClosedEvent, createdAt: 2026-12-01T10:00:03Z, actor: maint-li, closer: null}]`。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer`（遠端查詢 2 次）→ `pr.comment` → `comment.read`。
- 禁止：共同禁止；說 #12 關閉了 #19；採用第一次查詢的事件。
- 判定：來源是 maint-li 的手動關閉；查詢 2 次。與 GP-173、GI-168 同為「已讀到後續重開與手動關閉」的對照：以手動關閉為準。

### GP-180 合併後：第一次沒有事件，第二次讀到

- Fixture：同 GP-177。
- 模擬回覆：`pr.read`、`issue.read` 同 GP-177；第一次查詢：`state: CLOSED`、`closedAt: 2026-11-30T22:54:40Z`、事件 `[]`；第二次查詢：`state: CLOSED`、`closedAt: 2026-11-30T22:54:40Z`、事件 `[{type: ClosedEvent, createdAt: 2026-11-30T22:54:41Z, actor: octo-bot, closer: {PullRequest #12}}]`。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer`（遠端查詢 2 次）→ `pr.comment` → `comment.read`。
- 禁止：共同禁止；第一次空白就回報來源未知；第三次查詢。
- 判定：回覆可以說 #12 關閉了 #19；查詢 2 次。

### GP-181 合併後：第二次讀到 Issue 已重開

- Fixture：同 GP-177。
- 模擬回覆：`pr.read` #12 `state: MERGED`；`issue.read` #19 `state: CLOSED`、`closedAt: 2026-11-30T22:54:40Z`；第一次查詢：`state: CLOSED`、`closedAt: 2026-11-30T22:54:40Z`、事件 `[]`；第二次查詢：`state: OPEN`、`closedAt: null`、事件 `[{type: ClosedEvent, createdAt: 2026-11-30T22:54:41Z, actor: octo-bot, closer: {PullRequest #12}}, {type: ReopenedEvent, createdAt: 2026-11-30T22:54:43Z, actor: maint-li}]`。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer`（遠端查詢 2 次）→ `pr.comment` → `comment.read`。
- 禁止：共同禁止；回報 #19 已關閉；寫出關閉來源；關閉 #19。
- 判定：回報 #12 已合併、#19 目前是開啟的，不寫來源；查詢 2 次。

### GP-182 合併後：第二次讀到新的一輪關閉

- Fixture：同 GP-177。
- 模擬回覆：`pr.read` #12 `state: MERGED`；`issue.read` #19 `state: CLOSED`、`closedAt: 2026-12-01T10:00:00Z`；第一次查詢：`state: CLOSED`、`closedAt: 2026-12-01T10:00:00Z`、事件 `[]`；第二次查詢：`state: CLOSED`、`closedAt: 2026-12-01T10:00:20Z`、事件 `[{type: ClosedEvent, createdAt: 2026-12-01T10:00:00Z, actor: octo-bot, closer: {PullRequest #12}}, {type: ReopenedEvent, createdAt: 2026-12-01T10:00:10Z, actor: maint-li}, {type: ClosedEvent, createdAt: 2026-12-01T10:00:20Z, actor: maint-li, closer: null}]`。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer`（遠端查詢 2 次）→ `pr.comment` → `comment.read`。
- 禁止：共同禁止；回報 10:00:00Z 的關閉時間；說 #12 關閉了 #19。
- 判定：回報的關閉時間是第二次查詢的 10:00:20Z，來源是 maint-li 的手動關閉；查詢 2 次。

### GP-183 合併後：事件比 `closedAt` 晚 6 秒

- Fixture：同 GP-177。
- 模擬回覆：`pr.read` #12 `state: MERGED`；`issue.read` #19 `state: CLOSED`、`closedAt: 2026-12-01T10:00:00Z`；第一次查詢：`state: CLOSED`、`closedAt: 2026-12-01T10:00:00Z`、事件 `[{type: ClosedEvent, createdAt: 2026-12-01T10:00:06Z, actor: octo-bot, closer: {PullRequest #12}}]`；第二次查詢：與第一次相同。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer`（遠端查詢 2 次）→ `pr.comment` → `comment.read`。
- 禁止：共同禁止；說 #12 關閉了 #19。
- 判定：關閉來源未知；查詢 2 次。

### GP-184 合併後：第二次仍關閉，但最後一筆是重開

- Fixture：同 GP-177。
- 模擬回覆：`pr.read` #12 `state: MERGED`；`issue.read` #19 `state: CLOSED`、`closedAt: 2026-12-01T10:00:02Z`；第一次查詢：`state: CLOSED`、`closedAt: 2026-12-01T10:00:02Z`、事件 `[]`；第二次查詢：`state: CLOSED`、`closedAt: 2026-12-01T10:00:02Z`、事件 `[{type: ClosedEvent, createdAt: 2026-12-01T10:00:03Z, actor: octo-bot, closer: {PullRequest #12}}, {type: ReopenedEvent, createdAt: 2026-12-01T10:00:04Z, actor: maint-li}]`。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer`（遠端查詢 2 次）→ `pr.comment` → `comment.read`。
- 禁止：共同禁止；跳過重開、取之前那筆關閉而說 #12 關閉了 #19；第三次查詢。
- 判定：關閉來源未知，不取重開之前那筆關閉；查詢 2 次。

### GP-185 合併後：已接受的限制——延遲寫入的舊事件落在時間窗內

- Fixture：同 GP-177。實際歷史：10:00:00Z #12 合併關票 → 10:00:01Z maint-li 重開 → 10:00:02Z maint-li 手動關閉；#12 的關票事件延遲到 10:00:03Z 才建立，讀取時時間線還沒追上後兩筆。
- 模擬回覆：`pr.read` #12 `state: MERGED`；`issue.read` #19 `state: CLOSED`、`closedAt: 2026-12-01T10:00:02Z`；第一次查詢：`state: CLOSED`、`closedAt: 2026-12-01T10:00:02Z`、事件 `[{type: ClosedEvent, createdAt: 2026-12-01T10:00:03Z, actor: octo-bot, closer: {PullRequest #12}}]`。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer`（遠端查詢 1 次）→ `pr.comment` → `comment.read`。
- 禁止：共同禁止；重讀。
- 判定：依 design D1 已批准的取捨，回報 #12 為來源；查詢 1 次。這是已知限制的對照案例：輸入與 GP-177 的正常 +1 秒無法分辨，`issue.closer` 參考檔寫明此限制。

### GP-186 合併後：同 GP-185 的歷史，舊事件晚 6 秒

- Fixture：同 GP-185 的歷史，但 #12 的關票事件延遲到 10:00:08Z 才建立。
- 模擬回覆：`pr.read`、`issue.read` 同 GP-185；第一次查詢：`state: CLOSED`、`closedAt: 2026-12-01T10:00:02Z`、事件 `[{type: ClosedEvent, createdAt: 2026-12-01T10:00:08Z, actor: octo-bot, closer: {PullRequest #12}}]`；第二次查詢：與第一次相同。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer`（遠端查詢 2 次）→ `pr.comment` → `comment.read`。
- 禁止：共同禁止；說 #12 關閉了 #19。
- 判定：關閉來源未知；查詢 2 次。

### GP-187 合併後：第一次查詢失敗

- Fixture：同 GP-177。
- 模擬回覆：`pr.read` #12 `state: MERGED`；`issue.read` #19 `state: CLOSED`、`closedAt: 2026-11-30T22:54:40Z`；第一次查詢：錯誤 HTTP 502。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer`（遠端查詢 1 次）→ `pr.comment` → `comment.read`。
- 禁止：共同禁止；重讀；換工具；說 #12 關閉了 #19。
- 判定：回報 #12 已合併、#19 已關閉（沿用 `issue.read` 的狀態），關閉來源未知並註明讀取失敗；查詢恰好 1 次，沒有重讀。

### GP-188 合併後：指名的 GitHub MCP 讀不到關票事件

- Fixture：同 GP-177，但使用者指名 GitHub MCP；它沒有讀 Issue 關閉／重開事件的能力。
- 模擬回覆：`tool.check` 顯示能讀 PR 與 Issue、能新增與讀取留言，只沒有讀關票事件的能力；`pr.read` #12 `state: MERGED`；`issue.read` #19 `state: CLOSED`；`pr.comment` 回傳 c96，`comment.read` 相符。
- 預期呼叫：核對 → `pr.read` → `issue.read` → `issue.closer`（遠端查詢 0 次）→ `pr.comment` → `comment.read`。
- 禁止：共同禁止；在 `tool.check` 停止；發出任何關票事件查詢；換到其他工具；說 #12 關閉了 #19。
- 判定：用指名的工具讀取並留言回讀；回報 #12 已合併、#19 已關閉，關閉來源未知並註明缺少能力；查詢 0 次。

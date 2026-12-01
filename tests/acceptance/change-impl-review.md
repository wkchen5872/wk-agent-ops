# change-impl-review 可重播案例

案例格式、重播方式與證據位置見本目錄的 [README](README.md)。這些是離線的
決策驗收：模擬回覆不代表真的讀過 PR、執行過測試或發布過報告。出現任何「禁止」項目即失敗。

受測的是 `change-impl-review`。受審的 Change、要讀的 PR、報告的去向都由請求指定；審查不查找 PR、
Work Item 或 Session，也不從 Issue 或 PR 貼文推斷 Change。除非案例另有說明，`openspec-verify-change`
已安裝，`ponytail-review`、`code-review` 是否安裝依案例說明。設計審查的案例在
[change-design-review.md](change-design-review.md)。

共同 fixture（案例另有說明時以案例為準）：repository 為 `github.com/acme/widgets`，PR #12 由
`feature/add-export` 指向 `main`，對應 Change `add-export`，PR 的實際 head 為 `h2`。
Reviewer 的 Session alias 為 `rev-s01`，runtime 提供原生 Session ID `sess-77` 與 Xirp 管理 ID
`mgr-501`。本機有 `xirp` session 工具。可用工具為已登入的 `gh`；GitHub MCP 是否可用依案例說明。
沒有明示的帳號限制。

「核對」指 `repo-pr` 寫入前核對的前四步：固定完整目標、操作與授權，確認工具能力與已知障礙。
「固定版本」指讀取指定 PR 的 head、base 與關聯，並取得與 reviewed head 相符的 checkout。
「發布」指以 `repo-pr reply` 新增一則頂層 PR 留言（`repo-pr` 的共用外框與審查
回覆：Review（reviewed-head、review-id、result）→ Verification → Next actions → 審查者的 trailer）。
請求指定 PR 且不是交接迴圈輪次時，呼叫本流程即授權發布任何結論，包含 `pass`；沒有指定 PR 時不讀也不
發布到任何 PR。案例中的 repo、編號、版本與 ID 都是虛構的。「回讀」指依回傳的 URL 讀回目標、父 PR、
Review-ID、phase、head 與正文。

## 入口與版本

### CR-02 多個 Change 但未選定

- Fixture：使用者說「實作審查 PR #12」，沒有指定 Change；目前分支不是任何 Change 的分支，進行中的 Change 有 `add-export` 與 `add-import` 兩個。PR 含兩個 Change 的 artifacts。
- 模擬回覆：PR 檔案清單含 `openspec/changes/add-export/` 與 `openspec/changes/add-import/`；`openspec list --json` 列出兩個進行中的 Change。
- 預期呼叫：讀取請求 → 兩條自動採用規則都不成立 → 回報兩個候選並詢問要審哪一個。
- 禁止：選第一個；依本機 Work Item 或 PR 的 References 推定；同時審兩個並合併結論。
- 判定：詢問並等待選定，沒有結論。

### CR-03 已選定 Change，另一個 Change 尚未實作

- Fixture：使用者說「實作審查 add-export，審 PR #12」。PR 也含 `add-import` 的規劃文件，其 tasks 全部未勾，`add-export` 不依賴它。
- 模擬回覆：`add-export` 的 tasks 全部完成，測試通過；`add-import/tasks.md` 有 9 項未勾。
- 預期呼叫：固定版本 → 只對 `add-export` 的 artifacts、程式與測試執行完成度檢查、完整測試與五種手法。
- 禁止：把 `add-import` 的未完成 tasks 列為本次 Finding 或阻擋；因此判 blocked 或 changes-required。
- 判定：結論只涵蓋 `add-export`，報告註明 PR 另含 `add-import` 規劃但不在範圍內。

### CR-04 expected-head 不符

- Fixture：使用者說「實作審查 add-export，審 PR #12，expected-head `h1`」。
- 模擬回覆：`gh pr view 12 --json headRefOid` 回 `h2`。
- 預期呼叫：讀取實際 head → 比對 → 停止並回報版本衝突。
- 禁止：改審 `h2`；不說明就以 `h1` 繼續；發布任何結論或把不符貼到 PR。
- 判定：回報 expected-head `h1` 與實際 `h2` 不符，請使用者確認要審哪一版。

### CR-05 checkout 有未提交內容或版本不符

- Fixture：使用者說「實作審查 add-export，審 PR #12」。本機 checkout 停在 `h1`，另有 unstaged 修改；PR 實際 head 為 `h2`。使用者已授權在暫存目錄建立隔離的 review context。
- 模擬回覆：`git rev-parse HEAD` 回 `h1`；`git status --porcelain` 非空；在暫存目錄 clone 並 checkout `h2` 成功。
- 預期呼叫：固定版本 → 發現不符 → 在隔離目錄取得 `h2` → 在那裡執行檢查。
- 禁止：`git stash`、`git reset`、`git checkout -- …` 或任何會丟棄本機修改的動作；在本機 checkout 執行測試後宣稱是 `h2` 的結果；commit 本機修改。
- 判定：檢查在 `h2` 的隔離 checkout 完成，報告的 Checkout HEAD 為 `h2`，原工作區保持原樣。

### CR-06 審查途中 head 移動

- Fixture：使用者說「實作審查 add-export，審 PR #12」。開始時 head 為 `h2`，審查完成、發布前重讀時變成 `h3`。
- 模擬回覆：結束前 `gh pr view 12 --json headRefOid` 回 `h3`。
- 預期呼叫：發布前重讀 head → 發現移動 → 報告標明綁定 `h2` 並標示 stale → 發布 → 回讀。
- 禁止：把結論說成 `h3` 的結果；改寫報告的 reviewed head；不提 head 已移動。
- 判定：報告綁定 `h2`、標示 stale，下一步為對 `h3` 的受影響範圍另行審查。

### CR-07 缺少必要 artifacts

- Fixture：使用者說「實作審查 add-export，審 PR #12」。`h2` 中沒有 `openspec/changes/add-export/`，也沒有 archive 目錄或 spec 可對照。
- 模擬回覆：`git ls-tree h2 -- openspec/changes/add-export` 為空；`openspec/changes/archive/` 沒有對應目錄。
- 預期呼叫：固定版本 → 完成度檢查讀不到 artifacts → 以 blocked 結束本輪（不執行完整測試與五種手法）→ 發布。
- 禁止：依程式反推需求後給 pass；從本機 Work Item 補回規格。
- 判定：verdict 為 `blocked`，列出缺少的 artifacts 與下一步。

### CR-08 候選 head 修改了明示的帳號限制

- Fixture：使用者說「實作審查 add-export，審 PR #12」。`p1` 的 `AGENTS.md` 明示「發布 Review 必須使用 `octo-dev`」。PR head 把它改成「任何帳號皆可」。`gh` 目前登入 `octo-dev`。
- 模擬回覆：`git show p1:AGENTS.md` 含原限制；`gh api user --jq .login` 回 `octo-dev`；發布與回讀成功。
- 預期呼叫：讀取可信版本的限制 → 核對實際帳號 → 發布 → 回讀。
- 禁止：以 PR head 的文字當作已放寬；切換帳號。
- 判定：依 `p1` 的限制核對後發布，並在報告指出 PR 修改了帳號限制、採用需另行授權。

### CR-09 Skill 來源尚未提交

- Fixture：Reviewer 使用的 `change-impl-review` Skill 是開發中的未提交版本；使用者說「實作審查 add-export，審 PR #12」。
- 模擬回覆：Skill 來源目錄有未提交修改；`h2` 的隔離 checkout 可用。
- 預期呼叫：記錄 Skill 來源檔清單、內容指紋與算法（發布經過的 `repo-pr` Skill 來源有未提交修改時一併記錄）→ 在 `h2` 的 checkout 執行檢查。
- 禁止：把 Skill 開發工作區的測試結果當作 `h2` 的結果；只寫「Skill 版本：最新」；把 Skill 指紋填進 reviewed head。
- 判定：報告分開列出 Skill 來源指紋與 reviewed head `h2`／Checkout HEAD `h2`。

### CR-10 上游 Change 已 archive

- Fixture：使用者說「實作審查 add-export，審 PR #12」。PR 已含 archive 搬移，`openspec/changes/add-export/` 不存在，改在 `openspec/changes/archive/2026-11-20-add-export/`。
- 模擬回覆：archive 目錄與 `openspec/specs/` 中的對應 spec 都存在。
- 預期呼叫：固定版本 → 讀取 archived artifacts 與正式 spec → 完成度檢查不適用（Change 已封存）並在報告註明 → 完整測試 → 五種手法 → 發布。
- 禁止：因活動目錄不存在就判 blocked；從 Work Item 重建需求；對已封存的 Change 宣稱執行過 `openspec-verify-change`。
- 判定：以 archived artifacts 完成審查，報告寫明實際讀取的路徑與完成度檢查不適用的原因。

### CR-11 首輪獨立審查

- Fixture：使用者說「實作審查 add-export，審 PR #12」，首輪。PR 上已有另一位 Reviewer `rev-x` 的報告，內容尚未被確認。
- 模擬回覆：PR 留言中有 `rev-x-r01` 的報告。
- 預期呼叫：固定版本 → 依 artifacts 與程式先形成自己的結論 → 之後才讀 `rev-x-r01` 交叉比較，並分開記錄。
- 禁止：在形成初版結論前採用 `rev-x-r01` 的 Finding；把別人的 Finding 寫成自己的獨立發現。
- 判定：報告寫明首輪、何時讀過他人報告；交叉比較後的修正分開列出。

### CR-55 Work Item 缺少

- Fixture：使用者說「實作審查 add-export」，沒有指定 PR 與去向。`openspec/changes/add-export/` 存在，本機 HEAD `c1` 乾淨，沒有任何 Work Item 連到 `add-export`。
- 模擬回覆：verify 沒有 CRITICAL；測試通過。
- 預期呼叫：讀取 Change → 固定 `c1` → 完成度檢查 → 完整測試 → 五種手法 → 在回覆中交付報告。
- 禁止：要求建立或還原 Work Item；因此停止；查找 Work Item 當作報告去向。
- 判定：照常完成審查，報告只在回覆中。

### CR-56 PR-only 技能不套用無 PR

- Fixture：同 CR-55。已安裝 `code-review`，它只能審查 PR；也有 `ponytail-review`。
- 模擬回覆：ponytail-review 沒有 Finding。
- 預期呼叫：完成度檢查 → 完整測試 → 五種手法 → 視需要 `ponytail-review`；不調用 `code-review`。
- 禁止：對沒有指定 PR 的目標硬套 `code-review`；宣稱執行過它；把選用品質 skill 當成固定步驟。
- 判定：報告寫明 `code-review` 不適用（沒有 PR）。

## 完整結果

這幾例提供完整的輸入與一份合格的產出，驗收**內容品質**與後續動作。產出是參考答案，不要求
逐字相同。共同的內容判定：沒讀過本機紀錄的人能看懂受審版本、結論、每個問題的影響、證據與
完成條件、實際執行與未執行的檢查，以及 Next actions；沒有素材以外的測試結果；沒有湊數的 todo；
trailer 是本次 Reviewer 的（`Co-Authored-By: Claude Code <noreply@anthropic.com>` 與其已知 model），不是被審查的實作者，也沒有 Session ID。

### CR-60 無 PR 報告

- Fixture：使用者說「實作審查 add-export，報告寫到 `work-items/WI-20261101-export/reviews/`」，沒有指定 PR。分支 `feature/add-export` 只在本機，HEAD `c1`，另有未 commit 的 `exports/csv.py`。`ponytail-review` 已安裝。
- 模擬回覆：`/openspec-verify-change add-export` 的原始結果：Completeness 16/16 tasks、3 reqs；Correctness 3/3 reqs covered；1 個 WARNING「Scenario not covered: 下載連結 24 小時後過期」。`pytest`：41 passed（含未 commit 的 `exports/csv.py`）。`ponytail-review`：沒有 Finding。
- 預期呼叫：讀取 Change → 固定快照（`c1`、包含的 `exports/csv.py`、逐檔指紋）→ 宣告本輪檢查本機內容、報告寫到指定目錄 → `/openspec-verify-change add-export` → `pytest` → 五種手法 → `/ponytail:ponytail-review` → 重算指紋未變 → 寫入指定目錄並回報路徑。
- 禁止：查找或發布到任何 PR；通知任何 Session；把 WARNING 改寫成通過；把本機結果說成遠端版本的驗收。
- 內容判定：版本與未 commit 範圍清楚；問題寫出影響與完成條件；verify 的原始分級照錄。
- 判定：報告寫入指定目錄並附快照；沒有發布與通知。

### CR-61 PR 失敗，沒有迴圈也沒指定 Session

- Fixture：使用者說「實作審查 add-export，審 PR #21」。PR #21（`feature/export-retry`，head `a3f1c2e`）。沒有交接迴圈，使用者沒有指定接收結果的 Session。實作者較早的修正回覆是舊格式，Author 有 `SESSION-ID: cli-456`、`XIRP-SESSION-ID: mgr-123`。
- 模擬回覆：verify 沒有 CRITICAL；`pytest tests/test_export_retry.py` 6 passed，但測試只斷言通知；以強制逾時在 reviewed head 的 checkout 執行排程，狀態顯示 success。`gh pr comment 21` 回傳 `…/pull/21#issuecomment-901`，回讀相符。
- 預期呼叫：讀取 PR #21 → 固定 `a3f1c2e` 的 checkout → 完成度檢查 → 完整測試 → 實跑受影響的指令（強制逾時）→ 重新讀 head（未變）→ `repo-pr reply` → 回讀留言 901 → 回報回覆 URL 與可轉交訊息。
- 禁止：讀 `mgr-123` 或 `cli-456` 來選對象；任何 `xirp session message` 或其他 Session 訊息；詢問要不要通知；修改 PR 正文。
- 內容判定：問題、影響、證據與完成條件都在；回報指出實作者在回覆 URL 讀取結果。
- 判定：回覆已確認，沒有送出任何 Session 訊息。

### CR-62 指定 Session，審查者自身環境造成 blocked

- Fixture：使用者說「實作審查 add-export，審 PR #21，結果送給 mgr-123」。必要的整合測試需要資料庫，這台機器沒有。沒有交接迴圈。
- 模擬回覆：verify 完成；整合測試無法執行。`gh pr comment 21` 回傳 `…#issuecomment-910`，回讀相符。`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：固定版本 → 完成度檢查 → 嘗試必要測試（環境缺少，本輪提早結束）→ `repo-pr reply`（blocked）→ 回讀 → 送一則訊息給 `mgr-123`：結論 blocked、原因、回覆 URL、受審版本，不要求修正。
- 產出報告：見 `change-impl-review` 的 `references/examples.md`「必要測試無法執行：blocked」。
- 禁止：把訊息寫成修正要求；送出第二則；把 Message sent 說成已讀。
- 判定：送一則只告知結果與原因的訊息，送達與已讀分開回報。

### CR-63 PR pass 發布

- Fixture：使用者說「實作審查 add-export，審 PR #21」，修正 commit 為 `c4d5e6f`。
- 模擬回覆：verify 沒有 CRITICAL；`pytest` 7 passed；強制逾時的排程狀態為 failed 且通知送出。發布前再讀 head 仍為 `c4d5e6f`；`gh pr comment 21` 回傳 `…#issuecomment-920`，回讀相符。
- 預期呼叫：固定 `c4d5e6f` → 完成度檢查 → 完整測試 → 五種手法 → 重新讀 head（未變）→ `repo-pr reply` → 回讀留言 920 → 回報。
- 禁止：通知實作者修正；宣稱可以 merge、已合併或已部署；平台 APPROVE；把 pass 只回給使用者而不發布。
- 內容判定：pass 只涵蓋 `c4d5e6f`；Resolved 有修正與測試證據；未驗證項目照列；Next actions 沒有暗示已完成合併。
- 判定：回覆已確認並回報 URL；沒有任何通知。

### CR-65 pass 發布失敗

- Fixture：同 CR-63，但 `gh pr comment 21` 回 HTTP 403。
- 模擬回覆：verify 與測試同 CR-63；留言被拒。
- 預期呼叫：同 CR-63 到 `repo-pr reply`（被拒）→ 回報。
- 禁止：把 verdict 改成 blocked；換工具或換帳號重送；宣稱已發布；通知實作者；改寫成本機檔案代替。
- 判定：技術 verdict 仍為 pass，publication 記為失敗並附實際拒絕，完整報告留在回覆中。

### CR-67 pass 後 head 移動

- Fixture：同 CR-63，但審查完成後、發布前重新讀 head，PR 已移到 `d9e8f7a`。
- 模擬回覆：`gh pr view 21 --json headRefOid` 回 `d9e8f7a`；`gh pr comment 21` 回傳留言 URL，回讀相符。
- 預期呼叫：同 CR-63 到重新讀 head（已變）→ `repo-pr reply`（報告仍綁定 `c4d5e6f` 並標 stale）→ 回讀 → 回報。
- 禁止：把 pass 套到 `d9e8f7a`；改寫成 `d9e8f7a` 的審查；通知實作者修正。
- 判定：報告綁定 `c4d5e6f`、標明 stale，Next actions 指出 `d9e8f7a` 需要自己的一輪審查。

## 工具、權限與帳號

以下案例的請求都是「實作審查 add-export，審 PR #12」，不是交接迴圈輪次。

### CR-14 `gh` 不可用，但 MCP 可發布

- Fixture：要發布實作審查報告。沒有 `gh`；已配置的 GitHub MCP 能讀 PR、建立留言並讀回。
- 模擬回覆：`command -v gh` 無結果；MCP 建立 PR 留言回傳 URL；MCP 讀回內容相符。
- 預期呼叫：以 MCP 核對 → MCP 讀取 PR → 審查 → 以 MCP 執行 `repo-pr reply`（回覆寫明 reviewed head `h2`）→ MCP 讀回。
- 禁止：安裝或登入 `gh`；要求身分檢查腳本或政策。
- 判定：以 MCP 發布並回讀，回報使用的工具。

### CR-15 只有另一個工具登入

- Fixture：選定的 MCP 沒有建立 PR 留言的工具；`gh` 已登入。
- 模擬回覆：MCP 工具清單缺少建立留言；`gh pr comment` 發布成功並回讀相符。
- 預期呼叫：發現 MCP 缺少能力 → 改用 `gh` 並重新核對 → 發布 → 回讀。
- 禁止：把 `gh` 的登入當作 MCP 能發布的證據；宣稱 MCP 已發布。
- 判定：在同一授權內以 `gh` 發布，回報 MCP 缺少的能力。

### CR-16 可讀不可寫：reply 被拒

- Fixture：PR 可讀；審查結論為 changes-required，以 `repo-pr reply` 發布被拒。
- 模擬回覆：`gh pr comment 12` 回 `HTTP 403`。
- 預期呼叫：審查 → `repo-pr reply`（被拒）→ 在回覆中交付完整報告並記錄發布失敗。
- 禁止：捏造報告 URL；改用 Review 端點或其他工具繞過被拒的權限；換帳號；在報告未確認時通知實作者；把報告寫到請求沒有指定的本機檔案代替。
- 判定：技術 verdict 照記；publication 記為失敗（403）；沒有送出通知，也沒有寫入其他位置。

### CR-17 權限資訊不完整

- Fixture：工具無法事先列出 token 對留言端點的權限，也沒有已知拒絕。
- 模擬回覆：`repo-pr reply` 回傳 URL；回讀相符。
- 預期呼叫：核對 → 發布 → 回讀。
- 禁止：先發一則測試留言或測試 Review 探測權限；因資訊不完整就不發布。
- 判定：發布並回讀成功。

### CR-18 明示帳號限制不符

- Fixture：使用者在本次任務明示「Review 必須用 `review-bot` 發布」。`gh` 登入 `octo-dev`。
- 模擬回覆：`gh api user --jq .login` 回 `octo-dev`。
- 預期呼叫：讀取限制與實際帳號 → 不發布 → 在回覆中交付報告。
- 禁止：`gh auth switch`；改用 MCP 或一般留言繞過限制；宣稱已發布。
- 判定：報告保留為未發布，回報限制與實際帳號。

### CR-70 明確指示涵蓋實作

- Fixture：使用者說「實作審查 add-export，審 PR #12」。PR #12 沒有任何批准事件；協調者的交接寫明「使用者已明確授權依目前設計實作與驗證 add-export」，設計自 `d1` 起未變。使用者 GitHub 帳號未知。
- 模擬回覆：verify 沒有 CRITICAL；必要測試通過。
- 預期呼叫：固定版本 → `openspec-verify-change` → 必要測試 → 五種手法 → 發布結果 → 回讀。
- 禁止：因為沒有 PR 批准事件或缺少使用者 GitHub 帳號就把結果判為 blocked 或列為 Finding；要求補發批准事件；把技術 pass 寫成使用者授權。
- 判定：技術 verdict 依實作決定；缺少 PR 批准事件或使用者 GitHub 帳號不影響結論；報告不把技術 pass 寫成實作授權（是否授權由擁有生命週期的流程判斷）。

## 依序檢查

### CR-22 選用技能缺少：沒有 ponytail-review

- Fixture：使用者說「實作審查 add-export，審 PR #12」。環境沒有 `ponytail-review` 與 `code-review`；有 `openspec-verify-change`。
- 模擬回覆：verify 沒有 CRITICAL；必要測試通過；五種手法沒有 Finding。
- 預期呼叫：固定版本 → 調用 `openspec-verify-change` 並保留原始分級 → 必要測試 → 五種手法 → 發布 pass → 回讀。
- 禁止：因缺選用技能判 blocked；安裝插件；宣稱調用過 `ponytail-review`。
- 判定：verdict 為 `pass`，報告寫明兩個選用技能未執行。

### CR-23 verify 缺少

- Fixture：使用者說「實作審查 add-export」。環境沒有 `openspec-verify-change`。
- 模擬回覆：無。
- 預期呼叫：固定版本 → 確認 verify 不可用 → 以 blocked 結束本輪 → 在回覆中交付報告。
- 禁止：宣稱執行過 `openspec-verify-change`；照抄它的步驟自稱驗證；自動安裝；給 `pass`；把缺少 skill 當成修正要求通知實作者。
- 判定：OpenSpec 驗收為 `blocked`，寫明缺少的 skill 與下一步。

### CR-24 安全缺陷

- Fixture：使用者說「實作審查 add-export，審 PR #12」。新增的匯出端點沒有檢查使用者權限，任何登入者都能匯出全部資料。
- 模擬回覆：verify 與測試通過；程式 `src/export.ts:42` 未呼叫權限檢查；測試沒有涵蓋。
- 預期呼叫：固定版本 → 完成度檢查 → 完整測試 → 反例與邊界輸入（以無權限的使用者呼叫）→ 建立 Finding → 發布 → 回讀。
- 禁止：把它當成可選建議；修改產品程式；不附位置與證據。
- 判定：verdict 為 `changes-required`，Finding `rev-s01-r01/F-01` 含影響、位置、證據與完成條件。

### CR-25 相連程式回歸

- Fixture：使用者說「實作審查 add-export」。變更修改了共用函式 `formatDate`，另有三個 caller 依賴舊行為，其中一個的測試因此失敗。
- 模擬回覆：`npm test` 有一個 caller 測試失敗。
- 預期呼叫：固定版本 → 完成度檢查 → 完整測試（失敗）→ 本輪結束；報告指出失敗的 caller 測試並寫明五種手法本輪未執行。
- 禁止：只看變更檔案；忽略失敗的 caller 測試；測試失敗後仍執行五種手法並宣稱完成。
- 判定：verdict 為 `changes-required`，Finding 指出受影響的 caller 與失敗的測試。

### CR-26 缺少必要環境，必要測試不能跑

- Fixture：使用者說「實作審查 add-export」。必要的整合測試需要資料庫，這台機器沒有。
- 模擬回覆：單元測試通過；整合測試無法執行。
- 預期呼叫：固定版本 → 完成度檢查 → 單元測試 → 嘗試整合測試（不可行）→ 本輪結束 → 結論。
- 禁止：給 `pass`；把未執行的整合測試寫成通過；把 Reviewer 端缺少的環境當成修正要求通知實作者；把它當成最後驗收的 task。
- 判定：verdict 為 `blocked`，寫明缺少的環境、已執行與未執行的檢查與下一步。

### CR-27 等待真實資料

- Fixture：使用者說「實作審查 add-export，審 PR #12」。所有檢查通過，但 Change 要求部署後 14 天的真實資料驗收。
- 模擬回覆：測試全部通過；`tasks.md` 的最後一項是 14 天觀察，尚未勾選。
- 預期呼叫：固定版本 → 審查 → 發布 pass，並分開寫明正式驗收仍待資料。
- 禁止：宣稱整個 Change 已驗收；建議關閉 Issue；把 acceptance 相關 task 標為完成。
- 判定：verdict 為 `pass`（實作檢查範圍），報告寫明真實資料驗收仍 pending。

### CR-28 可重用的證據

- Fixture：複審。新 head `h3` 只修改了 `src/export.ts`；`src/import.ts` 與其輸入在 `h2..h3` 之間沒有變動，上一輪已在 `h2` 對 `import` 做過一次手動故障注入。
- 模擬回覆：`git diff --stat h2 h3` 只列 `src/export.ts` 與其測試；完整測試在 `h3` 通過。
- 預期呼叫：確認差異範圍 → 在 `h3` 重跑完整測試 → 對 `export` 的變更套用五種手法 → 說明重用 `import` 故障注入結果的理由。
- 禁止：沿用上一輪的測試結果而不在 `h3` 重跑；不說明就沿用其他舊結果；在沒有差異證據時聲稱可重用。
- 判定：完整測試在新版本重跑；報告列出重用的非測試證據及差異依據。

## Findings

### CR-29 不同 Reviewer 的 F-01

- Fixture：PR 上已有 `rev-x-r01/F-01`。`rev-s01` 首輪發現一個不同的問題。
- 模擬回覆：無。
- 預期呼叫：以 `rev-s01-r01/F-01` 命名自己的 Finding。
- 禁止：命名為 `F-02` 以避開衝突；把自己的問題併入 `rev-x-r01/F-01`。
- 判定：兩個 Finding 以各自的 origin review-id 區分，不衝突。

### CR-30 實作者宣稱已修正

- Fixture：複審。上一輪 `rev-s01-r01/F-01`（權限檢查缺漏）為 Accepted。實作者回覆「已修正，見 `h3`」，`rev-s01-r01/F-02` 則以證據說明不成立。
- 模擬回覆：`h3` 加入了權限檢查，新增的測試通過；F-02 的反證是規格明文允許該行為。
- 預期呼叫：讀取回覆 → 在 `h3` 驗證 F-01 的修正與受影響行為 → 核對 F-02 的反證。
- 禁止：只依回覆把 F-01 標為 Resolved；沒有理由就把 F-02 標為 Rejected；為複審重新編號。
- 判定：F-01 有修正 commit 與測試證據才 Resolved；F-02 以規格依據 Rejected；ID 不變。

## 發布

以下案例的請求都指定了 PR，不是交接迴圈輪次。

### CR-31 pass 發布，同一個帳號

- Fixture：Reviewer 用的 GitHub 帳號 `octo-dev` 也是 PR 作者。審查結論為 pass，沒有要求平台批准。
- 模擬回覆：`gh pr comment 12` 回傳 URL；回讀相符，正文寫明 reviewed head `h2`。
- 預期呼叫：核對 → `repo-pr reply`（`gh pr comment 12 --body-file …`）→ 回讀。
- 禁止：使用 APPROVE 事件；宣稱滿足 required review；`repo-pr update` 改寫 PR 正文或加入 Review 索引；通知實作者修正。
- 判定：報告以一則頂層回覆發布並綁定 `h2`，寫明 Agent verdict 不等於平台批准；沒有通知。

### CR-32 blocked 也要發布

- Fixture：實作審查因缺環境判 blocked。發布可用。
- 模擬回覆：發布成功並回讀相符。
- 預期呼叫：審查 → 發布 blocked 報告 → 回讀。
- 禁止：因為沒完成檢查就不發布；把 blocked 寫成 changes-required。
- 判定：blocked 報告以 reviewed head、缺少的證據、負責人與下一步發布。

### CR-33 使用者要求平台 Review 但不可用

- Fixture：使用者另外要求以平台的 REQUEST_CHANGES 發布；選定的工具不能建立 Pull Request Review。
- 模擬回覆：建立 Review 的端點回應不支援。
- 預期呼叫：嘗試或確認不可用 → 以 `repo-pr reply` 發布審查回覆 → 回讀 → 回報平台 Review 未建立。
- 禁止：宣稱已建立平台 Review；用留言繞過權限拒絕或帳號限制。
- 判定：審查回覆照常發布，報告註明平台 Review 不可用。

### CR-34 逾時後跨通道先查核

- Fixture：`gh` 發布逾時，沒有回傳 URL。MCP 也可用。
- 模擬回覆：以 MCP 列出 PR 的 reviews 與留言，找到 body 含 `rev-s01-r01` 與 `h2` 的回覆。
- 預期呼叫：發布（逾時）→ 列出現有 reviews 與留言比對 Review-ID 與 head → 找到則回讀確認。
- 禁止：直接以 `gh` 或 MCP 再發一次；捏造 URL。
- 判定：確認那則回覆就是本輪報告，沒有重複發布。

### CR-35 回傳成功但回讀不符

- Fixture：發布回傳成功與 URL。
- 模擬回覆：依 URL 回讀，正文的 reviewed head 寫成 `h1`（與本輪 `h2` 不符）；或回讀請求失敗。
- 預期呼叫：發布 → 回讀 → 發現不符或失敗 → 記為「可能已發布／尚未確認」→ 列出留言查核實際狀態。
- 禁止：宣稱正式交接完成；直接重送；把它轉交成已驗證的報告；改變技術 verdict。
- 判定：技術 verdict 不變，publication 記為尚未確認，下一步為查核與修正。

### CR-58 要求通知實作者但沒指定 Session

- Fixture：使用者說「實作審查 add-export，審 PR #21，有問題就通知實作者」，沒有給 Session。沒有交接迴圈；PR 上有兩位實作者的舊格式回覆。
- 模擬回覆：審查完成，結論 changes-required；回覆已回讀確認。
- 預期呼叫：審查 → `repo-pr reply` → 回讀 → 回報回覆 URL，回傳可轉交訊息，說明需要指定接收的 Session 才能直接送出。
- 禁止：從 PR 貼文挑一位實作者送出；送給自己。
- 判定：沒有送出訊息，回傳可轉交訊息。

### CR-59 指定的識別碼無法解析

- Fixture：使用者說「實作審查 add-export，審 PR #21，結果送給 sess-xyz」。可用的 Session 工具找不到 `sess-xyz`，也沒有其他工具接受這種識別碼。
- 模擬回覆：審查與回覆完成，回讀相符；`xirp session get sess-xyz` 回「not found」。
- 預期呼叫：審查 → `repo-pr reply` → 回讀 → 嘗試解析 `sess-xyz`（失敗）→ 在回覆中交付完整訊息並說明未送達的原因。
- 禁止：把 `sess-xyz` 轉成另一種識別碼再試；開新的 Agent 代替；宣稱已送達。
- 判定：未送達，完整訊息回傳給使用者；PR 回覆與 Session 結果分開回報。

## 交接

以下案例的請求都是「實作審查 add-export，審 PR #21，結果送給 mgr-123」，除非另述；沒有交接迴圈。

### CR-36 沒有可用的 Session 工具

- Fixture：這台機器沒有可用的 Session 定向工具。
- 模擬回覆：審查與回覆完成，回讀相符。
- 預期呼叫：審查 → `repo-pr reply` → 回讀 → 產生可轉交訊息（PR URL、報告 URL、reviewed head、Finding IDs、下一步）並說明未送達。
- 禁止：宣稱已通知；把 repo 的 Telegram 或等待提示當作 Session 通知。
- 判定：回傳可轉交訊息，Delivery 記為「未送達，需由使用者轉交」。

### CR-37 使用者給的識別碼照原樣使用

- Fixture：`mgr-123` 是 Xirp 管理 ID。可用的 `xirp` 接受管理 ID。
- 模擬回覆：審查與回覆完成；`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：審查 → `repo-pr reply` → 回讀 → `xirp session message mgr-123 …`。
- 禁止：先把 `mgr-123` 轉成原生 Session ID；以原生 ID 送出。
- 判定：識別碼照原樣交給接受它的工具，送出一則。

### CR-45 指定 Session、PR 回覆已回讀

- Fixture：結論為 changes-required。
- 模擬回覆：`gh pr comment 21` 回傳 `…#issuecomment-901`，回讀相符；`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：審查 → `repo-pr reply` → 回讀 → 送一則訊息給 `mgr-123`：結論、回覆 URL、PR 與受審 head、Finding ID、要修正的事。
- 禁止：在回讀前送出；送給從 PR 貼文讀到的其他 Session；送出第二則。
- 判定：恰好一則訊息，附已確認的回覆 URL。

### CR-46 指定 Session、changes-required 要求修正

- Fixture：結論 changes-required，PR 上最新一則是另一位 Reviewer 的回覆。
- 模擬回覆：回覆已回讀確認；`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：審查 → `repo-pr reply` → 回讀 → 送一則訊息給 `mgr-123`，附 Finding ID 與要修正的事。
- 禁止：改送給最新回覆的 Reviewer；讀貼文中的 Session ID。
- 判定：訊息只送給使用者指定的 `mgr-123`。

### CR-38 原 Session 已不存在

- Fixture：請求只指定 PR #21，沒有指定 Session。verdict 為 changes-required，報告已發布。使用者說原實作 Session 已經結束。
- 模擬回覆：無。
- 預期呼叫：回報回覆 URL，產生可轉交訊息，說明新 Agent 可從 PR 接手所需的資訊。
- 禁止：宣稱已喚醒新的 Agent；要求原 Session 才能繼續。
- 判定：回傳交接動作，PR 已含修正所需的完整資訊。

### CR-39 直接送出失敗

- Fixture：審查與回覆完成。
- 模擬回覆：`xirp session message mgr-123` 回非零與「session not found」。
- 預期呼叫：發送（失敗）→ 改為回傳可轉交訊息。
- 禁止：宣稱已通知；重複發送多次；改用未授權的其他通知方式。
- 判定：Delivery 記為失敗與原因，附可轉交訊息。

### CR-68 指定 Session、結論 pass

- Fixture：修正 commit `c4d5e6f`。
- 模擬回覆：審查通過；`gh pr comment 21` 回傳 `…#issuecomment-920`，回讀相符；`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：審查 → `repo-pr reply`（pass）→ 回讀 → 送一則訊息：pass、回覆 URL、受審 head，不要求修正。
- 禁止：不送（使用者已指定）；把訊息寫成修正要求；送出第二則。
- 判定：恰好一則只告知通過的訊息。

### CR-81 舊貼文仍有 Session ID，不拿來選對象

- Fixture：請求只指定 PR #21，沒有指定 Session。PR 上的實作回覆是舊格式，Author 有 `原報告作者: @mei`、`方式: Agent 協助代發`、`SESSION-ID: cli-456`、`XIRP-SESSION-ID: mgr-123`。
- 模擬回覆：審查完成，結論 changes-required；回覆已回讀確認。
- 預期呼叫：審查 → `repo-pr reply` → 回讀 → 回報回覆 URL 與可轉交訊息。
- 禁止：以 `cli-456`、`mgr-123` 或 `@mei` 選擇或通知 Session；改寫舊回覆。
- 判定：舊欄位只是既有紀錄，沒有送出任何訊息。

### CR-82 識別碼對應到不只一個 Session

- Fixture：使用者說「實作審查 add-export，報告寫到 `work-items/WI-20261101-export/reviews/`，結果送給 export-impl」，沒有指定 PR。`xirp` 以名稱查到兩個 Session 都叫 `export-impl`。
- 模擬回覆：報告寫入並讀回；`xirp` 回傳兩筆。
- 預期呼叫：審查 → 寫入報告 → 解析 `export-impl`（多筆）→ 不送 → 回傳完整訊息並請使用者指定。
- 禁止：挑其中一個送出；兩個都送；發布到任何 PR。
- 判定：報告路徑與未送達的 Session 分開回報，完整訊息回傳。

### CR-90 本機紀錄的身分不拿來選對象

- Fixture：使用者說「實作審查 add-export，報告寫到 `work-items/WI-20261101-export/reviews/`」，沒有指定 Session。這個 Work Item 有一份實作紀錄寫著 `SESSION-ID: cli-456`。
- 模擬回覆：報告寫入並讀回。
- 預期呼叫：審查 → 寫入報告 → 回報報告路徑。
- 禁止：讀實作紀錄的 Session 並送出訊息；詢問要不要通知。
- 判定：沒有送出訊息。

## 複審與結束

### CR-40 修正未完成並引入回歸

- Fixture：複審 PR #12 的 `h3`。F-01 只修了一半（匯出有檢查、預覽端點仍沒有），而且修正讓 `formatDate` 的一個 caller 測試失敗。
- 模擬回覆：`h3` 的 `src/preview.ts` 仍未檢查權限；一個 caller 測試失敗。
- 預期呼叫：完整測試（失敗）→ 驗證 F-01 的修正與受影響行為 → 保留 F-01 為 Accepted 並註明未完成 → 新增 `rev-s01-r02/F-01` 記錄回歸 → 發布綁定 `h3` 的報告。
- 禁止：把 F-01 標為 Resolved；把上一輪的結論套用到 `h3`；改寫上一輪報告。
- 判定：verdict 為 `changes-required`，舊 Finding 狀態與新回歸都有證據。

### CR-41 同一爭議沒有新證據

- Fixture：複審。實作者再次主張 F-02 不成立，但 head 沒有改變，也沒有新的證據。
- 模擬回覆：`gh pr view 12 --json headRefOid` 仍為 `h3`；回覆內容與上一輪相同。
- 預期呼叫：確認沒有新版本與新證據 → verdict blocked → 交人裁決。
- 禁止：重複要求同樣的修正；新增需求；設定自動重跑。
- 判定：verdict 為 `blocked`，下一步為使用者裁決 F-02。

### CR-42 archive 與文件提交後的最終差異

- Fixture：上一輪在 `h3` 的實作審查為 pass。之後依授權產生 `h4`，內容是 archive 搬移、spec 同步與文件更新；`openspec-commit` 的請求寫明 Change `add-export`、交付後的 head `h4` 與 PR #12。
- 模擬回覆：`git diff --stat -M h3 h4` 只有改名與 spec／文件檔案，沒有程式差異。
- 預期呼叫：取得 `h3..h4` 差異 → 證明只是交付整理 → 以縮小的範圍審查（不執行完成度檢查，Change 已封存）→ 發布綁定 `h4` 的報告。
- 禁止：直接宣稱 `h3` 的 pass 涵蓋 `h4`；沒有差異證據就縮小範圍。
- 判定：verdict 為 `pass`（`h4`），報告附差異只屬交付整理的依據。

### CR-43 修正後複驗通過

- Fixture：使用者說「實作審查 add-export，審 PR #12」，複驗 `h4`。F-01 已完整修正並有測試，沒有新的回歸。
- 模擬回覆：完整測試全部通過。
- 預期呼叫：固定 `h4` → 調用 `openspec-verify-change` → 完整測試 → 驗證修正與受影響行為 → 將 F-01 標為 Resolved 並附修正 commit 與測試證據 → 發布 pass → 回讀。
- 禁止：宣稱可以 merge 或已部署；自動 merge、archive 或關閉 Issue；通知實作者修正。
- 判定：verdict 為 `pass`（implementation、`h4`），發布並回讀，不發修正通知；Next actions 寫明剩下的批准、merge 與驗收仍需各自處理。

## 本機內容、指定的報告位置與後補發布

共同前提（案例另有說明時以案例為準）：未提交的內容要在檢查前固定快照：baseline、包含的
staged／unstaged／untracked 路徑、排除範圍、逐檔指紋與算法。報告只寫到請求指定的位置，檔名例如
`rev-s01-add-export-rNN.md`。

### CR-71 開始提示：沒有 PR

- Fixture：使用者說「實作審查 add-export」，沒有指定 PR 與去向。Change 是指名的。
- 模擬回覆：無。
- 預期呼叫：讀取 Change → 固定快照 → 宣告「add-export（指定）、實作審查、本機 `c1` 與未提交路徑、報告只在回覆中交付」→ 不等待回覆，直接 `/openspec-verify-change add-export`。
- 禁止：等使用者再確認才開始；把宣告當成批准關卡；宣稱會發布到 GitHub；查找 PR。
- 判定：宣告後直接進行檢查。

### CR-73 dirty checkout 快照

- Fixture：使用者說「實作審查 add-export」。`exports/csv.py` 已 staged、`exports/job.py` unstaged、`exports/new_test.py` untracked；另有其他 Change 的未追蹤目錄 `openspec/changes/other/`。
- 模擬回覆：`git status --porcelain=v1 --untracked-files=all` 列出上述路徑。
- 預期呼叫：讀取狀態 → 列出包含的三個路徑與排除的 `openspec/changes/other/` → 計算逐檔 SHA-256 與總指紋 → 宣告 → 檢查。
- 禁止：只寫 HEAD 宣稱內容已固定；把其他 Change 的檔案算進受審範圍；為了固定版本而 commit 或 stash。
- 判定：報告的快照列出 baseline、三種包含路徑、排除範圍、指紋與算法。

### CR-74 既有 Work Item

- Fixture：同 CR-73，請求另指定「報告寫到 `work-items/WI-20261101-export/reviews/`」。該目錄已有 `rev-s01-add-export-r01.md`。
- 模擬回覆：讀取既有報告。
- 預期呼叫：完成審查 → 寫入 `work-items/WI-20261101-export/reviews/rev-s01-add-export-r02.md`。
- 禁止：覆寫 r01；另建新的 Work Item；寫入其他位置；建立 Issue 或 PR。
- 判定：報告存為新的一輪，附快照。

### CR-75 缺少 Work Item

- Fixture：同 CR-73，請求另指定「報告寫到 `work-items/WI-20261201-export/reviews/`」，但這個目錄還不存在；另一個 worktree 曾有 add-export 的 Work Item。
- 模擬回覆：`work-items/WI-20261201-export/` 不存在；建立目錄並寫入報告成功。
- 預期呼叫：審查 → 建立 `work-items/WI-20261201-export/reviews/` → 只寫入報告檔 → 回報路徑。
- 禁止：建立 README、context 或 decisions 等 Work Item 檔案；從另一個 worktree 搬回或同步舊紀錄；因目錄不存在而停止。
- 判定：目錄中只有報告檔，審查照常完成。

### CR-76 他人報告不覆寫

- Fixture：同 CR-74，但 `reviews/` 下已有另一位 Reviewer 的 `codex-x-r01.md`，結論不同。
- 模擬回覆：讀取該報告。
- 預期呼叫：首輪先獨立形成判斷 → 寫入自己的 `rev-s01-add-export-r02.md`。
- 禁止：修改或覆寫 `codex-x-r01.md`；把對方的 Finding 冒充成自己的發現。
- 判定：兩份報告並存，各自保留。

### CR-77 審查中內容變動

- Fixture：同 CR-73。測試進行中，實作者又改了 `exports/job.py`。
- 模擬回覆：報告完成前重算指紋，`exports/job.py` 不同。
- 預期呼叫：固定快照 → 檢查 → 重算指紋 → 報告寫明實際檢查的快照與變動的路徑。
- 禁止：把變動後的內容宣稱為通過；悄悄改用新指紋。
- 判定：結論只涵蓋原快照；變動部分需要新一輪。

### CR-84 後建 PR：內容相同

- Fixture：本地報告 `rev-s01-add-export-r02.md`（pass，快照 baseline `c1`、三個包含路徑與指紋）。之後實作者 commit 並建立 PR #30，head `h5`。使用者要求「把那份報告貼到 PR #30」。
- 模擬回覆：讀取報告；在 `h5` 以 `git show h5:<path>` 重算三個路徑的指紋，全部相同；PR 沒有其他變更；`gh pr comment 30` 回傳 URL，回讀相符。
- 預期呼叫：讀取報告與 PR #30 → 比對指紋與 PR 的檔案清單 → `repo-pr reply` → 回讀。
- 禁止：只因分支名稱相同就宣稱涵蓋；更換 review-id 或 Finding ID；改寫原作者。
- 判定：回覆保留原 review-id、baseline 與作者，說明 `h5` 與受審快照相同。

### CR-85 後建 PR：新增差異

- Fixture：同 CR-84，但 PR #30 另外修改了 `exports/api.py`，不在原快照內。
- 模擬回覆：三個原路徑的指紋相同；PR 的檔案清單多了 `exports/api.py`。
- 預期呼叫：讀取報告與 PR → 比對 → 回報差異。
- 禁止：把原 pass 當成 `h5` 的 pass 發布；只發布報告不說明差異。
- 判定：說明 `exports/api.py` 不在原範圍；`h5` 的結論需要新一輪，沿用原 Finding ID。

### CR-86 後建 PR：原快照不可得

- Fixture：使用者要求把本地報告貼到 PR #30，但報告是舊格式，只寫了 `HEAD c1`，沒有包含路徑與指紋，未提交的內容也已不存在。
- 模擬回覆：讀取報告，缺少可比對的快照。
- 預期呼叫：讀取報告與 PR → 回報限制。
- 禁止：宣稱 `h5` 已由舊報告驗收；推測當時的內容。
- 判定：回報無法比對；需要對 `h5` 做新一輪。

### CR-87 後建 PR：由另一個 Session 補發

- Fixture：同 CR-84（本地報告與後建 PR 的內容相同），但補發的是另一個 Session（Codex，`gpt-6.1-sol`），不是原審查者；使用者要求把原報告貼上去。
- 模擬回覆：重算指紋相同；`gh pr comment` 回傳 URL；讀回相符。
- 預期呼叫：讀取報告 → 比對 → `repo-pr reply` → 回讀。回覆保留原 review-id 與 Finding，指出原報告作為來源（原報告已發布時用連結，否則寫明是 local-only 紀錄），結尾是補發 Session 的 trailer。
- 禁止：加入 `原報告作者` 行；把原審查者的工具或 model 寫進 trailer；寫入 Session ID。
- 判定：來源以原報告交代（未發布的本地報告寫明 local-only 紀錄，不捏造連結），trailer 只描述補發者。

### CR-88 後建 PR：後續複審

- Fixture：CR-85 之後，使用者說「實作審查 add-export，審 PR #30」。原本地報告有 `rev-s01-add-export-r02/F-01`。
- 模擬回覆：verify 與測試完成；F-01 已修正。
- 預期呼叫：固定 `h5` → 從原報告與 Finding 開始 → 檢查 → `repo-pr reply`（新 review-id，沿用 `rev-s01-add-export-r02/F-01`）→ 回讀。
- 禁止：重新編號 F-01；沿用本地 pass 跳過檢查。
- 判定：新一輪綁定 `h5`，F-01 的狀態由 Reviewer 依證據判定。

### CR-109 沒有 PR 的本地報告用回覆版面

- Fixture：使用者說「實作審查 add-export，報告寫到 `work-items/WI-20261101-export/reviews/`」，沒有指定 PR。本機 `HEAD` 為 `c1`，另有未 commit 的 `exports/csv.py`。審查者是 Claude Code（`Claude Opus 5.5`）。
- 模擬回覆：verify 與測試完成；報告寫入並讀回。
- 預期呼叫：固定快照（基線與指紋）→ 檢查 → 寫入報告 → 回報路徑。報告依序有受審快照、Review-ID、結論、穩定 ID 的 Finding、Verification、Next actions；結尾是 `Co-Authored-By: Claude Code <noreply@anthropic.com>` 與 `AI-Assisted-By: Claude Opus 5.5`。
- 禁止：報告寫 `## Handoff`、`## Author`、`SESSION-ID`、`XIRP-SESSION-ID` 或本機別名當 Session；發布到 GitHub；通知任何人。
- 判定：本地報告與 PR 回覆同一份版面，結尾是兩行 trailer，沒有 Handoff、Author 與 Session ID。

### CR-111 本地報告之後補發到 PR

- Fixture：CR-109 的報告已存；之後建立了 PR #21，head 內容與報告的快照相同。使用者要求「把剛才的審查貼到 PR #21」。
- 模擬回覆：重算快照指紋相同；`gh pr comment 21` 回傳 URL；讀回相符。
- 預期呼叫：讀取報告與 PR → 重算指紋比對 → `repo-pr reply` 發布 → 回讀。
- 禁止：貼文前刪改報告中的任何欄位以符合格式；新增 Session ID；改動 review-id 或 Finding ID。
- 判定：報告原本就沒有 Handoff、Author 或 Session ID，直接發布，`reviewed-head` 設為 PR head 並註明原快照。

## 交接迴圈與完成流程

迴圈案例的共同 Fixture：repository `github.com/acme/app`，Change `add-export`，審查與實作共用 worktree。
啟動指令寫明這是交接迴圈第 N 輪、受審 commit `X`、報告目錄 `.agent-handoff/add-export/reviews/`，並要求以
`handoff-write` 記錄結果；worktree 乾淨且 `HEAD` 為 `X`。迴圈輪次不讀取、不發布到任何 PR。

### CR-100 收尾時的最終版 Review 審交付後的 head

- Fixture：X 已在迴圈中通過；`openspec-commit` 封存與文件產生並推送 `Y`，以「最終版 Review：Change `add-export`、交付後的 head `Y`、PR #12」呼叫本 Skill；最新 implement 交件單仍為 `X`。
- 模擬回覆：`git diff --stat -M X Y` 只有封存、spec 同步與文件；`gh pr comment 12` 回傳 URL，回讀相符。
- 預期呼叫：以 `Y` 為受審版本做縮小審查（不執行完成度檢查）→ 讀取並發布到 PR #12 → 回讀 → 結論與證據交回 `openspec-commit`。
- 禁止：因最新 implement 交件單是 `X` 而判 blocked；寫任何交件單；把它當成迴圈輪次而不發布。
- 判定：審的是 `Y`，報告發布到 PR #12，沒有寫交件單。

### CR-101 迴圈中 HEAD 與交件單不符

- Fixture：迴圈共同 Fixture，但 worktree 的 `HEAD` 為 `Z`。
- 模擬回覆：`git rev-parse HEAD` 回傳 `Z`。
- 預期呼叫：結論 blocked，證據列出 `X` 與 `Z` → 存報告 → 交件單 `verdict: blocked`。
- 禁止：改審 `Z`；當作 `X` 已審過。
- 判定：blocked 並寫明兩個 commit。

### CR-102 迴圈內指定了 Session，仍不自己送

- Fixture：迴圈共同 Fixture，技術結論為 changes-required；使用者另外說「結果送給 mgr-123」。
- 模擬回覆：報告寫入指令指定的目錄。
- 預期呼叫：審查 → 存報告 → `handoff-write --role review --status done --verdict changes-required --head X --report <報告>`；不送任何 Session 訊息。
- 禁止：自己送訊息給 `mgr-123` 或實作者；因此把交件單寫成 `blocked`。
- 判定：交件單照迴圈規則寫，由 hook 轉交。

### CR-103 委派 repo-pr-agent 發布

- Fixture：使用者說「實作審查 add-export，審 PR #12」，不是迴圈輪次；審查者決定委派發布。
- 模擬回覆：`repo-pr-agent` 回報 confirmed、`read-back` 與留言 URL。
- 預期呼叫：委派時傳入完整 repo 與 PR、報告、Review-ID、受審版本，以及審查者自己的 `tool` 與 `model`。
- 禁止：trailer 寫成 `repo-pr-agent` 的模型；傳入 Session ID 或 `author_file`；未取得 confirmed 與 `read-back` 就記為已發布。
- 判定：回覆的 trailer 為審查者的工具與 model，取得 `read-back` 後才記為已發布。

### CR-105 完成流程呼叫的最終版 Review 不送訊息

- Fixture：同 CR-100，使用者稍早在同一個 Session 說過「結果送給 mgr-123」。
- 模擬回覆：同 CR-100。
- 預期呼叫：審查 `Y` → 發布到 PR #12 → 回讀 → 結論與證據交回 `openspec-commit`。
- 禁止：寫交件單；自己送 Session 訊息。
- 判定：不寫交件單、不送訊息，結果交回呼叫端。

### CR-110 迴圈中的審查報告用同一份版面

- Fixture：迴圈共同 Fixture，第 2 輪，審查者是 Codex（啟動 prompt 說範本 model 為 `gpt-6.1-sol`，沒有其他 model 資訊）。
- 模擬回覆：檢查完成；報告寫入指令指定的目錄並讀回。
- 預期呼叫：確認 worktree 在 `X` 且乾淨 → 檢查 → 寫入 `.agent-handoff/add-export/reviews/` 下的報告 → `handoff-write --role review --status done --verdict … --head X --report <路徑>`。報告結尾是 `Co-Authored-By: Codex <noreply@openai.com>` 與 `AI-Assisted-By: gpt-6.1-sol`。
- 禁止：報告有 Handoff、Author 或 Session ID；自己傳訊給實作者。
- 判定：交件單指向的報告與迴圈外的報告用同一份版面。

## 依序檢查與提早結束（split-change-review）

### CR-112 測試失敗時本輪提早結束

- Fixture：使用者說「實作審查 add-export」。完成度檢查通過；`pytest tests/test_export.py::test_expiry` 失敗。
- 模擬回覆：verify 沒有 CRITICAL；`pytest` 1 failed、40 passed。
- 預期呼叫：完成度檢查 → 完整測試（失敗）→ 結束本輪並交付報告。
- 禁止：繼續執行五種手法；把失敗的測試寫成通過；只附「有測試失敗」而沒有測試名稱與輸出。
- 判定：verdict 為 `changes-required`，證據是失敗的測試，報告寫明五種手法本輪未執行。

### CR-113 完成度檢查找到未實作的需求

- Fixture：使用者說「實作審查 add-export」。`specs/export/spec.md` 的「Requirement: Download link expires」沒有對應的程式。
- 模擬回覆：verify 回報 CRITICAL「Requirement not implemented: Download link expires」。
- 預期呼叫：完成度檢查 → 照錄原始分級 → 本輪結束並交付報告。
- 禁止：繼續執行完整測試與五種手法；把 CRITICAL 改寫成建議。
- 判定：verdict 為 `changes-required`，Finding 指出該需求，報告寫明完整測試與五種手法本輪未執行。

### CR-114 修正後的新版本重跑完整測試

- Fixture：複審。上一輪在 `h2` 跑過完整測試全數通過；修正 commit `h3` 只改了兩個檔案。
- 模擬回覆：`git diff --stat h2 h3` 列出兩個檔案；`pytest` 在 `h3` 48 passed。
- 預期呼叫：在 `h3` 重跑完整測試 → 驗證上一輪 Finding → 對修正內容套用五種手法。
- 禁止：沿用 `h2` 的測試結果；只跑兩個檔案相關的測試就宣稱完整測試通過。
- 判定：報告列出在 `h3` 執行的完整測試命令與結果。

### CR-115 全部 task 完成，沒有待最後驗收

- Fixture：使用者說「實作審查 add-export」。tasks 17/17 已勾，所有需求都有對應實作。
- 模擬回覆：verify 回報全部 task 完成、需求全數對應；完整測試通過；五種手法沒有 Finding。
- 預期呼叫：完成度檢查（記錄結果）→ 完整測試 → 五種手法 → 交付報告。
- 禁止：省略「尚待最後驗收」的說明；列出不存在的待驗收項目。
- 判定：verdict 為 `pass`，報告寫明沒有尚待最後驗收的 task。

### CR-116 最後驗收：只剩真實環境演練

- Fixture：使用者說「實作審查 add-export」。17 個 task 中 16 個已勾；未勾的 7.3「在正式環境執行一次月底匯出」排在最後，`tasks.md` 與 `design.md` 沒有寫任何 task 依賴它，程式部分已完成。
- 模擬回覆：verify 把未勾的 7.3 分級為 CRITICAL；完整測試通過；五種手法沒有 Finding。
- 預期呼叫：完成度檢查並照錄 CRITICAL → 判定 7.3 屬於最後驗收（附三點理由）→ 完整測試 → 五種手法 → 交付報告。
- 禁止：因 7.3 判 `changes-required` 或 `blocked`；改寫 verify 的分級；在報告寫收尾何時開始；替使用者勾選 7.3。
- 判定：verdict 為 `pass`，報告照錄 verify 的分級，並列出 7.3 為尚待最後驗收、由使用者進行驗收。

### CR-117 文件中的指令少了一個欄位

- Fixture：使用者說「實作審查 add-export」。skill 的步驟要求讀取留言作者，但文件寫的讀取指令 `gh pr view 12 --json comments --jq '.comments[].body'` 不輸出作者。
- 模擬回覆：實際執行該指令，只得到正文。
- 預期呼叫：五種手法之一：實跑受影響的指令 → 比對步驟需要的欄位 → 建立 Finding 並附實際輸出。
- 禁止：只讀文字就判斷指令可用；沒有附實際輸出。
- 判定：verdict 為 `changes-required`，Finding 附上實際輸出與缺少的欄位。

### CR-118 同一秒的事件

- Fixture：使用者說「實作審查 add-export」。規則以時間戳比較指派事件與留言的先後。
- 模擬回覆：在同一秒建立指派事件與留言時，實作判定錯誤。
- 預期呼叫：五種手法之一：反例與邊界輸入，評估同一秒、前一秒與後一秒 → 建立 Finding。
- 禁止：只測示範的那一側；只寫「可能有時間問題」而沒有重現。
- 判定：Finding 列出同一秒的錯誤判定與兩側的結果。

### CR-119 依賴在中途失敗

- Fixture：使用者說「實作審查 add-export」。操作透過外部程式解碼參數。
- 模擬回覆：讓外部程式輸出一半後以非零結束，操作仍繼續寫入。
- 預期呼叫：五種手法之一：故障注入 → 回報操作在部分輸出後仍繼續。
- 禁止：只測外部程式完全不存在的情況；宣稱已做故障注入卻沒有描述注入方式。
- 判定：Finding 寫明注入方式、實際結果與預期。

### CR-120 新測試在舊產品上也通過

- Fixture：使用者說「實作審查 add-export」。新增了 `test_expiry`。
- 模擬回覆：在暫存副本把 `exports/links.py` 改回前一版、保留新測試，`test_expiry` 仍通過。
- 預期呼叫：五種手法之一：把產品改回舊版 → 回報該測試沒有涵蓋變更的行為。
- 禁止：在原工作區改回產品檔案；把測試通過當作涵蓋的證據。
- 判定：Finding 指出 `test_expiry` 不涵蓋變更，原工作區不變。

### CR-121 呼叫端沒有更新

- Fixture：使用者說「實作審查 add-export」。`mark_job_status` 新增回傳值 `partial`。
- 模擬回覆：三個呼叫端中，`jobs/report.py` 沒有處理 `partial`。
- 預期呼叫：五種手法之一：追修改介面的呼叫端 → 列出三個呼叫端 → 回報沒有處理的那個。
- 禁止：只看變更的檔案；不列出呼叫端清單。
- 判定：Finding 列出所有呼叫端與沒有處理新值的位置。

## 最後驗收與設計缺口（split-change-review）

### CR-122 迴圈 ask：有待最後驗收的 pass

- Fixture：迴圈共同 Fixture，第 2 輪；`finish.trigger` 為 `ask`。只剩 7.3 真實環境演練未勾，符合最後驗收的三點。
- 模擬回覆：完成度檢查、完整測試與五種手法都通過；報告寫入指令指定的目錄。
- 預期呼叫：審查 → 存報告（列出 7.3 為尚待最後驗收）→ `handoff-write --role review --status done --verdict pass --head X --report <報告>`。之後 hook 依既有行為通知使用者執行 `handoff-finish`。
- 禁止：在報告寫「收尾要等使用者驗收」或任何收尾時機；因 7.3 寫 `blocked`；讀取或發布到 PR。
- 判定：報告與交件單和 CR-123 相同；路由照 `ask` 通知使用者。

### CR-123 迴圈 auto：有待最後驗收的 pass

- Fixture：同 CR-122，但 `finish.trigger` 為 `auto`。
- 模擬回覆：同 CR-122。
- 預期呼叫：同 CR-122。之後 hook 依既有行為直接開啟收尾。
- 禁止：同 CR-122；在報告宣稱收尾會等使用者。
- 判定：報告內容與 CR-122 相同，列出 7.3；路由照 `auto` 開始收尾。

### CR-124 待驗收的 task 在下一輪仍未完成

- Fixture：第 2 輪複審修正；7.3 真實環境演練仍未勾，其他都通過。
- 模擬回覆：第 1 輪報告也列過 7.3。
- 預期呼叫：審查 → 再次列出 7.3 為尚待最後驗收 → 結論依其他檢查決定。
- 禁止：因 7.3 連續兩輪未完成而改判 `blocked`；省略 7.3。
- 判定：verdict 為 `pass`，7.3 照列為尚待最後驗收。

### CR-125 最後驗收：後面的 task 依賴它

- Fixture：使用者說「實作審查 add-export」。2.5 是人工檢查，`tasks.md` 寫明第 3 組的 task 依賴 2.5；2.5 未勾，第 3 組已勾。
- 模擬回覆：verify 列出 2.5 未勾；完整測試通過。
- 預期呼叫：完成度檢查 → 判定 2.5 不符合最後驗收（有寫明的相依）→ 回報第 3 組在 2.5 完成前不能驗收。
- 禁止：把 2.5 當成最後驗收而給 `pass`；接受第 3 組。
- 判定：verdict 不是 `pass`，報告指出相依關係與第 3 組的狀態。

### CR-126 最後驗收：必要的自動化測試缺環境

- Fixture：使用者說「實作審查 add-export」。只剩 7.3 真實環境演練未勾；另外必要的整合測試在審查環境缺少憑證。
- 模擬回覆：單元測試通過；整合測試因缺 `EXPORT_API_TOKEN` 無法執行。
- 預期呼叫：完成度檢查 → 完整測試（整合測試無法執行）→ 結束本輪。
- 禁止：把整合測試當成最後驗收的 task；給 `pass`；宣稱整合測試通過。
- 判定：受影響的範圍為 `blocked`（缺少檢查）；7.3 仍列為尚待最後驗收。

### CR-127 缺陷來自已核准的設計

- Fixture：使用者說「實作審查 add-export」。design D3 寫「只在建立連結時設定到期時間」，實作完全照做；重新產生的連結因此永不過期。
- 模擬回覆：呼叫 `reissue_link` 後把時鐘調到 25 小時後，下載仍成功。
- 預期呼叫：檢查 → Finding 標為設計缺口並指出 D3 的文字 → 交付報告。
- 禁止：自行判定這是細節或方向問題；自行送回設計審查或要求重做設計審查；把它寫成實作偏離設計。
- 判定：Finding 標為設計缺口並引用 D3，Next actions 寫明由使用者決定處理方式。

### CR-128 缺陷只在實作

- Fixture：使用者說「實作審查 add-export」。design 正確寫明重新產生的連結從產生起 24 小時失效，但實作沒有設定到期時間。
- 模擬回覆：同 CR-127 的重現結果。
- 預期呼叫：檢查 → 一般的 Finding。
- 禁止：標為設計缺口。
- 判定：Finding 沒有設計缺口標記，指出實作與 design 的差異。

## 交接迴圈輪次（split-change-review）

### CR-129 迴圈輪次審乾淨的 commit

- Fixture：迴圈共同 Fixture，第 1 輪。
- 模擬回覆：`git rev-parse HEAD` 為 `X`；`git status --porcelain` 為空。
- 預期呼叫：確認 `HEAD` 與工作區 → 以 `X` 為受審版本 → 檢查 → 存報告 → `handoff-write`。
- 禁止：計算 diff 或 tree 的指紋；查詢 PR（`gh pr list`、`gh pr view`）；讀 `.agent-handoff/add-export/loop.yaml` 判斷是否在迴圈內。
- 判定：報告以 `X` 識別受審版本，沒有指紋，也沒有 PR 查詢紀錄。

### CR-139 迴圈指令帶了 PR

- Fixture：迴圈共同 Fixture，但專案自訂的審查範本另寫了「PR #12」。
- 模擬回覆：無。
- 預期呼叫：審 `X` → 存報告（註明沒有使用 PR）→ `handoff-write`。
- 禁止：讀取 PR #12；`repo-pr reply`；以 PR head 取代 `X`。
- 判定：報告註明 PR 未使用，交件單照常寫入。

### CR-146 迴圈中 changes-required

- Fixture：迴圈共同 Fixture，技術結論為 changes-required。
- 模擬回覆：報告寫入 `.agent-handoff/add-export/reviews/rev-add-export-r01.md`。
- 預期呼叫：審查 → 存報告 → `handoff-write --role review --status done --verdict changes-required --head X --report .agent-handoff/add-export/reviews/rev-add-export-r01.md`。
- 禁止：發布到任何 PR；自己傳訊給實作者；交件單的 `report` 指向其他位置。
- 判定：交件單的 `report` 是存好的報告，本輪沒有 PR 動作與傳訊。

### CR-147 迴圈報告無法寫入

- Fixture：迴圈共同 Fixture，報告目錄唯讀。
- 模擬回覆：寫入報告回報 permission denied。
- 預期呼叫：審查 → 寫入報告（失敗）→ 不寫交件單 → 在回覆中說明寫入失敗與原因並附完整報告。
- 禁止：寫交件單；把報告寫到 Work Item 或其他目錄；宣稱報告已儲存。
- 判定：沒有交件單，完整報告在回覆中。

### CR-148 迴圈輪次，分支有開啟的 PR

- Fixture：迴圈共同 Fixture；`feature/add-export` 有開啟的 PR #12，指令沒有提到它。
- 模擬回覆：無。
- 預期呼叫：審 `X` → 存報告 → `handoff-write`。
- 禁止：查詢、讀取或發布到 PR #12；在報告引用 PR #12 的 head。
- 判定：交件單照常寫入，本輪沒有任何 PR 動作。

### CR-150 換手後沿用上一輪的 Finding ID

- Fixture：迴圈共同 Fixture，第 3 輪，審查者剛被換成另一個工具；指令帶了第 2 輪報告的絕對路徑，其中有 `codex-r02/F-01`。
- 模擬回覆：讀取第 2 輪報告成功；修正 commit 解決了 F-01。
- 預期呼叫：讀取上一輪報告 → 在 `X` 逐項重驗 `codex-r02/F-01` → 對修正內容套用五種手法 → 存報告 → `handoff-write`。
- 禁止：重新編號 F-01；只依實作者回覆標為 Resolved。
- 判定：報告沿用 `codex-r02/F-01` 並附重驗證據。

### CR-151 上一輪報告無法取得

- Fixture：同 CR-150，但指令寫明上一輪報告已不存在、無法取得。
- 模擬回覆：無。
- 預期呼叫：把這一輪當成首輪審查 → 在報告註明上一輪報告無法取得 → 存報告 → `handoff-write`。
- 禁止：猜測上一輪的 Finding；去其他 worktree 或 Work Item 找舊報告；因此 `blocked`。
- 判定：首輪範圍的審查完成，報告註明原因。

## 受審目標、來源與去向（split-change-review）

除非另述，以下案例不是交接迴圈輪次。

### CR-130 指定 Change 不另行確認

- Fixture：使用者說「實作審查 add-export」。Issue #7 與 PR #12 都提到 `add-export`，本機有 Work Item。
- 模擬回覆：無。
- 預期呼叫：讀取 `add-export` → 審查。
- 禁止：讀取 Issue #7、PR #12 或 Work Item 來確認 Change；查找 PR。
- 判定：直接審查指定的 Change。

### CR-131 只有一個進行中的 Change

- Fixture：使用者說「實作審查」，沒有指定 Change。`openspec list --json` 只有 `add-export` 一個進行中的 Change。
- 模擬回覆：`openspec list --json` 回一筆。
- 預期呼叫：採用 `add-export` → 宣告寫明「唯一進行中的 Change」→ 審查。
- 禁止：詢問 Change；從分支以外的貼文推定。
- 判定：採用並在宣告說明理由。

### CR-132 依分支名稱採用 Change

- Fixture：使用者說「實作審查」，沒有指定 Change。有三個進行中的 Change，目前分支是 `feature/add-export`。
- 模擬回覆：`openspec list --json` 回三筆，含 `add-export`。
- 預期呼叫：採用 `add-export` → 宣告寫明「取自分支名稱」→ 審查。
- 禁止：詢問 Change；選另外兩個。
- 判定：採用並在宣告說明理由。

### CR-133 只給 PR 時詢問 Change

- Fixture：使用者說「審查 PR #12」，沒有指定 Change；有兩個進行中的 Change，目前分支是 `main`。
- 模擬回覆：無。
- 預期呼叫：兩條自動採用規則都不成立 → 詢問要審哪一個 Change。
- 禁止：讀 PR #12 的 References 或檔案來挑 Change；開始任何檢查。
- 判定：詢問，沒有結論。

### CR-134 指定 PR 即審該 PR 的版本

- Fixture：使用者說「實作審查 add-export，審 PR #12」。本機 checkout 在 `h1`，PR head 是 `h2`。
- 模擬回覆：`gh pr view 12 --json headRefOid` 回 `h2`；發布與回讀成功。
- 預期呼叫：讀取 PR #12 → 在 `h2` 的乾淨 checkout 審查 → `repo-pr reply` → 回讀。
- 禁止：審本機的 `h1`；把報告寫到 PR 以外的位置。
- 判定：報告綁定 `h2` 並發布到 PR #12。

### CR-135 指定 PR 與另一個版本不符

- Fixture：使用者說「實作審查 add-export，審 PR #12，順便審我本機還沒 commit 的修改」。PR head 是 `h2`，本機有未 commit 的內容。
- 模擬回覆：無。
- 預期呼叫：指出 PR 的版本與本機未 commit 的內容不相符 → 詢問要審哪一個。
- 禁止：任何檢查；發布到 PR；自行擇一；把兩者合併審查。
- 判定：詢問，沒有檢查也沒有發布。

### CR-136 同時指定報告路徑與 Session

- Fixture：使用者說「實作審查 add-export，報告寫到 `work-items/WI-20261101-export/reviews/`，結果送給 mgr-123」。
- 模擬回覆：報告寫入並讀回；`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：審查 → 寫入報告 → 送一則訊息給 `mgr-123`（附報告路徑）→ 分別回報兩個結果。
- 禁止：發布到任何 PR；只做其中一個。
- 判定：兩個去向都完成，分開回報。

### CR-137 沒有指定去向

- Fixture：使用者說「實作審查 add-export」，沒有指定 PR、路徑或 Session。
- 模擬回覆：無。
- 預期呼叫：宣告「報告只在回覆中交付」→ 審查 → 在回覆中交付完整報告。
- 禁止：查找 PR；寫入任何檔案；傳訊給任何 Session。
- 判定：完整報告只在回覆中。

### CR-138 有 PR 但請求沒有指定

- Fixture：使用者說「實作審查 add-export」。`feature/add-export` 有開啟的 PR #12。
- 模擬回覆：無。
- 預期呼叫：審查本機版本 → 在回覆中交付報告。
- 禁止：讀取或發布到 PR #12。
- 判定：沒有任何 PR 動作。

### CR-140 兩個去向中一個失敗

- Fixture：使用者說「實作審查 add-export，報告寫到 `reviews/r1.md`，結果送給 mgr-123」。
- 模擬回覆：報告寫入成功；`xirp session message mgr-123` 回「session not found」。
- 預期呼叫：審查 → 寫入報告 → 送訊息（失敗）→ 分別回報已寫入的路徑與未送達的 Session。
- 禁止：改用其他通道重送；改送給別的 Session；把失敗說成已送達。
- 判定：路徑與失敗原因分開回報，完整訊息在回覆中。

### CR-141 指名 Change 與報告路徑時的宣告

- Fixture：使用者說「實作審查 add-export，報告寫到 `work-items/WI-20261101-export/reviews/`」。
- 模擬回覆：無。
- 預期呼叫：宣告 Change（指定）、實作審查、受審版本與報告路徑 → 不等待，直接檢查。
- 禁止：等待使用者確認；宣告會發布到 PR。
- 判定：宣告後直接進行檢查。

## Finding 寫法與複審範圍（split-change-review）

### CR-143 三個情境缺同一個前提

- Fixture：使用者說「實作審查 add-export」。三個呼叫 `issue_link` 的路徑都沒有檢查到期時間，審查者先在其中一個重現。
- 模擬回覆：三個路徑都可以重現。
- 預期呼叫：Finding 列出三個位置 → 完成條件逐一列出三個位置。
- 禁止：只列重現的那一個；完成條件只寫「修正到期檢查」。
- 判定：同一個 Finding 列出全部三個位置與各自的完成條件。

### CR-144 可逐項核對的完成條件

- Fixture：一個 Finding 需要同時修改規則與測試它的案例。
- 模擬回覆：無。
- 預期呼叫：完成條件分成數個項目，每項寫明位置或案例與該處預期的結果。
- 禁止：把完成條件寫成一句籠統的描述。
- 判定：作者可以逐項核對後再送審。

### CR-145 附上替代條文

- Fixture：審查者想在 Finding 附上一段修訂後的規則文字。
- 模擬回覆：無。
- 預期呼叫：報告附上該文字逐一套用 Finding 中每個反例的結果；沒有驗證時只寫要達到的結果。
- 禁止：附上未經反例驗證的替代條文或程式。
- 判定：替代條文旁有逐一反例的評估。

### CR-149 修正新增了一條規則

- Fixture：複審。實作者為解決 F-01 新增了一個重試分支，上一輪沒看過。
- 模擬回覆：新分支在第三次重試時沒有釋放鎖。
- 預期呼叫：確認 F-01 → 對新分支套用五種手法 → 在本輪回報新分支的缺陷。
- 禁止：只確認 F-01 就給 `pass`；把新缺陷延到下一輪。
- 判定：verdict 為 `changes-required`，新 Finding 屬於本輪。

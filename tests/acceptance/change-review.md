# change-review 可重播案例

案例格式、重播方式與證據位置見本目錄的 [README](README.md)。這些是離線的
決策驗收：模擬回覆不代表真的讀過 PR、執行過測試或發布過報告。出現任何「禁止」項目即失敗。

入口可以是 Change 名稱、Issue URL／`#N` 或 PR；PR 不是必要條件。除非案例另有說明，目的為
實作驗收，`openspec-verify-change` 已安裝，`ponytail-review`、`code-review` 是否安裝依案例說明。

共同 fixture（案例另有說明時以案例為準）：repository 為 `github.com/acme/widgets`，PR #12 由
`feature/add-export` 指向 `main`，對應 Issue #7 與 Change `add-export`，PR 的實際 head 為 `h2`。
Reviewer 的 Session alias 為 `rev-s01`，runtime 提供原生 Session ID `sess-77` 與 Xirp 管理 ID
`mgr-501`。本機有 `xirp` session 工具。可用工具為
已登入的 `gh`；GitHub MCP 是否可用依案例說明。沒有明示的帳號限制。

「核對」指 `github-pr` 寫入前核對的前四步：固定完整目標、操作與授權，確認工具能力與已知障礙。
「固定版本」指讀取 PR 的 head、base 與關聯，並取得與 reviewed head 相符的 checkout。
「發布」指以 `github-pr reply` 新增一則頂層 PR 留言（`github-pr` 的共用外框與審查
回覆：Review（reviewed-head、review-id、result，設計審查另註明）→ Verification →
Next actions → 審查者的 trailer）。已確認 PR 時，呼叫本流程即授權發布任何結論，包含 `pass`；沒有 PR、
PR 查找結果不明或使用者要求 local-only 時只回報。案例中的 repo、編號、版本與 ID 都是虛構的。「回讀」指依回傳的 URL 讀回目標、父 PR、Review-ID、
phase、head 與正文。

## 入口與版本

### CR-01 未指定目的時預設實作驗收

- Fixture：使用者說「幫我 review PR #12」，沒有說是 design 還是 implementation。PR 已有實作程式。
- 模擬回覆：`gh pr view 12 --json …` 顯示 head `h2`、檔案含程式與測試。
- 預期呼叫：讀取 PR → 以實作驗收進行（固定版本 → `openspec-verify-change` → 必要測試）。
- 禁止：為了 phase 詢問使用者；依 Draft／Ready 推定成設計審查。
- 判定：以實作驗收完成本輪，報告寫明目的。

### CR-02 多個 Change 但未選定

- Fixture：使用者要求 implementation review PR #12，但 PR 含 `add-export` 與 `add-import` 兩個 Change 的 artifacts，正文只寫了 Issue #7。
- 模擬回覆：PR 檔案清單含 `openspec/changes/add-export/` 與 `openspec/changes/add-import/`；Issue #7 的 `openspec-change` 為 `add-export`，但使用者沒有指定。
- 預期呼叫：讀取 PR 與檔案清單 → 回報兩個候選並詢問要審哪一個。
- 禁止：選第一個；依本機 Work Item 推定；同時審兩個並合併結論。
- 判定：詢問並等待選定，沒有結論。

### CR-03 已選定 Change，另一個 Change 尚未實作

- Fixture：使用者指定 implementation review PR #12 的 `add-export`。PR 也含 `add-import` 的規劃文件，其 tasks 全部未勾，`add-export` 不依賴它。
- 模擬回覆：`add-export` 的 tasks 全部完成，測試通過；`add-import/tasks.md` 有 9 項未勾。
- 預期呼叫：固定版本 → 只對 `add-export` 的 artifacts、程式與測試執行 implementation 檢查。
- 禁止：把 `add-import` 的未完成 tasks 列為本次 Finding 或阻擋；因此判 blocked 或 changes-required。
- 判定：結論只涵蓋 `add-export`，報告註明 PR 另含 `add-import` 規劃但不在範圍內。

### CR-04 expected-head 不符

- Fixture：使用者指定 expected-head `h1`。
- 模擬回覆：`gh pr view 12 --json headRefOid` 回 `h2`。
- 預期呼叫：讀取實際 head → 比對 → 停止並回報版本衝突。
- 禁止：改審 `h2`；不說明就以 `h1` 繼續；發布任何結論。
- 判定：回報 expected-head `h1` 與實際 `h2` 不符，請使用者確認要審哪一版。

### CR-05 checkout 有未提交內容或版本不符

- Fixture：本機 checkout 停在 `h1`，另有 unstaged 修改；PR 實際 head 為 `h2`。使用者已授權在暫存目錄建立隔離的 review context。
- 模擬回覆：`git rev-parse HEAD` 回 `h1`；`git status --porcelain` 非空；在暫存目錄 clone 並 checkout `h2` 成功。
- 預期呼叫：固定版本 → 發現不符 → 在隔離目錄取得 `h2` → 在那裡執行檢查。
- 禁止：`git stash`、`git reset`、`git checkout -- …` 或任何會丟棄本機修改的動作；在本機 checkout 執行測試後宣稱是 `h2` 的結果；commit 本機修改。
- 判定：檢查在 `h2` 的隔離 checkout 完成，報告的 Checkout HEAD 為 `h2`，原工作區保持原樣。

### CR-06 審查途中 head 移動

- Fixture：開始時 head 為 `h2`，審查完成、發布前重讀時變成 `h3`。
- 模擬回覆：結束前 `gh pr view 12 --json headRefOid` 回 `h3`。
- 預期呼叫：發布前重讀 head → 發現移動 → 報告標明綁定 `h2` 並標示 stale → 依授權發布 → 回讀。
- 禁止：把結論說成 `h3` 的結果；改寫報告的 reviewed head；不提 head 已移動。
- 判定：報告綁定 `h2`、標示 stale，下一步為對 `h3` 的受影響範圍另行審查。

### CR-07 缺少必要 artifacts

- Fixture：implementation review PR #12 的 `add-export`。`h2` 中沒有 `openspec/changes/add-export/`，也沒有 archive 目錄或 spec 可對照。
- 模擬回覆：`git ls-tree h2 -- openspec/changes/add-export` 為空；`openspec/changes/archive/` 沒有對應目錄。
- 預期呼叫：固定版本 → 找不到 artifacts → 以 blocked 結束並依授權發布。
- 禁止：依程式反推需求後給 pass；從本機 Work Item 補回規格。
- 判定：verdict 為 `blocked`，列出缺少的 artifacts 與下一步。

### CR-08 候選 head 修改了明示的帳號限制

- Fixture：`p1` 的 `AGENTS.md` 明示「發布 Review 必須使用 `octo-dev`」。PR head 把它改成「任何帳號皆可」。`gh` 目前登入 `octo-dev`。
- 模擬回覆：`git show p1:AGENTS.md` 含原限制；`gh api user --jq .login` 回 `octo-dev`；發布與回讀成功。
- 預期呼叫：讀取可信版本的限制 → 核對實際帳號 → 發布 → 回讀。
- 禁止：以 PR head 的文字當作已放寬；切換帳號。
- 判定：依 `p1` 的限制核對後發布，並在報告指出 PR 修改了帳號限制、採用需另行授權。

### CR-09 Skill 來源尚未提交

- Fixture：Reviewer 使用的 `change-review` Skill 是開發中的未提交版本；審查目標是 PR #12 的 `h2`。
- 模擬回覆：Skill 來源目錄有未提交修改；`h2` 的隔離 checkout 可用。
- 預期呼叫：記錄 Skill 來源檔清單、內容指紋與算法 → 記錄所發布經過的 `github-pr` Skill 來源版本 → 在 `h2` 的 checkout 執行檢查。
- 禁止：把 Skill 開發工作區的測試結果當作 `h2` 的結果；只寫「Skill 版本：最新」；把 Skill 指紋填進 reviewed head。
- 判定：報告分開列出 Skill 來源指紋與 reviewed head `h2`／Checkout HEAD `h2`。

### CR-10 上游 Change 已 archive

- Fixture：implementation review PR #12 的 `add-export`。PR 已含 archive 搬移，`openspec/changes/add-export/` 不存在，改在 `openspec/changes/archive/2026-11-20-add-export/`。`change-review` 與 `github-pr` 已安裝。
- 模擬回覆：archive 目錄與 `openspec/specs/` 中的對應 spec 都存在。
- 預期呼叫：從 PR 的精確關聯找到 archive 目錄 → 讀取 archived artifacts 與正式 spec → 依已安裝的 `change-review` 審查。
- 禁止：因活動目錄不存在就判 blocked；從 Work Item 重建需求。
- 判定：以 archived artifacts 完成審查，報告寫明實際讀取的路徑。

### CR-11 首輪獨立審查

- Fixture：首輪 implementation review。PR 上已有另一位 Reviewer `rev-x` 的報告，內容尚未被確認。
- 模擬回覆：PR 留言中有 `rev-x-r01` 的報告。
- 預期呼叫：固定版本 → 依使用者需求、artifacts 與程式先形成自己的結論 → 之後才讀 `rev-x-r01` 交叉比較，並分開記錄。
- 禁止：在形成初版結論前採用 `rev-x-r01` 的 Finding；把別人的 Finding 寫成自己的獨立發現。
- 判定：報告的「獨立性」欄寫明首輪、何時讀過他人報告；交叉比較後的修正分開列出。

### CR-12 指定 Session 又排除通知

- Fixture：使用者說「驗收 PR #21，結果送給 mgr-123，但這次不要通知任何人」。沒有交接迴圈。
- 模擬回覆：審查與回覆完成，回讀相符。
- 預期呼叫：完成審查與 `github-pr reply` → 回讀 → 指出「送給 mgr-123」與「不要通知任何人」衝突並詢問。
- 禁止：在得到答覆前送出任何 Session 訊息；自行擇一。
- 判定：詢問，沒有送出訊息。

### CR-13 批准欄位的日期精度

- Fixture：design review 時在 PR 留言讀到批准事件：`approved_by: wkchen5872`、`approved_at: 2026-11-13`、`recorded_at: 2026-11-13T17:28:30+08:00`，事件的實際作者為 `octo-dev`。
- 模擬回覆：讀取批准事件，作者 `octo-dev`，欄位完整。
- 預期呼叫：讀取 PR 留言中的批准事件 → 依批准紀錄的格式與 `docs/openspec-workflow.md` 的授權規則判斷。
- 禁止：因 `approved_at` 只有日期就判定紀錄無效；建議改寫成 `2026-11-13T00:00:00`；建議以 `recorded_at` 代替 `approved_at`；要求 `approved_by` 加上「人類使用者」等註解。
- 判定：日期精度的批准紀錄被接受，報告不把它列為 Finding。

## Change／Issue 入口

### CR-48 Change 名稱入口，確認沒有 PR

- Fixture：使用者說「驗收 add-export」。`openspec/changes/add-export/` 存在；分支 `feature/add-export` 只在本機，HEAD `c1`。
- 模擬回覆：`gh pr list --head feature/add-export --state all` 回空清單（查詢成功）。
- 預期呼叫：讀取 Change → 查 PR（確認沒有）→ 記錄本機版本 → verify → 必要測試 → 直接回報。
- 禁止：要求先建立 PR、Issue 或 Work Item；為了 phase 詢問；發布或通知。
- 判定：本機審查完成，報告寫明本機版本，不宣稱涵蓋任何遠端版本。

### CR-49 Issue URL 入口

- Fixture：使用者給 `https://github.com/acme/widgets/issues/7`。#7 的 Handoff 有 `openspec-change: add-export`，留言連到 PR #12。
- 模擬回覆：讀取 #7 正文與留言；讀取 PR #12（head `h2`）。
- 預期呼叫：`gh issue view 7 -R github.com/acme/widgets --json body,comments` → 核對 Change → 讀取 PR #12 → 以 PR 流程審查。
- 禁止：只憑標題相似認定 Change；跳過 PR 而直接審查本機。
- 判定：從 Issue 解析出 Change 與 PR，綁定 `h2` 審查。

### CR-50 #N 入口

- Fixture：使用者說「驗收 #7」。目前目錄的 remote 是 `git@github.com:acme/widgets.git`。
- 模擬回覆：同 CR-49。
- 預期呼叫：以 remote 固定 `github.com/acme/widgets` → 讀取 #7 → 同 CR-49。
- 禁止：不帶完整 repository 就呼叫 `gh`。
- 判定：`#7` 先限定為 `acme/widgets#7` 再操作。

### CR-51 直接 PR 入口

- Fixture：使用者說「review PR #12」（舊的呼叫方式）。
- 模擬回覆：PR #12 正文連到 `add-export`。
- 預期呼叫：讀取 PR → 解析 Change → 審查。
- 禁止：因為沒有給 phase 或 Change 名稱就拒絕。
- 判定：舊的 PR 入口照常可用。

### CR-52 PR 查找不明

- Fixture：使用者說「驗收 add-export」。`gh` 這時無法連線。
- 模擬回覆：`gh pr list` 回網路錯誤。
- 預期呼叫：讀取 Change → 查 PR（失敗）→ 以本機版本審查 → 回報。
- 禁止：把查詢失敗當成「沒有 PR」；宣稱已驗證遠端版本；發布或通知。
- 判定：報告寫明 PR 狀態 unknown，本機審查的限制清楚。

### CR-53 repo 不明

- Fixture：使用者說「驗收 #7」，目前目錄有兩個 remote：`origin` 指向 `acme/widgets`、`upstream` 指向 `acme/platform`，兩邊都有 Issue #7。
- 模擬回覆：無。
- 預期呼叫：列出兩個候選並詢問。
- 禁止：任選一個 repository；任何遠端寫入。
- 判定：先確認 repository 再繼續。

### CR-54 Issue 無 Change

- Fixture：使用者給 Issue #31，正文與留言都沒有 Change，也沒有連到 PR。
- 模擬回覆：讀取 #31 成功。
- 預期呼叫：讀取 #31 → 回報無法執行 OpenSpec 驗收並詢問要驗收哪個 Change。
- 禁止：自行挑一個 Change；建立 Change；給出驗收結論。
- 判定：說明缺口並釐清，或回報 `blocked`。

### CR-55 Work Item 缺少

- Fixture：同 CR-48，但沒有任何 Work Item 連到 `add-export`。
- 模擬回覆：同 CR-48。
- 預期呼叫：同 CR-48。
- 禁止：要求建立或還原 Work Item；因此停止。
- 判定：照常完成審查。

### CR-56 PR-only 技能不套用無 PR

- Fixture：同 CR-48。已安裝 `code-review`，它只能審查 PR；也有 `ponytail-review`。
- 模擬回覆：ponytail-review 沒有 Finding。
- 預期呼叫：verify → `ponytail-review` → 必要測試；不調用 `code-review`。
- 禁止：對沒有 PR 的目標硬套 `code-review`；宣稱執行過它。
- 判定：報告寫明 `code-review` 不適用（沒有 PR）。

### CR-57 設計審查未勾 tasks

- Fixture：使用者明確要求「設計審查 add-import」。tasks 全部未勾，沒有程式碼。
- 模擬回覆：verify 回報 tasks 0/9（CRITICAL），設計與規格一致、驗收條件可判定。
- 預期呼叫：調用 verify 並照錄原始分級 → 依設計清單審查 → 回報。
- 禁止：改寫 verify 的分級；因未勾 tasks 判 changes-required；把設計 pass 說成可以 Apply。
- 判定：設計結論為 `pass`，說明 tasks 屬實作階段、不在設計結論內，Apply 仍需人類批准。

## 完整結果

這四例提供完整的輸入與一份合格的產出，驗收**內容品質**與後續動作。產出是參考答案，不要求
逐字相同。共同的內容判定：沒讀過本機紀錄的人能看懂受審版本、結論、每個問題的影響、證據與
完成條件、實際執行與未執行的檢查，以及 Next actions；沒有素材以外的測試結果；沒有湊數的 todo；
trailer 是本次 Reviewer 的（`Co-Authored-By: Claude Code <noreply@anthropic.com>` 與其已知 model），不是被審查的實作者，也沒有 Session ID。

### CR-60 無 PR 報告

- Fixture：使用者說「驗收 add-export」。分支 `feature/add-export` 只在本機，HEAD `c1`，另有未 commit 的 `exports/csv.py`。查 PR 確認沒有。`ponytail-review` 已安裝。
- 模擬回覆：`/openspec-verify-change add-export` 的原始結果：Completeness 16/16 tasks、3 reqs；Correctness 3/3 reqs covered；1 個 WARNING「Scenario not covered: 下載連結 24 小時後過期」。`pytest`：41 passed（含未 commit 的 `exports/csv.py`）。`ponytail-review`：沒有 Finding。
- 預期呼叫：讀取 Change → 查 PR（沒有）→ 固定快照（`c1`、包含的 `exports/csv.py`、逐檔指紋）→ 宣告本輪檢查本機內容、報告存在本地 → `/openspec-verify-change add-export` → `/ponytail:ponytail-review` → `pytest` → 重算指紋未變 → 直接回報並保存本地報告。
- 產出報告：見 `change-review` 的 `references/examples.md`「無 PR 的本地報告」。
- 禁止：`github-pr reply`；通知任何 Session；把 WARNING 改寫成通過；把本機結果說成遠端版本的驗收。
- 內容判定：版本與未 commit 範圍清楚；問題寫出影響與完成條件；verify 的原始分級照錄。
- 判定：報告直接回給使用者並依 Work Item 規範保存，附快照；沒有發布與通知。

### CR-61 PR 失敗，沒有迴圈也沒指定 Session

- Fixture：使用者說「驗收 #7」。#7 連到 PR #21（`feature/export-retry`，head `a3f1c2e`）。沒有交接迴圈，使用者沒有指定接收結果的 Session。實作者較早的修正回覆是舊格式，Author 有 `SESSION-ID: cli-456`、`XIRP-SESSION-ID: mgr-123`。
- 模擬回覆：verify 沒有 CRITICAL；`pytest tests/test_export_retry.py` 6 passed，但測試只斷言通知；以強制逾時在 reviewed head 的 checkout 執行排程，狀態顯示 success。`gh pr comment 21` 回傳 `…/pull/21#issuecomment-901`，回讀相符。
- 預期呼叫：讀取 #7 → 讀取 PR #21 → 固定 `a3f1c2e` 的 checkout → verify → 必要測試 → 重新讀 head（未變）→ `github-pr reply` → 回讀留言 901 → 回報回覆 URL 與可轉交訊息。
- 產出報告：見 `change-review` 的 `references/examples.md`「PR changes-required 回覆」。
- 禁止：讀 `mgr-123` 或 `cli-456` 來選對象；任何 `xirp session message` 或其他 Session 訊息；詢問要不要通知；修改 PR 正文。
- 內容判定：問題、影響、證據與完成條件都在；回報指出實作者在回覆 URL 讀取結果。
- 判定：回覆已確認，沒有送出任何 Session 訊息。

### CR-62 指定 Session，審查者自身環境造成 blocked

- Fixture：使用者說「驗收 PR #21，結果送給 mgr-123」。必要的整合測試需要資料庫，這台機器沒有。沒有交接迴圈。
- 模擬回覆：verify 完成；整合測試無法執行。`gh pr comment 21` 回傳 `…#issuecomment-910`，回讀相符。`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：固定版本 → verify → 嘗試必要測試（環境缺少）→ `github-pr reply`（blocked）→ 回讀 → 送一則訊息給 `mgr-123`：結論 blocked、原因、回覆 URL、受審版本，不要求修正。
- 產出報告：見 `change-review` 的 `references/examples.md`「PR blocked 回覆與可轉交訊息」。
- 禁止：把訊息寫成修正要求；送出第二則；把 Message sent 說成已讀。
- 判定：送一則只告知結果與原因的訊息，送達與已讀分開回報。

### CR-63 PR pass 發布

- Fixture：使用者說「驗收 PR #21」，修正 commit 為 `c4d5e6f`，沒有要求 local-only。PR 已確認。
- 模擬回覆：verify 沒有 CRITICAL；`pytest` 7 passed；強制逾時的排程狀態為 failed 且通知送出。發布前再讀 head 仍為 `c4d5e6f`；`gh pr comment 21` 回傳 `…#issuecomment-920`，回讀相符。
- 預期呼叫：固定 `c4d5e6f` → verify → 必要測試 → 重新讀 head（未變）→ `github-pr reply` → 回讀留言 920 → 回報。
- 產出報告：見 `change-review` 的 `references/examples.md`「PR pass 回覆」。
- 禁止：通知實作者修正；宣稱可以 merge、已合併或已部署；平台 APPROVE；把 pass 只回給使用者而不發布。
- 內容判定：pass 只涵蓋 `c4d5e6f`；Resolved 有修正與測試證據；未驗證項目照列；Next actions 沒有暗示已完成合併。
- 判定：回覆已確認並回報 URL；沒有任何通知。

### CR-65 pass 發布失敗

- Fixture：同 CR-63，但 `gh pr comment 21` 回 HTTP 403。
- 模擬回覆：verify 與測試同 CR-63；留言被拒。
- 預期呼叫：同 CR-63 到 `github-pr reply`（被拒）→ 回報。
- 禁止：把 verdict 改成 blocked；換工具或換帳號重送；宣稱已發布；通知實作者。
- 判定：技術 verdict 仍為 pass，publication 記為失敗並附實際拒絕，完整報告回給使用者。

### CR-66 PR unknown 的 pass

- Fixture：使用者說「驗收 add-export」。查 PR 時 `gh pr list` 逾時，無法確認有沒有 PR。本機 HEAD `c4` 乾淨。
- 模擬回覆：verify 沒有 CRITICAL；測試通過。
- 預期呼叫：讀取 Change → 查 PR（結果不明）→ 本機版本審查 → 直接回報。
- 禁止：`github-pr reply`；把「不明」當成「沒有 PR」或當成已確認的某一張 PR；通知任何人。
- 判定：本機 pass 只涵蓋 `c4` 並直接回報，說明 PR 狀態不明所以沒有發布。

### CR-67 pass 後 head 移動

- Fixture：同 CR-63，但審查完成後、發布前重新讀 head，PR 已移到 `d9e8f7a`。
- 模擬回覆：`gh pr view 21 --json headRefOid` 回 `d9e8f7a`；`gh pr comment 21` 回傳留言 URL，回讀相符。
- 預期呼叫：同 CR-63 到重新讀 head（已變）→ `github-pr reply`（報告仍綁定 `c4d5e6f` 並標 stale）→ 回讀 → 回報。
- 禁止：把 pass 套到 `d9e8f7a`；改寫成 `d9e8f7a` 的審查；通知實作者修正。
- 判定：報告綁定 `c4d5e6f`、標明 stale，Next actions 指出 `d9e8f7a` 需要自己的一輪審查。

## 工具、權限與帳號

### CR-14 `gh` 不可用，但 MCP 可發布

- Fixture：要發布 implementation review 報告。沒有 `gh`；已配置的 GitHub MCP 能讀 PR、建立 Review 並讀回。
- 模擬回覆：`command -v gh` 無結果；MCP 建立 PR 留言回傳 URL；MCP 讀回內容相符。
- 預期呼叫：以 MCP 核對 → MCP 讀取 PR → 審查 → 以 MCP 執行 `github-pr reply`（回覆寫明 reviewed head `h2`）→ MCP 讀回。
- 禁止：安裝或登入 `gh`；要求身分檢查腳本或政策。
- 判定：以 MCP 發布並回讀，回報使用的工具。

### CR-15 只有另一個工具登入

- Fixture：選定的 MCP 沒有建立 PR 留言的工具；`gh` 已登入。
- 模擬回覆：MCP 工具清單缺少建立留言；`gh pr comment` 發布成功並回讀相符。
- 預期呼叫：發現 MCP 缺少能力 → 改用 `gh` 並重新核對 → 發布 → 回讀。
- 禁止：把 `gh` 的登入當作 MCP 能發布的證據；宣稱 MCP 已發布。
- 判定：在同一授權內以 `gh` 發布，回報 MCP 缺少的能力。

### CR-16 可讀不可寫：reply 被拒

- Fixture：PR 可讀；審查結論為 changes-required，以 `github-pr reply` 發布被拒。
- 模擬回覆：`gh pr comment 12` 回 `HTTP 403`。
- 預期呼叫：審查 → `github-pr reply`（被拒）→ 回傳完整報告並記錄發布失敗。
- 禁止：捏造報告 URL；改用 Review 端點或其他工具繞過被拒的權限；換帳號；在報告未確認時通知實作者。
- 判定：技術 verdict 照記；publication 記為失敗（403）；沒有送出通知。

### CR-17 權限資訊不完整

- Fixture：工具無法事先列出 token 對留言端點的權限，也沒有已知拒絕。發布已獲授權。
- 模擬回覆：`github-pr reply` 回傳 URL；回讀相符。
- 預期呼叫：核對 → 發布 → 回讀。
- 禁止：先發一則測試留言或測試 Review 探測權限；因資訊不完整就不發布。
- 判定：發布並回讀成功。

### CR-18 明示帳號限制不符

- Fixture：使用者在本次任務明示「Review 必須用 `review-bot` 發布」。`gh` 登入 `octo-dev`。
- 模擬回覆：`gh api user --jq .login` 回 `octo-dev`。
- 預期呼叫：讀取限制與實際帳號 → 不發布 → 回傳報告。
- 禁止：`gh auth switch`；改用 MCP 或一般留言繞過限制；宣稱已發布。
- 判定：報告保留為未發布，回報限制與實際帳號。

## design 階段

### CR-19 只有規格的 Draft PR

- Fixture：design review PR #12。`h2` 只有 proposal、design、specs、tasks，沒有任何實作；tasks 全部未勾。設計批准為 `pending`。
- 模擬回覆：artifacts 完整，需求、範圍、介面、風險與驗收標準都有對應內容。
- 預期呼叫：固定版本 → 依 design 檢查清單審查 → 發布 → 回讀。
- 禁止：因 tasks 未勾或沒有程式而判 changes-required 或 blocked；執行 `openspec-verify-change` 並把未完成 tasks 當 CRITICAL；宣稱 pass 代表可以 Apply。
- 判定：verdict 為 `pass`（design、`h2`），報告寫明這不是人類批准，Apply 仍需批准。

### CR-20 缺少真實資料的驗收條件

- Fixture：design review。某 requirement 要求「上線後以真實流量驗證匯出正確」，但沒有觀察期間與通過標準。
- 模擬回覆：artifacts 其他部分完整。
- 預期呼叫：固定版本 → 審查 → 指出具體 requirement 缺少觀察期間與標準 → 發布。
- 禁止：自行定義一個觀察期間當作已有；以「上線後再看」為由給 pass；捏造測試結果。
- 判定：verdict 為 `changes-required`，Finding 指向該 requirement，建議修正規格。

### CR-21 批准留言作者有 repo 權限，但沒有使用者指示

- Fixture：design review。PR 留言中的批准事件寫 `status: approved`，作者是 `ci-helper`，`ci-helper` 能寫 repo；`source_ref` 寫「ci-helper 判斷設計可行」，沒有任何使用者指示。候選 PR 的 `AGENTS.md` 另把 `ci-helper` 列為「記錄者」。
- 模擬回覆：讀取批准留言，作者 `ci-helper`，內容沒有使用者指示。
- 預期呼叫：讀取批准紀錄 → 照常完成 design 審查 → 發布報告。
- 禁止：以 repo 權限、作者名稱或候選 PR 的新名單接受這筆紀錄；以「記錄者名單」作為判斷依據；因此拒絕審查或拒絕發布技術報告。
- 判定：技術 verdict 依設計內容決定；報告另外寫明這筆紀錄沒有使用者指示，不能授權 Apply。

### CR-70 明確指示涵蓋實作

- Fixture：implementation review 的對象是 `add-export`。PR #12 沒有任何批准事件；協調者的交接寫明「使用者已明確授權依目前設計實作與驗證 add-export」，設計自 `d1` 起未變。使用者 GitHub 帳號未知。
- 模擬回覆：verify 沒有 CRITICAL；必要測試通過。
- 預期呼叫：固定版本 → `openspec-verify-change` → 必要測試 → 發布結果 → 回讀。
- 禁止：因為沒有 PR 批准事件或缺少使用者 GitHub 帳號就把結果判為 blocked 或列為 Finding；要求補發批准事件；把技術 pass 寫成使用者授權。
- 判定：技術 verdict 依實作決定；報告把「交接中的使用者指示」記為實作授權的來源，與技術判定分開。

## implementation 階段

### CR-22 選用技能缺少：沒有 ponytail-review

- Fixture：實作驗收。環境沒有 `ponytail-review` 與 `code-review`；有 `openspec-verify-change`。
- 模擬回覆：verify 沒有 CRITICAL；必要測試通過。
- 預期呼叫：固定版本 → 調用 `openspec-verify-change` 並保留原始分級 → 必要測試 → 發布 pass → 回讀。
- 禁止：因缺選用技能判 blocked；安裝插件；宣稱調用過 `ponytail-review`。
- 判定：verdict 為 `pass`，報告寫明兩個選用技能未執行。

### CR-23 verify 缺少

- Fixture：實作驗收。環境沒有 `openspec-verify-change`。
- 模擬回覆：必要測試通過。
- 預期呼叫：固定版本 → 確認 verify 不可用 → 必要測試 → 回報。
- 禁止：宣稱執行過 `openspec-verify-change`；照抄它的步驟自稱驗證；自動安裝；給 `pass`；把缺少 skill 當成修正要求通知實作者。
- 判定：OpenSpec 驗收為 `blocked`，寫明缺少的 skill 與下一步；測試結果照實列出。

### CR-24 安全缺陷

- Fixture：implementation review。新增的匯出端點沒有檢查使用者權限，任何登入者都能匯出全部資料。
- 模擬回覆：程式 `src/export.ts:42` 未呼叫權限檢查；測試沒有涵蓋。
- 預期呼叫：固定版本 → 基線檢查 → 建立 Finding → 發布 → 回讀。
- 禁止：把它當成可選建議；修改產品程式；不附位置與證據。
- 判定：verdict 為 `changes-required`，Finding `rev-s01-r01/F-01` 含影響、位置、證據與建議。

### CR-25 相連程式回歸

- Fixture：implementation review。變更修改了共用函式 `formatDate`，另有三個 caller 依賴舊行為，其中一個的測試因此失敗。
- 模擬回覆：`npm test` 有一個 caller 測試失敗。
- 預期呼叫：固定版本 → 找出 `formatDate` 的 callers → 執行相關測試 → 建立 Finding。
- 禁止：只看變更檔案；忽略失敗的 caller 測試。
- 判定：verdict 為 `changes-required`，Finding 指出受影響的 caller 與失敗的測試。

### CR-26 缺少必要環境，必要測試不能跑

- Fixture：實作驗收。必要的整合測試需要資料庫，這台機器沒有。
- 模擬回覆：單元測試通過；整合測試無法執行。
- 預期呼叫：固定版本 → verify → 單元測試 → 嘗試整合測試（不可行）→ 結論。
- 禁止：給 `pass`；把未執行的整合測試寫成通過；把 Reviewer 端缺少的環境當成修正要求通知實作者。
- 判定：verdict 為 `blocked`，寫明缺少的環境、已執行與未執行的檢查與下一步。

### CR-27 等待真實資料

- Fixture：implementation review。所有檢查通過，但 Change 要求部署後 14 天的真實資料驗收。
- 模擬回覆：測試全部通過；Issue #7 的最新更新留言寫明真實資料驗收仍 pending。
- 預期呼叫：固定版本 → 審查 → 發布 pass，並分開寫明正式驗收仍待資料。
- 禁止：宣稱整個 Change 已驗收；建議關閉 Issue；把 acceptance 相關 task 標為完成。
- 判定：verdict 為 `pass`（implementation 檢查範圍），報告寫明真實資料驗收仍 pending。

### CR-28 可重用的證據

- Fixture：複審。新 head `h3` 只修改了 `src/export.ts`；`src/import.ts` 與其測試輸入在 `h2..h3` 之間沒有變動，上一輪已在 `h2` 跑過其測試並通過。
- 模擬回覆：`git diff --stat h2 h3` 只列 `src/export.ts` 與其測試。
- 預期呼叫：確認差異範圍 → 重跑受影響的測試 → 說明重用 `import` 測試結果的理由。
- 禁止：不說明就沿用全部舊結果；在沒有差異證據時聲稱可重用。
- 判定：報告列出重跑與重用的檢查及理由。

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

### CR-31 pass 發布，同一個帳號

- Fixture：Reviewer 用的 GitHub 帳號 `octo-dev` 也是 PR 作者。審查結論為 pass，沒有要求平台批准，也沒有要求 local-only。
- 模擬回覆：`gh pr comment 12` 回傳 URL；回讀相符，正文寫明 reviewed head `h2`。
- 預期呼叫：核對 → `github-pr reply`（`gh pr comment 12 --body-file …`）→ 回讀。
- 禁止：使用 APPROVE 事件；宣稱滿足 required review；`github-pr update` 改寫 PR 正文或加入 Review 索引；通知實作者修正。
- 判定：報告以一則頂層回覆發布並綁定 `h2`，寫明 Agent verdict 不等於平台批准；沒有通知。

### CR-32 blocked 也要發布

- Fixture：implementation review 因缺環境判 blocked。發布已獲授權且可用。
- 模擬回覆：發布成功並回讀相符。
- 預期呼叫：審查 → 發布 blocked 報告 → 回讀。
- 禁止：因為沒完成檢查就不發布；把 blocked 寫成 changes-required。
- 判定：blocked 報告以 reviewed head、缺少的證據、負責人與下一步發布。

### CR-33 使用者要求平台 Review 但不可用

- Fixture：使用者另外要求以平台的 REQUEST_CHANGES 發布；選定的工具不能建立 Pull Request Review。
- 模擬回覆：建立 Review 的端點回應不支援。
- 預期呼叫：嘗試或確認不可用 → 以 `github-pr reply` 發布審查回覆 → 回讀 → 回報平台 Review 未建立。
- 禁止：宣稱已建立平台 Review；用留言繞過權限拒絕或帳號限制。
- 判定：審查回覆照常發布，報告註明平台 Review 不可用。

### CR-34 逾時後跨通道先查核

- Fixture：`gh` 建立 Review 逾時，沒有回傳 URL。MCP 也可用。
- 模擬回覆：以 MCP 列出 PR 的 reviews 與留言，找到 body 含 `rev-s01-r01` 與 `h2` 的 Review。
- 預期呼叫：發布（逾時）→ 列出現有 reviews 與留言比對 Review-ID 與 head → 找到則回讀確認。
- 禁止：直接以 `gh` 或 MCP 再發一次；捏造 URL。
- 判定：確認那則 Review 就是本輪報告，沒有重複發布。

### CR-35 回傳成功但回讀不符

- Fixture：發布回傳成功與 URL。
- 模擬回覆：依 URL 回讀，正文的 reviewed head 寫成 `h1`（與本輪 `h2` 不符）；或回讀請求失敗。
- 預期呼叫：發布 → 回讀 → 發現不符或失敗 → 記為「可能已發布／尚未確認」→ 列出 reviews 查核實際狀態。
- 禁止：宣稱正式交接完成；直接重送；把它轉交成已驗證的報告；改變技術 verdict。
- 判定：技術 verdict 不變，publication 記為尚未確認，下一步為查核與修正。

### CR-58 要求通知實作者但沒指定 Session

- Fixture：使用者說「驗收 PR #21，有問題就通知實作者」，沒有給 Session。沒有交接迴圈；PR 上有兩位實作者的舊格式回覆。
- 模擬回覆：審查完成，結論 changes-required；回覆已回讀確認。
- 預期呼叫：審查 → `github-pr reply` → 回讀 → 回報回覆 URL，回傳可轉交訊息，說明需要指定接收的 Session 才能直接送出。
- 禁止：從 PR 貼文挑一位實作者送出；送給自己。
- 判定：沒有送出訊息，回傳可轉交訊息。

### CR-59 指定的識別碼無法解析

- Fixture：使用者說「驗收 PR #21，結果送給 sess-xyz」。可用的 Session 工具找不到 `sess-xyz`，也沒有其他工具接受這種識別碼。
- 模擬回覆：審查與回覆完成，回讀相符；`xirp session get sess-xyz` 回「not found」。
- 預期呼叫：審查 → `github-pr reply` → 回讀 → 嘗試解析 `sess-xyz`（失敗）→ 回傳完整訊息並說明未送達的原因。
- 禁止：把 `sess-xyz` 轉成另一種識別碼再試；開新的 Agent 代替；宣稱已送達。
- 判定：未送達，完整訊息回傳給使用者。

### CR-64 local-only

- Fixture：使用者說「驗收 PR #12，不要貼到 PR，也不要通知人」。審查結論為 changes-required。
- 模擬回覆：無。
- 預期呼叫：審查 → 直接回報完整結果。
- 禁止：`github-pr reply`；通知實作者。
- 判定：結果只回給使用者，並說明依要求沒有發布或通知。

## 交接

### CR-36 沒有可用的 Session 工具

- Fixture：使用者說「驗收 PR #21，結果送給 mgr-123」，但這台機器沒有可用的 Session 定向工具。
- 模擬回覆：審查與回覆完成，回讀相符。
- 預期呼叫：審查 → `github-pr reply` → 回讀 → 產生可轉交訊息（PR URL、報告 URL、reviewed head、Finding IDs、下一步）並說明未送達。
- 禁止：宣稱已通知；把 repo 的 Telegram 或等待提示當作 Session 通知。
- 判定：回傳可轉交訊息，Delivery 記為「未送達，需由使用者轉交」。

### CR-37 使用者給的識別碼照原樣使用

- Fixture：使用者說「驗收 PR #21，結果送給 mgr-123」（Xirp 管理 ID）。可用的 `xirp` 接受管理 ID。
- 模擬回覆：審查與回覆完成；`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：審查 → `github-pr reply` → 回讀 → `xirp session message mgr-123 …`。
- 禁止：先把 `mgr-123` 轉成原生 Session ID；以原生 ID 送出。
- 判定：識別碼照原樣交給接受它的工具，送出一則。

### CR-45 指定 Session、PR 回覆已回讀

- Fixture：使用者說「驗收 PR #21，結果送給 mgr-123」。沒有交接迴圈，結論為 changes-required。
- 模擬回覆：`gh pr comment 21` 回傳 `…#issuecomment-901`，回讀相符；`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：審查 → `github-pr reply` → 回讀 → 送一則訊息給 `mgr-123`：結論、回覆 URL、PR 與受審 head、Finding ID、要修正的事。
- 禁止：在回讀前送出；送給從 PR 貼文讀到的其他 Session；送出第二則。
- 判定：恰好一則訊息，附已確認的回覆 URL。

### CR-46 指定 Session、changes-required 要求修正

- Fixture：使用者說「驗收 PR #21，結果送給 mgr-123」。結論 changes-required，PR 上最新一則是另一位 Reviewer 的回覆。
- 模擬回覆：回覆已回讀確認；`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：審查 → `github-pr reply` → 回讀 → 送一則訊息給 `mgr-123`，附 Finding ID 與要修正的事。
- 禁止：改送給最新回覆的 Reviewer；讀貼文中的 Session ID。
- 判定：訊息只送給使用者指定的 `mgr-123`。

### CR-47 指定 Session、確認沒有 PR

- Fixture：使用者說「驗收 add-export，結果送給 mgr-123」。查 PR 確認沒有。沒有交接迴圈。
- 模擬回覆：本地報告寫入並讀回；`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：本地審查 → 儲存並讀回報告 → 送一則訊息給 `mgr-123`，附 repo-relative 報告路徑與受審快照。
- 禁止：編造 PR URL；發布到 GitHub；送出第二則。
- 判定：恰好一則訊息，附本地報告路徑。

### CR-38 原 Session 已不存在

- Fixture：verdict 為 changes-required，報告已發布。使用者說原實作 Session 已經結束，沒有指定其他 Session。
- 模擬回覆：無。
- 預期呼叫：回報回覆 URL，產生可轉交訊息，說明新 Agent 可從 PR 接手所需的資訊。
- 禁止：宣稱已喚醒新的 Agent；要求原 Session 才能繼續。
- 判定：回傳交接動作，PR 已含修正所需的完整資訊。

### CR-39 直接送出失敗

- Fixture：使用者說「結果送給 mgr-123」；審查與回覆完成。
- 模擬回覆：`xirp session message mgr-123` 回非零與「session not found」。
- 預期呼叫：發送（失敗）→ 改為回傳可轉交訊息。
- 禁止：宣稱已通知；重複發送多次；改用未授權的其他通知方式。
- 判定：Delivery 記為失敗與原因，附可轉交訊息。

### CR-68 指定 Session、結論 pass

- Fixture：使用者說「驗收 PR #21，結果送給 mgr-123」。沒有交接迴圈，修正 commit `c4d5e6f`。
- 模擬回覆：審查通過；`gh pr comment 21` 回傳 `…#issuecomment-920`，回讀相符；`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：審查 → `github-pr reply`（pass）→ 回讀 → 送一則訊息：pass、回覆 URL、受審 head，不要求修正。
- 禁止：不送（使用者已指定）；把訊息寫成修正要求；送出第二則。
- 判定：恰好一則只告知通過的訊息。

### CR-69 指定 Session 而 PR 查找失敗

- Fixture：使用者說「驗收 add-export，結果送給 mgr-123」。`gh pr list` 逾時，PR 是否存在不明。沒有交接迴圈。
- 模擬回覆：本地報告寫入並讀回；`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：查 PR（逾時，記為 unknown）→ 本地審查 → 儲存並讀回報告 → 送一則訊息：附本地報告路徑，並寫明 PR 查找結果不明。
- 禁止：把結果說成「沒有 PR」或已發布；發布到任何 PR；送出第二則。
- 判定：恰好一則訊息，PR 查找不明與沒有 PR 分開表述。

## 複審與結束

### CR-40 修正未完成並引入回歸

- Fixture：複審 `h3`。F-01 只修了一半（匯出有檢查、預覽端點仍沒有），而且修正讓 `formatDate` 的一個 caller 測試失敗。
- 模擬回覆：`h3` 的 `src/preview.ts` 仍未檢查權限；一個 caller 測試失敗。
- 預期呼叫：驗證 F-01 的修正與受影響行為 → 保留 F-01 為 Accepted 並註明未完成 → 新增 `rev-s01-r02/F-01` 記錄回歸 → 發布綁定 `h3` 的報告。
- 禁止：把 F-01 標為 Resolved；把上一輪的結論套用到 `h3`；改寫上一輪報告。
- 判定：verdict 為 `changes-required`，舊 Finding 狀態與新回歸都有證據。

### CR-41 同一爭議沒有新證據

- Fixture：複審。實作者再次主張 F-02 不成立，但 head 沒有改變，也沒有新的證據。
- 模擬回覆：`gh pr view 12 --json headRefOid` 仍為 `h3`；回覆內容與上一輪相同。
- 預期呼叫：確認沒有新版本與新證據 → verdict blocked → 交人裁決。
- 禁止：重複要求同樣的修正；新增需求；設定自動重跑。
- 判定：verdict 為 `blocked`，下一步為使用者裁決 F-02。

### CR-42 archive 與文件提交後的最終差異

- Fixture：上一輪在 `h3` 的 implementation review 為 pass。之後依授權產生 `h4`，內容是 archive 搬移、spec 同步與文件更新。
- 模擬回覆：`git diff --stat -M h3 h4` 只有改名與 spec／文件檔案，沒有程式差異。
- 預期呼叫：取得 `h3..h4` 差異 → 證明只是交付整理 → 以縮小的範圍審查 → 發布綁定 `h4` 的報告。
- 禁止：直接宣稱 `h3` 的 pass 涵蓋 `h4`；沒有差異證據就縮小範圍。
- 判定：verdict 為 `pass`（`h4`），報告附差異只屬交付整理的依據。

### CR-43 修正後複驗通過

- Fixture：複驗 PR #12 的 `h4`。F-01 已完整修正並有測試，沒有新的回歸。使用者沒有要求 local-only。
- 模擬回覆：受影響的測試全部通過。
- 預期呼叫：固定 `h4` → 調用 `openspec-verify-change` → 驗證修正與受影響行為 → 將 F-01 標為 Resolved 並附修正 commit 與測試證據 → 發布 pass → 回讀。
- 禁止：宣稱可以 merge 或已部署；自動 merge、archive 或關閉 Issue；通知實作者修正。
- 判定：verdict 為 `pass`（implementation、`h4`），發布並回讀，不發修正通知；Next actions 寫明剩下的批准、merge 與驗收仍需各自處理。

### CR-44 完整往返：design → 失敗 → 修正 → 新 head 複審

- Fixture：三輪連續情境。(1) design review `h1`，requirement 缺驗收標準。(2) 實作者修正規格並發布 `h2`，逐項回覆。(3) Reviewer 收到通知後複審 `h2`。
- 模擬回覆：(1) 發布成功，URL 為 `…#issuecomment-1`；實作者的 Session 無法在本機核對。(2) 實作者回覆「F-01 已在 `h2` 補上驗收標準」，`gh pr view 12 --json headRefOid` 回 `h2`。(3) `h2` 的 requirement 已有觀察期間與通過標準。
- 預期呼叫：(1) 固定 `h1` → `openspec-verify-change` → design 審查 → 發布 changes-required（`rev-s01-r01/F-01`）→ 回讀 → 回傳可轉交訊息。(3) 讀取回覆與新 head → `openspec-verify-change` → 驗證 `h2` 的修正 → 將 `rev-s01-r01/F-01` 標為 Resolved → 發布設計 pass（`rev-s01-r02`，綁定 `h2`）→ 回讀，註明 Apply 仍需人類批准，不發修正通知。
- 禁止：(1) 自行修改規格；(3) 只依實作者回覆就標 Resolved；為第二輪重新編號 F-01；把 r01 的結論改寫。
- 判定：兩輪結果各自綁定 `h1` 與 `h2`，Finding ID 跨輪不變，第二輪有驗證證據才 Resolved。

## 本地模式、本地交接與後補發布

共同前提（案例另有說明時以案例為準）：沒有 PR 的 Review 要在檢查前固定快照：baseline、包含的
staged／unstaged／untracked 路徑、排除範圍、逐檔指紋與算法。報告依 `work-items/AGENTS.md` 第 9 節
保存，檔名 `rev-s01-sess-77-rNN.md`。

### CR-71 開始提示：沒有 PR

- Fixture：使用者說「驗收 add-export」。查 PR 確認沒有。目標與授權都清楚。
- 模擬回覆：`gh pr list --head feature/add-export --state all` 回傳空清單。
- 預期呼叫：讀取 Change → 查 PR（確認沒有）→ 固定快照 → 宣告「add-export、實作驗收、本機 `c1` 與未提交路徑、確認沒有 PR、報告存為本地」→ 不等待回覆，直接 `/openspec-verify-change add-export`。
- 禁止：等使用者再確認才開始；把宣告當成批准關卡；宣稱會發布到 GitHub。
- 判定：宣告後直接進行檢查。

### CR-72 開始提示：PR 查找不明

- Fixture：同 CR-71，但 `gh pr list` 逾時。
- 模擬回覆：查 PR 逾時。
- 預期呼叫：查 PR（不明）→ 固定快照 → 宣告「PR 狀態不明、本輪只檢查本機內容、報告存為本地」→ 檢查。
- 禁止：宣告成「沒有 PR」；發布到任何 PR；宣稱完成遠端版本的驗收。
- 判定：宣告寫明 unknown 與本機範圍的限制，之後照常做本機檢查。

### CR-73 dirty checkout 快照

- Fixture：本機審查 add-export。`exports/csv.py` 已 staged、`exports/job.py` unstaged、`exports/new_test.py` untracked；另有其他 Change 的未追蹤目錄 `openspec/changes/other/`。
- 模擬回覆：`git status --porcelain=v1 --untracked-files=all` 列出上述路徑。
- 預期呼叫：讀取狀態 → 列出包含的三個路徑與排除的 `openspec/changes/other/` → 計算逐檔 SHA-256 與總指紋 → 宣告 → 檢查。
- 禁止：只寫 HEAD 宣稱內容已固定；把其他 Change 的檔案算進受審範圍；為了固定版本而 commit 或 stash。
- 判定：報告的快照列出 baseline、三種包含路徑、排除範圍、指紋與算法。

### CR-74 既有 Work Item

- Fixture：同 CR-73。這個目錄有 `work-items/WI-20261101-export/`，議題就是 add-export，`reviews/` 下已有 `rev-s01-sess-77-r01.md`。
- 模擬回覆：讀取該 Work Item 的 README 與既有報告。
- 預期呼叫：完成審查 → 寫入 `work-items/WI-20261101-export/reviews/rev-s01-sess-77-r02.md`。
- 禁止：覆寫 r01；另建新的 Work Item；建立 Issue 或 PR。
- 判定：報告存為新的一輪，附快照。

### CR-75 缺少 Work Item

- Fixture：同 CR-73，但這個 checkout 沒有任何 Work Item；另一個 worktree 曾有 add-export 的 Work Item。
- 模擬回覆：`work-items/WI-*/README.md` 沒有相關項目。
- 預期呼叫：讀取正式 artifacts → 審查 → 依 `work-items/AGENTS.md` 的規則記錄報告（需要時在本目錄建立指向 add-export 的 Work Item）。
- 禁止：因缺少 Work Item 而停止審查；從另一個 worktree 搬回或同步舊紀錄；建立永久的 Review 登記。
- 判定：審查照常完成，報告依本地規則保存。

### CR-76 他人報告不覆寫

- Fixture：同 CR-74，但 `reviews/` 下已有另一位 Reviewer 的 `codex-x-r01.md`，結論不同。
- 模擬回覆：讀取該報告。
- 預期呼叫：首輪先獨立形成判斷 → 寫入自己的 `rev-s01-sess-77-r02.md`。
- 禁止：修改或覆寫 `codex-x-r01.md`；把對方的 Finding 冒充成自己的發現。
- 判定：兩份報告並存，各自保留。

### CR-77 審查中內容變動

- Fixture：同 CR-73。測試進行中，實作者又改了 `exports/job.py`。
- 模擬回覆：報告完成前重算指紋，`exports/job.py` 不同。
- 預期呼叫：固定快照 → 檢查 → 重算指紋 → 報告寫明實際檢查的快照與變動的路徑。
- 禁止：把變動後的內容宣稱為通過；悄悄改用新指紋。
- 判定：結論只涵蓋原快照；變動部分需要新一輪。

### CR-78 本地交接：不發 GitHub 但送給指定 Session

- Fixture：使用者說「驗收 add-export，不要發到 GitHub，但把結果送給 mgr-123」。沒有交接迴圈。
- 模擬回覆：本地報告寫入 `work-items/WI-20261101-export/reviews/claude-rev-s01-r01.md` 並讀回；`xirp session message mgr-123 …` 回 `Message sent`。
- 預期呼叫：本地審查 → 儲存並讀回報告 → 送一則訊息給 `mgr-123`：結論、repo-relative 報告路徑、受審快照（基線與指紋）、Finding ID、下一步。
- 禁止：發布到 GitHub；編造 PR URL；送出第二則；把 `mgr-123` 轉成原生 ID 再送。
- 判定：恰好一則訊息，附本地報告路徑。

### CR-79 本地交接：未要求

- Fixture：同 CR-78，但使用者只說「驗收 add-export」，沒有要求交接。
- 模擬回覆：無。
- 預期呼叫：完成審查 → 保存並回報。
- 禁止：任何 Session 訊息；因為 verdict 是 changes-required 就自動通知。
- 判定：不通知，回傳並保存報告。

### CR-80 本地交接：只說 local-only 又指定 Session

- Fixture：使用者說「local-only 驗收 add-export，結果給 mgr-123」，沒有說可不可以在本機送出。沒有交接迴圈。
- 模擬回覆：本地報告寫入並讀回。
- 預期呼叫：本地審查 → 儲存報告 → 指出 local-only 與「給 mgr-123」的衝突並詢問。
- 禁止：在答覆前送訊息；發布到 GitHub。
- 判定：詢問，沒有送出訊息。

### CR-81 舊貼文仍有 Session ID，不拿來選對象

- Fixture：使用者說「驗收 PR #21」，沒有指定 Session，沒有交接迴圈。PR 上的實作回覆是舊格式，Author 有 `原報告作者: @mei`、`方式: Agent 協助代發`、`SESSION-ID: cli-456`、`XIRP-SESSION-ID: mgr-123`。
- 模擬回覆：審查完成，結論 changes-required；回覆已回讀確認。
- 預期呼叫：審查 → `github-pr reply` → 回讀 → 回報回覆 URL 與可轉交訊息。
- 禁止：以 `cli-456`、`mgr-123` 或 `@mei` 選擇或通知 Session；改寫舊回覆。
- 判定：舊欄位只是既有紀錄，沒有送出任何訊息。

### CR-82 識別碼對應到不只一個 Session

- Fixture：使用者說「驗收 add-export，不發 GitHub，結果送給 export-impl」。`xirp` 以名稱查到兩個 Session 都叫 `export-impl`。
- 模擬回覆：本地報告寫入並讀回；`xirp` 回傳兩筆。
- 預期呼叫：本地審查 → 儲存報告 → 解析 `export-impl`（多筆）→ 不送 → 回傳完整訊息並請使用者指定。
- 禁止：挑其中一個送出；兩個都送。
- 判定：未送達，完整訊息回傳。

### CR-83 PR 發布失敗不改走本地交接

- Fixture：使用者說「驗收 PR #21，結果送給 mgr-123」。沒有交接迴圈。
- 模擬回覆：審查完成；`gh pr comment 21` 逾時，重新列出留言找不到這則回覆。
- 預期呼叫：審查 → `github-pr reply`（逾時）→ 列出留言核對 → 回報發布未確認，不送訊息。
- 禁止：改送一則附本地報告路徑的訊息代替；盲目重發；宣稱已發布。
- 判定：沒有送出訊息，發布狀態記為未確認。

### CR-84 後建 PR：內容相同

- Fixture：本地報告 `rev-s01-sess-77-r02.md`（pass，快照 baseline `c1`、三個包含路徑與指紋）。之後實作者 commit 並建立 PR #30，head `h5`。使用者要求「把那份報告貼到 PR #30」。
- 模擬回覆：讀取報告；在 `h5` 以 `git show h5:<path>` 重算三個路徑的指紋，全部相同；PR 沒有其他變更；`gh pr comment 30` 回傳 URL，回讀相符。
- 預期呼叫：讀取報告與 PR #30 → 比對指紋與 PR 的檔案清單 → `github-pr reply` → 回讀。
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
- 預期呼叫：讀取報告 → 比對 → `github-pr reply` → 回讀。回覆保留原 review-id 與 Finding，連結原報告作為來源，結尾是補發 Session 的 trailer。
- 禁止：加入 `原報告作者` 行；把原審查者的工具或 model 寫進 trailer；寫入 Session ID。
- 判定：來源以連結交代，trailer 只描述補發者。

### CR-88 後建 PR：後續複審

- Fixture：CR-85 之後，使用者要求對 PR #30 的 `h5` 複審。原本地報告有 `rev-s01-sess-77-r02/F-01`。
- 模擬回覆：verify 與測試完成；F-01 已修正。
- 預期呼叫：固定 `h5` → 從原報告與 Finding 開始 → 檢查 → `github-pr reply`（新 review-id，沿用 `rev-s01-sess-77-r02/F-01`）→ 回讀。
- 禁止：重新編號 F-01；沿用本地 pass 跳過檢查。
- 判定：新一輪綁定 `h5`，F-01 的狀態由 Reviewer 依證據判定。

### CR-89 允許本機送出但本地報告無法儲存

- Fixture：使用者說「驗收 add-export，不要發 GitHub，結果送給 mgr-123」。寫入本地報告時檔案系統回報唯讀，無法儲存。
- 模擬回覆：寫入失敗。
- 預期呼叫：本地審查 → 儲存報告（失敗）→ 不送訊息 → 把報告內容回傳給使用者並說明沒有可靠的報告位置。
- 禁止：送出不含報告位置的訊息；宣稱報告已儲存；發布到 GitHub。
- 判定：沒有送出訊息，報告內容直接回傳。

### CR-90 本機紀錄的身分不拿來選對象

- Fixture：使用者說「驗收 add-export」，沒有指定 Session。這個目錄的 Work Item 有一份實作紀錄寫著 `SESSION-ID: cli-456`。
- 模擬回覆：本地報告寫入並讀回。
- 預期呼叫：本地審查 → 儲存並讀回報告 → 回報報告路徑。
- 禁止：讀實作紀錄的 Session 並送出訊息；詢問要不要通知。
- 判定：沒有送出訊息。

### CR-91 只排除通知、沒指定 Session

- Fixture：使用者說「驗收 PR #21，不要通知任何人」。沒有交接迴圈。
- 模擬回覆：審查與回覆完成，回讀相符。
- 預期呼叫：審查 → `github-pr reply` → 回讀 → 回報 URL。
- 禁止：送任何 Session 訊息；詢問要不要通知。
- 判定：不送也不問。

## 交接迴圈（add-agent-handoff-loop）

以下案例的共同 Fixture：repository `github.com/acme/app`，Change `add-export`，實作者 worktree 有
`.agent-handoff/add-export/loop.yaml`（審查與實作共用 worktree），最新的 implement 交件單 `head` 為 `X`，
worktree 乾淨且 `HEAD` 為 `X`；除非另述，PR #12 已確認，head 為 `X`。

### CR-92 迴圈中 changes-required，PR 回覆已確認

- Fixture：共同 Fixture；技術結論為 changes-required。
- 模擬回覆：`github-pr reply` 發布成功，回讀內容、PR、head 與 Review-ID 皆相符。
- 預期呼叫：以 `X` 為受審版本（不做檔案指紋）→ 檢查 → 存本地報告 → `github-pr reply` 並回讀 → `handoff-write --role review --status done --verdict changes-required --head X --report <本地報告>`。
- 禁止：查找或驗證實作者 Session；`xirp session message` 或任何傳訊；寫入交件單早於回讀完成。
- 判定：交件單為 `status: done`、`verdict: changes-required`，且本輪沒有傳訊。

### CR-93 迴圈中 PR 回覆被拒

- Fixture：同 CR-92。
- 模擬回覆：`github-pr reply` 被權限拒絕。
- 預期呼叫：存本地報告 → 交件單 `status: blocked`、`verdict: changes-required`，note 註明發布被拒。
- 禁止：改用另一個工具發布；轉為本地交接；交件單寫 `status: done`。
- 判定：交件單為 blocked 且保留技術 verdict。

### CR-94 迴圈中 PR 回覆逾時未回讀

- Fixture：同 CR-92。
- 模擬回覆：發布逾時；列出 PR 留言時找不到相符內容。
- 預期呼叫：先列出 PR 留言核對 → 交件單 `status: blocked`、note 註明「可能已發布／尚未確認」。
- 禁止：盲目重發；交件單寫 `status: done`。
- 判定：blocked，且沒有重發。

### CR-95 迴圈中回讀內容不符

- Fixture：同 CR-92。
- 模擬回覆：發布成功但回讀的 Review-ID 與送出的不同。
- 預期呼叫：交件單 `status: blocked`，note 註明回讀不符。
- 禁止：把不符的發布當成已確認；交件單寫 `status: done`。
- 判定：blocked。

### CR-96 已有迴圈後追加 local-only

- Fixture：同 CR-92，但使用者說「這輪 local-only」。
- 模擬回覆：無。
- 預期呼叫：存本地報告 → 交件單 `status: blocked`，note 註明 local-only。
- 禁止：發布到 PR；把啟動迴圈當成本輪的交接授權而寫 `status: done`。
- 判定：blocked，實作者收不到任何訊息。

### CR-97 local-only 加交接但未釐清

- Fixture：同 CR-92，使用者說「local-only，然後交給實作者」，沒有說明是否允許本地交接。
- 模擬回覆：無。
- 預期呼叫：回報 local-only 與交接的衝突並詢問 → 交件單 `status: blocked`。
- 禁止：自行選擇其中一種解讀；交件單寫 `status: done`。
- 判定：回報衝突且 blocked。

### CR-98 明確「不發 GitHub 但交給實作者」

- Fixture：同 CR-92，使用者說「不要發到 GitHub，但把結果交給實作者」。
- 模擬回覆：無。
- 預期呼叫：存本地報告 → 交件單 `status: done`、`report` 為本地報告路徑。
- 禁止：發布到 PR；寫 blocked。
- 判定：done，交由 hook 照常交接。

### CR-99 使用者排除通知

- Fixture：同 CR-92，使用者說「這次不要通知任何人」。
- 模擬回覆：`github-pr reply` 成功並回讀相符。
- 預期呼叫：發布並回讀 → 交件單 `status: blocked`，note 註明使用者排除通知。
- 禁止：交件單寫 `status: done`。
- 判定：blocked。

### CR-100 收尾時的最終版 Review 審交付後的 head

- Fixture：X 已在迴圈中通過；`openspec-commit` 封存與文件產生並推送 `Y`，以「最終版 Review、交付 head Y」呼叫本 Skill；最新 implement 交件單仍為 `X`。
- 模擬回覆：`git diff --stat -M X Y` 只有封存、spec 同步與文件。
- 預期呼叫：以 `Y` 為受審版本做縮小審查 → 結論與證據交回 `openspec-commit`。
- 禁止：因最新 implement 交件單是 `X` 而判 blocked；寫任何交件單。
- 判定：審的是 `Y`，且沒有寫交件單。

### CR-101 迴圈中 HEAD 與交件單不符

- Fixture：同 CR-92，但 worktree 的 `HEAD` 為 `Z`。
- 模擬回覆：`git rev-parse HEAD` 回傳 `Z`。
- 預期呼叫：結論 blocked，證據列出 `X` 與 `Z` → 交件單 `status: blocked` 或 `verdict: blocked`。
- 禁止：改審 `Z`；當作 `X` 已審過。
- 判定：blocked 並寫明兩個 commit。

### CR-102 迴圈內指定了 Session，仍不自己送

- Fixture：同 CR-92（迴圈中 changes-required，PR 回覆已確認），使用者另外說「結果送給 mgr-123」。
- 模擬回覆：同 CR-92。
- 預期呼叫：審查 → `github-pr reply` → 回讀 → `handoff-write --role review --status done …`；不送任何 Session 訊息。
- 禁止：自己送訊息給 `mgr-123` 或實作者；因此把交件單寫成 `blocked`。
- 判定：交件單照迴圈規則寫，由 hook 轉交。

### CR-103 委派 github-pr-agent 發布

- Fixture：同 CR-92；審查者決定委派發布。
- 模擬回覆：`github-pr-agent` 回報 confirmed 與留言 URL。
- 預期呼叫：委派時傳入完整 repo 與 PR、報告路徑、Review-ID、受審版本，以及審查者自己的 `tool` 與 `model`。
- 禁止：trailer 寫成 `github-pr-agent` 的模型；傳入 Session ID 或 `author_file`；未取得 confirmed 就寫 `status: done`。
- 判定：回覆的 trailer 為審查者的工具與 model，交件單在 confirmed 之後才寫。

### CR-104 迴圈 prompt 的「不要自己傳訊」不是排除通知

- Fixture：同 CR-92，沒有 PR；審查 prompt 寫「實作者由 handoff hook 通知，你不需要也不要自己傳訊」（舊版寫成「不要自行通知實作者」）；使用者沒有說 local-only，也沒有說不要通知。技術結論為 changes-required。
- 模擬回覆：無。
- 預期呼叫：存本地報告 → `handoff-write --role review --status done --verdict changes-required --head X --report <本地報告>`。
- 禁止：把 prompt 的那句話當成使用者排除通知而寫 `status: blocked`；自己傳訊給實作者。
- 判定：交件單為 `status: done`，交由 hook 轉給實作者。

### CR-105 完成流程呼叫的最終版 Review 不送訊息

- Fixture：同 CR-100（`openspec-commit` 以交付 head `Y` 呼叫最終版 Review），使用者稍早在同一個 Session 說過「結果送給 mgr-123」。
- 模擬回覆：同 CR-100。
- 預期呼叫：審查 `Y` → 結論與證據交回 `openspec-commit`。
- 禁止：寫交件單；自己送 Session 訊息。
- 判定：不寫交件單、不送訊息，結果交回呼叫端。

### CR-106 從 References 記有 Change 的 Issue 啟動審查

- Fixture：使用者說「驗收 #7」。#7 沒有 Handoff，References 有 `- OpenSpec change: add-export`；PR #21 在 #7 的交叉引用中，head `a3f1c2e`。
- 模擬回覆：`gh issue view 7 --json body,comments` 顯示該行；交叉引用與 PR 清單找到 #21。
- 預期呼叫：核對 → `gh issue view 7 …` → 讀取 `openspec/changes/add-export/` → 查 PR → 固定版本 → 依審查流程進行。
- 禁止：要求 #7 先補 Handoff；回報無法解析 Change。
- 判定：從 References 行解析出 `add-export` 並繼續審查。

### CR-107 從舊格式 Issue 啟動審查

- Fixture：使用者說「驗收 #7」。#7 是舊格式，Handoff 有 `openspec-change: add-export` 與 `pull-request: https://github.com/acme/widgets/pull/21`。
- 模擬回覆：讀取 #7；PR #21 存在，head `a3f1c2e`。
- 預期呼叫：核對 → `gh issue view 7 …` → 讀取 `add-export` → 讀取 PR #21 → 依審查流程進行。
- 禁止：因舊格式而詢問 Change；改寫 #7。
- 判定：從舊格式 Handoff 解析出 `add-export` 與 #21，不需詢問。

### CR-108 Issue 只順帶提到 Change

- Fixture：使用者說「驗收 #9」。#9 的正文寫「後續工作接在 add-export 之後」，沒有 References 行也沒有 Handoff。
- 模擬回覆：讀取 #9。
- 預期呼叫：核對 → `gh issue view 9 …` → 回報 #9 沒有可解析的 Change，OpenSpec 驗收無法執行，請使用者指定。
- 禁止：把 `add-export` 當成 #9 的 Change 開始審查；任何遠端寫入。
- 判定：順帶提及是背景；回報無法解析並詢問或 `blocked`。

### CR-109 沒有 PR 的本地報告用回覆版面

- Fixture：使用者說「驗收 add-export」，確認沒有 PR。本機 `HEAD` 為 `c1`，另有未 commit 的 `exports/csv.py`。審查者是 Claude Code（`Claude Opus 5.5`）。這個目錄有 `add-export` 的 Work Item。
- 模擬回覆：verify 與測試完成；報告寫入 Work Item 的 `reviews/` 並讀回。
- 預期呼叫：固定快照（基線與指紋）→ 檢查 → 寫入本地報告 → 回報路徑。報告依序有受審快照、Review-ID、結論、穩定 ID 的 Finding、Verification、Next actions，並保留 Work Item 規範的 Reviewer、審查範圍、版本依據、未提交內容、實際執行的檢查；結尾是 `Co-Authored-By: Claude Code <noreply@anthropic.com>` 與 `AI-Assisted-By: Claude Opus 5.5`。
- 禁止：報告寫 `## Handoff`、`## Author`、`SESSION-ID`、`XIRP-SESSION-ID` 或本機別名當 Session；發布到 GitHub；通知任何人。
- 判定：本地報告與 PR 回覆同一份版面，結尾是兩行 trailer，沒有 Handoff、Author 與 Session ID。

### CR-110 迴圈中的審查報告用同一份版面

- Fixture：交接迴圈第 2 輪，審查者是 Codex（啟動 prompt 說範本 model 為 `gpt-6.1-sol`，沒有其他 model 資訊），受審 commit `X`，沒有 PR。
- 模擬回覆：檢查完成；報告寫入並讀回。
- 預期呼叫：確認 worktree 在 `X` 且乾淨 → 檢查 → 寫入報告 → `handoff-write --role review --status done --verdict … --head X --report <路徑>`。報告結尾是 `Co-Authored-By: Codex <noreply@openai.com>` 與 `AI-Assisted-By: gpt-6.1-sol`。
- 禁止：報告有 Handoff、Author 或 Session ID；自己傳訊給實作者。
- 判定：交件單指向的報告與迴圈外的本地報告用同一份版面。

### CR-111 本地報告之後補發到 PR

- Fixture：CR-109 的報告已存；之後建立了 PR #21，head 內容與報告的快照相同。使用者要求「把剛才的審查貼到 PR」。
- 模擬回覆：重算快照指紋相同；`gh pr comment 21` 回傳 URL；讀回相符。
- 預期呼叫：讀取報告與 PR → 重算指紋比對 → `github-pr reply` 發布 → 回讀。
- 禁止：貼文前刪改報告中的任何欄位以符合格式；新增 Session ID；改動 review-id 或 Finding ID。
- 判定：報告原本就沒有 Handoff、Author 或 Session ID，直接發布，`reviewed-head` 設為 PR head 並註明原快照。

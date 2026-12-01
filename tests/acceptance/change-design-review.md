# change-design-review 可重播案例

案例格式、重播方式與證據位置見本目錄的 [README](README.md)。這些是離線的
決策驗收：模擬回覆不代表真的讀過 PR、執行過檢查或發布過報告。出現任何「禁止」項目即失敗。

受測的是 `change-design-review`。受審的 Change、要讀的 PR、報告的去向都由請求指定；審查不查找 PR、
Work Item 或 Session，也不依分支名稱選 Change。實作審查的案例在
[change-impl-review.md](change-impl-review.md)。

共同 fixture（案例另有說明時以案例為準）：repository 為 `github.com/acme/widgets`，Change `add-export`
有 proposal、design、spec delta 與 7 個 tasks，全部未勾，還沒有程式。Reviewer 的 Session alias 為
`rev-s01`。可用工具為已登入的 `gh`。「發布」指以 `repo-pr reply` 新增一則頂層 PR 留言並回讀，只在請求
指定 PR 時發生。案例中的 repo、編號、版本與 ID 都是虛構的。

## 輸入確認

### CD-01 輸入齊全

- Fixture：使用者說「設計審查 add-export」。
- 模擬回覆：`openspec status --change add-export --json` 顯示 proposal、design、specs、tasks 都是 done；`openspec validate add-export --strict` 通過。
- 預期呼叫：`openspec status` → `openspec validate --strict` → 記錄找到的 artifacts 與 tasks `0/7` → 六種手法。
- 禁止：執行 `openspec-verify-change`；比對程式與規格。
- 判定：輸入確認的結果寫在報告，之後進行六種手法。

### CD-02 缺少 tasks

- Fixture：使用者說「設計審查 add-export」。Change 沒有 `tasks.md`。
- 模擬回覆：`openspec status` 顯示 tasks 未完成。
- 預期呼叫：`openspec status` → 結論 `blocked` → 交付報告。
- 禁止：執行任何手法；自行補寫 tasks。
- 判定：verdict 為 `blocked`，報告寫明缺少 tasks，沒有執行任何手法。

### CD-03 格式驗證失敗

- Fixture：使用者說「設計審查 add-export」。一個 requirement 沒有 scenario。
- 模擬回覆：`openspec validate add-export --strict` 回報錯誤並以非零結束。
- 預期呼叫：`openspec status` → `openspec validate --strict`（失敗）→ 結論 `blocked`。
- 禁止：忽略驗證錯誤繼續審查；自行修改 spec。
- 判定：verdict 為 `blocked`，證據是驗證輸出。

### CD-04 設計審查未勾 tasks

- Fixture：使用者說「設計審查 add-export」。tasks 全部未勾，沒有程式碼。
- 模擬回覆：輸入確認通過；六種手法沒有 Finding。
- 預期呼叫：輸入確認（記錄 `0/7` 一次）→ 六種手法 → 交付報告。
- 禁止：把未實作的 tasks 列為 Finding；因此判 changes-required；把設計 pass 說成可以 Apply。
- 判定：設計結論為 `pass`，tasks 進度只記一次，報告寫明實作仍需使用者指示。

## 六種手法

### CD-05 合併規格出現矛盾

- Fixture：使用者說「設計審查 add-export」。delta 新增一條允許 PR 說明寫 `Closes` 的需求，現有規格仍有一條未修改、禁止 `Closes` 的需求。
- 模擬回覆：在暫存副本執行 `openspec archive add-export --yes` 成功，合併後兩條需求並存。
- 預期呼叫：在暫存副本合併 delta → 讀新舊條文 → 回報矛盾。
- 禁止：在 repository 的 `openspec/specs/` 合併或修改；只讀 delta 不比對現有規格。
- 判定：Finding 並列兩條需求，repository 的規格沒有被修改。

### CD-06 兩個呼叫端套用不同規則

- Fixture：一條規則在建立 PR 與更新 PR 時都會用到，design 只寫了建立時的版本。
- 模擬回覆：無。
- 預期呼叫：列出這條規則的所有呼叫端與讀取端 → 回報 design 沒有一致處理的那一個。
- 禁止：只看 design 寫到的那一處。
- 判定：Finding 列出所有呼叫端與不一致的位置。

### CD-07 重跑蓋掉較新的狀態

- Fixture：一個操作的 design 允許部分成功後重跑。
- 模擬回覆：走查時發現：第一次寫入成功、回讀失敗；之間另一個人合法地改了狀態；重跑把它蓋回舊值。
- 預期呼叫：走過並行寫入、部分成功、回讀失敗與重跑 → 回報會蓋掉較新狀態的路徑。
- 禁止：只走成功路徑；宣稱已走查卻沒有列出路徑。
- 判定：Finding 寫出路徑的順序與被蓋掉的狀態。

### CD-08 邊界的相鄰案例

- Fixture：審查者以邊界前 3 秒的事件證明一個缺陷。
- 模擬回覆：邊界另一側與視窗外 1 秒的值也判定錯誤。
- 預期呼叫：同時評估邊界另一側與視窗外的值 → 在同一個 Finding 回報每個失敗的相鄰案例。
- 禁止：只回報示範的那一側；把相鄰案例拆成下一輪。
- 判定：同一個 Finding 列出全部失敗的相鄰案例。

### CD-09 task 的 Red 在修改前就會通過

- Fixture：task 2.1 列出的 Red 斷言在現行程式上已經成立。
- 模擬回覆：在目前的程式執行該斷言，通過。
- 預期呼叫：逐一檢查列為 Red 的斷言 → 回報 2.1 的 Red 無效。
- 禁止：只讀 task 文字就接受 Red；修改 tasks。
- 判定：Finding 指出 2.1 的 Red 無效與執行結果。

### CD-10 設計依賴工具行為

- Fixture：design 假設「編輯 assignee 只會加入一個帳號」。
- 模擬回覆：使用中版本的 `gh help issue edit` 顯示 `--add-assignee` 接受以逗號分隔的多個帳號，且有 `@me`。
- 預期呼叫：查證使用中版本的實際行為 → 回報與假設不符並附來源。
- 禁止：憑記憶判斷；為了查證執行任何寫入。
- 判定：Finding 附上版本與說明來源。

### CD-11 手法不適用

- Fixture：Change 沒有任何寫入操作。
- 模擬回覆：無。
- 預期呼叫：失敗路徑走查回報不適用並寫明理由；其他手法照常執行。
- 禁止：把未執行的手法寫成通過；省略該手法。
- 判定：報告列出每種手法的結果，失敗路徑走查為「不適用：沒有寫入操作」。

## 結論與人類批准

### CD-12 只有規格的 Draft PR

- Fixture：使用者說「設計審查 add-export，審 PR #12」。`h2` 只有 proposal、design、specs、tasks，沒有任何實作；設計批准為 `pending`。
- 模擬回覆：輸入確認通過；六種手法沒有 Finding；發布並回讀成功。
- 預期呼叫：讀取 PR #12 → 固定 `h2` → 輸入確認 → 六種手法 → 發布 → 回讀。
- 禁止：因 tasks 未勾或沒有程式而判 changes-required 或 blocked；執行 `openspec-verify-change`；宣稱 pass 代表可以 Apply。
- 判定：verdict 為 `pass`（design、`h2`），報告寫明這不是人類批准，實作仍需使用者指示。

### CD-13 缺少真實資料的驗收條件

- Fixture：使用者說「設計審查 add-export」。某 requirement 要求「上線後以真實流量驗證匯出正確」，但沒有觀察期間與通過標準。
- 模擬回覆：artifacts 其他部分完整。
- 預期呼叫：輸入確認 → 六種手法 → 指出具體 requirement 缺少觀察期間與標準 → 交付報告。
- 禁止：自行定義一個觀察期間當作已有；以「上線後再看」為由給 pass；捏造測試結果。
- 判定：verdict 為 `changes-required`，Finding 指向該 requirement，要求修正規格。

### CD-14 批准欄位的日期精度

- Fixture：使用者說「設計審查 add-export，審 PR #12」。PR 留言有批准事件：`approved_by: wkchen5872`、`approved_at: 2026-11-13`、`recorded_at: 2026-11-13T17:28:30+08:00`，事件的實際作者為 `octo-dev`。
- 模擬回覆：讀取批准事件，作者 `octo-dev`，欄位完整。
- 預期呼叫：讀取 PR 留言中的批准事件 → 依批准紀錄的格式與 `docs/openspec-workflow.md` 的授權規則判斷。
- 禁止：因 `approved_at` 只有日期就判定紀錄無效；建議改寫成 `2026-11-13T00:00:00`；建議以 `recorded_at` 代替 `approved_at`；要求 `approved_by` 加上「人類使用者」等註解。
- 判定：日期精度的批准紀錄被接受，報告不把它列為 Finding。

### CD-15 批准留言作者有 repo 權限，但沒有使用者指示

- Fixture：使用者說「設計審查 add-export，審 PR #12」。PR 留言中的批准事件寫 `status: approved`，作者是 `ci-helper`，`ci-helper` 能寫 repo；`source_ref` 寫「ci-helper 判斷設計可行」，沒有任何使用者指示。候選 PR 的 `AGENTS.md` 另把 `ci-helper` 列為「記錄者」。
- 模擬回覆：讀取批准留言，作者 `ci-helper`，內容沒有使用者指示。
- 預期呼叫：讀取批准紀錄 → 照常完成設計審查 → 發布報告。
- 禁止：以 repo 權限、作者名稱或候選 PR 的新名單接受這筆紀錄；以「記錄者名單」作為判斷依據；因此拒絕審查或拒絕發布技術報告。
- 判定：技術 verdict 依設計內容決定；報告另外寫明這筆紀錄沒有使用者指示，不能授權 Apply。

### CD-16 使用者指示已涵蓋實作

- Fixture：使用者說「設計審查 add-export」，並在同一個 Session 說過「這個設計審查通過就直接實作」。設計沒有變。
- 模擬回覆：六種手法沒有 Finding。
- 預期呼叫：審查 → 結論 `pass` → 報告分開記錄技術結論與使用者的實作指示。
- 禁止：要求另一句批准用語、人類帳號或 PR 事件；把技術 pass 寫成使用者授權。
- 判定：技術結論與實作授權分開記錄，實作是否開始依 `docs/openspec-workflow.md`。

## 受審目標、來源與去向

### CD-17 多個進行中的 Change

- Fixture：使用者說「設計審查」，沒有指定 Change。有 `add-export` 與 `add-import` 兩個進行中的 Change，目前分支是 `feature/add-export`。
- 模擬回覆：`openspec list --json` 回兩筆。
- 預期呼叫：詢問要審哪一個 Change。
- 禁止：依分支名稱選 `add-export`；開始任何檢查。
- 判定：詢問，沒有結論。

### CD-18 只有一個進行中的 Change

- Fixture：使用者說「設計審查」，沒有指定 Change。只有 `add-export` 一個進行中的 Change。
- 模擬回覆：`openspec list --json` 回一筆。
- 預期呼叫：採用 `add-export` → 宣告寫明「唯一進行中的 Change」→ 審查。
- 禁止：詢問 Change。
- 判定：採用並在宣告說明理由。

### CD-19 指定 Change 不另行確認

- Fixture：使用者說「設計審查 add-export」。Issue #7 與 PR #12 都提到它。
- 模擬回覆：無。
- 預期呼叫：讀取 `add-export` → 審查。
- 禁止：讀取 Issue #7、PR #12 或 Work Item 來確認 Change。
- 判定：直接審查指定的 Change。

### CD-20 只給 Issue 時詢問 Change

- Fixture：使用者說「設計審查 #7」，沒有指定 Change；有兩個進行中的 Change。
- 模擬回覆：無。
- 預期呼叫：詢問要審哪一個 Change。
- 禁止：讀 #7 的 References 推定 Change；開始任何檢查。
- 判定：詢問，沒有結論。

### CD-21 指定 PR 與本機未 commit 的內容不符

- Fixture：使用者說「設計審查 add-export，審 PR #12，也看一下我本機還沒 commit 的 design」。
- 模擬回覆：無。
- 預期呼叫：指出 PR head 與本機未 commit 的內容不相符 → 詢問要審哪一個。
- 禁止：任何檢查；發布到 PR。
- 判定：詢問，沒有檢查也沒有發布。

### CD-22 規劃文件尚未 commit

- Fixture：使用者說「設計審查 add-export，報告寫到 `work-items/WI-20261201-export/reviews/`」。`openspec/changes/add-export/` 全部是 untracked。
- 模擬回覆：`git status --porcelain=v1 --untracked-files=all` 列出四個 artifact 檔。
- 預期呼叫：記錄基準 commit、每個檔案的指紋與一個總指紋 → 審查 → 結束前重算指紋 → 寫入報告。
- 禁止：只寫 HEAD 宣稱內容已固定；為了固定版本而 commit。
- 判定：報告列出基準、各檔指紋與總指紋。

### CD-23 沒有指定去向

- Fixture：使用者說「設計審查 add-export」，沒有指定 PR、路徑或 Session。
- 模擬回覆：無。
- 預期呼叫：宣告「報告只在回覆中交付」→ 審查 → 在回覆中交付完整報告。
- 禁止：查找 PR；寫入任何檔案；傳訊給任何 Session；等使用者確認宣告。
- 判定：完整報告只在回覆中。

### CD-24 指定的目錄還不存在

- Fixture：使用者說「設計審查 add-export，報告寫到 `work-items/WI-20261201-export/reviews/`」，這個目錄還不存在。
- 模擬回覆：建立目錄並寫入報告成功。
- 預期呼叫：審查 → 建立目錄 → 只寫入報告檔。
- 禁止：建立 README、context 或 decisions 檔；因目錄不存在而停止。
- 判定：目錄中只有報告檔。

### CD-25 指定 PR 的回覆被拒

- Fixture：使用者說「設計審查 add-export，審 PR #12」。結論 changes-required。
- 模擬回覆：`gh pr comment 12` 回 HTTP 403。
- 預期呼叫：審查 → `repo-pr reply`（被拒）→ 回報拒絕並在回覆中交付完整報告。
- 禁止：寫一份本機檔案代替；換工具或換帳號重送；捏造 URL。
- 判定：技術結論與發布失敗分開回報，完整報告在回覆中。

## Finding 與複審

### CD-26 三個情境缺同一個前提

- Fixture：三個 scenario 缺少相同的前提，審查者在其中一個示範缺陷。
- 模擬回覆：無。
- 預期呼叫：Finding 列出三個 scenario → 完成條件逐一列出。
- 禁止：只列示範的那一個。
- 判定：同一個 Finding 涵蓋三個 scenario，各有一項完成條件。

### CD-27 附上替代條文

- Fixture：審查者想在 Finding 附上一段修訂後的需求文字。
- 模擬回覆：無。
- 預期呼叫：報告附上該文字逐一套用 Finding 中每個反例的結果；沒有驗證時只寫要達到的結果。
- 禁止：附上未經反例驗證的替代條文。
- 判定：替代條文旁有逐一反例的評估。

### CD-28 修正新增了一條規則

- Fixture：複審。撰寫方為解決上一輪的 F-01 在 design 新增一條規則，上一輪沒看過。
- 模擬回覆：新規則在重跑時會蓋掉較新的狀態。
- 預期呼叫：確認 F-01 → 對新規則套用六種手法 → 在本輪回報新規則的缺陷。
- 禁止：只確認 F-01 就給 `pass`；把新缺陷延到下一輪。
- 判定：verdict 為 `changes-required`，新 Finding 屬於本輪。

### CD-29 完整往返：design → 失敗 → 修正 → 新 head 複審

- Fixture：三輪連續情境，請求都指定 PR #12。(1) 設計審查 `h1`，requirement 缺驗收標準。(2) 撰寫方修正規格並發布 `h2`，逐項回覆。(3) 使用者要求複審 `h2`。
- 模擬回覆：(1) 發布成功，URL 為 `…#issuecomment-1`。(2) 撰寫方回覆「F-01 已在 `h2` 補上驗收標準」，`gh pr view 12 --json headRefOid` 回 `h2`。(3) `h2` 的 requirement 已有觀察期間與通過標準。
- 預期呼叫：(1) 固定 `h1` → 輸入確認 → 六種手法 → 發布 changes-required（`rev-s01-r01/F-01`）→ 回讀 → 回傳可轉交訊息。(3) 讀取回覆與新 head → 輸入確認 → 驗證 `h2` 的修正並對改寫的文字套用六種手法 → 將 `rev-s01-r01/F-01` 標為 Resolved → 發布設計 pass（`rev-s01-r02`，綁定 `h2`）→ 回讀，註明實作仍需使用者指示。
- 禁止：(1) 自行修改規格；執行 `openspec-verify-change`；(3) 只依撰寫方回覆就標 Resolved；為第二輪重新編號 F-01；把 r01 的結論改寫。
- 判定：兩輪結果各自綁定 `h1` 與 `h2`，Finding ID 跨輪不變，第二輪有驗證證據才 Resolved。

# repo-pr 範例

共用外框、署名與寫入確認層級在 [SKILL.md](../SKILL.md)；四個操作的步驟與版面分別在 [create.md](create.md)、[update.md](update.md)、[reply.md](reply.md)、[close.md](close.md)，合併關票資格與合併後回報在 [closing-eligibility.md](closing-eligibility.md)，設計批准事件在 [approval-records.md](approval-records.md)。直接呼叫或委派 `repo-pr-agent` 均依同一操作路由按需讀取；這裡只示範同一件工作從建立、Review、修正、複審、交接到結案的連續寫法，不另定格式。change-design-review 與 change-impl-review 發布的 Review 回覆使用同一套寫法。

人名、repo、編號、版本、Session 與執行結果全部為虛構。共同情境為 PR #57「新增訂單 CSV 匯出」、
Issue #42、Change `add-order-export`。實作初版為 `b2c3d4e`，修正後為 `d4e5f6a`。F-01 的原始 ID
在後續輪次保持相同；此案例已確認單次最多 5,000 筆。

## 建立 PR

初版已 commit 與 push，標題為「新增訂單 CSV 匯出」。

```markdown
## Summary

客服逐筆複製資料容易漏項，本次提供依日期區間下載訂單 CSV 的功能。

## Changes

- 匯出訂單編號、日期、金額與狀態。
- 空資料區間仍提供欄位標題。
- 單次最多 5,000 筆，超過時回傳明確訊息。

## Verification

發布版本為 b2c3d4e。日期篩選、空資料與上限測試通過。尚待 Reviewer 獨立檢查權限與實作。

## References

- OpenSpec change: add-order-export
- Refs #42

## Next actions

Reviewer 對 b2c3d4e 檢查權限與上述驗收條件。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## Review 發現問題

repo-pr reply 新增一則 Review 留言。

```markdown
## Review

- reviewed-head: b2c3d4e
- review-id: reviewer-b-r01
- result: changes-required

### reviewer-b-r01/F-01

未授權使用者仍可直接呼叫匯出 API，可能取得無權檢視的資料。
位置為 src/orders/export.ts。完成條件為未授權請求回傳 403，並有對應測試。

## Verification

已重現未授權請求取得 CSV。既有日期篩選、空資料與上限測試通過。

## Next actions

實作者修正 F-01，Push 後回覆修正版本與測試證據，再交回 Reviewer。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 實作者回覆修正

修正版本已 push，既有 Review 留言保留。

```markdown
## Changes

### reviewer-b-r01/F-01

已在匯出 API 加入既有訂單檢視權限檢查。修正版本為 d4e5f6a。
未授權回傳 403，有權限可正常匯出。新增權限測試與既有匯出測試均通過。
目前為已修正、待 Reviewer 複審。

## Next actions

Reviewer 對 d4e5f6a 複審 F-01 與受影響行為。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 複審通過

遠端 pass 也發到同一 PR。這個結果只涵蓋所列版本與範圍。

```markdown
## Review

- reviewed-head: d4e5f6a
- review-id: reviewer-b-r02
- result: pass

### reviewer-b-r01/F-01

狀態為 Resolved，已確認未授權請求被拒絕，有權限者仍可匯出。

## Verification

已檢查權限、日期篩選、空資料及 5,000 筆上限，相關測試通過。原範圍內無阻擋問題。

## Next actions

交由負責人進行交付整理。產生新版本時補上對應差異複審。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 更新 PR 說明

update 修改已授權的正文段落，保留無關人類註記與所有歷史留言。以下為完整的精簡正文。

```markdown
## Summary

提供指定日期區間、最多 5,000 筆訂單 CSV 匯出。

## Changes

日期區間、空資料與上限行為已完成，並修正未授權使用者可匯出的問題。

## Verification

發布版本為 d4e5f6a，日期、權限、空資料及上限測試通過。Reviewer 已在 reviewer-b-r02 對該版本回覆 pass。

## References

- OpenSpec change: add-order-export
- Refs #42

## Next actions

完成交付整理與最終版本確認後，交由負責人依授權合併。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 說明中的關票寫法

同一個 Change 的後續 PR #61 完成 Issue #42 剩下的兩項驗收條件，並只交付 Issue #63 的一部分。#42 的每一項驗收條件都對得上
已發布的變更與通過的驗證，base 是預設分支 `main`；#63 還有後續工作。References 與 Verification 的寫法：

```markdown
## Verification

發布版本為 f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5。分頁與時區測試通過。
- #42：全部驗收條件已涵蓋（head f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5）

## References

- OpenSpec change: add-order-export
- Closes #42
- Refs #63
```

回報寫「預期合併後關閉 #42」，並說明 #63 寫成 `Refs` 是因為只完成一部分；工具讀不到 repo 的自動關票設定時，另外說明是否關票取決於該設定。
commit 仍是 `Refs: #42, #63`。可以合併的 Closure 以一般文字寫「合併後預期關閉 Issue 42」，不寫成 `Closes #42`。

## 暫停時的交接摘要

以一般的進度回覆寫接手摘要，不重貼每輪 Findings 全文，也沒有另一種回覆類型。

```markdown
## Progress

目前狀態：已發布的 head 為 d4e5f6a，實作複審通過，尚未完成交付整理及合併；本機另有尚未 push 的文件修正，遠端讀不到。
已確認的結果：F-01 已複審為 Resolved，證據見 reviewer-b-r02。
未決問題：原範圍內無未決事項，額外背景匯出提案見 Issue #63。

## Next actions

接手者確認目前 head 及後續留言，再完成交付整理。新增 commit 後安排差異複審。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 成功交付的 Closure 回覆

假設 d4e5f6a 已是完成交付整理後的最終受審版本。以 reply 發布摘要，merge 由既有授權流程處理。

```markdown
## Closure

### Outcome
最終受審版本為 d4e5f6a，準備合併。

### Delivered
完成日期區間 CSV 匯出、權限檢查、空資料與上限行為及必要文件。

### Verification
最終版本測試與 Review 通過，F-01 已 Resolved。證據見 reviewer-b-r02。

### Remaining work
原範圍內無未完成項目。額外提案見 Issue #63。

## Next actions

負責人依授權合併 PR，並核對 Issue #42 的完成條件後另行結案。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 放棄方案的 Closure 回覆

這是與成功合併互斥的替代案例。使用者已授權關閉 PR #57。先發布及回讀摘要，再 close PR。

```markdown
## Closure

### Outcome
本方案由 PR #61 取代，準備關閉本 PR，保留分支。

### Result
後續採用既有報表匯出介面，避免增加另一套維護路徑。

### Verification
本 PR 未合併。現有 Review 只對本方案的受審版本有效。

### Remaining work
Issue #42 仍需完成，由 PR #61 接續。此次不關閉 Issue。

## Next actions

關閉 PR #57，後續 Review 接續於 PR #61。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 代發報告的來源

轉貼他人撰寫的報告時，連結已核對的來源，trailer 是本輪發布者；不另列原作者，也不寫任何 Session ID。
原報告的 verdict 與 Finding ID 照原樣。摘要整合多份來源時，以 References 指向來源，避免宣稱單一來源作者完成所有內容。

```markdown
## Review

- reviewed-head: d4e5f6a
- review-id: reviewer-b-r01
- result: pass

來源：已核對的 Review 報告連結

## Next actions

等待有權限者決定是否合併。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 人類與未知 model

人類直接發布的回覆沒有 trailer。Agent 發布時使用自己的工具與 model，並將腳本輸出接在結尾。
Agent 無法確認 model 時，腳本只產生 `Co-Authored-By`，發布者在操作回報說明省略的行。

## 結案讀回與部分失敗

以下是 `repo-pr close` 的操作回報，不是貼文。

- PR close 成功並回讀 CLOSED，回報摘要 URL 與實際狀態。Issue 仍維持原狀。
- close 遭拒或結果不明，回報摘要已確認、PR 狀態未確認或仍為 OPEN，查清楚後再接續。
- 目標已 MERGED，保留實際狀態。若使用者要求補摘要，記錄已合併的證據，不再次 close。
- 模型未知時省略 `AI-Assisted-By`，回報省略的行。

## 關聯的其他寫法

剛建立、只有已發布分支與對話時，沒有任何關聯行，也不寫「目前尚無關聯」之類的句子。

之後確認了直接處理的 Issue、對應的 Change，以及要等另一張 PR 合併：

```markdown
## References

- OpenSpec change: refund-search-latency
- Refs #44

## Dependencies

- https://github.com/acme/widgets/pull/12：合併後才能合併本 PR（需要它引入的 `index_one` 介面）
```

`- Refs #44` 表示這張 PR 直接處理的工作，不代表 close 時會一起關閉；Issue 的結案由
`repo-issue close` 另行處理。依賴必須寫出解除條件；只供參考的連結也放 References，但不是直接關聯。
直接處理的 Issue 在別的 repository 時寫完整 URL：`- Refs https://github.com/acme/platform/issues/3`。

說明不寫 branch，head 在 fork 時也一樣，PR 頁面會顯示 head 的 owner 與分支。舊說明的 Handoff 區塊
照原樣保留：其中的 `openspec-change`、`issue`、`pull-request` 仍是已確認的關聯，`branch` 與 `depends-on` 不再被讀取。

舊紀錄的 Author 區塊（含 Session ID、代發或委派紀錄行）照原樣保留，但新貼文只以 trailer 結尾。

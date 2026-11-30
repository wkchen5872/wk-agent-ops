# repo-issue 範例

欄位、外框與缺值規則在本 Skill 的 `SKILL.md`；這裡只示範同一件工作從建立到結案的
連續寫法，不另定格式。

以下人名、repo、編號、版本、Session、測試與驗收結果全部為虛構。共同情境為 Issue #42「新增
訂單 CSV 匯出」、PR #57、Change `add-order-export`。`a1b2c3d` 是設計草案，`d4e5f6a` 是修正
後實作。正式發布時優先使用已查核的遠端 URL。

## 建立 Issue

情境為需求已討論一部分，準備跨成員交接。標題為「新增訂單 CSV 匯出功能」。

```markdown
## Goal

客服目前逐筆複製訂單，整理大量資料時容易漏項。希望有訂單檢視權限的使用者，能依日期區間匯出 CSV。本次涵蓋訂單基本資料，付款明細與附件另行處理。

## Acceptance criteria

- 可以下載指定日期區間的 CSV。
- 欄位包含訂單編號、日期、金額與狀態。
- 沒有訂單檢視權限的使用者無法匯出。
- 空資料區間仍可取得含欄位標題的 CSV。

## Current state

設計草案已發布於 a1b2c3d，尚未實作及建立 PR。

## Confirmed decisions

採 CSV，沿用既有的訂單檢視權限。

## Open questions

需確認一般匯出資料量，再決定大量資料的處理方式。

## References

- OpenSpec change: add-order-export
- 規格草案：openspec/changes/add-order-export/（local-only，尚未 push）

## Next actions

@mei 提供常見資料量，設計負責人補齊限制與驗收方式後安排設計審查。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 分流、相依與認領

這三個操作沒有貼文，結果只回報給使用者。使用者說「#42 可以給 agent 做了」：

```text
triage #42 → ready-for-agent
- repo label ready-for-agent：已存在，未修改
- 加上 ready-for-agent：confirmed（回讀）
- 移除 needs-triage：confirmed（回讀）
- 目前分流 label：ready-for-agent（另有 enhancement，未變）
```

使用者說「#42 要等 #40 關閉」：

```text
block #42 blocked by github.com/acme/shop#40
- 新增關係：confirmed（回讀完整 blocker 清單含 acme/shop#40）
- 正文的 Dependencies 未變
```

#40 關閉後，另一個 Session 說「接下一張」：`next` 讀完全部 open Issue，可接清單（完整）為 #42、#51；
重新確認 #42 的四個條件後認領：

```text
claim #42 → claimed
- 帳號：dev-kai
- 回讀 assignee：dev-kai（完整）
- 分流 label：ready-for-agent
- 正文 Dependencies：- https://github.com/acme/shop/issues/40：關閉後才能開始（已關閉）
```

## 追加進度或回覆

update 新增一則留言，原始正文與舊留言保留。

```markdown
## Changes

已確認單次支援 5,000 筆，超過時回傳明確訊息。此限制已納入設計並取得人類確認。PR #57 已發布初版，正在等待權限與日期篩選 Review。

## Next actions

Reviewer 對 PR #57 的發布版本檢查上述驗收條件。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 換人時的交接摘要

已有多輪留言，需要讓另一個環境接手：用一般的進度留言寫出完整摘要，沒有另一種貼文類型。
讀取時仍需核對此留言之後的事件及目前版本。

```markdown
## Changes

目前狀態：實作已發布至 d4e5f6a，權限問題已修正並通過複審，尚未合併；本機沒有未發布的工作。
已確認的結果：日期篩選、空資料及權限測試通過，單次上限為 5,000 筆。證據見 PR #57 的 reviewer-b-r02 回覆。
未決問題：原範圍內無未決需求。高於上限的背景匯出為額外提案，追蹤於 Issue #63。
正式任務見 openspec/changes/add-order-export/tasks.md。

## Next actions

接手者核對目前 head 及後續留言，再由負責人完成交付整理與授權的合併操作。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 放棄認領的留言

另一張票 #51 由 dev-kai 認領後，發現缺少外部決策而放棄。留言先發布並回讀，之後才移除 dev-kai 的 assignee；
label `ready-for-agent` 不動。

```markdown
## Changes

已確認匯出欄位沿用訂單列表；草稿實作在本機分支，尚未發布。付款狀態的對照表需要財務確認，確認前無法完成驗收條件 2，所以放棄這張票的認領。

## Next actions

財務確認付款狀態對照表後，下一位接手者從驗收條件 2 開始；本機草稿不作為依據。

Co-Authored-By: Claude Code <noreply@anthropic.com>
AI-Assisted-By: Claude Opus 5.5
```

```text
release #51
- 留言：confirmed（回讀，…/issues/51#issuecomment-901）
- 移除 dev-kai：confirmed（回讀 assignee 為空；label ready-for-agent 未變）
```

## 完成結案摘要

此例假設 PR 已合併且原範圍驗收有證據。先新增並回讀摘要，再將 Issue 以 completed 關閉並回讀。

```markdown
## Closure

### Outcome
原範圍已完成，準備以 completed 關閉。

### Result
客服可以匯出最多 5,000 筆指定日期區間的訂單 CSV，權限沿用訂單檢視權限。

### Acceptance
已驗證欄位、日期區間、空資料、上限及未授權拒絕。證據見 PR #57 的最終驗證回覆。該 PR 已合併。

### Remaining work
原範圍內無未完成事項。超過上限的背景匯出提案由 Issue #63 追蹤。

## Next actions

關閉本 Issue，額外提案接續於 #63。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 取消結案摘要

這是另一個取消情境，與前述完成案例互斥。close reason 使用 not planned。

```markdown
## Closure

### Outcome
使用者已取消本需求，準備以 not planned 關閉。

### Result
團隊決定沿用既有報表，不新增 CSV 匯出。

### Remaining work
PR #57 仍需負責人另外決定是否關閉，此次 Issue close 不操作該 PR。

## Next actions

關閉本 Issue，將 PR #57 的處置交給負責人確認。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 人類直接建立的最小案例

沒有 OpenSpec 或 branch 的初步問題，也能由人類發布。

```markdown
## Goal

客服發現跨月查詢結果與月報不同，請協助確認日期邊界是否一致。

## Next actions

@mei 補上可重現的日期區間與已去識別化資料。
```

## 模型無法確認

Agent 無法確認目前的 model 時，省略整行 `AI-Assisted-By`，仍照常發布，並在操作回報說明省略了哪一行。
不從來源紀錄或其他 Agent 推測 model，也不以工具名稱代替。

```markdown
## Next actions

@mei 補上可重現的日期區間。

Co-Authored-By: Codex <noreply@openai.com>
```

## repository 有覆寫範本

repository 的 `docs/agent-trailers.md` 只有一個 fenced block，內容是兩行署名加一行固定文字
`Team: platform`。寫入這個 repository 的貼文依範本的順序結尾；對其他 repository 發文時仍用預設兩行。

```markdown
## Next actions

Reviewer 對 `d4e5f6a` 檢查上限訊息與權限。

Co-Authored-By: Claude Code <noreply@anthropic.com>
AI-Assisted-By: Claude Opus 5.5
Team: platform
```

範本不合格（例如缺少 `AI-Assisted-By`、加回 Session 行，或固定文字寫成 `Note: Fixes #19`）時，改用預設兩行，
在操作回報說明原因，留言照常發布。

## 摘要成功但 close 失敗

這段不是貼文，而是 `repo-issue close` 的操作回報。

已回讀 Closure 留言後，狀態操作遭拒。操作回報寫「摘要已發布，Issue 仍為 OPEN，關閉失敗」，附已確認的留言 URL。重試先查目前 state、reason 與摘要是否仍適用，再執行缺少且仍獲授權的操作。摘要中原本的「準備關閉」不改寫為成功。

## 代發他人的進度報告

Codex Session 把實作者 @mei 寫好的進度報告貼到 #42。內容要讓讀者不必開本機紀錄也看得懂，並連結
已核對的來源；trailer 仍是這次發布的 Codex Session，不另列原作者。

```markdown
## Changes

匯出上限改為單次 5,000 筆，超過時回傳明確訊息；上限測試通過。
來源：https://github.com/acme/widgets/pull/57#issuecomment-880

## Next actions

Reviewer 對 `d4e5f6a` 檢查上限訊息與權限。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-sol
```

## 舊格式 Issue 追加留言

#7 是舊格式的 Issue，正文的 Author 還有舊的方式行、人類行與 Session ID。追加進度時照常新增一則留言，
正文與舊 Author 都不改寫，也不把舊正文中的人類帳號或 Session 當成本輪身分。新留言以 trailer 結尾：

```markdown
## Next actions

等 Reviewer 檢查 `d4e5f6a`。

Co-Authored-By: Claude Code <noreply@anthropic.com>
AI-Assisted-By: Claude Opus 5.5
```

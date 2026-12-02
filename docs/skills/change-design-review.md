---
type: Playbook
title: Change Design Review 設計審查指南
description: 使用 change-design-review 在實作前審查一個 OpenSpec Change 的規劃文件。
tags: [skills, review, openspec, design]
timestamp: 2026-12-01T00:00:00+08:00
---

# Change Design Review 設計審查指南

`change-design-review` 在實作開始前審查一個 OpenSpec Change 的 proposal、design、spec delta 與 tasks。
一次呼叫是一輪審查，結論是 `pass`、`changes-required` 或 `blocked`。實作完成後的審查請用
[`change-impl-review`](/docs/skills/change-impl-review.md)。

- 設計審查專屬流程圖：[設計審查流程](/template/common/skills/change-design-review/references/design-review-flow.svg)
- 兩階段共用總覽：[一輪 Review 詳細流程（設計審查／實作審查共用入口、版本固定與報告去向）](diagrams/review-workflow.svg)

## 你要在請求裡寫什麼

審查 skill 只負責審查與寫報告。受審的 Change、要讀的 PR、報告的去向都由請求指定，skill 不自行查找。

| 輸入 | 沒有寫時 |
|---|---|
| Change | 只有一個進行中的 change 時自動採用；否則詢問（設計審查不依分支名稱判斷） |
| 受審版本 | 目前工作區；未 commit 的規劃文件記錄快照與每個檔案的指紋 |
| PR | 不讀也不發布到 PR。指定 PR 就是審該 PR 的版本，報告用 `repo-pr reply` 寫回並回讀 |
| 報告位置（Work Item、目錄或檔案） | 不寫檔，只在回覆中交付 |
| 接收結果的 session | 不傳訊 |

範例：

```text
設計審查 add-export，報告寫到 work-items/WI-20261201-add-export/reviews/
設計審查 add-export，審 PR #21 的版本，報告回覆到 PR
```

同一個請求同時指定 PR 與另一個 commit 時，skill 會指出兩者不相符並詢問要審哪一個。指定的去向
寫入失敗時，skill 如實回報並把完整報告留在回覆中，不改寫到其他位置。

## 一輪做什麼

1. **固定版本**：commit、未 commit 的快照，或指定 PR 的 head。
2. **確認輸入**：`openspec status` 與 `openspec validate --strict`；缺少 artifact 或驗證失敗即 `blocked`，
   不執行任何手法。tasks 進度只記一次數字，未實作的 task 不是 Finding。不執行 `openspec-verify-change`。
3. **六種手法**：合併規格比對、呼叫端與讀取端一致、失敗路徑走查、相鄰反例、task Red 有效性、
   外部工具事實。每種手法都回報結果、不適用的理由或未執行的原因。
4. **Finding**：一類問題列出所有受影響的位置；完成條件寫成可逐項核對的清單；修訂建議只寫要達到的結果。
5. **結論與交付**：依請求指定的去向交付。

複審時，上一輪之後新增或改寫的內容會當成首輪，用六種手法重新審。

## 設計 pass 不是批准

`pass` 只是技術結論，不是人類的設計批准，也不代表可以開始實作。是否可以實作依
[OpenSpec 工作流程](/docs/openspec-workflow.md)：使用者涵蓋該設計的明確指示即可，不需要 PR 事件。

## 使用建議：一個 change 用一個審查 session

一個 change 用一個審查 session，換 change 就換 session。同一個 session 累積的對話會讓後面的輪次
沿用前一個 change 的脈絡，也讓輸入量變大。skill 不檢查也不拒絕，這是安排 session 的方式；交接
迴圈已經這樣安排。

## 相關文件

- [Change Impl Review 實作審查指南](/docs/skills/change-impl-review.md)
- [GitHub PR 操作指南](/docs/skills/repo-pr.md)
- [本機開發四階段流程](/docs/workflow/local-development.md)

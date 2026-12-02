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

1. **固定版本**。乾淨的 commit 記完整 SHA。未 commit 的規劃文件依快照程序記錄指紋，並在交付前重算。
   在迴圈外指定 PR 時，依 PR 程序確認 head 及任何 `expected-head`。
2. **確認輸入**：`openspec status` 與 `openspec validate --strict`；缺少 artifact 或驗證失敗即 `blocked`，
   不執行任何手法。tasks 進度只記一次數字，未實作的 task 不是 Finding。不執行 `openspec-verify-change`。
3. **六種手法**：合併規格比對、呼叫端與讀取端一致、失敗路徑走查、相鄰反例、task Red 有效性、
   外部工具事實。每種手法都回報結果、不適用的理由或未執行的原因。
4. **Finding**。列出同類問題所有已發現的位置、具體後果與可逐項核對的完成條件。
5. **結論與交付**。附上六種手法的結果，依請求指定的去向交付。

乾淨 commit 的對話首審使用 Skill 主檔、checklist 與需要的報告範例。遇到未提交文件、
指定 PR、複審或傳送至另一個 session 時，在對應步驟才開啟該程序。複審會比對上一輪版本，
重查受影響的 Finding，並以六種手法審查新增或改寫的內容。

## 哪些情況要修正設計

需求取捨仍未決，且會實質影響需求、成本、風險或可行性時，請負責方補上決定。
例如方案必須由客戶承擔更新、備份和復原，這些責任仍未確認，就需要先釐清。
成本及維運責任已確認，所選方案符合限制且其他檢查通過時，單一方案可以通過。

資安 Finding 要指出哪個角色在什麼條件下會取得哪項資料，以及預期的允許或拒絕結果。
架構 Finding 要指出耦合對既有契約或已知變更的具體影響。例如交付失敗時覆蓋技術
verdict，修正後應能讀回原 verdict 與交付失敗的紀錄。只有拆類別的偏好時，可以列為建議。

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

---
type: Playbook
title: Change Impl Review 實作審查指南
description: 使用 change-impl-review 對一個 OpenSpec Change 的實作做 OpenSpec 驗收與程式碼品質審查。
tags: [skills, review, openspec, quality]
generated: { by: codex/gpt-6.2-sol, at: "2026-12-02T23:22:33+08:00" }
---

# Change Impl Review 實作審查指南

`change-impl-review` 審查一個 OpenSpec Change 實作完成後的版本，包含 OpenSpec 驗收與程式碼品質。
一次呼叫是一輪審查，結論是 `pass`、`changes-required` 或 `blocked`。實作前的規劃審查請用
[`change-design-review`](/docs/skills/change-design-review.md)。

- 實作審查專屬流程圖：[實作審查流程](/template/common/skills/change-impl-review/references/implementation-review-flow.svg)
- 兩階段共用總覽：[一輪 Review 詳細流程（設計審查／實作審查共用入口、版本固定與報告去向）](diagrams/review-workflow.svg)

## 你要在請求裡寫什麼

審查 skill 只負責審查與寫報告。受審的 Change、要讀的 PR、報告的去向都由請求指定，skill 不自行查找
PR、Work Item 或 session，也不從 Issue 或 PR 貼文推斷 Change。

| 輸入 | 沒有寫時 |
|---|---|
| Change | 只有一個進行中的 change，或目前分支是該 change 的分支（`feature/<change-id>`）時自動採用；否則詢問 |
| 受審版本 | 目前工作區；未 commit 的內容記錄快照與每個檔案的指紋 |
| PR | 不讀也不發布到 PR。迴圈外指定 PR 就是審該 PR 的版本，報告用 `repo-pr reply` 寫回並回讀 |
| 報告位置（Work Item、目錄或檔案） | 不寫檔，只在回覆中交付 |
| 另一個接收結果的 session 識別值 | 不傳訊 |
| 複審用的上一輪報告 | 取本對話中的上一輪 |

範例：

```text
實作審查 add-export 的 commit <SHA>，報告只在對話回覆
實作審查 add-export，報告寫到 work-items/WI-20261201-add-export/reviews/
實作審查 add-export，審 PR #21，報告回覆到 PR
```

同一個請求同時指定 PR 與另一個 commit 時，skill 會指出兩者不相符並詢問。若提供的 `expected-head`
與 PR head 不符，本輪停止並只向呼叫者回報。指定的去向失敗時如實回報，
完整報告留在回覆中，不改走其他去向。

「只在本 session 回覆」和「只在本對話回覆」都直接在目前對話交付完整報告，跳過其他交付程序。

## 一輪做什麼

乾淨 commit 的對話首審依 Skill 主檔和檢查清單完成。指定 PR、交接迴圈或未提交內容時，在固定版本前
讀取對應的版本程序。複審在固定版本後讀取證據比較規則。報告完成時才按指定去向讀取交付程序。

1. **固定版本**：交接迴圈輪次是交件的 commit（核對 `HEAD` 與工作區乾淨，不算 diff 指紋）；迴圈外
   指定 PR 時是 PR head；其他情況是 commit 或未 commit 的快照。
2. **依序檢查**，前兩項未通過時本輪提早結束：
   1. **完成度。** 進行中的 Change 實際調用 `openspec-verify-change` 並照錄原始分級。已封存的
      Change 從受審版本找出 archive，讀取 proposal、delta specs、tasks 與適用的 design，再核對實作和驗收證據。
      確認缺實作時為 `changes-required`，缺必要資料時為 `blocked`。
   2. **必要測試證據。** 完成度通過後才開始，逐版要求的檢查也在此時執行。首輪在受審版本執行
      專案要求的測試。複審逐項交代新取得的證據與沿用依據，並保留受審版本的逐版檢查紀錄。
   3. 五種手法：實跑受影響的指令或工具、反例與邊界輸入、故障注入、把產品改回舊版確認新測試會失敗、
      追修改介面的呼叫端。反例與故障注入只對會出貨到 repo 以外，或失敗時可能遺失或改動使用者的檔案、Git 歷史、
      遠端、權限或資料的行為做足；其餘行為中罕見且可手動復原的情境不列為 Finding。
3. **最後驗收的 task**：需要人工或真實環境、沒有被後面的 task 依賴、不是實作缺漏的 task，不影響結論。
   其他都通過時結論為 `pass`，報告列出尚待最後驗收的 task，由使用者進行驗收。報告不寫收尾何時開始。
4. **設計缺口**：問題出在已核准的設計本身時，Finding 標為設計缺口；屬於細節或方向由使用者決定。
5. **Finding 與交付**：一類問題列出所有受影響的位置，完成條件寫成可逐項核對的清單，依指定的去向交付。

## 交接迴圈中

迴圈輪次不讀取、不發布到 PR，即使分支有開啟的 PR 或指令帶了 PR。審查者把報告存到指令指定的目錄
（`.agent-handoff/<change-id>/reviews/`），再以 `handoff-write` 寫 review 交件單；不自己傳訊，由
handoff hook 通知實作者。報告直接寫到指定目錄。若無法建立目錄或存檔，完整報告與失敗原因只在對話回覆，
不另存報告或寫交件單。第 2 輪以後指令帶上一輪報告的路徑，審查者沿用原本的
Finding ID 逐項重驗。詳見 [交接迴圈 README](/scripts/handoff/README.md)。

結論為 `pass` 時，收尾何時開始照迴圈 workflow 的 review 階段：`next: end`（預設 `coding-review-flow`）通知使用者迴圈完成，`next: finish`（`coding-auto-flow`）直接開始收尾。

## 審查已封存的 Change

照一般入口指定 Change 與受審版本。迴圈外指定 PR 時，按 PR head 核對同版封存內容與實作。
報告以 `repo-pr reply` 寫回並回讀。首次審查仍按完成度、必要測試證據與五種手法的順序執行。

## 複審如何沿用證據

從前輪報告確認已審 A，比較 A 與受審 B 的實際內容。即使只有封存搬移，也要確認相同的內容與路徑
是否適用於每項檢查。若實作、測試、設定、依賴、指令或執行條件改變而影響結果，在 B 重新取證。
報告列出兩版 SHA、新取得的結果與沿用依據。

在 B 重驗既有 Finding 與受影響行為。Agent 指示改變時，開啟裝有 B 版規則的新 session 觸發該情境，
依實際動作與產出判定。

## 使用建議：一個 change 用一個審查 session

一個 change 用一個審查 session，換 change 就換 session。同一個 session 累積的對話會讓後面的輪次沿用
前一個 change 的脈絡，也讓輸入量變大。skill 不檢查也不拒絕，這是安排 session 的方式；交接迴圈已經
這樣安排。

## 相關文件

- [Change Design Review 設計審查指南](/docs/skills/change-design-review.md)
- [GitHub PR 操作指南](/docs/skills/repo-pr.md)
- [OpenSpec Commit 操作指南](/docs/skills/openspec-commit.md)
- [本機開發四階段流程](/docs/workflow/local-development.md)

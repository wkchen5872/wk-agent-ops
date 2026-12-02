# Proposal

## Why

Issue #27 的 PR 交付入口已退役，但實作審查仍會跳過封存後的完整性檢查，並要求每個新版本重跑全部必要測試。兩者都妨礙 Reviewer 根據指定版本的證據做判斷。

## What Changes

- 移除由 openspec-commit 觸發的最終版 Review；使用者指定封存版本或 PR 時走一般審查。
- 封存後首次審查仍依序核對完整性、必要測試與行為證據。
- 複審比較 A 與 B，逐項交代沿用依據與新取得的證據。Agent 規則改變時以實際執行驗收。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `change-impl-review`：封存後的完整性來源及各版本的測試證據。
- `change-review`：退役最終版審查專用入口，保留一般 PR 與複審行為。

## Impact

影響實作審查範本、checklist、相關範例與流程圖、操作指南和行為驗收。驗收以封存版本的缺漏與修改 Skill 規則的真實 Agent 案例為主。後續載入重構另案處理。Refs #27。

# Proposal

## Why

單純指定乾淨 commit 並要求在對話回覆的 Reviewer，目前在進入版本選擇前已讀到 PR 回讀、通知失敗及工作區快照等規則。這個 Change 將主流程與條件式程序解耦，讓實際讀取的內容反映使用者的請求。

## What Changes

- 縮短 description，主檔保留選定版本、檢查順序、停點及情境入口。
- 依情境載入 PR、handoff、快照、複審、通知與後續發布說明；以既有 checklist 統一判定標準。
- 用乾淨 commit 的真實 Agent 讀取紀錄驗收，並檢查指定版本、交付與 Finding 身分相容性。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `change-impl-review`：普通對話審查可在不載入特殊情境作業說明下完成。

## Impact

依賴 `revise-implementation-review-evidence`。實作前以已整合第一案的版本為基線。範圍為實作審查 Skill、其文件、安裝與受影響測試；設計審查及 repo-issue、repo-pr 的操作不在範圍內。

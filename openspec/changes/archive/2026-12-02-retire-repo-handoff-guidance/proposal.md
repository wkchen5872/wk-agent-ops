# Proposal

## Why

各團隊開 Issue、發布 PR 的時機不同。將一組 GitHub 觸點隨 installer 配送，會讓 Agent 把本 repo 的協作示例當成其他專案的指示。

## What Changes

- **BREAKING**：停止配送 repo-handoff Rule、整合指南及 SVG。升級時移除已知原版副本，保留並回報自訂副本。
- 保留本機四階段，從共用入口與本機流程說明及圖移除安排 Issue／PR 時點的內容。需要 GitHub 操作時仍可直接使用各 Skill。
- 驗收以乾淨新裝、升級後重裝，以及四階段文件與圖的檢查為準。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `install-profile-cli`：停止配送協作指引，安全退役歷代安裝副本。
- `github-change-handoff`：解除對整合指南、流程圖及統一規劃入口的要求。

## Impact

涉及 installer、範本、安裝產物、本 repo 文件與安裝測試。各 Skill、專用 agents 與本機交接迴圈均在範圍外；#25、#27 獨立處理。

# Proposal

## Why

repo-pr 的委派入口要求完整讀取主檔。普通進度回覆也會載入 Git 發布、說明更新及關閉流程；description 又把所有寫入概括成需要回讀。Issue Skill 分組後的實測文件量顯示，可以用按需閱讀降低一般操作的上下文成本。

## What Changes

- 保留 repo-pr 單一入口，按 create、update、reply、close 導向四份操作指引，直接呼叫與 Claude／Codex 委派採用同一路徑。
- 入口列明授權、副作用與確認層級；只有 create 可以發布 Git。普通進度及 Changes 回覆可核對回傳 URL；Review、Closure、批准、混合與未分類回覆完整回讀。
- 集中既有 Issue 關閉資格與合併後來源判讀，讓需要它的正文操作與 Closure 讀同一份規則。保留既有工具、批准、範例與共用文字契約。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `github-pr`：安裝後以操作選擇所需指引，入口與委派準確表達確認等級。

## Impact

影響 PR Skill 範本、委派 Agent、文件、安裝產物及契約測試。以普通進度回覆及包含 Closes 的建立、更新、Closure 驗收操作路由、完成證據及閱讀量。Issue 的 queue-next、共用 resolver 配送與 GitHub 工作流程維持原有責任範圍。

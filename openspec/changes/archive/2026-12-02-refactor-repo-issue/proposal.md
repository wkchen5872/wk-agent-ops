# Proposal

## Why

repo-issue 的委派入口要求全文讀取，普通留言也會帶入認領碰撞及解除認領的恢復步驟。description 對回讀的承諾與 update 正文衝突，next 的候選判定則靠 Agent 重做，缺少可重播的輸入輸出驗證。

## What Changes

- 保留一個 repo-issue 入口及八個操作。生命週期與佇列作業分別按需讀取，入口提供授權邊界與完成證據；一般留言採 returned-url，release 留言與 Closure 採 read-back。
- 讓 gh、MCP 取得的完整性證據進入同一個唯讀 next 判定腳本。保留缺頁時的部分結果，以及未指定票 claim 寫入前重讀的要求。
- resolve-repo 只維護一份來源，由 installer 配送到兩個 Skill 現有的 scripts/resolve-repo。各 Skill 可以獨立使用。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `github-issue`：直接及委派操作使用同一份按需閱讀指引，入口摘要準確反映寫入確認等級。
- `issue-work-queue`：提供可離線重播、與取數工具無關的可接票判定。
- `repo-target-resolution`：單一來源配送至 Issue 與 PR Skill 的既有可執行路徑。

## Impact

影響 template 內的 Issue Skill、Claude／Codex 委派入口、resolver 來源與 scripts/skills/install.sh、安裝產物及測試。驗收涵蓋八項操作路由、一般留言與交還的確認差異、佇列 fixtures、乾淨安裝與重裝。PR 主檔、工作流程觸點與遠端 GitHub 操作均在範圍外。

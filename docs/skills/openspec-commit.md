---
type: Playbook
title: OpenSpec Commit 操作指南
description: 在乾淨的工作區封存一個 OpenSpec Change，分開提交封存與文件。
tags: [skills, openspec, git, commit]
generated: { by: codex/GPT-6, at: 2026-12-01T23:24:53+08:00 }
sources:
  - id: commit-skill
    resource: /template/common/skills/openspec-commit/SKILL.md
    title: OpenSpec Commit
---

# OpenSpec Commit 操作指南

`openspec-commit` 在本機完成一個 OpenSpec Change 的封存與文件更新。有文件變更時，封存與文件各有一個 commit。[^commit-skill]

## 在 Change 的工作區收尾

1. 在 Change 的 Git worktree 根目錄啟動 Agent。確認實作與適用的驗證已完成，實作也已提交。執行 `git status --short`，預期沒有輸出。收尾期間讓同一個 worktree 只有一個寫入者。
2. 輸入工具對應的命令。以實際 Change ID 替換 `<change-id>`。

   | 工具 | 輸入 |
   | --- | --- |
   | Claude Code | `/opsx:commit <change-id>` |
   | Antigravity | `/opsx-commit <change-id>` |
   | Codex | `執行 openspec-commit <change-id>` |

   省略名稱時，只有一個未封存的 Change 就會選用它。有多個時，從回報的候選清單選一個，再指定名稱執行。

3. 檢視回報中的封存路徑、規格同步結果與封存 commit SHA。文件步驟以目前分支相對 base 的提交為範圍。有文件變更時，另有文件 commit SHA。用 `git show --name-status --format= <sha>` 核對每個 commit 的完整 repo 相對路徑。[^commit-skill]

封存與文件提交都把 `change_id` 和 `archive_path` 傳給 writer。有已確認的 Issue 或 PR 時，再以 `refs` 傳入完整 URL。兩次都由 writer 依已核實的推送目的地決定哪些網址可以縮寫。兩次提交都省略 `paths`，由 writer 提交各步驟產生的全部變更。因此流程一開始需要乾淨的工作區，封存提交也才能包含同步後的主規格。[^commit-skill]

本工作流程**只做本機 commit，不執行 push，也不讀取或寫入任何 PR／Issue**（即使請求中一併要求，也會先完成本地收尾，再請你另依授權改用 `repo-pr` 或 `repo-issue`，詳見 [GitHub 協作整合](../repo-handoff.md)）。

## 收尾停下時怎麼辦

- **專案設定指向另一個 worktree**。從要收尾的 worktree 根目錄啟動，並確認 `CLAUDE_PROJECT_DIR` 若有設定也指向同一個 worktree。
- **工作區有未提交變更**。依回報確認各檔案的用途，處理完並確認工作區乾淨後，再執行收尾。
- **無法確認工作區乾淨**。查看 selector 的 Git 診斷。若檔案須透過 clean filter 才能重新比對，或本機缺少屬性物件，收尾會停在封存前。處理診斷指出的狀況，讓 selector 能以本機資料確認乾淨後再試。
- **封存已搬移，封存 commit 尚未建立**。檢視主規格與封存目錄，手動提交封存。接著依回報的提交範圍更新文件。
- **封存已提交，文件未更新**。保留封存 commit。若工作區已有部分文件變更，先檢視並處理。依回報在同一 worktree 執行 `doc-updater --range <A>..<B>`，將 `<A>`、`<B>` 換成涵蓋實作和封存的 Git refs。檢視結果後提交文件變更。這個範圍也會排除 merge commit。
- **文件 commit 失敗**。先用 `git status` 與 `git log -1` 確認實際狀態。若文件仍留在工作區，檢視後手動提交。若結果仍不明，保留現況供判斷。

封存後由使用者接手剩餘步驟。要確認「沒有文件影響」、「有文件需要更新但未更新」及各停點的差異，見 [OpenSpec Commit 工作流程](../workflow/commit.md)。[^commit-skill]

## 相關文件

- [Git Commit Writer 使用手冊](git-commit-writer.md)
- [Doc Updater 使用手冊](doc-updater.md)
- [本機開發四階段流程中的封存與交付](../workflow/local-development.md#04-封存與交付)

[^commit-skill]: [OpenSpec Commit 來源](../../template/common/skills/openspec-commit/SKILL.md)。

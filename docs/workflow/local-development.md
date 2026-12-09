---
type: Playbook
title: 本機開發四階段流程
description: 使用者確認的本機開發流程：開立規格、實作、Review 與修正交接、封存與交付；各階段的呼叫、人工檢核點、停止條件與交接產物。
tags: [workflow, openspec, local-development]
generated: { by: Codex/gpt-6.2-sol, at: 2026-12-02T16:45:30+08:00 }
sources:
  - id: review-skill
    resource: /template/common/skills/change-impl-review/SKILL.md
    title: Change Impl Review
  - id: design-review-skill
    resource: /template/common/skills/change-design-review/SKILL.md
    title: Change Design Review
  - id: commit-skill
    resource: /template/common/skills/openspec-commit/SKILL.md
    title: OpenSpec Commit
---

# 本機開發四階段流程

| 階段 | 輸入 | 操作 | 產出 |
| --- | --- | --- | --- |
| **01 開立規格** | 需求或可重現的問題 | `opsx-branch`、`openspec-ff-change`、確認規格 | Change、分支與實作授權 |
| **02 實作** | 已確認的 Change 與實作授權 | `openspec-apply-change`、`openspec-verify-change` | 本機變更與驗證證據 |
| **03 Review 與修正交接** | Change、受審版本與驗證證據 | `change-impl-review` | 審查結論、證據與待辦 |
| **04 封存與交付** | 已驗收的 Change、乾淨工作區 | `openspec-commit` | 封存 commit，有文件變更時另有文件 commit |

## 01 開立規格

![01 開立規格](diagrams/local-development-define.svg)

1. 釐清需求、影響、驗收條件與未決事項。需要多輪討論時，可使用本機 Work Item。
2. 確認 repo、既有分支與工作區。建立新 Change 前用 `opsx-branch <change-id>` 準備工作分支，再用 `openspec-ff-change` 建立 proposal、design、specs 與 tasks。已有對應 Change 時沿用。
3. 依需要用 `change-design-review` 審查規格。確認範圍及實作授權後，把 Change 與分支交給實作者。[^design-review-skill]

## 02 實作

![02 實作](diagrams/local-development-implement.svg)

1. 確認 Change、分支、實作授權與本輪範圍。
2. 用 `openspec-apply-change` 逐項實作，依專案規範執行 TDD 並更新 tasks。
3. 用 `openspec-verify-change` 與必要測試檢查實作。驗證失敗時修正並重跑。通過後整理本機成果與驗證證據，供下一輪 Review 使用。

## 03 Review 與修正交接

![03 Review 與修正交接](diagrams/local-development-review.svg)

1. 呼叫 `change-impl-review`，指定 Change、受審版本及報告去向。省略 Change 時，只有一個進行中的 Change，或分支與 Change 同名，才由 Skill 自行選定。
2. 固定受審版本，執行完成度檢查、必要測試及審查。完成度或測試未通過時，依 Skill 結束本輪並回報。
3. 交付結論與證據。指定 Work Item 或路徑時寫檔，指定 session 時傳訊，其餘在回覆中交付。[^review-skill]

- **pass** 由使用者完成報告列出的最後驗收後，進入 04。
- **changes-required** 交回 02。實作者修正並回報後，以新版本啟動下一輪。
- **blocked** 補齊證據或環境後重啟 Review。設計缺口交由使用者決定。

每個 pass 都以報告記載的受審版本為準。

### 選用本機交接迴圈

以 `handoff-start` 啟動迴圈。實作者提交後寫 implement 交件單，Stop hook 據此開啟或通知審查者。
審查者以交件單的 head 固定版本，將報告存到 `.agent-handoff/<change-id>/reviews/`，再寫 review 交件單。
需要修正時，hook 會把報告路徑交給實作者。達輪數上限或 blocked 時，hook 會通知你處理。
用該目錄的交件單與 `routing.log` 查進度。安裝、通知設定及重試方式見[交接迴圈操作指南](../../scripts/handoff/README.md)。

## 04 封存與交付

![04 封存與交付](diagrams/local-development-finish.svg)

在實作已提交的工作區執行 [`openspec-commit`](../skills/openspec-commit.md)。收尾期間由同一個寫入者操作。

1. 選定一個未封存的 Change。
2. 檢查工作區乾淨。
3. 同步主規格並封存。
4. 用 `git-commit-writer` 提交封存。
5. 用 `doc-updater --branch <目前分支>` 更新文件，並提供封存路徑。
6. 有文件變更時，用第二個 commit 提交。[^commit-skill]

迴圈審查通過後，若使用預設的 `coding-review-flow`，可執行 `handoff-finish <change-id>` 在分支目前所在的 worktree 單獨開啟 `closer` 角色收尾（不屬於迴圈，不寫交件單也不觸發通知）；若使用 `coding-auto-flow`，則由 Stop hook 自動開啟 `finish` 階段，走完六步後寫 `finish` / `done`（中途停下時寫 `blocked` 並記錄停點）。

收尾停在封存前時，處理原因並恢復乾淨工作區後可重試。封存已搬移時，依現有 commit 與工作區狀態手動補完。
文件步驟停下時，保留封存 commit，再限定範圍更新及提交文件。完整說明見[交接迴圈收尾](../agent-handoff/README.md#4-handoff-finish-branch--單獨開啟收尾角色)。

## GitHub 操作

使用者指定 Issue 或 PR 操作時，直接使用 [repo-issue](../skills/repo-issue.md)、[repo-pr](../skills/repo-pr.md) 或對應的審查 Skill。
GitHub 寫入依當次授權執行。

[^design-review-skill]: [Change Design Review](../../template/common/skills/change-design-review/SKILL.md)。
[^review-skill]: [Change Impl Review](../../template/common/skills/change-impl-review/SKILL.md)。
[^commit-skill]: [OpenSpec Commit](../../template/common/skills/openspec-commit/SKILL.md)。

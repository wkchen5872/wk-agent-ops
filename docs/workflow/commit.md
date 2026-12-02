---
type: Playbook
title: OpenSpec Commit Workflow
description: Archive, documentation, and commit orchestration across Claude, Codex, and Antigravity.
tags: [workflow, openspec, agents]
generated: { by: codex/GPT-6, at: 2026-12-02T12:27:15+08:00 }
sources:
  - id: commit-skill
    resource: /template/common/skills/openspec-commit/SKILL.md
    title: OpenSpec Commit
  - id: doc-updater
    resource: /template/common/skills/doc-updater/SKILL.md
    title: Doc Updater
---

# OpenSpec Commit Workflow

`openspec-commit` 在實作已提交且工作區乾淨時，於本機收尾一個未封存的 Change。這是[本機開發四階段流程](local-development.md)第 04 階段的本地步驟。收尾期間每個 worktree 只由一個寫入者操作。需要 GitHub 協作時，另按 [GitHub 協作整合](../repo-handoff.md) 執行。[^commit-skill]

[六步收尾流程圖（SVG）](../diagrams/local-development-finish.svg)

## 進入方式

所有 provider 共用同一份 project-owned `openspec-commit` skill，但入口保持
provider-specific：

| Provider | 入口 | Adapter 行為 |
|---|---|---|
| Claude Code | `/opsx:commit [change-name]` | `.claude/commands/opsx/commit.md` 透過 Skill tool 委派一次 |
| Antigravity | `/opsx-commit [change-name]` | `.agents/workflows/opsx-commit.md` 啟用 skill 一次；host 不支援 nested activation 時，在目前 context 讀取已安裝的 `SKILL.md` |
| Codex | 直接呼叫 `openspec-commit` | 使用已安裝的 project skill，不建立 command alias |

兩個 adapter 都只傳遞可選的 change name，不自行執行 archive、文件更新或
commit。這些步驟仍由 canonical skill 擁有。

Claude Code 與 Codex 在文件及 commit 階段分別呼叫
`doc-updater-agent`、`git-commit-writer-agent`；若任一 subagent 不存在便停止，
不靜默降級。其他 provider 預設使用 `.agents/skills/` 下同名但沒有
`-agent` 後綴的 portable skills。

## 執行順序

| 步驟 | 行為 |
| --- | --- |
| 1. 選定 Change | `scripts/select-change` 從未封存的 Change 選定一個。未指定且有多個時列出候選，等待使用者指定。找不到未封存的候選時停止。 |
| 2. 檢查工作區 | 同一支腳本檢查後續封存及提交使用的 worktree。若 `CLAUDE_PROJECT_DIR` 無法解析或指向另一個 worktree，先停止。排除被 Git 忽略的檔案後，有未提交內容就列出路徑並停止。需要執行 Git clean filter 或因其他原因無法確認乾淨時，停在封存前並回報原因。 |
| 3. 同步規格並封存 | `openspec-archive-change` 將 delta specs 同步至主規格，再搬移 Change。同步失敗就停下。 |
| 4. 提交封存 | `git-commit-writer` 驗證 `archive_path` 並提交封存及規格變更。 |
| 5. 更新文件 | 以 `git symbolic-ref -q HEAD` 取得目前分支，去掉 `refs/heads/`，傳入 `doc-updater --branch <分支>` 與 `archive_path`。分支含斜線或有同名 tag 時，仍傳完整分支名。 |
| 6. 提交文件 | 有文件變更時，再以 `git-commit-writer` 建立文件 commit。 |

兩次提交都傳相同的 `change_id`、`archive_path`。`openspec-commit` 選出已確認直接處理的 Issue 或 PR，再以 `refs` 傳給 writer。兩次都省略 `paths`，writer 以 `git add -A` 暫存各步驟產生的全部變更。封存提交因此涵蓋同步後的主規格。回報透過 `git show --name-status --format= <sha>` 列出每個 commit 的完整 repo 相對路徑。獨立使用 writer 時可指定路徑。[^commit-skill] [指定提交範圍](../skills/git-commit-writer.md#指定提交範圍)

兩次提交都由 writer 依已核實的推送目的地排版 `Refs:`。目的地無法核實時，保留完整 URL。
執行提交的 agent 以自己的工具與提交當下已知的模型呼叫 `git-commit-writer` 的 `scripts/trailer`。輸出原樣接在 `Refs:`（若有）之後。模型仍未知時只留工具署名，並回報省略模型行。[署名腳本用法](../skills/git-commit-writer.md#產生署名-trailer)

### 讀取文件更新結果

`doc-updater` 檢視目前分支相對預設 base `main` 的提交範圍，使用非 merge commit，涵蓋標題未帶 Change ID 的實作提交。[^doc-updater]

| 文件步驟結果 | 收尾結果 |
| --- | --- |
| 完成且有文件變更 | 提交文件，回報 SHA 與路徑。 |
| 已檢視且沒有文件影響 | 跳過文件 commit，回報分支、base 與檢視的 commit 數。 |
| 有受影響的文件且全部被略過 | 跳過文件 commit，回報「有文件需要更新但未更新」，列出被略過的文件和原因。 |
| 無法判定範圍或更新停下 | 保留封存 commit，回報「文件未更新」、原因、封存 SHA 及手動續作方式。有殘留變更時列出路徑。 |

各結果都保留 `doc-updater` 回報的被排除 merge commit 與被略過的文件。merge commit 帶進來的變更不在檢視範圍內。[^commit-skill][^doc-updater]

## Provider 邊界

OpenSpec CLI 產生的原生 action 與 wk-agent-ops 安裝的 portable workflow 是
兩個不同邊界。

### OpenSpec CLI 原生 archive action

所有 Provider 均透過專案已安裝之通用 skill 執行封存，不另外建立特定 slash command 或 workflow alias：

| Provider | 通用 skill | 執行方式 |
|---|---|---|
| Claude Code | `.agents/skills/openspec-archive-change/`（`.claude/skills/` symlink） | `/openspec-archive-change` 或自然語言觸發 |
| Codex | `.agents/skills/openspec-archive-change/` | 直接呼叫 `openspec-archive-change` |
| Antigravity | `.agents/skills/openspec-archive-change/` | `/openspec-archive-change` 或自然語言觸發 |

`apply`、`archive`、`bulk-archive`、`continue` 是 OpenSpec 概念 action；在本專案中
統一使用 portable skill（如 `openspec-apply-change`、`openspec-archive-change` 等）。
唯一的專用 slash command 與 workflow alias 保留給收尾協調整合的 `commit`（即 `/opsx:commit` 與 `/opsx-commit`）。

### wk-agent-ops portable workflow

`scripts/skills/install.sh` 只產生：

| Template source | Installed target |
|---|---|
| `template/common/skills/*` | `.claude/skills/*`、`.agents/skills/*` |
| `template/common/.claude/commands/` | `.claude/commands/`（包含 `opsx/commit.md`、`notify-setup.md`） |
| `template/common/.agents/workflows/opsx-commit.md` | `.agents/workflows/opsx-commit.md` |
| `template/common/.codex/agents/*.toml` | `.codex/agents/*.toml` |

Installer 對 `.codex/` 的管理只限於 project-owned `.codex/agents/`；不產生
單數 `.agent/`，也不修改 OpenSpec provider setup 管理的 `.codex/skills/`。

## 停點與手動續作

| 停點 | 接手方式 |
| --- | --- |
| 尚未封存 | 排除原因。以 `git status` 確認工作區乾淨後，重新執行 `openspec-commit <change-id>`。 |
| 已搬移封存，尚未提交 | 檢視封存路徑與規格變更，手動提交封存，再處理文件。 |
| 封存已提交，步驟 5 停下 | 保留封存 commit。detached HEAD、在 base 分支執行或 `doc-updater` 回傳 `status=none` 都是可能的停點。先處理殘留文件變更，再用明確範圍更新文件。 |
| 文件 commit 失敗 | 檢視工作區，手動提交文件。 |

寫入結果不明時，先用 `git status` 與 `git log -1` 查證，依實際狀態回報停點。封存後由使用者接手。手動更新文件時，在同一 worktree 執行 `doc-updater --range <A>..<B>`，將 `<A>`、`<B>` 換成涵蓋實作和封存的 Git refs。檢視差異後提交文件變更。這個範圍也會排除 merge commit。[^commit-skill][^doc-updater]

## 相關文件

- [多 Agent 協作工作流](/docs/workflow/guide.md)
- [本機開發四階段流程](/docs/workflow/local-development.md)
- [Doc Updater](/docs/skills/doc-updater.md)
- [Git Commit Writer](/docs/skills/git-commit-writer.md)

[^commit-skill]: [OpenSpec Commit 來源](../../template/common/skills/openspec-commit/SKILL.md)。
[^doc-updater]: [Doc Updater 來源](../../template/common/skills/doc-updater/SKILL.md)。

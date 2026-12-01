---
type: Playbook
title: Doc Updater
description: Update repository documentation for an explicit committed Git scope.
tags: [skills, documentation, git]
timestamp: 2026-07-30T00:00:00+08:00
---

# doc-updater

`doc-updater` 從指定的 Git commit 範圍找出受影響的文件，再依已提交的
`HEAD` 更新內容。預設盤點 `docs/` 以及根目錄的 `README.md`、`AGENTS.md`。
文件變更留在工作區供你審閱。

## 1. 確認安裝與工作目錄

在要更新文件的 Git repository 根目錄執行。若是從舊版升級，用
[wk-agent-ops 安裝腳本](../../scripts/skills/install.sh) 指定該 repository 重跑
common profile。各入口使用同一份 skill 流程。

| 工具 | 入口 |
| --- | --- |
| Claude Code | `/doc-updater` 或 `@"doc-updater-agent"` |
| Codex | `$doc-updater` 或委派 `doc-updater-agent` |
| Antigravity 及其他支援 project skill 的工具 | 呼叫已安裝的 `doc-updater` skill |

## 2. 指定一種範圍

先提交要寫入文件的程式變更。用適合目前歷史的一種範圍呼叫 skill。

| 輸入 | 範圍 |
| --- | --- |
| `--change add-export` | 從 `HEAD` 可達、Conventional Commit scope 恰為 `add-export` 的非 merge commit。適合分散於多個 commit 的變更。 |
| `--branch feature/add-export` | 以 `main` 為預設 base，從分岔點取至分支頂端。可加 `--base release`。 |
| `--range A..B` | 從 A 之後到 B。A 必須是 B 的祖先。可用 SHA 或可解析的 Git ref。 |

例如，在 Claude Code 以 `/doc-updater --change add-export` 呼叫，或在 Codex
用 `$doc-updater --range HEAD~3..HEAD`。文件放在其他目錄時加上
`docs_dir=documentation/`，根目錄的兩個入口文件仍會一起盤點。

遠端分支只查 `git remote` 所列遠端的預設 `refs/remotes/<remote>/<name>`，
自訂 fetch refspec 與遠端名稱互為路徑前綴造成的 ref 重疊屬於已知限制。

branch 與 range 的終點必須已在當前 `HEAD` 的歷史中。未合併的分支可在自己的
checkout 上執行。以 merge commit 合併且分支仍存在時，resolver 會從指定 base 的
first-parent 歷史找合併點，並列出該 merge。範圍內的 merge 也會列出，其整合改動
不參與文件影響分析。分支以 fast-forward 或 squash 合併、已刪除，或存在多個可能
的合併點時，可以改給明確的 commit range。

### 先預覽 Git 範圍

從目標 repository 根目錄執行以下命令。Claude Code 安裝位置可改用
`.claude/skills/doc-updater/scripts/resolve-range`。

```bash
.agents/skills/doc-updater/scripts/resolve-range --range 'HEAD~3..HEAD'
```

成功時會看到 `status=resolved`、來源、適用的 base 與 head、`commit=` 清單和
`path=`。每個 `path=` 會標明在 `HEAD` 存在或已移除。`dirty=` 表示該路徑另有
未提交修改，skill 仍以 `HEAD` 為準。這支腳本只預覽範圍，退出碼為 `0`（已解析）、
`3`（`status=none`，請查看 `reason=`）或 `64`（參數錯誤）。
預覽時停用 Git 自訂 clean filter。若工作區使用 filter 轉換過的檔案，resolver 可能
回報 `dirty=`，文件仍以 `HEAD` 的內容為準。

## 3. 檢查文件變更與回報

Skill 會先找 repository 的文件規範，再按既有的文件結構找候選項目。它可以新增
文件、更新過時的章節與圖稿、刪除主題已移除的文件，並修正可編輯的索引與連結。
若沒有明文規範，沿用同類文件的格式。

若任何合格的目標文件有未提交修改，skill 會列出目標並在編輯前停止。請先整理
這些修改，再用同個範圍重跑。狀態檢查排除 `assume-unchanged` 或 `skip-worktree`
隱藏的修改、submodule 內部修改，以及被忽略的檔案。若是受管理或解析後越界的
路徑，skill 會跳過該路徑，並列出仍指向搬移或已刪除文件的連結。

完成後看 `git status --short`，再用 `git diff` 檢視已追蹤文件並開啟新建的文件。
回報會列出範圍與 commit、採用的規範、各檔案及理由、剩餘連結，以及執行與未執行
的檢查。確認後由你決定何時提交。

## 選填的封存上下文

工作流可傳入 `change_id` 與 `archive_path`。沒有別種範圍時，
`change_id` 用作 change 名稱。Skill 會在挑選文件前驗證封存路徑並讀取 proposal
與可用的 delta specs，實作敘述則以範圍內的 commit 和 `HEAD` 為依據。

[Skill 範本](../../template/common/skills/doc-updater/SKILL.md) ·
[Claude Code agent 範本](../../template/common/.claude/agents/doc-updater-agent.md) ·
[Codex agent 範本](../../template/common/.codex/agents/doc-updater-agent.toml)

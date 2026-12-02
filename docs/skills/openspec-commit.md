---
type: Playbook
title: OpenSpec Commit 操作指南
description: 在乾淨的工作區執行 openspec-commit 六步本地收尾：同步規格並提交封存，再依分支更新與提交文件。
tags: [skills, openspec, git, commit]
generated: { by: Antigravity/Gemini 4 Hydrogen, at: 2026-12-02T14:57:00+08:00 }
sources:
  - id: commit-skill
    resource: /template/common/skills/openspec-commit/SKILL.md
    title: OpenSpec Commit
  - id: doc-updater
    resource: /template/common/skills/doc-updater/SKILL.md
    title: Doc Updater
---

# OpenSpec Commit 操作指南

`openspec-commit` 在實作已提交且工作區乾淨時，於本機完成一個未封存 OpenSpec Change 的收尾。這是[本機開發四階段流程](../workflow/local-development.md#04-封存與交付)第 04 階段的本地步驟；收尾期間同一個 worktree 只允許一個寫入者。[^commit-skill]

> [!IMPORTANT]
> 本工作流程**只做本機 commit，不執行 `push`，也不讀取或寫入任何 PR／Issue**（即使請求中一併要求，也會先完成本地收尾，再請你另依授權改用 [repo-pr](repo-pr.md) 或 [repo-issue](repo-issue.md)）。

![openspec-commit 六步收尾流程](../workflow/diagrams/local-development-finish.svg)
*圖 1：`openspec-commit` 六步本地收尾流程與停點（[SVG 原稿](../workflow/diagrams/local-development-finish.svg)）。*

---

## 1. 在 Change 的工作區收尾

1. 在 Change 的 Git worktree 根目錄啟動 Agent。確認實作與適用的驗證已完成、實作也已提交；執行 `git status --short` 預期沒有輸出。
2. 輸入對應工具的觸發入口（以實際 Change ID 替換 `<change-id>`；省略名稱時，若只有一個未封存 Change 會自動選用，多個則列出候選）：

   | Provider | 入口 | Adapter 行為 |
   |---|---|---|
   | **Claude Code** | `/opsx:commit [change-id]` | `.claude/commands/opsx/commit.md` 透過 Skill tool 委派一次 |
   | **Antigravity** | `/opsx-commit [change-id]` | `.agents/workflows/opsx-commit.md` 啟用 skill 一次；不支援 nested activation 時直接於當前 context 讀取 `SKILL.md` |
   | **Codex** | `執行 openspec-commit [change-id]` | 直接呼叫 project skill，不建立 command alias |

3. 檢視回報中的封存路徑、規格同步結果與各 commit SHA，並用 `git show --name-status --format= <sha>` 核對每個 commit 的完整 repo 相對路徑。[^commit-skill]

---

## 2. 六步執行順序

| 步驟 | 行為 |
|---|---|
| **1. 選定 Change** | `scripts/select-change` 從未封存的 Change 選定一個；未指定且有多個時列出候選等待指定；找不到時停止。 |
| **2. 檢查工作區** | 同一支腳本檢查目標 worktree（若 `CLAUDE_PROJECT_DIR` 指向其他 worktree 則先停止）。排除 Git 忽略檔案後，有未提交內容即列出路徑並停止；遇到需執行 clean filter 或無法確認乾淨時亦停止。 |
| **3. 同步規格並封存** | `scripts/archive-change` 確認任務全部完成後執行 `openspec archive <change-id> -y --json`，由 CLI 同步 delta specs 並搬移 Change，從輸出取得 `archive_path` 與同步結果（`synced`、`already-synced` 或 `none`）。任務未完成、CLI 失敗或無法確認同步時，在任何 commit 前停下；agent 不自行改寫主規格，也不使用 `--skip-specs`、`--no-validate`。 |
| **4. 提交封存** | 呼叫 `git-commit-writer` 驗證 `archive_path` 並提交封存及規格變更。 |
| **5. 更新文件** | 以 `git symbolic-ref -q HEAD` 取得目前分支（去掉 `refs/heads/`），傳入 `doc-updater --branch <分支>` 與 `archive_path`（分支含斜線或同名 tag 時仍傳完整分支名）。 |
| **6. 提交文件** | 有文件變更時，再呼叫 `git-commit-writer` 建立獨立的文件 commit。 |

- Claude Code 與 Codex 在步驟 4–6 分別呼叫 `doc-updater-agent` 與 `git-commit-writer-agent`（缺少時停止、不靜默降級）；其他工具使用 `.agents/skills/` 下的同名 portable skills。
- 封存與文件提交都把 `change_id` 和 `archive_path` 傳給 writer。有已確認的 Issue 或 PR 時，再以 `refs` 傳入完整 URL。兩次都由 writer 依已核實的推送目的地決定哪些網址可以縮寫。兩次提交都省略 `paths`，由 writer 提交各步驟產生的全部變更。因此流程一開始需要乾淨的工作區，封存提交也才能包含同步後的主規格。[^commit-skill]
- 執行提交的 agent 用自己的工具與提交當下已知的模型執行署名腳本，將輸出接在 `Refs:`（若有）之後。模型未知時只留工具署名，並回報省略模型行。[署名腳本用法](git-commit-writer.md#產生署名-trailer)

### 讀取文件更新結果

`doc-updater` 預設檢視目前分支相對於 `main` 的非 merge commit 範圍（涵蓋標題未帶 Change ID 的實作提交；merge commit 帶進來的變更不在檢視範圍內）：[^doc-updater]

| 文件步驟結果 | 收尾結果 |
|---|---|
| 完成且有文件變更 | 建立文件 commit，回報 SHA 與完整路徑。 |
| 已檢視且沒有文件影響 | 跳過步驟 6，回報分支、base 與檢視的 commit 數。 |
| 有受影響文件且全部被略過 | 跳過步驟 6，回報「有文件需要更新但未更新」，列出被略過的文件與原因。 |
| 無法判定範圍或更新停下 | 保留封存 commit，回報「文件未更新」、原因、封存 SHA 及手動續作方式（有殘留變更時列出路徑）。 |

---

## 3. 收尾停下與手動續作

| 停點 | 處理與接手方式 |
|---|---|
| **專案設定指向另一個 worktree** | 從要收尾的 worktree 根目錄啟動，並確認 `CLAUDE_PROJECT_DIR` 指向同一個 worktree。 |
| **工作區有未提交變更** | 依回報處理各檔案，以 `git status` 確認乾淨後重新執行 `openspec-commit <change-id>`。 |
| **無法確認工作區乾淨** | 查看 selector 的 Git 診斷（如 clean filter 或缺少屬性物件），處理後讓 selector 能以本機資料確認乾淨再試。 |
| **封存已搬移，尚未提交** | 檢視主規格與封存目錄，手動提交封存，再手動執行文件更新。 |
| **封存已提交，步驟 5 停下** | 保留封存 commit（常見於 detached HEAD、在 base 分支執行或 `doc-updater` 回傳 `status=none`）。先檢視並處理工作區殘留變更，再於同一 worktree 執行 `doc-updater --range <A>..<B>`（將 `<A>`、`<B>` 換成涵蓋實作與封存的 Git refs；排除 merge commit），檢視差異後提交。 |
| **文件 commit 失敗** | 先用 `git status` 與 `git log -1` 查證實際狀態；若文件仍留在工作區，檢視後手動提交；結果不明則保留現況供判斷。 |

---

## 4. Provider 邊界

OpenSpec CLI 產生的通用 skill（如 `openspec-archive-change`）與 `wk-agent-ops` 安裝的收尾入口為兩個獨立邊界，收尾流程不呼叫這些 skill：`apply`、`archive`、`bulk-archive`、`continue` 統一使用已安裝的 portable skills；唯一的專用 slash command 與 workflow alias 保留給收尾協調入口（`/opsx:commit` 與 `/opsx-commit`）。

`scripts/skills/install.sh` 僅管理 `template/common/skills/*`、`template/common/.claude/commands/`（含 `opsx/commit.md`、`notify-setup.md`）、`template/common/.agents/workflows/opsx-commit.md` 與 `template/common/.codex/agents/*.toml`，不修改 `.codex/config.toml`、`.codex/skills/` 或單數 `.agent/`。

---

## 相關文件

- [本機開發四階段流程 — 04 封存與交付](../workflow/local-development.md#04-封存與交付)
- [多 Agent 協作工作流](../workflow/guide.md)
- [Git Commit Writer 使用手冊](git-commit-writer.md)
- [Doc Updater 使用手冊](doc-updater.md)

[^commit-skill]: [OpenSpec Commit 來源](../../template/common/skills/openspec-commit/SKILL.md)。
[^doc-updater]: [Doc Updater 來源](../../template/common/skills/doc-updater/SKILL.md)。

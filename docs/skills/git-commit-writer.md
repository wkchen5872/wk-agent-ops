---
type: Playbook
title: Git Commit Writer
description: Stage a completed worktree and create one Conventional Commits commit.
tags: [skills, git, commits]
generated: { by: codex/GPT-5, at: 2026-11-22T23:23:18+08:00 }
sources:
  - id: commit-skill
    resource: /template/common/skills/git-commit-writer/SKILL.md
    title: Git Commit Writer Skill
---

# Git Commit Writer

`git-commit-writer` 是一個專門用來生成符合 [Conventional Commits](https://www.conventionalcommits.org/) 規範之 Git commit 的自動化工具。它可以作為 `openspec-commit` 流程的一部分自動被呼叫，也可以由開發者獨立手動觸發。

---

## 核心功能

1. **精確 Context 優先**：若由 `openspec-commit` 呼叫，會直接接收並使用 `archive_path` 與 `change_id`；若為獨立呼叫，則依當前分支與 staged 變更自動關聯。
2. **自動推斷 Commit Type**：根據 `git diff` 內容自動判斷變更性質（`feat`, `fix`, `docs`, `refactor`, `chore`, `test`）。
3. **高品質 Subject 與 Body**：從 proposal 或實際變更內容推導「為什麼改 (Why)」與「改了什麼 (What)」；呼叫端也可提供未超過 72 字元的 `subject` 原樣保留標題。
4. **透明的協作標註**：
   - `Co-Authored-By`: 自動標註執行的 AI 工具與對應 email（如 Claude Code 或 Codex）。
   - `AI-Assisted-By`: 記錄協作的 AI 模型名稱。
   - `Committed-By`: 僅在委派的提交 agent 實際建立 commit 時，記錄該 agent 與其模型。
   - `Refs`: 自動帶入本次工作直接處理且已確認的 GitHub Issue 或 PR 編號（如 `Refs: #19`）。
5. **完整 Staging 防護**：自動執行 `git add -A`，若無任何變更則安全停止；若觸發 pre-commit hook 格式化檔案，會重新 staging 後再完成提交。
6. **即刻執行**：生成符合規範的訊息後直接執行 `git commit`，不需開發者反覆手動確認。

---

## 運作流程

```text
               ┌────────────────────────┐
               │ 呼叫 git-commit-writer │
               └───────────┬────────────┘
                           │
             ┌─────────────┴─────────────┐
             ▼                           ▼
    [由 openspec-commit 呼叫]        [手動獨立呼叫]
    接收精確 archive_path         自動偵測當前分支與變更
             │                           │
             └─────────────┬─────────────┘
                           ▼
                  執行 git add -A
                           │
                           ▼
                 Staged diff 是否為空？
                 ├─ 是 ──► 停止（Nothing to commit）
                 └─ 否
                           │
                           ▼
             推斷 commit type, subject, body
             並附加 Refs 與 AI 協作標籤
                           │
                           ▼
                    執行 git commit
                           │
                           ▼
                  Pre-commit hook 檢查
                 ├─ 失敗 ──► 修正後重新 git add -A 並重試
                 └─ 通過
                           │
                           ▼
             完成提交，回傳 commit hash 與主旨
```

---

## Commit 格式規範

### 1. 帶有 OpenSpec Context（標準開發流程）
```text
<type>(<change-id>): <subject>

<body>

Refs: #19
Co-Authored-By: Claude Code <noreply@anthropic.com>
AI-Assisted-By: Claude 3.7 Sonnet
```

### 2. 無 OpenSpec Context（一般獨立提交）
```text
<type>: <subject>

<body>

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: GPT-6
```

### 3. 在 Pi root session 中提交
```text
<type>: <subject>

<body>

Co-Authored-By: Pi
AI-Assisted-By: claude-opus-5-5
```

### 4. 委派的提交 agent
委派給 Claude Code 或 Codex 的 `git-commit-writer-agent` 時，根 session 的
`Co-Authored-By` 與 `AI-Assisted-By` 保持不變，並在其後記錄實際提交的 agent。
Pi 只有在 subagent 執行 portable skill 時才使用相同規則；root session 不加這一行。[^commit-skill]

```text
Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: gpt-6.1-terra
Committed-By: git-commit-writer-agent (gpt-5.6-luna)
```

提供 `subject` 時會原樣作為 commit 標題；空字串或超過 72 字元時，writer 會回報並改用自動產生的標題。[^commit-skill]

### Trailer 標籤說明
- **Refs**：直接處理的 Issue 或 PR 編號（同 repo 寫 `#N`，跨 repo 寫完整網址）。
- **Co-Authored-By**：目前已驗證支援 `Claude Code <noreply@anthropic.com>` 與 `Codex <noreply@openai.com>`；Pi 寫成 `Co-Authored-By: Pi`，不附 email。
- **AI-Assisted-By**：記錄本次協作的核心模型名稱（如 `GPT-6` 或 `Claude 3.7 Sonnet`）。模型名稱不從環境變數推定，唯一例外是 Pi root session（`PI_CODING_AGENT=true` 且沒有 `PI_SUBAGENT_PARENT_SESSION`）：Pi 不在 prompt 中寫出模型，而是在每個 shell 指令注入 `PI_MODEL`，所以沒有使用者或呼叫端提供的名稱時，writer 讀 commit 當下的 `PI_MODEL`，原樣記錄模型 ID、不加 provider；`/model` 換模型後記錄新模型，空值視為未知。Pi subagent 的 `PI_MODEL` 是 subagent 自己的模型，不使用；Claude Code、Codex 等其他工具即使環境中有 `PI_MODEL` 也不使用。
- **Committed-By**：只出現在委派提交，位在署名各行之後；模型取提交 agent 自己的 runtime 或定義，絕不取 root session 的 `assisting_model`。不知道模型時只保留 agent 名稱並回報，不阻擋提交。[^commit-skill]

順序固定為 `Refs:`（有確認的引用才寫）、署名各行、`Committed-By`（只有委派時，一行）。commit、Issue、PR 用同一份署名規則，
`git-commit-writer`、`repo-issue`、`repo-pr` 三個 Skill 各有一份逐位元相同的「Attribution trailer」區塊。

### 用 `docs/agent-trailers.md` 調整署名

repo 可以新增並自行維護 `docs/agent-trailers.md`（進 git；installer 不建立也不覆寫它）。檔案是一般 Markdown，只能有一個
fenced code block，該區塊就是範本，例如：

````markdown
```text
Co-Authored-By: {tool} {email}
AI-Assisted-By: {model}
Team: platform
```
````

限制：

- 只能調整行序、決定 `Co-Authored-By` 帶不帶 email（`{tool} {email}` 或 `{tool}`）、加固定文字的 `Key: value` 行。
- `Co-Authored-By` 與 `AI-Assisted-By` 各恰好一行，值不能寫死；佔位符只有 `{tool}`、`{email}`、`{model}`。
- 不能用保留的 key（不分大小寫）：`Committed-By`、`Refs`、`Closes`、`Fixes`、`Resolves`、`SESSION-ID`、`XIRP-SESSION-ID`、`Posted-By`。
- 固定文字不能含本機絕對路徑、hostname、credential、Session 識別碼，也不能把關閉用語和 Issue／PR 引用寫在一起（例如 `Note: Fixes #19`）。
- 只對這個 checkout 自己的 repo 生效（PR 的 base 或 head 是它就算）；對別的 repo 寫入時用預設，也不透過網路讀別的 repo 的範本。
- 範本不合格或讀不到時，只有署名退回預設兩行並回報原因，commit 或貼文照常完成。

---

## Type 推斷原則

| 變更性質 | Type | 適用情境範例 |
| :--- | :--- | :--- |
| **新功能 / 新能力** | `feat` | 新增資料來源、新工具、新 Skill、新功能 |
| **修復錯誤** | `fix` | 修正解析邏輯、修復 Bug、修正型別錯誤 |
| **重構** | `refactor` | 結構調整、不改變對外行為的程式碼優化 |
| **文件** | `docs` | 僅修改 `docs/`、`README.md` 或註解 |
| **維護 / 設定** | `chore` | 修改 `.gitignore`、更新 dependencies、調整安裝腳本 |
| **測試** | `test` | 新增或更新測試案例、測試腳本 |

---

## 獨立使用方式（新人 Step-by-Step）

當你已經手動完成開發，想要快速產生標準 commit 時：

### 步驟 1：確認工作區狀態
先透過 `git status` 確認你的程式碼已完成且工作區處於欲提交狀態。

### 步驟 2：呼叫 Agent 或 Skill
- **在 Claude Code 中**：
  ```text
  @"git-commit-writer-agent"
  ```
- **在 Codex 中**：
  直接輸入指令呼叫 `git-commit-writer`。
- **在其他支援 Project Skill 的環境中**：
  呼叫 `/git-commit-writer`。

### 步驟 3：檢視提交結果
工具會自動暫存變更、分析變更內容、產生合規的 Conventional Commit 訊息並完成提交。最後會輸出產生的 commit hash 與主旨供你核對。

> [!TIP]
> 如果你的變更屬於完整的 OpenSpec 規格流程，建議使用 [`openspec-commit`](/docs/skills/openspec-commit.md)，它會自動串聯 Change 封存、文件更新與此提交工具。

---

## 相關組件與原始碼

- **Skill 定義**：`template/common/skills/git-commit-writer/SKILL.md`
- **Claude Agent**：`template/common/.claude/agents/git-commit-writer-agent.md`
- **Codex Agent**：`template/common/.codex/agents/git-commit-writer-agent.toml`
- **安裝目標**：`.claude/skills/git-commit-writer/` 與 `.agents/skills/git-commit-writer/`
- **上層工作流**：[OpenSpec Commit 操作指南](/docs/skills/openspec-commit.md)

[^commit-skill]: [Git Commit Writer Skill](/template/common/skills/git-commit-writer/SKILL.md)

---
type: Playbook
title: Git Commit Writer
description: Create one Conventional Commits commit for specified paths or the whole worktree.
tags: [skills, git, commits]
generated: { by: codex/GPT-6, at: 2026-12-02T12:27:15+08:00 }
sources:
  - id: commit-skill
    resource: /template/common/skills/git-commit-writer/SKILL.md
    title: Git Commit Writer Skill
---

# Git Commit Writer

用 `git-commit-writer` 建立一個本機 Conventional Commits commit。從要提交的
Git worktree 根目錄啟動 agent，再呼叫 Skill。
在 Claude Code 可輸入 `/git-commit-writer`，在 Codex 可說「用 git-commit-writer 提交」。
Claude Code 和 Codex 也可透過 `git-commit-writer-agent` 委派執行。[^commit-skill]

## 指定提交範圍

輸入「用 git-commit-writer 幫我 commit `docs/` 目錄」。
Skill 將範圍解析為 `paths=docs/`。在 worktree 根目錄，對應的 Git 指令為：

```bash
GIT_LITERAL_PATHSPECS=1 git add -A -- docs/
GIT_LITERAL_PATHSPECS=1 git diff --cached -- docs/
GIT_LITERAL_PATHSPECS=1 git commit --cleanup=verbatim -m "<message>" -- docs/
git show --name-only --format= HEAD
```

`<message>` 由 Skill 依 diff 產生，包含主旨、內文與署名。Writer 將自己的暫存與
提交命令限定在 `docs/`。Git hooks 與 `.gitattributes` drivers 依 repo 設定照常
執行，可能改動其他檔案或讓它們進入 commit。

提交後，writer 比對實際的檔案清單，逐一點名範圍外已提交的路徑，並保留該 commit
供你處理。一般 pre-commit 檢查失敗時，先修正範圍內的問題，再用同一組路徑重新
暫存並重試。[^commit-skill]

也可以指定單一檔案、多個路徑、尚未封存的 Change，或本 session 剛完成的修改。
當請求的範圍無法解析時，Skill 會詢問。受委派的 agent 會停下並回報呼叫端。
省略範圍時，writer 以 `git add -A` 提交整個工作區的變更。[^commit-skill]

## 選用輸入

| 輸入 | 用途 |
| --- | --- |
| `paths` | 一個或多個 repo 相對路徑。省略時提交全部變更。 |
| `change_id` | 指定標題的 scope。提交尚未封存的 `add-export` 規格時，可傳 `paths=openspec/changes/add-export/` 與 `change_id=add-export`。 |
| `archive_path` | 指定已存在的封存目錄，須搭配 `change_id`。 |
| `refs` | 呼叫端已確認的 `#N` 或 Issue、PR 完整網址。 |
| `subject` | 直接用作標題。空字串或超過 72 字元時，回報並依 diff 產生標題。 |

Scope 優先使用 `change_id`，其次使用分支恰為 `feature/<名稱>` 時的名稱。
兩者皆無時使用 `<type>: <subject>`。writer 依暫存 diff 選擇 type，並在對應的
`proposal.md` 存在時讀取意圖。完成後核對回報的 hash、標題及檔案清單。[^commit-skill]

## 產生署名 trailer

`git-commit-writer`、`repo-issue`、`repo-pr` 各附一份相同的 `scripts/trailer`。寫入者用 `--tool` 傳自己的工具名稱，用 `--model` 傳自己在寫入當下已知的模型名稱或 ID。沒有較新的模型資訊時，可用啟動器告知的自身模型。若 agent 定義使用 `haiku` 等別名，採用執行環境已知的完整模型 ID。[^commit-skill]

在 `wk-agent-ops` 根目錄執行以下範例。腳本只把署名印到標準輸出。使用安裝版時，從對應 Skill 的目錄執行 `./scripts/trailer`。

```bash
template/common/skills/git-commit-writer/scripts/trailer --tool "Claude Code" --model "Claude Opus 5.5"
```

```text
Co-Authored-By: Claude Code <noreply@anthropic.com>
AI-Assisted-By: Claude Opus 5.5
```

`Co-Authored-By` 為 Claude Code 與 Codex 附上對應的 email，其他工具只列名稱。模型未知時省略 `--model`。在 Pi 中，`PI_CODING_AGENT=true` 時腳本會取該 session 的 `PI_MODEL`。其他環境忽略此變數。

```bash
PI_CODING_AGENT=true PI_MODEL=claude-opus-5-5 template/common/skills/git-commit-writer/scripts/trailer --tool Pi
```

```text
Co-Authored-By: Pi
AI-Assisted-By: claude-opus-5-5
```

模型仍未知時，腳本只輸出 `Co-Authored-By`。寫入者照常提交並回報省略 `AI-Assisted-By`。

呼叫端提供 `refs` 時，writer 在署名的前一行寫入 `Refs:`。只有與已核實推送目的地
同 repo 的網址可縮成 `#N`。例如 origin 從 `upstream/project` fetch、往
`me/project` push 時，保留 upstream 的完整 Issue URL。目的地無法核實時，保留所有
有效的完整網址，省略裸 `#N` 並回報。可用 `git remote get-url --push --all origin`
檢查 origin 的推送網址。[^commit-skill]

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

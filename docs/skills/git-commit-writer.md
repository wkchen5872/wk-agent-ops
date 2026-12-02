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
Git worktree 根目錄啟動 agent，先用 `git --no-optional-locks status --short` 確認變更，再呼叫 Skill。
在 Claude Code 可輸入 `/git-commit-writer`，在 Codex 可說「用 git-commit-writer 提交」。
Claude Code 和 Codex 也可透過 `git-commit-writer-agent` 委派執行。[^commit-skill]

## 指定提交範圍

輸入「用 git-commit-writer 幫我 commit `docs/` 目錄」。
Skill 將範圍解析為 `paths=docs/`。在 worktree 根目錄，對應的 Git 指令為：

```bash
.agents/skills/git-commit-writer/scripts/commit-scoped --stage -- docs/
GIT_LITERAL_PATHSPECS=1 git diff --cached -- docs/
.agents/skills/git-commit-writer/scripts/commit-scoped "<message>" -- docs/
```

`<message>` 由 Skill 依 diff 產生，包含主旨、內文與署名。`docs/` 外的已暫存
變更保留在暫存區。用 `git show --name-status --format= HEAD` 核對提交路徑，
用 `git diff --cached --name-only` 查看仍在暫存區的檔案。Claude Code 可用
`.claude/skills/git-commit-writer/scripts/commit-scoped`。

Helper 以 Git 原本的設定執行檔案式與設定式 hooks。有啟用的 hooks 時，需從可啟用
macOS `sandbox-exec` 的環境執行。寫入保護允許 hook 修改選取的路徑，並阻止它
寫入範圍外工作樹。範圍內已有硬連結檔案、或無法啟用工作樹寫入保護時，helper
會在執行受影響的 Git 操作前停止。

若暫時 index 被 hook 加入範圍外變更，helper 會在建立 commit 前停止，並保留原有
的範圍外暫存。若是一般 pre-commit 檢查失敗，先修正範圍內的問題，再以同一組路徑
重新暫存和重試。[^commit-skill]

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

## 相關文件

- [OpenSpec Commit 工作流程](/docs/workflow/commit.md)
- [Git Commit Writer Skill](/template/common/skills/git-commit-writer/SKILL.md)
- [Claude Agent](/template/common/.claude/agents/git-commit-writer-agent.md)
- [Codex Agent](/template/common/.codex/agents/git-commit-writer-agent.toml)

[^commit-skill]: [Git Commit Writer Skill](/template/common/skills/git-commit-writer/SKILL.md)

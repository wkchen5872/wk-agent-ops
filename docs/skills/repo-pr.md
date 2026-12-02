---
type: Playbook
title: GitHub PR 操作指南
description: 使用 repo-pr 技能建立 Draft PR、更新說明、回覆審查留言或關閉 PR。
tags: [skills, github, pr, handoff]
generated: { by: codex/GPT-5, at: 2026-12-01T08:58:21+08:00 }
sources:
  - id: pr-close-reporting
    resource: /template/common/skills/repo-pr/references/closing-eligibility.md
    title: repo-pr 合併後關票回報規則
---

# GitHub PR 操作指南

`repo-pr` 是管理 GitHub Pull Request 生命週期的薄封裝工具。它負責建立 Draft PR、更新 PR 說明內容、發布 Review 審查與修復回覆，以及在不 merge 的情況下正常關閉 PR。

共用外框、目標與工具順序、寫入確認層級與署名規則由 `SKILL.md` 持有，四個操作按需讀取各自參考檔（`references/create.md`、`references/update.md`、`references/reply.md`、`references/close.md`），條件式規則放在 `references/closing-eligibility.md` 與 `references/approval-records.md`，完整範例見 `references/examples.md`。直接呼叫與委派 `repo-pr-agent` 共用同一路由。

---

## 支援的操作

```text
               ┌────────────────────────┐
               │       repo-pr        │
               └───┬───┬────────┬───┬───┘
                   │   │        │   │
        ┌──────────┘   │        │   └──────────┐
        ▼              ▼        ▼              ▼
    [create]       [update]  [reply]        [close]
  檢查/commit/push  更新 PR   回覆審查/修正   發布結案留言
  建立 Draft PR     本文說明  發表進度摘要    關閉 PR (不 merge)
  (唯一會寫 Git)
```

| 操作 | 觸發需求 | 授權後的行為 |
|---|---|---|
| **create** | 欲開立的分支變更與相關素材 | 執行必要檢查 → 建立限定範圍的 commit → 正常 push → **開立 Draft PR**（或沿用已存在的 PR） |
| **update** | PR 網址或編號、欲更新內容 | 重新編修並更新 PR 正文的說明區塊 |
| **reply** | PR 網址或編號、留言內容 | 在 PR 發表頂層留言（Review、Changes、進度或 Closure；也用來記錄設計批准） |
| **close** | PR 網址或編號、關閉原因 | 先發布 Closure 結案摘要留言並回讀確認，再將 PR 關閉（**不進行 merge**） |

> [!IMPORTANT]
> **只有 `create` 會執行 Git 操作**（commit 與 push）。其餘的 `update`、`reply` 與 `close` 均只操作 GitHub PR 留言與狀態，絕不會擅自變更 Git 分支或推送程式碼。

### 合併時關票（`Closes`）

PR 說明的 `## References` 可以用 `- Closes #N` 列出這張 PR 完成的 Issue，合併時由 GitHub 自動關閉；不符合資格的關聯一律寫 `- Refs #N`。`create` 與 `update` 共用同一套 **7 項資格條件**（須全部符合）：

1. 該 Issue 位於 PR 的 **base repo**。
2. PR 的 base 是**預設分支**（如 `main`）。
3. 工具沒有顯示該 repo 停用了合併後自動關票。
4. 你**沒有**要求讓該 Issue 保持 open。
5. 已發布的內容**包含實作**（純設計 Draft PR 不行）。
6. 有證據顯示**完成全部範圍**——每項驗收條件都對得上已發布的變更與驗證，或你明確確認完成。
7. 合併後**不需要再驗收**。

- **記錄依據**：只說「改成合併時關閉」不算確認完成；寫 `Closes` 時，說明的 Verification 會記下依據與完整 head SHA（以你的確認為依據時另記 Issue 正文的 SHA-256 指紋），之後 head 或票的內容改變就重新判斷。
- **`update` 規則**：只在你明確要求時才改成 `Closes`；描述較新版本時，不再符合的 `Closes` 會自動改回 `Refs`，但不會自動升級。
- **Closure 留言**：可以合併的 Closure 會先重新判斷資格，不符合就不發布；回覆中只用一般文字說明「預期合併後關閉」，不寫 `Closes #N`。
- **合併後回報與 5 秒歸因窗口**：合併前只說「預期」；合併後分開回報 PR 與 Issue 的狀態。只有對應目前關閉狀態的關票事件指向這張 PR 時，才說是它關的：
  - 以同一次讀取取得的 Issue 狀態、關閉時間（`closedAt`）及最後一筆關閉／重開事件判定：事件必須是關閉事件，且時間不得早於 `closedAt`、最多晚 **5 秒**。
  - 第一次沒有合格事件時才會約等待 5 秒重讀一次，並只採用第二次結果；讀取失敗或工具缺少這項能力時，仍回報 PR 與 Issue 狀態，但關閉來源記為「未知」。
  - 第二次讀到 Issue 已重開或有不同的關閉狀態時，回報新狀態，不沿用先前讀取。[^pr-close-reporting]
- **其他位置**：commit、Issue 貼文與 PR 回覆仍只用 `Refs`；任何地方都不用 `Fixes`、`Resolves`。不合併就關閉 PR 不會關票。

---

## 目標 repo、平台與工具

**目標 repo 不必指明。** Skill 每次執行附帶的 `scripts/resolve-repo`，從本機的 `git remote` 算出 host、owner、repository 與平台；不寫設定檔、不連網，也不執行 `git` 以外的程式。優先順序是：

1. 這次對話中指明的 repo，或完整的 Issue／PR 網址（PR 網址就是 base）（與 checkout 不同時照指明的做，並在回報中說明）。
2. 專案規則明寫的 repo（例如預設分支上的 `AGENTS.md`）。
3. 推斷結果。只有一個 repo 時直接採用；fork 等多個 remote 指向不同 repo 時，採用 `gh repo set-default` 記下的預設（沒有 `gh` 也可以用 `git config remote.<name>.gh-resolved base` 設定）。

推斷結果是多個候選且沒有預設、什麼都推不出來，或 SSH 別名無法從設定檔靜態確認時，Agent 會列出候選與原因，在任何遠端呼叫前先問你；設定一次預設 repo 之後就不必再問。

**平台。** GitHub（`github.com`、`*.ghe.com`）照常操作；GitLab 目前尚未支援，Agent 會在任何遠端呼叫前停下並回報；其他 host 只有在你指明平台，或 `gh` 確認它服務該 host 時才繼續。

**工具。** 你或專案規則指名的工具優先，它不能用就停下回報、不自行換工具。沒有指名時先用 `gh`，`gh` 沒安裝、未登入目標 host 或缺少需要的操作時，才在同一份授權內改用已設定的 GitHub MCP。平台明確拒絕的操作不換工具再試；寫入結果不明時先查實際狀態，不重送。

| 情況 | 處理 |
|---|---|
| 工具不可用（沒安裝、未登入目標 host） | 回報，改用順序中的下一個工具 |
| 缺少這次需要的操作 | 回報缺口，改用下一個工具 |
| 平台明確拒絕 | 停止該操作並回報，不經其他工具再試 |
| 寫入結果不明（逾時等） | 先查實際狀態，確定前不重送 |
| 權限資訊不完整但沒有已知的拒絕 | 照授權執行，以實際回應判斷 |

`SKILL.md` 與各操作參考檔（`references/create.md`、`update.md`、`reply.md`、`close.md`、`closing-eligibility.md`）只寫「要做什麼」（`pr.create`、`pr.comment` 等動作名稱）；實際指令在每種工具一份的參考檔：`references/tool-gh.md`、`references/tool-github-mcp.md`，以及只說明尚未支援的 `references/tool-gitlab.md`。選定工具後只讀那一份。

---

## push 目的地的核對

`create` 在 stage、commit、push 之前，先確認 head 分支要推送的 remote 的**全部** push 目的地：必須恰好一個、host 已確認，而且是推斷出的 base 本身，或你這次指明為 head 的 fork。同時確認 git 讀取那個目的地時實際連到的位置也是同一個 repo。任何一項不成立就停下回報，不修改 remote 設定。push 一律經由 remote 名稱，檢查與回讀都對已核對的目的地進行。

推斷出的 repo 是 PR 的 **base**；head 的 repo 由 head 分支實際發布的位置決定，兩者可以不同（fork）。

## 寫入的確認

| 寫入 | 確認方式 |
|---|---|
| 建立 PR、更新說明、關閉、Review 回覆、Closure、批准紀錄 | 從 GitHub 再讀一次，核對目標與內容或狀態 |
| 修正回報（Changes）與一般進度回覆 | 工具回報成功，且回傳的網址指向這個 PR 就算完成，不再讀一次 |

同一則回覆同時屬於兩級（例如修正回報又帶 Closure）或分類不明時，照完整回讀。回傳的網址缺少或指向別處、或逾時，都視為結果不明，先查實際狀態，不重送。

---

## 新人 Step-by-Step 使用教學

### 步驟 1：實作完成後發布 Draft PR (`create`)

當你在本機分支實作完畢並通過測試，決定發布到遠端讓團隊或 Agent 審查時：

1. **直接對 Agent 說**：
   ```text
   幫我開一個 Draft PR
   ```
   或指定 Change：
   ```text
   將這個 change 發布為 Draft PR
   ```
2. **工具執行動作**：
   - 推斷 base repo 並核對 push 目的地；檢查目前分支與變更。
   - 產生只涵蓋本次工作的 Git commit 並正常 push 至遠端分支。
   - 開立 **Draft PR**（預設為草稿狀態，避免誤觸 CI 自動部署或提早合併）。
   - 發文的 agent 用自己的工具與寫入當下已知的模型呼叫 Skill 的 `scripts/trailer`，把輸出原樣放在貼文結尾（`reply` 新增留言時亦同）。
     署名沒有標題，也不含 Session ID。委派時由受委派的 agent 署名，收到的舊署名換成自己的；模型仍未知時只留工具署名，並回報省略模型行。人類直接發文沒有 trailer。[署名腳本用法](git-commit-writer.md#產生署名-trailer)
   - 回讀並提供 PR 連結（例如 `#21`）。

### 步驟 2：更新 PR 描述內容 (`update`)

當規格有重大調整，需要同步更新 PR 正文的背景、目標或驗收項目時：

1. **直接對 Agent 說**：
   ```text
   更新 PR #21 的說明，補充第三點驗收條件
   ```
2. **工具執行動作**：
   - 先判斷說明屬於舊格式（有 `## Handoff`、`## Author` 或舊 marker）、新格式（結尾是 trailer）或一般說明，只改被授權的段落。
   - 新確認的關聯加成 `## References` 的一行（`- OpenSpec change: <id>` 或 `- Refs #N`）；舊區塊逐位元不變。
   - 只會替換既有的結尾 trailer，從不新增；不把舊格式轉成新格式。

### 步驟 3：回覆 Review 審查或回報修正 (`reply`)

當收到審查意見並完成修正，或需要記錄進度（暫停或換人時寫成交接摘要）時：

1. **直接對 Agent 說**：
   ```text
   回覆 PR #21：已修正審查提出的型別錯誤，測試全數通過
   ```
2. **工具執行動作**：
   - 格式化回覆內容（包含修改項目、測試依據與最新 commit SHA）。
   - 以頂層留言（top-level comment）發布至 PR，方便審查者複查。

### 步驟 4：工作被取代或取消時關閉 PR (`close`)

如果某項工作決定放棄、改用其他架構，或分支已不再需要時：

1. **直接對 Agent 說**：
   ```text
   關閉 PR #21，原因：改用新版架構，此實作作廢
   ```
2. **工具執行動作**：
   - 發表 Closure 摘要留言，詳細記錄關閉原因。
   - 關閉 PR（**絕不執行 merge**）。
   - 關聯的 Issue 保持原狀，由開發者或專門流程獨立決定是否結案。

---

## 核心設計原則

1. **Draft PR 優先**：建立時一律為 Draft PR，確保所有人在正式審查通過前都不會誤 merge。
2. **審查與修正回讀**：每一次 review 與 repair 均透過 `reply` 留下結構化紀錄，讓接手者能跨 Session 銜接。
3. **權限嚴格控管**：絕不自動 merge、絕不 force push。`Closes` 只在有完成全部範圍的證據時才寫。
4. **寫讀同一個 repo**：push 經由 remote 名稱，檢查與回讀對已核對的目的地；目的地不只一個或無法確認就先停下。

---

## 相關文件

- [GitHub Issue 操作指南](/docs/skills/repo-issue.md)
- [Change Design Review 設計審查指南](/docs/skills/change-design-review.md)
- [Change Impl Review 實作審查指南](/docs/skills/change-impl-review.md)
- [本機開發四階段流程](/docs/workflow/local-development.md)

[^pr-close-reporting]: [repo-pr 合併後關票回報規則](/template/common/skills/repo-pr/references/closing-eligibility.md)，`Expected, not done`。

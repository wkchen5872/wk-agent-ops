---
type: Playbook
title: GitHub Issue 操作指南
description: 使用 repo-issue 技能建立、更新或關閉 GitHub Issue 來追蹤工作，並以 Issue 作為工作佇列（找下一張、認領、放棄、分流、相依）。
tags: [skills, github, issue, handoff]
generated: { by: "Antigravity/Gemini 4 Neon", at: "2026-12-02T20:37:00+08:00" }
sources:
  - id: issue-close-source
    resource: /template/common/skills/repo-issue/references/tool-gh.md
    title: repo-issue 關閉來源讀取規則
---

# GitHub Issue 操作指南

`repo-issue` 是將本機工作（Work Item、OpenSpec Change、分支或當前對話）登錄至 GitHub 的薄封裝工具。它的目的是讓只看 GitHub 的其他協作者或 Agent 能一眼看懂問題背景、驗收標準與下一步進度。

共用外框、目標與工具順序、寫入確認層級與署名規則由 `SKILL.md` 持有，操作細節依分組按需讀取 `references/issue-lifecycle.md`（`create`／`update`／`close`）或 `references/issue-queue.md`（`next`／`claim`／`release`／`triage`／`block`），完整範例見 `references/examples.md`。

---

## 支援的操作

```text
                       ┌──────────────────┐
                       │    repo-issue    │
                       └────────┬─────────┘
             ┌──────────────────┴──────────────────┐
             ▼                                     ▼
        [基本生命週期]                        [工作佇列管理]
   ┌─────────┼─────────┐             ┌─────┬───────┼───────┬───────┐
   ▼         ▼         ▼             ▼     ▼       ▼       ▼       ▼
[create]  [update]  [close]       [next] [claim] [release] [triage] [block]
建立新票  進度留言  結案關閉       找可接  認領票  交還票    設分流  設相依
```

| 操作 | 觸發需求 | 授權後的行為 |
|---|---|---|
| **create** | 來源（Work Item、Change、分支或 Session 討論）；目標 repo 由 `git remote` 推斷 | 建立一筆結構化 Issue（若已有對應 Issue 則直接沿用回報） |
| **update** | 目標 Issue（編號或網址）、進度說明 | 在該 Issue 新增一則進度留言；暫停或轉交時寫成完整摘要（**絕不改寫主文**） |
| **close** | 目標 Issue、結案原因（已完成或取消） | 先發表 Closure 結案摘要留言並回讀確認，再將 Issue 標記為 completed 或 not planned 關閉 |

### 工作佇列

Issue 的佇列狀態只用三種機器可讀的資料表示：分流 label（`needs-triage`、`needs-info`、`ready-for-agent`、`ready-for-human`、`wontfix`，至多一個）、
assignee（有人在做）、GitHub 原生的 blocked-by 相依（被擋住）。正文的 `## Dependencies` 仍寫解除條件給人看，但不影響佇列。

| 操作 | 觸發需求 | 授權後的行為 |
|---|---|---|
| **next** | 目標 repo（「有哪些票可以接」） | 唯讀：收齊觀察與完整性證據後，交由離線的 `scripts/queue-next`（Python 3 標準函式庫）篩出 open、唯一分流 label 是 `ready-for-agent`、沒有 assignee、沒有尚未關閉的 blocker 的票，依數值編號排序；沒讀完就標明不完整 |
| **claim** | 指定的票，或「接下一張」 | 未指定票時若 `next` 的外層清單不完整（`list_complete: false`）即停下，完整時對第一張候選重讀並重新確認四條件；只把自己加為 assignee（單項寫入），回讀只有自己才算認領；看到別人同時加入就撤回自己 |
| **release** | 自己持有的票與原因 | 先發一則進度與原因的留言並回讀，再移除自己的 assignee；label 不動 |
| **triage** | 票與你指定的分流狀態 | 先加上目標 label 並回讀，再逐一移除其他分流 label；repo 缺少 label 時以固定說明建立。Agent 不會自己把票升為 `ready-for-agent` |
| **block** | 被擋的票、擋住它的票、新增或移除 | 新增或移除一條原生 blocked-by 關係並回讀完整清單 |

`create` 預設為新票加上 `needs-triage`（你指定狀態就用指定的，明說不要 label 就不加）；來源中「等另一張票關閉」的相依會另外建立原生關係，
關係都確認後才加分流 label，所以還沒建完的票不會出現在可接清單。assignee、label 與相依一律單項寫入，不送出整組清單。

> [!NOTE]
> `repo-issue` 永遠不會修改 Git 分支、不產生 commit、不推送 remote，也不會修改既有的 PR。`update` 與 `close` 不動 label、assignee 與相依；
> 任何操作都不會指派或移除別人。

---

## 目標 repo、平台與工具

**目標 repo 不必指明。** Skill 每次執行附帶的 `scripts/resolve-repo`，從本機的 `git remote` 算出 host、owner、repository 與平台；不寫設定檔、不連網，也不執行 `git` 以外的程式。優先順序是：

1. 這次對話中指明的 repo，或完整的 Issue／PR 網址（與 checkout 不同時照指明的做，並在回報中說明）。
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

`SKILL.md` 與兩份操作分組參考檔（`references/issue-lifecycle.md`、`references/issue-queue.md`）只寫「要做什麼」（`issue.create`、`issue.comment`、`issue.queue` 等動作名稱）；實際指令在每種工具一份的參考檔：`references/tool-gh.md`、`references/tool-github-mcp.md`，以及只說明尚未支援的 `references/tool-gitlab.md`。選定工具後只讀那一份。

---

## 寫入的確認

| 寫入 | 確認方式 |
|---|---|
| 建立 Issue、Closure 留言與關閉狀態，以及所有佇列寫入（`claim`、`release` 留言與移除 assignee、`triage`、`block`） | `read-back`：從 GitHub 再讀一次，核對目標與內容或狀態 |
| 一般進度留言（`update`） | `returned-url`：工具回報成功，且回傳的網址指向目標 host／owner／repo 與這張 Issue 就算完成，不再讀一次 |

回傳的網址缺少或指向別處、或逾時，都視為結果不明，先查實際留言，不重送。

---

## 新人 Step-by-Step 使用教學

### 情境 1：將目前的工作建立為 GitHub Issue (`create`)

當你在本機討論完需求或完成規格開立，希望在 GitHub 開立 Issue 追蹤時：

1. **直接對 Agent 說**：
   ```text
   幫我建立 issue
   ```
   或指定關聯的 Change：
   ```text
   用 change <change-id> 建立 GitHub issue
   ```
2. **工具執行動作**：
   - 從 `git remote` 推斷目標 repository（如 `owner/repo`），無法確定時先問你；依順序選定工具並確認它能做這個操作。
   - 檢查是否已經存在同一筆工作的 Issue。
   - 產出包含：`## Goal`（目標）、`## Acceptance criteria`（驗收標準）、有內容時的 `## References`（已確認的 Change 寫成 `- OpenSpec change: <id>`）與 `## Dependencies`（依賴與解除條件）、`## Next actions`（下一步）的標準主文。
   - 發文的 agent 用自己的工具與寫入當下已知的模型呼叫 Skill 的 `scripts/trailer`，把輸出原樣放在貼文結尾。
     署名沒有標題，也不含 Session ID。委派時由受委派的 agent 署名，收到的舊署名換成自己的。
     模型仍未知時只留工具署名，並回報省略模型行。人類直接發文沒有 trailer。[署名腳本用法](git-commit-writer.md#產生署名-trailer)
   - 建立完成後回讀並回報 Issue 網址（例如 `#15`）。

### 情境 2：回報工作進度或回覆 Issue (`update`)

當你完成了一個階段，想在 Issue 留下進度記錄時：

1. **直接對 Agent 說**：
   ```text
   更新 issue #15 的進度：已完成單元測試，準備進入 review
   ```
2. **工具執行動作**：
   - 找到 `#15` Issue。
   - 以留言形式新增進度；暫停或換人時，同一則留言寫成交接摘要（目前狀態、已確認的決策、未決問題、已發布的版本、證據與下一步）。
   - 保持 Issue 原本文本不動，歷史歷程完全可追溯。

### 情境 3：完成驗收，關閉 Issue (`close`)

當工作全部完成且通過驗收，或是該工作決定取消時：

1. **直接對 Agent 說**：
   ```text
   驗收完成，幫我關閉 issue #15
   ```
   或如果是放棄該需求：
   ```text
   關閉 issue #15，原因：此需求已被其他架構取代 (not planned)
   ```
2. **工具執行動作**：
   - 整理 Closure 結案摘要（包含完成項目、成果鏈結或取消原因）。
   - 發布結案留言並回讀確認無誤。
   - 執行關閉該 Issue。

### 情境 4：從工作佇列接手、分流或交還 Issue (`next` / `claim` / `release` / `triage` / `block`)

當團隊用 Issue 作為工作佇列管理待辦事項時：

1. **查看有哪些可接的票（`next`，唯讀）**：
   ```text
   目前有哪些 issue 可以接？
   ```
   - 列出 open、唯一分流 label 為 `ready-for-agent`、無 assignee 且沒有未關閉 blocker 的票。
2. **認領或交還票（`claim` / `release`）**：
   ```text
   幫我認領下一張 issue（或：幫我認領 issue #15）
   ```
   - `claim` 會先查詢並只將自己加為 assignee，回讀確認沒有撞票；若中途做不下去，說「交還 issue #15，原因：…」就會先留進度留言再移除 assignee（`release`）。
3. **設定分流狀態或相依（`triage` / `block`）**：
   ```text
   把 issue #15 標記為 ready-for-agent
   設定 issue #15 被 #12 擋住
   ```
   - `triage` 依你的明確指示切換唯一分流 label；`block` 建立或移除 GitHub 原生 blocked-by 關係。

---

## 核心設計原則

1. **不覆寫主文**：Issue 建立後的任何進展或討論，一律以留言（comment）追蹤，保留完整時間軸。
2. **獨立結案與 5 秒歸因窗口**：關閉 Issue 只處理該 Issue 本身，不會擅自關閉或合併關聯的 PR。PR 說明以 `- Closes #N` 列出的票由平台在合併時關閉，不另補 Closure；之後要求 `close` 時只回報實際狀態，並依以下規則判定關閉來源：
   - 最後一筆關閉／重開事件必須是關閉事件，且時間落在 Issue `closedAt` 起算的 **0 至 5 秒內**；較早的事件不會回退採用。
   - 第一次讀取沒有合格事件時，會約等待 5 秒重讀一次，且只以第二次結果回報；讀取失敗或工具不支援事件讀取時，來源一律標記為「未知」，不會寫入任何變更。[^issue-close-source]
   - 這個 5 秒窗口是歸因用的保守啟發式：若舊關閉事件延遲到達，而中間的重開與再次關閉都未出現在時間線，仍可能誤判來源；它不改變 Issue 的實際狀態或任何 GitHub 寫入。[^issue-close-source]
3. **不猜目標**：目標 repo 從 `git remote` 推斷，推不出來就問；推斷出的目標一律以完整的 host／owner／repo 傳給工具。
4. **無本機依賴**：GitHub 是對外公開的單一事實來源，協作者不需要取得你的本機臨時對話或 Work Item 也能看懂。

---

## 相關文件

- [GitHub PR 操作指南](/docs/skills/repo-pr.md)
- [本機開發四階段流程](/docs/workflow/local-development.md)

[^issue-close-source]: [repo-issue 關閉來源讀取規則](/template/common/skills/repo-issue/references/tool-gh.md)，`issue.closer`。

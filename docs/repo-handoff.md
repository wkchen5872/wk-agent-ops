---
type: Reference
title: GitHub 協作整合
description: 個人開發流程的四個階段在哪些時點接上 GitHub Issue／PR、呼叫哪個 Skill 的哪個操作、交接什麼資訊；貼文格式與寫入規則由各 Skill 持有。
tags: [agents, github, workflow, openspec]
generated: { by: claude-code/Claude Opus 5.5, at: 2026-11-14T23:51:02+08:00 }
---

<!-- Managed by wk-agent-ops · do not edit here — re-running install.sh overwrites this file. -->

# GitHub 協作整合

本文件說明個人開發流程如何接上 GitHub 協作：每個階段在什麼時點用到 Issue 或 PR、呼叫哪個
Skill 的哪個操作、交出與取回什麼資訊。

它不是貼文格式的規範。Issue／PR 的格式、署名 trailer、關聯寫法、寫入前核對與回讀都在各 Skill 內，執行
Skill 時不需要先讀本文件。是否可以進到下一階段（例如開始實作），由
[OpenSpec Workflow](openspec-workflow.md) 決定。

GitHub 協作是選用的：沒有 Issue 或 PR，四個階段一樣能在本機完成。

## 入口對照

| Skill | 負責 | 操作 | 安裝位置 |
| --- | --- | --- | --- |
| `repo-issue` | Issue 的建立、進度留言（含暫停與轉交的摘要）與結案；工作佇列：找下一張、認領、放棄、分流、相依 | create、update、close、next、claim、release、triage、block | `.claude/skills/repo-issue/SKILL.md`、`.agents/skills/repo-issue/SKILL.md` |
| `repo-pr` | PR 的建立（含必要的檢查、commit 與 push）、說明更新、審查／修正／交接／結案回覆、不合併的關閉、批准紀錄 | create、update、reply、close | `.claude/skills/repo-pr/SKILL.md`、`.agents/skills/repo-pr/SKILL.md` |
| `change-design-review` | 實作前一輪設計審查；請求指定 PR 時審該 PR 的版本並經 `repo-pr reply` 寫回 | 依請求指定的 Change 與去向 | `.claude/skills/change-design-review/SKILL.md`、`.agents/skills/change-design-review/SKILL.md` |
| `change-impl-review` | 實作完成後一輪 OpenSpec 驗收與程式碼品質審查；請求指定 PR 時審該 PR 的版本並經 `repo-pr reply` 寫回 | 依請求指定的 Change 與去向 | `.claude/skills/change-impl-review/SKILL.md`、`.agents/skills/change-impl-review/SKILL.md` |
| `openspec-commit` | 封存、文件更新與 commit；獲授權時經 `repo-pr` 交付或關閉 | 依交付意圖 | `.claude/skills/openspec-commit/SKILL.md`、`.agents/skills/openspec-commit/SKILL.md` |

不會自動載入 Skill 的工具，直接開啟上表的 `SKILL.md`。既有專案的 `AGENTS.md` 若仍寫著
「操作 Issue／PR 前先讀本文件」，讀完本節後依對應 Skill 執行即可。

## 各階段的觸點

[流程圖](diagrams/repo-handoff.svg) 是搭配 OpenSpec 流程時的一種組合示例，不是必要流程。

### 01 開立規格

有兩個入口，規劃確認後都交給實作，產出相同：Change、branch、已確認的範圍與實作授權；有
Issue 時再加上 Issue URL。

| | Issue-first | Change-first |
| --- | --- | --- |
| 起點 | 同仁或自己已開了 Issue | 需求已能在本機描述 |
| GitHub 觸點 | 讀取既有 Issue；使用者要求時以 `repo-issue update` 新增留言，以 References 行記下 Change | 需要追蹤時以 `repo-issue create` 建立；已有同一件工作的 Issue 就沿用 |
| 帶入 | Issue URL、問題與影響、驗收資訊、未決事項 | 已確認的範圍與決策 |
| 產出 | Change 與 branch；proposal 引用該 Issue | Change 與 branch；有 Issue 時加上 Issue URL |
| 不做 | 不另開新 Issue，不改寫他人的 Issue 正文；Issue 缺少驗收資訊時列為規劃中的未決事項，不自行補上 | 不為了補欄位而建立 Issue |

團隊要求遠端設計審查時，可以先以 `repo-pr create` 發布只有設計的 Draft PR，實作時沿用同一
張 PR。

### 02 實作與發布

| 時點 | 操作 | 帶入 | 取回 |
| --- | --- | --- | --- |
| 使用者決定發布實作 | `repo-pr create`（含必要的檢查、commit、push 與 Draft PR）；同一件工作已有 PR 時，另行 push 後以 `repo-pr update` 說明新版本 | Change、branch、Issue、驗證結果 | PR URL、已發布的 head |
| 暫停、換人或換機器 | `repo-issue update` 或 `repo-pr reply` 發布一則進度摘要 | 目前狀態與已發布版本 | 留言 URL |

不發布時，直接以本機版本進入 Review。

### 03 Review 與修正交接

| 情況 | 操作 | 帶入 | 取回 |
| --- | --- | --- | --- |
| 請求指定 PR | `change-design-review` 或 `change-impl-review` 審該 PR 的版本，以 `repo-pr reply` 發布任何結論（含 pass）並回讀；結果留在 PR，訊息只送到請求指定的接收對象 | Change 與 PR | 審查回覆 URL、Finding ID |
| 沒有指定 PR | 審查 skill 不查找 PR、不寫 GitHub；報告寫到請求指定的 Work Item 或路徑，沒有指定時只在回覆中交付 | Change 與版本 | 報告與（未 commit 時的）內容指紋 |
| 交接迴圈的審查輪次 | `change-impl-review` 不讀取、不發布到 PR，報告存到 `.agent-handoff/<change-id>/reviews/` 並寫交件單 | 迴圈指令 | 交件單與報告路徑 |
| 修正之後 | 實作者 push 後以 `repo-pr reply` 逐項回覆，再由 Reviewer 對新 head 複審 | 修正 commit 與驗證結果 | 修正回覆 URL |

交接迴圈（`agent-handoff` Skill 的交件單）只在單一機器上的個人流程中運作；跨人的實作與審核以 PR 為交接媒介，
不延伸交件單。迴圈預設不 push、不開 PR，交給團隊時才以 `repo-pr create` 開 PR。

使用交接迴圈時，Review 結束改寫 review 交件單，由 Stop hook 交接；
發布未確認時交件單為 blocked，不轉為本地交接。PR 回覆可委派 `repo-pr-agent`，trailer 仍是審查者的工具與 model。

### 找票、認領與相依（任何階段）

| 情況 | 操作 | 結果 |
| --- | --- | --- |
| 想知道有哪些票可以接 | `repo-issue next`（唯讀） | open、唯一的分流 label 是 `ready-for-agent`、沒有 assignee、沒有尚未關閉的原生 blocker 的票，依編號排序；清單沒讀完時標明不完整 |
| 要開始做某張票 | `repo-issue claim`（指定票，或取清單第一張） | 自己成為 assignee 並回讀；撞票時撤回。認領之後怎麼做仍依 OpenSpec 流程 |
| 做不下去、要交還 | `repo-issue release` | 先留一則進度與原因的留言並回讀，再移除自己的 assignee |
| 使用者決定分流狀態 | `repo-issue triage` | 票上恰好一個分流 label；Agent 不自行升為 `ready-for-agent` |
| 票要等另一張票關閉 | `repo-issue block`（或 `create` 時一併建立） | 原生 blocked-by 關係；正文的 Dependencies 仍寫解除條件 |

### 04 封存與交付

| 交付意圖 | 操作 |
| --- | --- |
| 本地完成 | `openspec-commit`：archive、文件更新、commit；不寫 GitHub |
| 成功交付（獲授權） | push → `repo-pr update` → 對最終 head 審查（`change-impl-review`，請求寫明 Change、交付後的 head 與 PR）→ `repo-pr reply` 發布準備合併的 Closure；merge 另依授權 |
| 取消或被取代（獲授權） | `repo-pr close`：先發布並回讀 Closure，再只關閉該 PR，不合併 |
| Issue 結案 | PR 說明以 `- Closes #N` 列出的 Issue（`repo-pr` 依資格決定：完成全部範圍、合併後不需再驗收、base 是預設分支），授權合併即授權平台在合併時關閉，不另補 Issue Closure；其餘（只有 `Refs`、只做一部分、合併後還要驗收、沒有 PR）以 `repo-issue close` 依原範圍驗收後另行處理 |

使用交接迴圈時，`openspec-commit` 依 `finish.delivery` 決定是否走成功交付；最終版 Review 審交付後的 head，
迴圈中較早的 pass 不能代替。`repo-pr update` 與 Closure 可委派 `repo-pr-agent`，trailer 仍是收尾者的工具與 model。

## 寫入的確認

每次寫入後，Skill 依寫入的種類確認結果，分兩級：

| 等級（委派回報中的名稱） | 寫入種類 | 確認方式 |
| --- | --- | --- |
| 完整回讀（`read-back`） | 建立 Issue、建立 PR、更新 PR 說明、關閉 Issue 或 PR、Review 回覆、Closure、批准紀錄 | 以回傳的識別碼從平台再讀一次，核對目標與內容或狀態 |
| 確認回傳結果（`returned-url`） | 只有 Issue 的進度留言、PR 的 Changes 回覆與進度回覆 | 工具回報成功，且回傳的 URL 指向預期的 host／owner／repo 與那一張 Issue 或 PR |

分類不明的留言，以及同時符合兩級的留言（例如既回報修正又帶 Closure），一律完整回讀。逾時、沒有回傳 URL、URL 指向別處或回讀不符，
都是結果不明：先查實際狀態，不重送，也不換工具重送。後續步驟要依據的貼文（審查紀錄、ready-to-merge、關閉），委派時必須同時收到
`confirmed` 與 `read-back`。

## 從舊名稱升級

`github-issue`、`github-pr` 已改名為 `repo-issue`、`repo-pr`（委派 agent、規則檔、本文件與圖一併改名）。已安裝舊版的專案依序：

1. 確認沒有進行中的交接迴圈，先升級交接迴圈 runtime：`bash <wk-agent-ops>/scripts/handoff/install.sh`（收尾 prompt 改用 `repo-pr update`），
   再在每個專案執行 `bash <wk-agent-ops>/scripts/skills/install.sh`。兩層只支援同版一起升級；runtime 仍寫 `github-pr` 時專案 installer 會警告。
2. installer 只移除與同一路徑某個出貨版本內容、執行權限都相同的舊副本：`.claude/skills/`、`.agents/skills/` 下的 `github-issue`、`github-pr`，
   `github-issue-agent`、`github-pr-agent`，`github-handoff.md` 規則檔，以及 `docs/github-handoff.md` 與其圖。skill 目錄整個一起判斷；
   改過的、多了檔案或子目錄的、混用不同版本的、含 symlink 的，整個保留並回報新名稱，由你自行刪除或合併（保留期間舊 skill 仍可能被觸發）。
3. `.agent-handoff/roles.yaml` 是你的檔案，installer 只警告不修改；把其中的 `github-pr`、`github-issue` 改成新名稱。專案自己寫的規則或 prompt 也要自行更新。
4. fork 或多個 remote 指向不同 repo 的 checkout，設定一次預設 repo：`gh repo set-default`，或不裝 `gh` 時
   `git config remote.<name>.gh-resolved base`（在預設 repo 的那個 remote 上）。沒有預設時 skill 每次都會先問。
5. 以 SSH 連線、而 `~/.ssh/config` 含 `Match`、萬用字元的 `HostName`、腳本不跟進的 `Include`，或 git 設了 `core.sshCommand` 時，skill 無法靜態確認 host，
   每次都會先問。全域範圍的 `Include`（在任何 `Host` 行之前、路徑能確定）會被跟進，所以系統預設的 `Include /etc/ssh/ssh_config.d/*` 不會造成詢問。
   被詢問時，在請求或專案規則中寫明 repo。remote 若是沒有對應的 SSH 別名（例如 `git@work:…`），也可以改成完整 host 的 URL（例如 `git@github.com:owner/repo.git`）；
   但完整 host 的 SSH URL 仍會讀 SSH 設定，原因在設定檔本身時（上述任一種）不會因此確認。
   只有原因是 `Include` 寫在 `Host` 區塊之後、它的路徑能靜態解讀（沒有引號、`#`、變數等），而且確實想讓它全域生效時，才把它移到設定檔開頭；
   這會讓原本只在該 `Host` 區塊適用時才引入的內容變成全域引入。路徑無法解讀或其他原因造成的詢問，移動 `Include` 也不會解除。
6. 回復到舊版：以 `git revert` 回到改名前，依同樣順序重跑兩層 installer；舊名稱會重新安裝，但新名稱不在舊版 installer 的清理範圍，
   需要手動刪除 `repo-*` 的 skill 目錄、`repo-*-agent`、`repo-handoff.md` 規則檔與 `docs/repo-handoff.md`、`docs/diagrams/repo-handoff.svg`。

## 不在本文件

| 內容 | 位置 |
| --- | --- |
| Issue／PR 的格式、署名 trailer、關聯寫法（References、Dependencies）、寫入前核對與回讀 | `repo-issue`、`repo-pr` 的 `SKILL.md` 與 `references/` |
| 審查識別、Finding 與報告範例 | `change-design-review`、`change-impl-review` 的 `SKILL.md` 與 `references/` |
| 批准紀錄的格式、查找與版本核對 | `repo-pr` 的 `references/approval-records.md` |
| 是否可以開始實作、各階段的授權與證據 | [OpenSpec Workflow](openspec-workflow.md) |
| 驗收案例與重播方法 | wk-agent-ops 來源 repo 的 `tests/acceptance/`，不隨安裝散布 |

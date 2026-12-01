---
type: Playbook
title: 本機開發四階段流程
description: 使用者確認的本機開發流程：開立規格、實作與發布、Review 與修正交接、封存與交付；各階段的呼叫、人工檢核點、停止條件與交接產物。
tags: [workflow, openspec, github, local-development]
generated: { by: Codex/GPT-6.1-Sol, at: 2026-11-14T17:10:35+08:00 }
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
  - id: github-contract
    resource: /docs/repo-handoff.md
    title: GitHub 協作整合
  - id: delivery-design
    resource: /openspec/changes/archive/2026-11-14-extend-openspec-commit-delivery/design.md
    title: Commit 交付擴充設計
---

# 本機開發四階段流程

這是本 repo 採用的本機標準開發流程。將日常開發工作收斂為清晰的四個階段：開立規格、實作與發布、Review 與修正交接、封存與交付。
GitHub Issue／PR 的格式、寫入前核對與結案規則在 `repo-issue`、`repo-pr` Skill 內；各階段在哪些時點接上 GitHub，見 [GitHub 協作整合](../repo-handoff.md)。

## 四階段總覽

```text
  ┌─────────────────┐       ┌─────────────────┐
  │  01 開立規格    │ ───►  │  02 實作與發布  │
  │  釐清需求與產出 │       │  TDD、驗證與檢核│
  └─────────────────┘       └────────┬────────┘
                                     │
                                     ▼
  ┌─────────────────┐       ┌─────────────────┐
  │  04 封存與交付  │ ◄───  │  03 Review 審查 │
  │  封存、文件與提交│ (pass)│  結論判定與修正 │
  └─────────────────┘       └─────────────────┘
```

| 階段 | 核心目標 | 呼叫工具 / 指令 | 產出成果 |
| --- | --- | --- | --- |
| **01 開立規格** | 釐清需求，建立分支與規格 | `opsx-branch`, `openspec-ff-change` | 規格 artifacts, `feature/<change-id>` |
| **02 實作與發布** | 依規格 TDD 實作並驗證功能 | `openspec-apply-change`, `openspec-verify-change`, `repo-pr create` | 完成之代碼、測試通過證據、Draft PR（選用） |
| **03 Review 與修正交接** | 驗收功能品質，產出結論 | `change-impl-review`, `repo-pr reply` | 審查結論（pass / changes-required / blocked） |
| **04 封存與交付** | 封存規格、同步文件、提交並交付 | `openspec-commit` | 封存目錄、同步文件、Conventional Commit、交付 PR（選用） |

每張圖只保留 SVG 原稿。

## 01 開立規格

[SVG 原稿](../diagrams/local-development-define.svg)

![01 開立規格](../diagrams/local-development-define.svg)

開立規格有兩個入口，規劃確認後都交給實作：

| 項目 | Issue-first | Change-first |
| --- | --- | --- |
| 起點 | 同仁或自己已開了 Issue | 需求或 Bug 已能在本機描述；需要多輪討論時，可在本機使用 Work Item |
| 主路徑 | 讀取 Issue 的問題、影響、驗收資訊與未決事項 → 確認 repo、既有分支與工作區 → 準備工作分支 → 建立或沿用對應的 Change（proposal 引用該 Issue） → 人工確認規格與後續動作 | 確認 repo、既有分支與工作區 → 準備工作分支 → `openspec-ff-change` → 人工確認規格與後續動作 |
| GitHub 觸點 | 使用者要求記下關聯時，以 `repo-issue update` 在該 Issue 新增留言寫明 Change 與 branch | 需要追蹤時以 `repo-issue create` 建立；已有同一件工作的 Issue 就沿用 |
| 不做的事 | 不另開新 Issue，不改寫他人的 Issue 正文；Issue 缺少驗收資訊時，在規劃中列為未決事項，不自行補上 | 不為了補欄位而建立 Issue |

| 項目 | 內容 |
| --- | --- |
| 選用 | 團隊要求遠端設計批准時，先發布設計 Draft PR，實作時沿用 |
| 交接產物 | Change、branch、已確認範圍與實作授權；有 Issue 時加上 Issue URL，Issue 不是必要產物 |

## 02 實作與發布

[SVG 原稿](../diagrams/local-development-implement.svg)

![02 實作與發布](../diagrams/local-development-implement.svg)

| 項目 | 內容 |
| --- | --- |
| 前提 | Change 與已確認的設計、分支、實作授權 |
| 主路徑 | `openspec-apply-change` 逐項實作並依專案規範 TDD → `openspec-verify-change` 與必要測試 → **人工發布檢核** |
| 分支 | 驗證失敗回到實作；人工檢核決定「暫不發布」時，成果留在本機，也可以直接進本地 Review |
| 發布 | 選擇發布時才處理必要的 commit 與 push，再以 `repo-pr create` 建 Draft PR，或沿用同一工作的既有 PR（另行 push 後 `repo-pr update`） |
| 交接產物 | 本地成果與驗證證據；選擇發布時另有 PR 與已發布版本 |

## 03 Review 與修正交接

[SVG 原稿](../diagrams/local-development-review.svg)

![03 Review 與修正交接](../diagrams/local-development-review.svg)

| 項目 | 內容 |
| --- | --- |
| 入口 | `change-impl-review`；請求寫明 Change、要審的版本或 PR，以及報告的去向。沒寫 Change 時只在只有一個進行中的 change 或分支同名時自動採用。實作前的規劃審查用 `change-design-review` |
| 主路徑 | 固定受審版本 → 完成度檢查（`openspec-verify-change`）→ 完整測試 → 五種手法 → 作出結論 → 依指定的去向交付；前兩項未通過時本輪提早結束 |
| 回報 | 請求指定 PR 時審該 PR 的版本，以 `repo-pr reply` 發布任何結論（含 pass）並回讀；指定 Work Item 或路徑才寫檔，指定 session 才傳訊；都沒指定時只在回覆中交付。審查 skill 不查找 PR |
| 結論 | pass 進入 04，報告列出尚待最後驗收的 task，由使用者驗收；changes-required 交回 02，實作者修正並回覆後，再明確啟動新一輪；blocked 先補齊證據。問題出在設計本身時標為設計缺口，由使用者決定處理方式 |
| 邊界 | 舊 pass 不涵蓋新 head；後補 PR 前須核對其 head 與本地快照，差異未驗證不得當成當前 PR 的 pass；Review 不修改產品，也不 merge |

**交接迴圈（選用）**：以 `handoff-start` 啟動時，02 與 03 之間的交接由交件單與 Stop hook 完成：實作者 commit 後寫
implement 交件單，hook 開或通知審查者；審查者以交件單的 head 固定版本，把報告存到 `.agent-handoff/<change-id>/reviews/`
後寫 review 交件單，不讀取也不發布到 PR，不自行通知實作者；第 2 輪起訊息帶上一輪報告的路徑；
changes-required 由 hook 把報告路徑轉給實作者，達輪數上限或 blocked 時通知你。hook 對每張交件單發一則進度通知
（實作完成、審查退回或通過、收尾完成，可用 `NOTIFY_HANDOFF_IMPLEMENT`、`NOTIFY_HANDOFF_REVIEW`、`NOTIFY_HANDOFF_FINISH` 關閉），
迴圈停下等你時發「需要你處理」，這一則不能關閉；訊息附 Agent 的工具／模型／effort 與下一步。傳給審查者或實作者失敗時不算交付，
之後的 hook 執行或 `handoff-route --foreground` 會重試。流程見
[交接流程](../diagrams/agent-handoff-loop.svg) 與 [啟動流程](../diagrams/agent-handoff-start.svg)，操作見
[交接迴圈說明](../../scripts/handoff/README.md)。

**交接迴圈與 PR 的分界**：交件單迴圈是個人電腦上的內部流程，PR 是團隊協作的流程，兩者不混用。

| | 交件單迴圈 | GitHub Issue／PR |
| --- | --- | --- |
| 範圍 | 一台電腦上，你的幾個 Agent | 人與人之間 |
| 媒介 | 本機 commit、`.agent-handoff/` 交件單、Stop hook | push、PR、留言 |
| 誰看得到 | 只有你 | 團隊 |
| 用途 | 免去轉貼訊息、加快本機的實作與 Review | 留下別人看得懂的紀錄，做正式審核 |

- 交件單不跨人：別人讀不到你的 `.agent-handoff/`，你的 hook 也通知不到他。跨人交接一律走 PR，
  使用 `repo-pr`、`change-impl-review` 的 Review 回覆、修正回覆、進度摘要與 Closure（關聯寫在 References，結尾是署名 trailer）。
- 你實作、別人審：先用迴圈在本機跑到內部 Review 通過，再開 PR 交給對方；對方以 `change-impl-review` 審該 PR 並回覆，你再修正。
- 別人實作、你審：直接以 `change-impl-review` 審 PR（請求中指定 PR）並發布結論，不需要交件單。
- 因此迴圈預設不 push、不開 PR，審查結論也只存本地；PR 是交給團隊的時點，不是迴圈的一部分。

> **備註：Session 宿主只看得到自己開啟的 Session。** 迴圈中的實作者、審查者與收尾 Session 由 `handoff-start`、hook 或
> `handoff-finish` 透過設定的宿主（Xirp 或 Herdr）開啟，會出現在該宿主的 Session 清單或工作區 Tab；Agent 自己在 Session 內派出的子代理（例如 Claude Code 的 Agent）
> 與背景指令（例如在背景跑的完整測試）不會單獨出現在宿主介面。此時 Session 可能顯示 `idle` 或忙碌，其實在等背景工作完成，結束後
> 會自動接續。審查者要等實作者寫出 implement 交件單、該輪結束時才由 hook 開啟，所以在實作者還在
> 子代理或背景檢查階段時，宿主介面裡沒有審查者是正常的。判斷進度看 `.agent-handoff/<change-id>/` 的交件單與 `routing.log`。

## 04 封存與交付

[SVG 原稿](../diagrams/local-development-finish.svg)

![04 封存與交付](../diagrams/local-development-finish.svg)

由 [`openspec-commit`](commit.md) 執行。

**本地完成（預設）**：`openspec-archive-change` → `doc-updater` → `git-commit-writer`。只要求本地完成時，即使有 PR，也不會 push、建立 PR、merge 或 close。沒有 PR 也不影響本地 commit。[^commit-skill]

**成功交付（需授權）**，依序執行：

1. 正常 push，並讀回 remote head。
2. 以 `repo-pr update` 說明這個版本。
3. 確認最終 head 有 Review 證據。封存與文件 commit 會產生新 head，舊 pass 不涵蓋它。
4. 以 `repo-pr reply` 發布 Closure，內容寫明 ready for an authorized merge。

若最終 head 已有相符的 pass，可沿用該份證據；需要新一輪 Review 時，須有該輪審查／驗收授權。
缺少授權或結果為 changes-required／blocked 時，停在 Closure 之前。merge 另依授權處理，本流程不執行。[^delivery-design]

**取消或被取代（需明確授權與理由）**：委派 `repo-pr close`。它會先發布並回讀 Closure，再關閉該 PR。放棄的成果不 push，關聯的 Issue、依賴與分支都維持原狀。

**Issue**：PR 完成票的全部範圍、合併後不需再驗收、base 是預設分支時，`repo-pr` 在說明的 References 寫 `- Closes #N`，
授權合併就是授權平台在合併時關票，不另補 Issue Closure。其餘情況（只做一部分、合併後還要驗收、沒有 PR）說明寫 `Refs #N`，
依原範圍驗收後以 `repo-issue close` 另行結案。`Closes` 只出現在 PR 說明；Issue 貼文、PR 回覆與 commit 仍只用 `Refs`，任何地方都不用 `Fixes`。[^github-contract]

**交接迴圈中的收尾**：pass 後預設通知你執行 `handoff-finish`，它確認 pass 對應實作者 worktree 目前乾淨的 HEAD 才開收尾 Session；
`openspec-commit` 依 `finish.delivery` 決定本地完成或 PR 交付，PR 交付時以交付後的 head 做最終版 Review，結束時寫 finish 交件單。

**中斷接續**：依 archive 路徑、Git history、remote head 與 PR 留言判斷已完成的部分，只補缺少且已授權的步驟，不重複 commit，也不重貼已確認的摘要。細節見 [OpenSpec Commit Workflow](commit.md)。

## 不在本流程內

- 前兩階段不新增 workflow skill。
- 本流程不包含自動 merge、連帶關閉 Issue、刪除分支、Projects、排程或自動派工。
- 遠端寫入都依當次授權執行；本文描述流程本身，不授權任何寫入。

## 來源與驗收範圍

- Review 的現行規則見 `change-design-review` 與 `change-impl-review`；報告去向、迴圈輪次與後補 PR 的版本核對以這兩個 Skill 為準。
- Commit 交付擴充的完成 tasks 與驗收範圍見 [archive tasks](../../openspec/changes/archive/2026-11-14-extend-openspec-commit-delivery/tasks.md)。
- 圖稿索引與維護位置見 [正式圖稿索引](../diagrams/README.md)。

[^review-skill]: [Change Impl Review 來源](../../template/common/skills/change-impl-review/SKILL.md)；設計審查見 [Change Design Review 來源](../../template/common/skills/change-design-review/SKILL.md)。
[^commit-skill]: [OpenSpec Commit 來源](../../template/common/skills/openspec-commit/SKILL.md)。
[^github-contract]: [GitHub 協作整合](../repo-handoff.md)；貼文格式與關聯規則在 `repo-issue`、`repo-pr` Skill。
[^delivery-design]: [Commit 交付擴充設計](../../openspec/changes/archive/2026-11-14-extend-openspec-commit-delivery/design.md)；實作與本地驗證狀態以對應 archive 與驗證紀錄為準。

# Proposal

## Why

`repo-issue` 目前只會建立、留言與關閉 Issue，而且明文禁止碰 label 與 assignee。結果是 Issue 只能當成說明文件：

- 沒有人能回答「現在有哪些票可以接」。票是否已分流、是否有人在做、是否被別的票擋住，都只寫在正文與留言裡，機器讀不出來。
- 兩個 Agent 同時開工時沒有任何訊號可以互相避開。
- 票與票之間的先後只寫在正文的 `## Dependencies`，GitHub 的介面與查詢都看不到。
- PR 合併後，Issue 一律要另外授權、另外關。絕大多數情況下 PR 就是把票做完，這一步只是重複操作。

這個 change 讓 Issue 成為工作佇列：分流結果用五個固定的 label 表示，「有人在做」用 assignee 表示，「被擋住」用 GitHub 原生的 issue dependencies 表示；Agent 可以查出下一張可以接的票並認領。同時允許 PR 說明用 `Closes #N`，讓完整解決票的 PR 在合併時一併關票。

## What Changes

### 佇列狀態（`repo-issue`）

- 取消「不改 label 與 assignee」的禁令，但只限於下列新操作；`update` 與 `close` 仍然不動 label 與 assignee。
- 五個分流 label，名稱固定：`needs-triage`、`needs-info`、`ready-for-agent`、`ready-for-human`、`wontfix`。每張票至多一個。label 只表示分流結果，不表示進行中或被擋住。
- 「進行中」只用 assignee 表示：assignee 就是認領。
- 「被擋住」只用 GitHub 原生的 blocked-by 關係表示。

### 新操作（`repo-issue`）

- `next`：唯讀。列出可以接的票：open、唯一的分流 label 是 `ready-for-agent`、沒有 assignee、沒有尚未關閉的 blocker；依 Issue 編號由小到大排列。票的清單或某張票的 blocker 沒有讀完時，不把它當成可以接。
- `claim`：先查再認領。確認票沒有 assignee 後把自己加為 assignee，這是這張票的第一個寫入；寫入後回讀。回讀發現還有別人時，撤回自己的認領並回報，不開工。沒有指定票時，取完整清單的第一張，寫入前重新確認它仍然可以接。
- `release`：放棄認領。先留一則說明進度與原因的留言並回讀，再移除自己的 assignee 並回讀；label 與其他 assignee 不動。
- `triage`：依使用者的指示把票設為五個分流狀態之一，並移除其他分流 label；repo 缺少該 label 時當場建立。不關票，不動 assignee。
- `block`：在兩張票之間新增或移除原生的 blocked-by 關係，寫入後回讀。
- assignee、label 與相依的寫入一律是「加上或移除指定的一項」，不送出整組清單，避免蓋掉別人同時做的變更。工具只能整組寫入時，視為沒有這個操作。

### `create` 的調整（`repo-issue`）

- 新票帶一個分流 label：使用者指定的那一個，沒有指定時是 `needs-triage`。使用者明說不加 label 時不加。
- 來源中「要等另一張 Issue 關閉」的相依，除了照舊寫在正文的 `## Dependencies`，另外建立原生的 blocked-by 關係。其他相依（等 PR 合併、等部署、等驗收）只寫在正文。
- 有原生相依的新票，先建立（不帶分流 label）、逐一確認相依都記錄了，最後才加上分流 label；在那之前票不會出現在可接清單，也不會被自動挑選。

### 關票方式（`repo-pr`、流程文件）（**BREAKING**）

- PR 說明的 References 可以寫 `- Closes #N`。有證據顯示 PR 完成了該 Issue 的全部範圍（每項驗收條件都對得上已發布的變更與驗證，或使用者確認工作已完成；只要求「改成合併時關閉」不算）、合併後不需要再驗收、不是只有設計的 PR、base 是 repo 的預設分支、Issue 在同一個 repo、repo 沒有停用自動關票時，`create` 不必另外詢問就寫 `Closes`；其餘情況寫 `Refs` 並回報原因。
- `update` 用同一套條件：只有使用者明確要求才改成 `Closes`；描述較新的版本時，已不符合條件的 `Closes` 會改回 `Refs`。發布可以合併的 Closure 之前重新檢查，不符合就不發布。
- 回報只說「預期合併後關閉」。合併後分開回報 PR 與 Issue 的狀態；只有平台的關票事件指向這張 PR 時，才說是它關的。
- `Closes` 只出現在 PR 說明。Issue 貼文、PR 回覆、commit 訊息仍然只用 `Refs`。
- 合併帶有 `Closes #N` 的 PR 視為關閉該 Issue 的授權；`docs/openspec-workflow.md` 第 5 節、`docs/repo-handoff.md`、`docs/workflow/local-development.md` 與對應的規格跟著修改。由合併關閉的票不補 Issue Closure；skill 自己執行的關閉仍然先發布並回讀 Closure。
- `github-pr` 規格中原本的 scenario「Description never closes an Issue by keyword」保留名稱，內容改為只適用於不符合關票條件的 Issue。沒有 PR、PR 只做一部分、或合併後還要驗收的票，仍然用 `repo-issue close` 另外關。
- 不合併就關閉 PR（`repo-pr close`）不會關票，這點不變。

### 配套

- `repo-issue-agent`（Claude 與 Codex）接受新操作；結果一律標明回讀等級。
- 每種工具的參考檔（`tool-gh.md`、`tool-github-mcp.md`）加入新動作；GitLab 仍然只說明尚未支援。
- 題庫、測試與文件（`docs/repo-handoff.md`、`docs/skills/`、`AGENTS.md`、`docs/agent-protocol.md`）同步更新。

### 不做

- 不處理 sub-issue（父子票）。
- 不做自動分流：Agent 不會自己把票升為 `ready-for-agent`。
- 不做認領的原子鎖；接受一兩秒的空窗與偶爾撞票（觀察到撞票的一方撤回）。同一個帳號下的多個 Agent 無法用 assignee 區分彼此，這是已知限制。
- 不做「認領後自動開始實作」的流程；認領之後怎麼做，仍由 `docs/openspec-workflow.md` 決定。
- 不改 commit 訊息的引用規則，不改 trailer。
- 不實作 GitLab。

## Capabilities

### New Capabilities

- `issue-work-queue`：以分流 label、assignee 與原生相依表示 Issue 的佇列狀態，並定義查詢可接的票、認領、放棄認領、分流與相依的行為。

### Modified Capabilities

- `github-issue`：入口新增佇列操作；關票的 requirement 改名並說明已關閉的票如何回報；委派 agent 接受新操作。
- `github-pr`：PR 說明可以用 `Closes #N` 表示合併時關票，並定義資格、`create` 與 `update` 共用的判斷、預期與實際關閉的回報。
- `github-change-handoff`：直接關聯多一種寫法 `- Closes #N`，讀取端把它視為直接處理的 Issue；「先發布 Closure 再關閉」限定於 skill 自己執行的關閉。
- `git-commit-writer`、`openspec-commit`、`change-review`：讀取關聯證據時認得 PR 說明中的 `- Closes #N`；commit 的輸出仍是 `Refs:`。
- `openspec-change-lifecycle`：Issue 關閉仍是獨立階段，但合併帶有 `Closes` 的 PR 即授權關閉該 Issue。

## Impact

- 來源：`template/common/skills/repo-issue/`（`SKILL.md`、三份工具參考檔、`references/examples.md`）、`template/common/skills/repo-pr/`（`SKILL.md`、`references/examples.md`；共用區塊 `shared-frame` 兩份一起改）、
  `template/common/.claude/agents/repo-issue-agent.md`、`template/common/.codex/agents/repo-issue-agent.toml`、`template/common/docs/{openspec-workflow,repo-handoff,agent-protocol}.md`、`docs/workflow/local-development.md`。
- 讀取端：`change-review`、`openspec-commit`、`git-commit-writer`（skill 與 Claude、Codex 兩份原生定義）、`repo-pr` 中為 commit 蒐集引用的段落，都要認得 `- Closes #N`。
- 測試與題庫：`tests/test_repo_handoff.sh`、`tests/test_repo_pr_publication.sh`、`tests/acceptance/{repo-issue,repo-pr,shared}.md`。
- 文件：`AGENTS.md`、`docs/skills/repo-issue.md`、`docs/skills/repo-pr.md`、`README.md` 中的相關說明。
- 對使用者：
  - 第一次在某個 repo 建立 Issue 或分流時，會在該 repo 建立缺少的分流 label（需要對應的權限；被拒絕時回報，不改用其他方式）。
  - 說明中以 `Closes` 列出的 Issue，預期在 PR 合併時由平台關閉；實際是否關閉取決於 repo 的設定，skill 在回報時會分開說明預期與讀到的實際狀態。不想自動關的票，在要求建立 PR 時說明，或事後要求改成 `Refs`。
  - 原生相依需要平台支援 issue dependencies；不支援時回報，正文的 `## Dependencies` 仍然保留。
- 驗收條件：
  - 對一組 open 的票，`next` 只列出同時符合四個條件的票，順序固定。
  - `claim` 在回讀確認 assignee 只有自己之前，不回報已認領；撞票時撤回；別人在讀寫之間加入的 assignee 不會被蓋掉。
  - `release` 之後票回到可接狀態（label 不變、自己不在 assignee 中），且留有一則說明。
  - `triage` 之後票恰好有一個分流 label。
  - `repo-pr create` 與 `update` 依同一套資格寫 `Closes` 或 `Refs`，回報中說明預期合併後關閉哪些票、其餘為什麼是 `Refs`。
  - 帶有原生相依的新票，在相依確認之前不會出現在可接清單。
  - 完整檢查全部通過，`openspec validate issue-work-queue --strict` 通過。

# Design

## Context

動機見 `proposal.md`。這裡只列影響做法的現況：

- **共同外框。** `github-issue` 與 `github-pr` 的 `SKILL.md` 各有一段 `<!-- shared-frame:start -->`…`<!-- shared-frame:end -->`（各約 130 行），
  內容是 Handoff、Next actions、Author 的版面與規則；`tests/test_github_handoff.sh` 用 `frame_of()` 取出兩段比對是否逐位元相同。
- **署名規則分散在四處。** `git-commit-writer/SKILL.md`（Step 5–6）、兩份 `git-commit-writer-agent` 定義、共同外框的 Author 小節，
  以及 `github-pr` create 自己做 scoped commit 時硬寫的 trailer 順序（`github-pr/SKILL.md` Step 5）。commit 帶 provider email，貼文明文不帶。
- **Session ID 的讀取者。** `change-review` Step 6 從 PR 上實作回覆的 Author 讀 `SESSION-ID`／`XIRP-SESSION-ID` 找實作者；
  批准紀錄（`github-pr/references/approval-records.md`）的 `recorded_by` 另外記 Session reference 與 type。
- **關聯的讀取者。** Handoff 區塊的欄位被四個地方讀：Issue create 的防重複、`change-review` Step 1 解析 Change 與 PR、
  `openspec-commit` 收集直接處理的 Issue／PR、`git-commit-writer` 的 `github_references` 證據來源。
- **`handoff-author` 與兩層安裝。** `agent-handoff` skill 的腳本輸出四行 Author。`scripts/handoff/lib/handoff.sh` 的 `ho_author()` 把角色 prompt 的 `{author}`
  換成「用 `handoff-author` 產生 Author 區塊」。這份 `handoff.sh` 由 `scripts/handoff/install.sh` 裝到使用者層（`~/.config/wk-workflow/handoff/lib/`），
  skill 與腳本則由 `scripts/skills/install.sh` 裝到各 repo；兩個 installer 分開執行。專案 installer 用不帶 `--delete` 的 `rsync`，從 template 刪掉的檔案在已安裝的 repo 仍會留著。
- **PR update。** 現行規則允許更新舊格式的說明：有 `wk-agent-ops:handoff` marker 時在 marker 內更新，保留 marker 外的人工內容與批准證據。
- **驗收題庫。** `tests/acceptance/` 的案例以離線重播驗收 Agent 的決策；`tests/test_github_handoff.sh` 以案例代號（例如 GI-53 至 GI-55、GP-93、GP-94）作為回歸錨點，
  `tests/test_acceptance_bank.sh` 只檢查題庫結構。

限制：skill、agent、rule 一律改 `template/common/`，再跑 `scripts/skills/install.sh`；每個入口 skill 必須自足，不能要求讀另一個 skill 的檔案。

## Goals / Non-Goals

**Goals:**

- 貼文只剩「內容、Next actions、trailer」三部分，兩個 skill 的共同外框明顯縮短。
- commit、Issue、PR 的 trailer 規則只有一種寫法，所有寫入路徑都用它。
- repo 能用一個進 git 的檔案調整 trailer，不需要改 skill，也不能藉此改寫歸屬或加回已移除的欄位。
- 移除欄位後，原本靠它們運作的流程（關聯解析、批准紀錄、暫停摘要、迴圈的角色 prompt）都有明確的新做法。

**Non-Goals:**

- 不改寫或遷移任何既有 Issue、PR、留言、批准事件。
- 不動 commit 的 `Committed-By` 規則本身、交件單與 routing log 的欄位、迴圈的路由與通知。
- 不解禁 `Closes`／`Fixes`，不使用 GitHub 原生的 sub-issue 或相依功能，不寫 label 或 assignee。
- 不改 skill 名稱，不把 `gh` 指令抽出 skill，不改「目標 repo 要明確指定」與現有的回讀步驟。
- 不寫任何會解析或套用 trailer 範本的腳本；覆寫不支援自訂佔位符。
- 不清理已安裝 repo 裡舊的 `handoff-author`。

## Decisions

### D1：trailer 規則放在三個 skill 各自的共用區塊，所有寫入路徑都指向它

在 `git-commit-writer`、`github-issue`、`github-pr` 的 `SKILL.md` 各放一段 `<!-- attribution-trailers:start -->`…`<!-- attribution-trailers:end -->`，
內容相同：預設兩行、email 對應表、model 的認定、人類直接發文不加、覆寫檔的讀法與無效時的處理。`tests/test_github_handoff.sh` 比對三份是否逐位元相同。

寫入路徑共五條，全部改為依這個區塊：

| 路徑 | 位置 | 改法 |
|---|---|---|
| root session 用 skill commit | `git-commit-writer/SKILL.md` | 原本重複的規則改為指向區塊 |
| 委派 commit | 兩份 `git-commit-writer-agent` 定義 | 寫明覆寫規則；`Committed-By` 接在署名各行之後 |
| `github-pr create` 的 scoped commit | `github-pr/SKILL.md` Step 5 | 刪掉硬寫的兩行與對應表，改為「`Refs:` 之後接區塊定義的 trailer」 |
| Issue 貼文 | `github-issue` 共同外框 | 見 D3 |
| PR 貼文 | `github-pr` 共同外框 | 見 D3 |

commit 訊息的 trailer 順序固定為：`Refs:`（有才寫）、署名各行（預設兩行，或覆寫範本的各行）、`Committed-By`（只有委派時，一行）。
`Committed-By`、Pi 讀 `PI_MODEL`、`assisting_model` 輸入屬於 commit 專屬規則，留在區塊之外。

- 替代方案：寫進 managed 的 `docs/agent-protocol.md`。不採用，因為入口 skill 規定要自足，而且 protocol 每個任務都載入。
- 替代方案：只寫在 `git-commit-writer`，其他 skill 指過去。不採用，同樣違反自足。

### D2：覆寫檔是 `docs/agent-trailers.md`，只能做有限的調整

檔案是一般的 Markdown，可以有說明文字，但只能有一個 fenced code block，該區塊就是 trailer 範本。由 Agent 讀取，沒有腳本套用。

**範本的規則：**

| 項目 | 規則 |
|---|---|
| `Co-Authored-By` 行 | 恰好一行，值只能是 `{tool} {email}` 或 `{tool}` |
| `AI-Assisted-By` 行 | 恰好一行，值只能是 `{model}` |
| 其他行 | 固定文字的 `Key: value`，不含佔位符 |
| 保留的 key（不得出現） | `Committed-By`、`Refs`、`Closes`、`Fixes`、`Resolves`、`SESSION-ID`、`XIRP-SESSION-ID`、`Posted-By` |
| key 的比對 | 不分大小寫。`refs: #33` 視同 `Refs`；`co-authored-by` 與 `Co-Authored-By` 算同一個 key，出現兩次即重複 |
| 固定文字的值 | 不得含 trailer 本來就不能揭露的資料：本機絕對路徑、hostname、credential、Session 識別碼；也不得把關閉用語（close、fix、resolve 的任何形式）和 Issue／PR 引用寫在一起，例如 `Note: Fixes #19` |
| 佔位符 | 只有 `{tool}`、`{email}`、`{model}`，填法與預設相同 |

因此覆寫能做的只有三件事：調整行的順序、決定帶不帶 email、加上固定文字的行。它不能把工具或 model 寫死成別的值，
不能加回已移除的 Session 或 `Posted-By`，也不能重複 `Refs`、`Committed-By` 這些另有規則的 trailer。
key 不分大小寫比對，是因為 Git 處理 trailer 時就把大小寫不同的 key 當成同一個；`refs: #33` 若被放行，會和 commit 的 `Refs:` 互相取代。
「不寫 `Closes`／`Fixes`」是 commit 與貼文既有的規則，優先於覆寫；所以保留 key 擋不住的 `Note: Fixes #19` 由值的檢查擋下，結果同樣是整份範本無效、退回預設，貼文仍用 `Refs`。
不含引用的一般文字（例如 `Team: platform fixes squad`）不受影響。上表任何一項不符，整份範本無效。

**不合格時：** 改用內建預設並回報原因。只有 trailer 退回預設，這次寫入的目標、內容、引用與其他判斷都和沒有覆寫檔時相同，寫入照常完成。

**讀哪一份：** 讀寫入當下所在工作樹裡的檔案，以工作樹的現況為準（包含尚未 commit 的修改）。只有寫入目標是這個 checkout 自己的 repo 時才套用；
PR 的 base 或 head 是這個 repo 就算。對別的 repo 發 Issue、或沒有目標 repo 的工作樹時，用預設。不透過網路去讀別的 repo 的覆寫檔。

**安裝：** installer 不建立這個檔案（`template/common/docs/` 不放範本），也不列入 `MANAGED_FILES`，所以重跑 installer 不會動它。

- 路徑選 `docs/` 的理由：protocol 規定專案自己的規則放在 `AGENTS.md` 或 `docs/`；`.claude/`、`.agents/` 是 installer 管理的目錄。
- 替代方案：支援自訂佔位符（例如 `Reviewed-By: {reviewer}`）。不採用。值的來源與查證方式要由每個 repo 自己描述，Agent 的解讀會不一致，
  而且這是把 Session ID 之類的欄位加回來的管道。等真的有 repo 需要動態值時再另開 change。
- 替代方案：`~/.config/` 下的個人覆寫。不採用，使用者已確認 trailer 是團隊的。

### D3：貼文的 trailer 沒有標題，是貼文的最後一段

`## Author` 標題移除，trailer 接在 Next actions 之後、與前文空一行。GitHub 在 Issue、PR、留言裡會把單一換行顯示成換行，各行不會黏在一起。
email 沿用 commit 的已驗證對應表（Codex、Claude Code），其他工具含 Pi 只寫名稱。這等於撤銷現行「貼文不帶 provider email」的規定，讓三處一致。

model 是寫入當下 root session 所知的 model。啟動者在 prompt 裡告知的 model 也算已知，但只在 Session 沒有更新的資訊時採用（見 D8）。
委派貼文時，`github-issue-agent`、`github-pr-agent` 照抄呼叫端給的工具與 model，不加自己的紀錄。

### D4：Handoff 區塊移除；關聯只有兩種可辨認的寫法

| 原 Handoff 行 | 新寫法 |
|---|---|
| `openspec-change` | `## References` 的一行 `- OpenSpec change: <change-id>`，確認了才寫；Issue 與 PR 相同 |
| `issue`（PR 直接處理的 Issue） | `## References` 的一行 `- Refs #N`，跨 repo 時 `- Refs <完整 URL>` |
| `pull-request` | 不寫；GitHub 會在 Issue 上顯示引用它的 PR |
| `branch` | 不寫；PR 頁面顯示 head branch，Issue 不需要 |
| `work-item` | 不寫；本機紀錄別人讀不到 |
| `depends-on` | `## Dependencies` 的一項，連結加解除條件 |

沒有任何關聯時什麼都不寫，也不寫「目前尚無關聯」這類句子。

**三種關係的分界：**

- **直接關聯**：References 裡的 `- OpenSpec change:` 與 `- Refs` 行，或舊格式 Handoff 的對應欄位。
- **依賴**：Dependencies 區段的項目。
- **背景**：其他任何提及，包含內文或留言裡順帶提到的 Change 名稱、Issue 編號。背景不構成關聯，也不會被傳給 commit writer。

留言也適用同一規則：留言要有 `- OpenSpec change:` 這一行才算補上關聯，「等 add-export 完成」這種句子不算。

**讀取端：**

| 讀取者 | 讀什麼 | 新格式 | 舊格式 |
|---|---|---|---|
| `github-issue` create／update 的既有 Issue 辨識 | Issue 的 Change | References 行（正文或留言） | Handoff 的 `openspec-change` |
| `github-pr` 找既有 PR | base、完整的 head、與這件工作的關聯 | 現行的查法不變：base branch、head 的 repo／owner／branch、工作關聯，多個候選時列出並詢問 | 只是不再把 Handoff 的 `branch` 行當成佐證 |
| `github-pr create` 的 scoped commit | 這件工作直接處理的 Issue／PR | 已讀過的貼文中，References 指名這個 Change 的 Issue，或 `- Refs` 行 | 已讀過的 Handoff 的 `issue`、`pull-request` |
| `change-review` Step 1 | Issue／PR 的 Change、Issue 對應的 PR | References 行；PR 由 GitHub 的交叉引用與 PR 清單查 | Handoff 的 `openspec-change`、`pull-request` |
| `openspec-commit` 收集直接引用 | PR 直接處理的 Issue | 已讀過的 PR 說明裡的 `- Refs` 行 | 已讀過的 Handoff 的 `issue`、`pull-request` |
| `git-commit-writer` 的 `github_references` 證據 | 同上 | 同上 | 同上 |

找既有 PR 這一項要特別說明：移除的只有貼文裡的 `branch` 行，比對 PR 的條件一項都沒少。同一個 head 對 `main` 與 `release` 各有一個 PR 時，仍以選定的 base 區分；沒有選定 base 就列出兩者並詢問。

舊格式的 `branch`、`work-item`、`depends-on` 不再被任何流程讀取。這是有意的：`branch` 與 `depends-on` 原本就不是直接關聯，`work-item` 只是本機線索。
新舊格式對同一則貼文給出不同的 Change 時，回報兩者並詢問，不擇一。`openspec-commit` 仍然不為了補引用而另外查 GitHub。

使用者原本傾向 Issue 完全不寫 Change，後來確認保留選填的一行。原因是防重複：現行規格要求「對同一個 Change 重複 create 時回傳既有 Issue」，
判斷依據就是 Issue 上記錄的 Change；完全不寫的話，重複 create 只能靠標題與內容比對，結果會變成每次都要問使用者。

- 替代方案：把 Issue 編號寫回 Change 的 `proposal.md` 當作關聯。不採用，`github-issue` 明文不修改 Change。

### D5：既有內容的處理路徑

新寫的內容一律是新格式：Issue create、PR create 的正文，以及任何新的留言或回覆（不論接在什麼格式之後，都不動既有的正文與留言）。

PR update 先判定目標說明屬於哪一類，再決定怎麼改。判定依序進行，先符合者為準：

| 順序 | 判定條件 | 類別 | 做法 |
|---|---|---|---|
| 1 | 有 `## Handoff` 標題、`## Author` 標題，或舊的 `wk-agent-ops:handoff` marker（任一即可） | 舊格式 | 被授權的工作段落就地修改（有 marker 時在 marker 內）；新確認的關聯加成 References 行；Handoff 區塊、Author 區塊、人工附註、批准證據逐位元不變；不補 trailer |
| 2 | 以上皆無，且結尾是署名 trailer | 新格式 | 改被授權的段落與 References 行；結尾的 trailer 換成這次更新者的 |
| 3 | 以上皆無，結尾也沒有 trailer（例如人類手寫的說明） | 一般 | 改被授權的段落；新確認的關聯加成 References 行；不補 trailer |

一句話的規則：update 只會替換既有的結尾 trailer，從不新增；舊區塊永遠不動。只有 marker、沒有兩個標題的說明屬於第 1 類。
**References 行放在哪裡。** 先定出可編輯的範圍：有舊 marker 時是 marker 之間，否則是整份正文。範圍內已有 `## References` 就加在裡面。沒有時新增該區段，
放在範圍內第一個出現的下列位置之前：`## Next actions` 標題、`## Author` 標題、結尾的 trailer；三者都沒有時放在範圍的最後。
因此只有一對 marker 的說明，References 加在 marker 內的最後，marker 外一個字都不寫；只有 Goal 的手寫說明，References 加在正文最後，不加 trailer。

舊格式說明不補 trailer 的理由：它已有 Author 區塊作為當時的署名紀錄，再加一段會讓同一則說明有兩種署名。
邊界不清楚時（marker 破損或重複、標題重複、Author 區塊沒有明確結尾）先詢問，不以整份取代來「轉成新格式」。已知有其他寫入者正在更新同一份說明時，維持現行規則：先確定單一寫入者。
`openspec-commit` 呼叫 update 時走同一套規則，回讀要求不變。

共同外框裡解讀舊格式的段落（`null` 欄位、`方式`／`人類` 行、`SESSION-ID: <id> (xirp)`、舊的代發標記）全部刪除，只留本節的規則與 D4 的舊格式讀取。

### D6：Checkpoint 併入進度留言，但摘要的語義保留

Issue update 與 PR reply 不再有 Checkpoint 這個類型與版面；PR reply 的類型剩 Review、Changes、進度、Closure。原本 Checkpoint 承擔的要求全部移到進度留言：

- **寫的人**：因暫停、轉交或多輪重大討論而寫時，講清楚現況、已確認的決策或結果、未決問題、已發布的版本或尚未發布的工作、證據與 Next actions；
  連結正式的任務清單，不複製它；例行進度維持精簡。
- **讀的人**：對照摘要之後的事件與目前版本，不把最新一則摘要當成最新狀態；重疊的摘要互相矛盾時提出來協調，不用時間戳自行裁決。
- 既有的 Checkpoint 貼文照一般摘要讀取。

規格上這是把 `github-change-handoff` 的 Checkpoint 要求改名並保留內容，不是刪除。Closure 的「先發布並回讀，再變更狀態」不變。

### D7：`change-review` 只把結果送給使用者指定的 Session

刪除從 Author 讀身分、區分 native 與 Xirp ID、核對本機對應的所有步驟。是否直接送訊息分兩種情境，互不重疊。

**在交接迴圈內**：審查者自己不送任何訊息，即使使用者指定了 Session。交件單怎麼寫、何時是 `status: blocked`、由 hook 轉給誰，全部依現行的迴圈規則，這次不改：
明確排除通知或要求 local-only 時交件單為 `blocked`；PR 回覆未確認時為 `blocked`；明確要求「不發 GitHub 但交給實作者」時為 `done`；完成流程呼叫的 final-version review 不寫交件單。

**不在迴圈內**：依下表決定，各列條件互斥。

| 使用者是否指定 Session | 這次請求對通知與 GitHub 的指示 | 報告狀態 | 動作 |
|---|---|---|---|
| 否 | 任何（含明確排除通知） | 任何 | 不送、不詢問；回報 PR 回覆的 URL，或回傳可轉交的訊息 |
| 是 | 同一請求又說不要通知任何人 | 任何 | 指出衝突並詢問；得到答覆前不送 |
| 是 | 只說 local-only，沒說可否在本機送出 | 任何 | 指出衝突並詢問；得到答覆前不送 |
| 是 | 明確說不發 GitHub、但把結果送給該 Session | 本地報告已儲存 | 送一則，附本地報告路徑 |
| 是 | 沒有其他限制，有 PR | Review 回覆已回讀確認 | 送一則，附回覆 URL |
| 是 | 沒有其他限制，有 PR | 回覆被拒、逾時或未確認 | 不送；不以本機訊息代替 |
| 是 | 沒有其他限制，確認沒有 PR | 本地報告已儲存 | 送一則，附本地報告路徑 |
| 是 | 沒有其他限制，PR 查找失敗（unknown） | 本地報告已儲存 | 送一則，附本地報告路徑，並寫明 PR 查找結果不明；不說成「沒有 PR」，也不說成已發布 |
| 是 | 允許在本機送出的任一情況 | 本地報告無法儲存或回讀 | 不送；把報告內容回傳給使用者，並回報沒有可靠的報告位置 |

「只說 local-only」與「明確說不發 GitHub 但送給某 Session」的區別沿用迴圈規則裡已有的分法：前者沒有交代能不能在本機送出，所以要問；後者已經講明。

「送一則」的前提是上表中報告位置已確認的那幾列；表中沒有對應的狀態一律不送。「PR 查找不明」與「確認沒有 PR」維持現行規格的區別。

訊息內容：結論、報告位置、受審版本或快照、Finding ID、下一步。在可以送的列中，任何結論都送，因為使用者要的是結果；是否要求對方修正由結論決定——
`pass` 與「審查者自己缺少環境」造成的 `blocked` 只告知結果，不要求修正。這保留了現行「通過不觸發修正通知」的意思。

Session 識別碼照使用者給的原樣使用，交給接受該種識別碼的 Session 工具；不在 native ID 與管理 ID 之間轉換。工具無法把它對應到唯一一個 Session 時視為未送達，
回傳完整訊息並說明原因。「已送出」與「已讀、已開始修」分開回報。

**本地報告的格式（Step 4）。** 現行 Step 4 要求報告放在 Handoff／Author 外框裡並記兩種 Session ID。改為：本地報告與 PR 回覆用同一份 Review 版面——
受審版本或快照、Review-ID、結論、穩定 ID 的 Finding、Verification、Next actions——結尾是審查者的 trailer，沒有 Handoff、Author 與 Session ID。
Work Item 規範對本地審查紀錄要求的欄位（Scope and Baseline 的 Reviewer、審查範圍、版本依據、未提交內容、實際執行的檢查）照樣保留，那是 Work Item 的規定，不是貼文格式。
trailer 依共用規則決定（預設兩行，或 repo 的覆寫範本），迴圈內外相同。這樣之後把本地報告補發到 PR 時，不需要先刪掉什麼。

### D8：不再提供 `handoff-author`；角色 prompt 提供啟動資訊，trailer 仍依共用規則

`ho_author()` 保留函式與 `{author}` 佔位符（已安裝 repo 的 `.agent-handoff/roles.yaml` 仍在用），輸出改成一句話：
這個角色啟動時的工具與範本 model 是什麼；GitHub 回覆與報告的結尾，依所用 skill 的 trailer 規則寫。工具名稱沿用 `ho_harness_tool` 的結果。

範本 model 是啟動資訊，不是指定值。依 D3，它只在角色沒有更新的資訊時算作已知的 model；角色知道自己換了 model 就寫目前的，repo 有覆寫範本就照範本。
這樣迴圈內與迴圈外的貼文用同一套規則。交件單與 routing log 的欄位不變，它們本來就另外記錄 Session 與 model。

從 template 刪除 `agent-handoff/scripts/handoff-author`、`agent-handoff/SKILL.md` 的對應小節，以及四份 GitHub agent 定義的 `author_file` 輸入。
agent 定義改成接受呼叫端的 `tool` 與 `model`：缺 `tool` 就不寫入並回報；缺 `model` 就省略 model 行並回報。

**兩層安裝：只支援兩層同版。** runtime（使用者層）與 skill（專案層）必須一起升級，中間狀態不保證輸出格式：

| 專案 skill | 使用者層 runtime | 是否支援 | 會發生什麼 | 怎麼恢復 |
|---|---|---|---|---|
| 新 | 新 | 支援 | 新格式 | — |
| 舊 | 舊 | 支援（尚未升級） | 舊格式 | — |
| 新 | 舊 | 不支援 | 舊 prompt 叫角色執行 `handoff-author` 並把輸出交給 agent 的 `author_file`，但新的 agent 定義已不接受它，新 skill 也沒有 Author 區塊；全新安裝的 repo 連腳本都沒有。委派的 PR 回覆可能因缺少 `tool` 而被拒寫，該輪因此沒有回覆、交付卡住 | 執行 `bash scripts/handoff/install.sh` 升級 runtime，再重新啟動該輪 |
| 舊 | 新 | 不支援 | 新 prompt 不提腳本，角色依舊 skill 寫舊格式的 Author，但沒有腳本代抄 Session ID | 在該 repo 執行 `bash scripts/skills/install.sh` |
| 任一層升級時有進行中的迴圈 | — | 不支援 | 已送出的 prompt 不會改變；後續的貼文格式不確定，委派的回覆也可能被拒寫 | 先完成或以 `handoff-cleanup` 結束迴圈，升級後重新啟動 |

不支援的狀態不會遺失已寫入的資料或交件單，但不只是格式問題：該輪可能發不出必要的 PR 回覆，迴圈因此停在 `blocked` 等人處理。做法：

- 升級順序：先確認沒有進行中的迴圈，再升級 runtime，最後升級各 repo 的專案 skill。回復時順序相同。
- 專案 installer 在兩種情況印出警告並指出解法，仍以成功結束：使用者層的 `lib/handoff.sh` 仍提到 `handoff-author`（runtime 過舊，先升級再啟動迴圈）；
  這個 repo 的任一 worktree 有進行中的迴圈（`.agent-handoff/*/loop.yaml` 存在）。範圍和 runtime 找迴圈時一樣是整個 repo 的所有 worktree，
  因為 `handoff-start` 可以把 `loop.yaml` 寫在另外建立的實作 worktree 裡，只看安裝目標會漏掉。警告要指出迴圈所在的 worktree。沒有安裝 runtime 時不警告。
- 專案 installer 不刪除已安裝的 `handoff-author`。它在升級後沒有人呼叫；留著是為了不在不支援的狀態下再多製造一個「找不到檔案」的錯誤，不代表該狀態受支援。
- 「舊 skill 加新 runtime」無法由新程式偵測（那個 repo 沒有重跑 installer），只能靠文件說明的升級步驟。

- 替代方案：讓新的 agent 定義繼續接受 `author_file` 以相容舊 runtime。不採用，那等於保留整套 Author 區塊的寫入路徑，和這次的目的相反。
- 替代方案：保留腳本，改成只印兩行。不採用，腳本不會讀 repo 的覆寫範本，迴圈內外會變成兩套規則。

### D9：`Committed-By` 規則不動，只明確它的位置

commit 的委派紀錄維持現狀，位置在署名各行之後（有覆寫範本時，在範本最後一行之後），一次、一行。root session 自己 commit 時不加。
這次只移除 GitHub 貼文的 `Posted-By`，兩者因此不對稱：委派的 commit 記得是哪個 agent 送出的，委派的貼文不記。

### D10：批准紀錄的 `recorded_by` 只寫工具

新的批准事件與取代事件，`recorded_by` 由 `Agent-Tool <工具> · Session <reference>（<type>）` 改為 `Agent-Tool <工具>`；
`approval-records.md` 的完整 provenance 表刪除 Session reference／type 與 `Machine-Alias` 兩列，保留 role、工具、model、時間、revision。
事件外層依共同外框，結尾是記錄者的 trailer。其餘欄位（status、approved_by、approved_at、approved_scope、artifact_revision、source_kind、source_ref、recorded_at、supersedes）不變。

判定哪一則批准有效，一直是看來源、範圍、版本與取代關係，不看 Session；所以舊事件照原樣有效，不改寫。發布帳號只代表發布者，這點也不變。

## 資料流

```
寫入 commit／Issue／PR
        |
        v
寫入目標是這個 checkout 自己的 repo？ ──否──> 預設兩行
        |
       是
        v
工作樹有 docs/agent-trailers.md？ ──沒有──> 預設兩行
        |
       有
        v
範本合格？（一個 fenced block；兩行署名各一、值未寫死；其他行為固定文字；無保留 key）
        |                         |
       是                        否
        |                         v
        v                  預設兩行，回報原因；其餘判斷不變
   用範本各行
        |
        v
填 {tool}（目前寫入的工具）、{email}（對應表，查不到就不寫）、{model}（寫入當下所知；不知道就省略該行並回報）
        |
        v
commit：Refs（有才寫）→ 署名各行 → Committed-By（僅委派）
貼文：貼文最後一段，前面空一行，不加標題
```

## TDD 策略與測試邊界

改的是 Markdown 的 skill 與 agent 定義、一小段 shell（`ho_author()`）與 installer 的一個檢查。驗證分三層，各驗不同的東西：

| 層 | 驗什麼 | 工具 |
|---|---|---|
| 來源文字 | skill、agent 定義、references 的規則與版面；三份 trailer 區塊相同；共同外框相同 | 現有 `tests/test_*.sh` 的 `grep`／`awk` 斷言 |
| 渲染結果與腳本行為 | `ho_author()` 渲染出的 prompt；installer 對覆寫檔與過舊 runtime 的行為 | `tests/handoff/*.sh` 的假 CLI 與暫存 `HOME`；`tests/test_github_handoff.sh` 的暫存安裝目標 |
| Agent 的決策 | 讀了 skill 之後會提出哪些呼叫、寫出什麼內容 | `tests/acceptance/` 的案例離線重播 |

- **每個 task 是一個可驗證的行為切片**，包含：受影響的驗收案例（預期結果）、來源文字的斷言、來源修改、離線重播。順序是先寫案例的預期判定與斷言並跑出 Red，再改來源轉 Green，最後重播受影響的案例。
- **Red 的有效性**：Red 必須是「新行為尚未成立」造成的斷言失敗。要求舊格式存在的既有斷言先改成新斷言再跑；語法、fixture 或路徑錯誤造成的失敗不算。
  預期一開始就通過的檢查（例如 installer 不碰覆寫檔）記為「行為已存在」，不當作 Red。
- **禁止字樣的斷言有明確範圍**：只掃來源中「現行規則與版面」的部分，不做全樹的禁止。兩類內容明確允許出現舊字樣：
  標明為舊格式的 fixture（驗收案例的 Fixture 與模擬回覆、references 裡的舊格式範例），以及規則本身提到舊欄位的句子（D4、D5 的舊格式讀取、覆寫的保留 key 清單）。
  驗收案例則檢查「預期呼叫」與「判定」欄位不要求寫出舊欄位。
- **案例代號保留**：`tests/test_github_handoff.sh` 錨定的代號（GI-53 至 GI-55、GP-93、GP-94 等）保留代號、改寫內容；確實要刪除的案例，在同一個 task 更新測試的錨點與「同 X-NN」的引用，
  並依 `tests/acceptance/README.md` 的去重準則記錄。
- **離線重播**依 `tests/acceptance/README.md`：正常啟動的 Agent Session 只讀受測 skill 與案例的 Fixture、模擬回覆，說明它會提出的呼叫與輸出，再比對預期呼叫、禁止與判定。
  預期判定在重播前寫定，之後不為了追認結果而修改。每個 task 重播自己的案例，結果（案例檔版本、輸入、實際輸出摘要、差異、每案結果、使用的工具與 model）寫在 Work Item 的 `agents/` 下，不寫進 `docs/`。
  重播不對 GitHub 發出真實請求，不能用來宣稱真的發過貼文。
- **切片的邊界**：共同外框由兩個 skill 共用且受逐位元比對，所以凡是改外框的 task，都在同一個 task 內改完 Issue 與 PR 兩邊引用它的所有版面（包含在第 4 組才移除的 Checkpoint 版面）、範例與對應斷言；不留下「外框已改、另一邊版面未改」的中間狀態。
  改變寫入格式之前，先讓讀取端接受新舊兩種格式：第 3 組先做讀取端的 task，最後才做寫入格式的 task，所以任何時點讀取端都認得當時寫得出來的格式。
  需要兩個輸出都到位才能比對的驗收（例如 scoped commit 與 PR 說明的署名相同），放在後一個輸出完成的 task。
  共同外框的 Author 規則被三種寫入入口引用——Session 自己發文、委派給專用 agent、記錄批准事件——所以這三者的署名在同一個 task（2.1）改完；批准事件正文的 `recorded_by` 與外層無關，留在自己的 task（2.2）。
  每個 task 結束時，它列出的測試檔都要能通過。案例的新預期、fixture、來源修改與重播放在同一個 task；例如 GI-53 至 GI-55、GP-93、GP-94 在委派的 task 才改寫，之前的 task 不碰它們。
- **兩層安裝**：升級路徑以暫存 `HOME` 與暫存 repo 自動測試（先裝舊版的 fixture，再依序跑兩個 installer，檢查渲染出的 prompt 與 agent 定義的輸入）。
  回復路徑不適合放進常態測試，因為它需要變更前的整份來源；改為實作時做一次有紀錄的演練：寫定步驟與預期結果，在暫存 `HOME` 與變更前 commit 的工作樹上執行，記錄實際結果。
- **測試邊界**：不測 GitHub 如何顯示 trailer；不做真實的 GitHub 寫入。
- **檢查的層級**：每個 task 跑該 task 的測試檔；每組結束跑受影響的測試檔；最後跑全部並以任何一個失敗即非零的方式執行。
- **`openspec validate`**：`--strict` 目前回報兩個長度警告，都來自現行主規格本來就超過 500 字元的要求（`change-review` 的「Reports use the review format and the PR reply entry」593 字元、
  `git-commit-writer` 的「Emit tool attribution and model metadata」568 字元）。依 OpenSpec 的指引，MODIFIED 不為了長度拆分或刪減既有內容。
  因此最終檢查的通過條件是：`openspec validate`（非 strict）exit 0，而且 `--strict` 的輸出只有這兩個警告、沒有 ERROR。

## Risks / Trade-offs

- [新舊格式並存，同一個 Issue 或 PR 上會同時出現兩種貼文] → 不遷移是刻意的；D4、D5 規定各讀取端與 update 對兩種格式的處理，並有新舊混合的驗收案例。
- [沒有迴圈時，審查未通過不會自動通知實作者] → 使用者確認的行為改變。報告一定回報 PR 回覆的 URL；需要通知時在呼叫時指定 Session，或使用交接迴圈。
- [委派貼文看不出是哪個 agent 送出的] → 接受。GitHub 仍顯示發文帳號，trailer 記錄負責內容的工具與 model。
- [覆寫只支援固定文字，repo 想加動態值做不到] → 這一版刻意不做；需要時另開 change，屆時要一併定義值的來源與查證。
- [覆寫範本寫壞] → 只接受 D2 表中的形式，其餘一律退回預設並回報，不嘗試修復，也不影響寫入的其他部分。
- [舊貼文的 `depends-on`、`branch` 不再被讀取] → 沒有流程依賴它們做決定；依賴關係需要時由人從貼文閱讀。
- [已安裝 repo 留著沒人呼叫的 `handoff-author`] → 接受，見 D8；刪除它的風險比留著大。
- [runtime 與專案 skill 版本不一致，或升級時有進行中的迴圈] → 明列為不支援的狀態，見 D8；可能造成該輪發不出回覆而停在 `blocked`。能由新程式偵測的兩種情況由 installer 警告。
- [覆寫範本的固定文字是否含不可揭露的資料，要由 Agent 判斷] → 規則列出四類資料；判斷為是就整份無效並回報，寧可退回預設。
- [改動面大，漏改某份範例或案例] → 每個切片同時改來源、references 與案例，並以有範圍的斷言檢查；最後一組另做整體掃描並逐筆說明保留的舊字樣。
- [`Posted-By` 是 2026-11-22 才加入的] → 這次撤回它在貼文上的部分，`record-delegated-agent-attribution` 的 commit 部分不受影響。

## Migration Plan

1. 依 `tasks.md` 的順序修改 `template/common/`、`scripts/` 與測試，每組結束時測試通過。
2. 升級前先完成或結束進行中的交接迴圈；升級期間有迴圈在跑是不支援的狀態（D8）。
3. 在本 repo 升級：先 `bash scripts/handoff/install.sh`（使用者層 runtime），再 `bash scripts/skills/install.sh`（專案層 skill 與 managed 文件）。
4. 其他 repo 各自重跑 `scripts/skills/install.sh` 後採用新格式；runtime 是使用者層的，升級一次即可。不需要動既有的 Issue、PR、批准事件或 `.agent-handoff/roles.yaml`。
   還沒重跑的 repo 處於「舊 skill 加新 runtime」的不支援狀態，在那裡啟動迴圈前要先重跑。
5. 想調整 trailer 的 repo 自行新增 `docs/agent-trailers.md`。

回復方式：先完成或結束進行中的迴圈，revert 這個 change 的 commit，再依序重跑 `scripts/handoff/install.sh` 與各 repo 的 `scripts/skills/install.sh`；template 恢復 `handoff-author`，兩層回到舊版。
回復的演練在實作時做一次並留下紀錄（見 TDD 策略）。
回復前用新格式寫出的貼文沒有 Session ID，回復後 `change-review` 對那些貼文會回報找不到實作者並回傳可轉交的訊息，這是它現有的行為；
新格式的 References 行不被舊版的關聯辨識讀取，那些 Issue 重複 create 時會被當成沒有關聯而需要詢問。

## Open Questions

（無。`Closes`／`Fixes` 與原生相依、skill 改名與指令抽層、佇列的 label 與認領、覆寫的自訂佔位符屬於後續的 change，不影響這份設計。）

# Design

## Context

`repo-issue`、`repo-pr` 是只有文字指示的 skill（`SKILL.md` 加上每種工具一份的參考檔），由 Agent 讀了之後呼叫 `gh` 或 GitHub MCP。前兩個 change 已經完成：貼文格式與 trailer 精簡、skill 不綁平台、目標 repo 由 `scripts/resolve-repo` 推斷、工具順序固定、寫入確認分兩級。

現況與這次有關的規定：

- `repo-issue`「What this skill may change」明文：不改 Issue 的 body、title、labels、assignees。
- 共用區塊 `shared-frame`（兩個 skill 逐位元相同）明文：`Never write Closes or Fixes; use Refs`。
- `docs/openspec-workflow.md` 第 5 節與 `openspec-change-lifecycle` 規格：Issue 關閉是獨立階段，各自需要授權與證據。
- 寫入確認（`github-change-handoff`「Write confirmation depends on the kind of write」）：只有三種留言用回傳的 URL 確認，其餘一律回讀。這次新增的寫入全部落在「其餘」，所以這條規格不需要修改。

已確認的決策（Work Item `decisions.md`）：D-004 允許寫 label 與 assignee；D-005 五個 label 名稱；D-006 先查再設 assignee；D-014 狀態表示照 mattpocock/skills 的做法；D-015 預設合併即關票。

查證過的事實（2026-11-30）：

- 本機 `gh` 2.106.0：`gh issue edit` 有 `--add-assignee`／`--remove-assignee`（接受 `@me`）、`--add-label`／`--remove-label`、`--add-blocked-by`／`--remove-blocked-by`；`gh issue create` 有 `--blocked-by`；
  `gh issue view` 與 `gh issue list` 的 `--json` 欄位包含 `assignees`、`labels`、`blockedBy`、`blocking`；`gh label create` 有 `--description`。
- mattpocock/skills 1.3.1（`setup-matt-pocock-skills/issue-tracker-github.md`、`wayfinder/SKILL.md`、`to-tickets/SKILL.md`）：label 只表示分流；認領是 `gh issue edit <n> --add-assignee @me`，而且是第一個寫入；
  擋住用原生 issue dependencies（REST `issues/<n>/dependencies/blocked_by`，參數是 blocker 的資料庫 id）；可接的票是 open、沒有未關閉的 blocker、沒有 assignee。
- 審查中查證的事實（`reviews/codex-01a22a6b-issue-work-queue-r01.md`）：`gh issue edit` 的 assignee 旗標是「讀清單、寫回整組」，label 旗標的加與減是兩個各自的寫入、可能只成功一個；`blockedBy` 帶 `totalCount`，節點只取前 50 筆，節點有 `state`；GitHub 的 repo 設定可以停用合併後自動關票，一張 PR 最多關聯十張 Issue；官方 GitHub MCP 的 `issue_write` 是設定整組 `assignees`／`labels`。
- 尚未查證、留給實作第一個 task 確認並記錄的事：`gh` 的相依旗標是單一關係的寫入還是整組寫回（以 v2.106.0 的原始碼為準）；自動關票的設定能否由 `gh` 或 MCP 讀到；官方 GitHub MCP server 實際啟用的工具中，有沒有單項的 assignee、label 與相依操作，以及 label 建立。

## Goals / Non-Goals

**Goals**

- 一個查詢就能回答「哪些票可以接」，判斷只依賴機器可讀的狀態。
- 認領、放棄、分流、相依各有一個明確的操作，寫入後都回讀。
- 完整解決票的 PR 合併時一併關票，不需要第二次授權。
- 既有的 `create`、`update`、`close` 行為除了下面明列的調整外不變。

**Non-Goals**

- sub-issue、里程碑、專案看板。
- 自動分流、自動挑票後自動實作。
- 認領的原子性。
- GitLab 的指令。
- 修改 commit 訊息的引用規則或 trailer 規則。

## Decisions

### D1：三種狀態各用一個機制，互不重疊

| 要回答的問題 | 機制 | 值 |
|---|---|---|
| 這張票分流到哪裡了 | 分流 label，至多一個 | `needs-triage`、`needs-info`、`ready-for-agent`、`ready-for-human`、`wontfix` |
| 有沒有人在做 | assignee | 有任何 assignee 就是已被認領 |
| 是否被別的票擋住 | 原生 blocked-by | 有任何尚未關閉的 blocker 就是被擋住 |

label 的意義（建立 label 時作為固定的說明文字）：

| label | 說明 |
|---|---|
| `needs-triage` | Maintainer needs to evaluate this issue |
| `needs-info` | Waiting on reporter for more information |
| `ready-for-agent` | Fully specified, ready for an AFK agent |
| `ready-for-human` | Requires human implementation |
| `wontfix` | Will not be actioned |

不新增 `in-progress`、`blocked` 之類的 label。理由：同一件事只有一個來源，就不會出現 label 說進行中、assignee 卻是空的這種不一致。

替代方案：用 label 表示進行中。不採用，因為它和 assignee 重複，而且放棄認領時要改兩個地方。

### D2：可以接的票

一張票可以接，必須同時符合：

1. 狀態是 open。
2. 它帶的分流 label 恰好一個，而且是 `ready-for-agent`。帶兩個以上分流 label 的票不算，並在結果中列為「分流不一致」。
3. 沒有任何 assignee。
4. 沒有尚未關閉的 blocker。

排序依 Issue 編號由小到大。理由：穩定、不需要額外欄位、兩個 Agent 看到的順序相同。

`next` 是唯讀操作，不需要寫入授權。它只看上述四項機器可讀的狀態，不讀正文；正文 `## Dependencies` 裡的文字不影響清單。

**資料是否完整要分兩層判斷：**

- **票的清單**：工具一次回傳的筆數有上限。`issue.queue` 必須讀到最後一頁，或明確回報「沒有讀完」。沒有讀完時，`next` 仍列出已知符合的票，但標明清單不完整、第一張不保證是編號最小的。
- **單張票的 blocker**：工具回傳的 blocker 也可能只是前幾筆（`gh` 2.106.0 的 `blockedBy` 帶 `totalCount`，節點只取前 50 筆，每個節點有 `state`）。回傳的筆數少於總數、節點沒有狀態、或讀取失敗時，要補讀其餘的；補不到就把這張票列為「相依狀態不明」，不算可以接。
  同一條規則用在 `claim` 的檢查與 `block` 移除後的回讀：要說「沒有這個 blocker」，必須讀到完整的 blocker 清單。
- **單張票的 label 與 assignee**：「唯一的分流 label」與「沒有 assignee」「只有自己」都是對整組資料的判斷，所以讀取必須能證明完整。`gh` 2.106.0 的 `labels` 只取前 100 個節點；assignee 除了使用者帳號，平台還可以指派 Bot 之類的非使用者帳號，它們在另一個欄位。
  label 的讀取要嘛讀完全部，要嘛用能直接回答「五個分流 label 各自在不在」的方式；assignee 的讀取要包含平台支援的所有可指派對象。做不到時，這張票列為「狀態不明」，不算可以接；`claim` 的回讀做不到時結果是 `unconfirmed`。

替代方案：依建立時間或優先權 label 排序。不採用，目前沒有優先權的概念，編號順序與建立順序相同。

### D3：認領

「自己」指這次操作所用的工具實際登入的帳號（新動作 `viewer.read`），不是 git 的作者，也不是模型。

**工具契約：只加、只減一個帳號。** `issue.assign` 與 `issue.unassign` 必須是「對這張票加上／移除指定的一個帳號」，不可以送出整組 assignee。理由：`gh issue edit --add-assignee` 與 `--remove-assignee` 會先讀清單再寫回整組（`gh` v2.106.0 `pkg/cmd/issue/edit/edit.go`、`pkg/cmd/pr/shared/editable_http.go`），別人在讀寫之間加入時會被蓋掉，而且事後回讀看不出來。
`gh` 的參考檔改用 GitHub 的單項端點（`POST`／`DELETE repos/<owner>/<repo>/issues/<n>/assignees`，只帶一個帳號）。MCP 的工具如果只能設定整組 assignee，就算沒有這個操作，在寫入之前依工具順序處理。`issue.label` 的加與減、`issue.block` 與 `issue.unblock` 適用同一條契約。

指定了票時：

1. `viewer.read` 取得帳號。
2. `issue.read` 讀狀態、assignee、label、blocker（blocker 依 D2 判斷是否完整）。
3. 判斷：
   - 已關閉：停止並回報。
   - assignee 中有別人：停止並回報，不加入、不接手。
   - assignee 只有自己：回報 `already-claimed`，不寫入。這可能是另一個 Session、先前沒有確認成功的認領，或人工指派，從 GitHub 上分辨不出來；是否繼續由使用者決定。
   - 有尚未關閉的 blocker，或相依狀態不明：停止並回報。
   - 分流 label 不是 `ready-for-agent`（包含沒有任何分流 label）：照常認領，並在結果中說明目前的 label 或「沒有分流 label」。使用者明確指定了這張票，人也可以認領 `ready-for-human` 的票。沒有分流 label 的票可能是建立到一半的票（D6），所以結果中要特別標出。
4. `issue.assign` 把自己加為 assignee。這是這個 Session 對這張票的第一個寫入，在任何留言、分支或程式碼變更之前。
5. `issue.read` 回讀，各操作只依自己的回讀判斷：
   - assignee 恰好只有自己：`claimed`。
   - 有自己也有別人：撞票。`issue.unassign` 移除自己並回讀，回報 `collision` 與對方帳號，不開工。
   - 沒有自己：`failed`（例如這個帳號不能被指派）。不開工，不重送。

沒有指定票時：

1. 做 `next`。清單沒有讀完時停止並回報，不認領——無法證明第一張是編號最小的。
2. 取第一張，走上面的步驟 1 到 3，而且**寫入前重新確認 D2 的四個條件**（包含 label 仍是唯一的 `ready-for-agent`）。重讀時已不符合的票跳過，改看清單的下一張；這不算撞票。
3. 清單用完就回報沒有可以接的票，並列出被排除的原因統計。
4. 撞票後不自動改拿下一張；要再拿是一次新的請求（D-019）。

各步驟的結果與下一步：

| 情況 | 結果 | 之後可以做什麼 |
|---|---|---|
| 指派被平台拒絕 | `failed`，回報拒絕 | 不換工具、不重送 |
| 指派逾時或結果不明、或回讀失敗 | `unconfirmed` | 不開工、不重送；先 `issue.read`。之後讀到只有自己時是 `already-claimed`，由使用者決定 |
| 撞票，撤回已回讀確認 | `collision`，`withdrawal=confirmed` | 不開工 |
| 撞票，撤回被拒絕或結果不明 | `collision`，`withdrawal=failed` 或 `unconfirmed` | 不開工、不換工具；回報自己可能仍在 assignee 中，由使用者處理 |

認領不改 label、不留言。assignee 本身就是訊號。認領成立後，如果正文有 `## Dependencies`，結果中把那一段原樣列出，提醒認領者確認；它不阻擋認領。

已知限制：先查再設之間有空窗，兩個帳號可能同時寫入。先回讀的一方可能看到只有自己而開工，後回讀的一方看到兩個人並撤回——這時前者保有認領，是正確的結果；只有兩邊都看到對方時才會雙方都撤回。同一個帳號下的兩個 Session 無法互相分辨；這個風險由使用者自己安排（同一帳號不要同時讓兩個 Session 自動挑票）。不引入鎖。

### D4：放棄認領

前提：票的 assignee 中有自己；否則回報沒有可放棄的認領，不寫入。

1. 寫一則留言：目前進度、已確認的決定、未完成的部分、放棄的原因，以及 Next actions。版面沿用進度留言與「Pause and transfer summaries」的要求。
2. `issue.comment` 發布，並用 `comment.read` 回讀。這則留言是後續狀態變更的依據，不屬於只確認回傳 URL 的三種留言。
3. `issue.unassign` 移除自己（單項移除，D3 的契約）。
4. `issue.read` 回讀：自己不在 assignee 中。其他 assignee 與所有 label 不變。

留言與移除分開回報，每一步各有 `confirmed`／`unconfirmed`／`failed`：

| 情況 | 回報 | 重跑時 |
|---|---|---|
| 留言逾時或結果不明 | 留言 `unconfirmed`；沒有移除 | 同一個 Session 還有準備好的文字與界線：完整讀界線之後的留言，符合四點的沿用；全部讀完且沒有符合的才重發 |
| 留言已確認，移除被拒絕 | 留言 URL、移除 `failed`、票仍由自己持有 | 帶著同一次嘗試回報的留言 URL 重跑：回讀確認它屬於這張票、作者是自己，並確認目前的認領仍是同一輪（見下）後，只做移除 |
| 移除送出但回讀失敗 | 留言 URL、移除 `unconfirmed` | 先 `issue.read`；自己已不在就完成，不重送；自己還在時，先確認是同一輪認領（見下）才重送 |

**辨識「這一次的」放棄留言。** 發布之前，先完整讀一次這張票的留言，記下當時最後一則留言的識別（沒有留言就記「無」）。這是這一次嘗試的界線。一則留言要同時符合下面四點，才算這一次的放棄留言：

1. 它屬於這張票；
2. 作者是自己這個帳號；
3. 內容與這次準備的文字逐字相同；
4. 它排在界線之後。

只符合前三點不夠——同一個帳號上週放棄時可能用過同一段文字。前一次結果回報的留言 URL 也一樣要通過第 1、2 點，而且必須是「同一次嘗試」回報的：同一個 Session 自己的結果，或呼叫端連同那次結果一起交回來的 URL。只知道「某一則舊留言的 URL」不算。

重發的條件同樣嚴格：界線之後的留言**全部讀完**（所有分頁），而且沒有任何一則符合，才可以再發一次。留言沒有讀完、有多則候選、先前的寫入可能還在生效、或界線已經遺失（例如換了 Session 又沒有那次的結果）時，不移除 assignee、不重發，列出候選並回報不確定。

**重跑時要移除的必須是同一輪認領。** 留言對了還不夠：上一次的移除可能其實成功了（只是回讀逾時），之後這個帳號又被重新指派；這時拿著上一次的留言 URL 重跑，會把新的認領撤掉。所以重跑在送出移除之前，用 `issue.assign-history` 讀這個帳號在這張票上的指派與取消指派事件，與放棄留言的時間比對：

- 留言之後有一筆取消指派自己的事件：上一次的移除已經成功。回報原來那次放棄已完成；目前若又有自己，那是新的認領，不動它。
- 留言之後沒有任何指派或取消指派自己的事件，而且自己仍在 assignee 中：仍是同一輪認領，可以移除。
- 事件讀不到或沒有讀完：停在不確定，保留 assignee 並回報，不用舊留言重送移除。

`issue.read` 與兩份工具參考檔因此要能完整列出留言（讀到最後一頁或回報沒有讀完），並回傳每則留言的作者、識別與時間。

### D5：分流

`triage` 需要使用者明確指出要設成哪一個狀態（直接說 label 名稱，或意思明確的說法，例如「這張可以給 agent 做了」）。意思不明時先問。Agent 不會自己決定把票升為 `ready-for-agent`。

1. `tool.check` 確認這次需要的能力都在（讀 repo 的 label、建立 label、對票加一個 label、移除一個 label）。缺少時在任何寫入之前依工具順序處理。
2. `issue.read` 讀目前的 label。票上的分流 label 已經恰好是目標時，不寫入，回報已符合。
3. `label.ensure`：目標 label 在 repo 中不存在時建立它，說明文字用 D1 的表，**建立後讀回確認它存在**，並在結果中回報建立了哪個 label。已存在的 label 不修改（不改顏色，不改說明）。
4. `issue.label` 加上目標 label（單項寫入，D3 的契約），然後 `issue.read` 回讀。**確認目標 label 已經在票上，才進行下一步**；沒有生效或讀不到時停止，不移除任何舊的 label。
5. 對票上其他的每一個分流 label：`issue.label` 移除它（單項寫入），然後 `issue.read` 回讀，確認目標 label 還在、這一個已經不在，才處理下一個。回讀不符或讀不到時停止，後面的不再移除。
6. 最後一次回讀的結果必須是：票上的分流 label 恰好是目標那一個；操作前就有的非分流 label 都還在（別人在這段時間加上的 label 留著，不算差異）。

先加、確認、後減的理由：任何一步失敗時，票上至少還有原本的分流 label，或同時有兩個；兩個分流 label 依 D2 不算可以接，不會被自動挑走。

部分結果分開回報：repo label 是否已建立、目標 label 是否已加上、哪些舊的分流 label 還在。已建立的 repo label 不回收。重跑從 `issue.read` 的現況開始，只補還缺的步驟。

`triage` 不關票（設成 `wontfix` 也不關，關票是 `close`），不動 assignee，不留言。

建立 label 是 repo 層級的寫入，但屬於 `triage` 與 `create` 授權的一部分，不另外詢問（D-019）。被平台拒絕時，回報拒絕並停止該操作，不改用其他工具，也不改成只寫在正文。

`create` 時的 label：使用者指定了狀態就用那一個；沒有指定就用 `needs-triage`；使用者明說不加 label 就不加（D-019）。`tool.check` 與 `label.ensure`（含讀回）都在建立 Issue 之前；label 建立被拒絕時，不建立 Issue。沒有原生相依要建立時，建立 Issue 的同時帶上 label，回讀時一併確認。有原生相依時的順序見 D6。`create` 的 label 與相依規則在同一個 task 實作，不會出現「會加 `ready-for-agent`、卻還不會建立相依」的中間版本。

### D6：相依

原生的 blocked-by 是佇列判斷的唯一依據。正文的 `## Dependencies` 保留，仍然寫明解除條件，給人看。兩者並存的理由：

- 原生關係只能表達「等另一張 Issue 關閉」。等 PR 合併、等部署、等驗收，原生關係表達不了，只能寫在正文。
- 平台或工具不支援原生相依時，正文仍然有紀錄，不需要另一套退路。

**`block` 操作**（新增或移除一條關係）：

1. 寫入前確認：`tool.check` 顯示工具有新增、移除與讀取相依的能力；兩張票各自的完整識別（host、owner、repo、編號）都已確定，而且兩張票都讀得到。
2. 拒絕的情況，不寫入：兩張票是同一張；blocker 在另一個 host（原生關係不跨 host）。
3. `issue.read` 讀被擋那張票的完整 blocker 清單。要新增的關係已經存在，或要移除的關係已經不存在：不寫入，回報已符合。
4. `issue.block` 或 `issue.unblock`（單一關係的寫入）。
5. `issue.read` 回讀完整的 blocker 清單，以完整識別比對（另一個 repo 的同號 Issue 不是同一張）。清單不完整時結果是 `unconfirmed`。

寫入時的錯誤一律是寫入結果，不是「缺少能力」：平台拒絕（例如會形成循環、沒有權限）是拒絕，回報並停止；`404` 可能是端點不存在，也可能是票找不到，兩者分不出來，所以當成失敗回報，不改用其他工具重送。「缺少能力」只在步驟 1、寫入之前判定。

**`create` 時的原生相依**：來源中的相依如果是一張已確認的 Issue、而且解除條件就是那張 Issue 關閉，它既寫在正文的 `## Dependencies`，也建立原生關係。為了不讓「已知被擋住的新票」在關係建立之前就出現在可接清單，順序固定為：

1. 寫入前：`tool.check`（含相依與 label 的能力）、確認每一張 blocker 的完整識別、`label.ensure`（含讀回）。
2. `issue.create`，**不帶分流 label**。沒有分流 label 的票不在可接清單中。回讀。
3. 對每一張 blocker：`issue.block`，然後回讀確認這一條關係已經在完整的 blocker 清單中，才處理下一張。任何一條沒有確認就停止，不寫後面的關係，也不加 label。
4. 關係全部確認後，才用 `issue.label` 加上分流 label，並回讀。

使用者明說不加 label 時，略過步驟 1 的 `label.ensure` 與步驟 4；關係仍然照步驟 3 建立並確認。

各步分開回報 `confirmed`／`unconfirmed`／`failed`：Issue URL、每一條關係、分流 label。步驟 3 以前失敗時，票上沒有分流 label。步驟 4 送出但回讀逾時是 `unconfirmed`——label 可能已經生效；這時所有關係都已確認，所以即使票進入可接清單也是正確的狀態，重跑只需要讀一次確認。結果中寫出補完所需的後續操作（`block`、`triage`）。

**「不會被提早領走」的範圍**：沒有分流 label 的票不會出現在 `next` 的清單，也不會被未指定票的 `claim` 選中。有人指名認領它時仍然可以認領（D3），結果會標出它沒有分流 label 並列出正文的 Dependencies；已經確認的原生關係照樣會擋下認領。

**重跑與重複建立要分開**：`create` 只會替「這個 Session 剛才自己建立、手上有 URL 的那張票」補完缺少的步驟。只是在查重時找到一張已有關聯的票，仍然照既有規則只回報它，不改它的 label 與相依。

### D7：`Closes`

只有 PR 說明可以寫關閉關鍵字，而且只有一種寫法：References 下的 `- Closes #N`。

**資格判斷（`create` 與 `update` 共用同一套）。** 對一張已確認、由這個 PR 直接處理的 Issue，下面全部成立才寫 `- Closes #N`，否則寫 `- Refs`：

| # | 條件 | 不成立時 |
|---|---|---|
| 1 | Issue 在 PR 的 base repo | `- Refs <完整 URL>` |
| 2 | PR 的 base 是該 repo 的預設分支 | `- Refs #N`，說明平台不會從這個 base 關票 |
| 3 | 工具讀得到的 repo 設定沒有顯示「合併後自動關閉關聯的 Issue」已停用 | `- Refs #N`，說明該設定已停用 |
| 4 | 使用者沒有要求不要自動關 | `- Refs #N` |
| 5 | 已發布的內容包含實作，不是只有設計文件 | `- Refs #N` |
| 6 | **有證據顯示這個 PR 完成了票的全部範圍**：(a) 票的每一項驗收條件都對得上已發布的變更與它的驗證結果；或 (b) 使用者明確確認「這個 PR 完成這張票的全部範圍」 | `- Refs #N`，說明缺少哪一項的證據 |
| 7 | 票沒有必須在合併之後才能做的驗收（實際資料、部署後確認等） | `- Refs #N` |

第 6 項需要正面的證據。「資料沒有提到還有剩下的工作」不算證據；票沒有可核對的驗收條件、使用者也沒有確認時，寫 `Refs` 並回報。

**「要求用關票的寫法」與「確認工作完成」是兩件事。**「把 #19 改成合併時關閉」只是前者，滿足第 4 項，不滿足第 6 項。第 6 項的 (b) 需要使用者說的是工作已經完成整張票；只有要求寫法、而 (a) 又不成立時，先問使用者是否確認完成，不直接寫 `Closes`。

**完成的依據要寫進說明，之後才能重新核對。** 寫下 `- Closes #N` 的同時，在說明的 Verification 加一行，說明依據與它所針對的版本：

```markdown
- #19：全部驗收條件已涵蓋（head <完整 SHA>）
- #19：使用者確認此 PR 完成全部範圍（head <完整 SHA>；Issue 正文 sha256:<指紋>）
```

之後重新判斷第 6 項時（`update` 描述較新版本、`reply` 準備發布可以合併的 Closure）：

- 依據是 (a)：用票**目前的**正文與驗收條件、PR **目前的**已發布 head 與驗證結果，重新逐項核對。
- 依據是 (b)：使用者的確認只對當時的版本與當時的票有效，所以確認的當下要把兩者都記下來——PR 已發布 head 的完整 SHA，以及當時讀到的 Issue 正文的 SHA-256 指紋（對工具回傳的正文原文計算）。重新判斷時再讀一次：目前的 head 與記下的 SHA 相同，而且目前正文的指紋與記下的相同，確認才繼續有效。任何一個不同、依據行缺少其中一項、或正文讀不到時，確認失效，需要使用者重新確認或改用 (a)。
  不用「票的最後編輯時間」來判斷：只看時間分不出「先編輯、後確認」與「先確認、後編輯」，PR 說明自己的編輯時間也不是依據行寫下的時間。指紋直接比對內容，不需要知道先後。
- 說明裡有 `- Closes #N` 卻沒有對應的依據行（例如人工加上的）：當成沒有依據，處理方式與失效相同。

讀取來源：票的正文與驗收條件來自 `issue.read`（`repo-pr` 的兩份工具參考檔新增這個動作）；已發布的 head 與變更來自既有的 `pr.read`、`compare.read`；驗證結果來自說明的 Verification 與這次的素材。第 3 項的設定讀不到時不阻擋，但回報中說明「是否關票取決於 repo 的設定」。同一張 Issue 只會出現一種寫法。平台一張 PR 最多關聯十張 Issue；符合資格的超過十張時先問。

D-015 的「預設一起關」落在這裡：資格成立時不需要使用者另外說，就寫 `Closes`。

回報的用語：寫入時只說「預期合併後關閉 #N」，並列出寫成 `Refs` 的票與原因。合併之後分三層回報，不混在一起：

1. PR 是否已合併、Issue 是否已關閉——兩個狀態各自回讀、各自回報。
2. **「由這個 PR 關閉」是歸因，需要另外的證據**：造成票**目前這次關閉**的那一筆關票事件，指出關閉者就是這張 PR（GitHub 的 `ClosedEvent.closer`，新動作 `issue.closer`），或等效的平台證據。PR 已合併加上 Issue 已關閉並不夠——票可能在合併之前就被人手動關了，或是被另一張 PR 關的。
   一張票可以被關閉、重開、再關閉，所以時間線上可能有好幾筆關票事件。`issue.closer` 只回傳對應目前關閉狀態的那一筆：最後一筆關票事件，而且它之後沒有重開事件、它的時間與票的 `closedAt` 相符。選不出這樣的一筆時回傳「不明」，不拿較早的事件代替——票曾經被這張 PR 關過、後來重開又被人手動關掉時，來源是手動，不是這張 PR。
3. 讀不到關票事件，或它指向別的來源：只回報兩個狀態，關閉的來源寫「不明」或照實寫出讀到的來源。

PR 已合併但 Issue 仍然 open（設定停用、關聯被人改掉等）時，照實回報，不補關——那需要 `repo-issue close` 與它自己的授權。

skill 的規則只管它自己寫的那一行。平台上還有別的方式會關票（在介面上手動關聯、commit 訊息裡的關閉關鍵字），所以說明裡只有 `Refs` 不保證票不會被關，把 `Closes` 改回 `Refs` 也只是移除 skill 寫的那個關鍵字；讀得到其他關聯時在回報中列出。

**`repo-pr update`：**

- 改成 `Closes`：只有使用者明確要求時才做，而且要通過上表全部七項。要求本身只滿足第 4 項；第 6 項要另外成立——(a) 逐項證據，或使用者確認工作完成 (b)。不通過就保持 `Refs` 並說明原因，缺的是 (b) 時詢問使用者。通過時同樣寫下依據行。
- 改成 `Refs`：使用者要求時照做。另外，update 在描述較新的已發布版本時，對說明中既有的每一行 `Closes` 重新判斷資格；已經不成立的（例如範圍縮小、票新增了合併後的驗收），在這次獲授權的更新中改成 `Refs` 並回報。只會往保守的方向自動修正，不會自動改成 `Closes`。
- 其餘情況兩種行都不動。改的只是 References 中的那一行，其他內容照既有的 update 規則保留。

**`repo-pr reply`：** 表示可以合併的 Closure 先讀目前的說明，對其中每一行 `Closes` 重新判斷資格。全部成立時，用一般文字說明合併後預期關閉哪些 Issue（不寫 `Closes #N` 這種會被平台解讀的寫法）。有任何一行已不成立時，回報並**不發布可以合併的 Closure**；修正說明要走 `update` 與它的授權。合併之後補的摘要：依上面的三層回報。

**`repo-pr close`**（不合併就關閉）：照舊只關這個 PR。說明裡的 `Closes` 不會生效，Closure 中說明這些票沒有被關閉。

**合併關票的證據。** 既有規則「關閉前先發布並回讀 Closure」只適用於 skill 自己執行的關閉（`repo-issue close`、`repo-pr close`），這次明確寫進規格。由合併關閉的票不補 Issue Closure：事前的紀錄是 PR 的說明、審查紀錄與可以合併的 Closure；事後的證據是對應目前關閉狀態、指向這張 PR 的關票事件（與上面的歸因同一個判準）。
之後有人對這張票要求 `repo-issue close`：回報實際狀態；關閉的來源用同一個判準——`issue.closer` 讀到關票事件指向某張 PR 時才說是它關的，讀不到時只回報票的狀態，不猜。`gh` 的 `closedByPullRequestsReferences` 只是「有關聯的 PR」，不是關票的證據，不用來歸因。

其他地方不變：commit 訊息仍然只寫 `Refs:`，包括 `create` 自己做的那個 commit；Issue 貼文、PR 回覆不寫 `Closes`；trailer 覆寫檔的保留字仍然包含 `Closes`。

**讀取端。** PR 說明 References 中的 `- Closes #N` 與 `- Refs #N` 一樣是「直接處理的 Issue」，`#N` 指的是 PR 的 base repo 的 Issue。所有自己讀原始關聯證據的入口都要認得它：

- `openspec-commit/SKILL.md`（蒐集交給 commit writer 的引用）；
- `change-review/SKILL.md`（從 Change、Issue 或 PR 找出對應的 PR 與 Issue）；
- `git-commit-writer/SKILL.md` 與兩份原生定義（Claude `.md`、Codex `.toml`）中列舉證據來源的段落；
- `repo-pr/SKILL.md` 中 `create` 為自己的 commit 蒐集引用的段落。

輸出不變：一律 `Refs:`，依既有規則以 host／owner／repo／編號去重；commit 所在的 repo 與 PR 的 base repo 不同時（fork），寫完整的 Issue URL。只有 PR 說明 References 下的那一行算數；正文其他地方或留言中出現的 `Closes #19` 字樣是背景。不為了這些引用另外查 GitHub、amend 或建立空的 commit。

### D8：流程文件

- `template/common/docs/openspec-workflow.md` 第 5 節：Issue 關閉仍然列為獨立階段，加上一個例外——授權合併一個說明中寫了 `Closes #N` 的 PR，就是授權平台在合併時關閉那張 Issue；所以合併後還有必要驗收的工作，PR 說明不可以寫 `Closes`。「GitHub handoff」一節補上佇列操作的入口。
- `template/common/docs/repo-handoff.md`「Issue 結案」那一列（目前寫「不跟著 PR 一起關閉」）與 `docs/workflow/local-development.md` 中「不使用 `Closes`／`Fixes`」的段落，改成新的規則。
- 規格：`openspec-change-lifecycle`「Lifecycle stages retain their own evidence and authority」、`github-change-handoff`「Closure preserves outcome evidence before state mutation」、`github-pr`「PR posts have no Handoff or Author block」（其中禁止關閉關鍵字的 scenario）、`github-issue` 的關票 requirement（改名，因為關票不再一律是獨立授權）同步修改。

### D9：skill 本文的結構

- `SKILL.md` 的操作表加入 `next`、`claim`、`release`、`triage`、`block`，每個操作一節，寫法與既有三個操作相同（只寫動作名稱，不寫指令）。
- 新動作：`viewer.read`、`issue.queue`、`issue.assign`、`issue.unassign`、`label.ensure`、`issue.label`、`issue.block`、`issue.unblock`。`issue.closer`（對應目前關閉狀態的關票事件）、`issue.assign-history`（某個帳號在這張票上的指派與取消指派事件）。`issue.read` 的回傳加入完整的 assignee（含非使用者帳號）、完整的 label、完整的 blocker 清單與完整的留言（含作者、識別與時間）；每一項都要能分辨「讀完了」與「沒有讀完」。
- `tool-gh.md`、`tool-github-mcp.md` 各自為每個新動作寫一節，並寫明 D3 的單項寫入契約。`tool-gh.md` 的 assignee、label 用單項的 REST 端點；相依的寫法依 task 1.1 對版本化原始碼的查證決定（旗標是單一關係的寫入才可以用，否則用 REST 端點）。
- `repo-pr` 的兩份工具參考檔：`tool.check` 或 `pr.read` 補上 D7 需要的輸入——repo 的預設分支、讀得到時的自動關票設定、PR 目前關聯的關閉對象、合併狀態；新增 `issue.read`（票的正文、驗收條件、狀態、`closedAt`）與 `issue.closer`。
- `tool-gitlab.md` 不變。
- frontmatter 的 `description` 補上新的觸發語句（「接下一張」「有哪些票可以接」「認領」「放棄認領」「標成 ready-for-agent」「這張被 #N 擋住」）。
- 「What this skill may change」改寫：label 只由 `triage` 與 `create` 寫入；assignee 只由 `claim` 與 `release` 寫入，而且只寫自己；相依只由 `block` 與 `create` 寫入。`update`、`close` 不動這三者。任何操作都不會指派或移除別人。
- 共用區塊 `shared-frame` 中「Never write Closes or Fixes」那一條改寫，兩個 skill 同時修改，維持逐位元相同。

### D10：委派 agent

`repo-issue-agent`（Claude `.md`、Codex `.toml`）的 `operation` 接受新操作。`next` 沒有寫入，結果是清單與是否完整。其他新操作的結果沿用 `confirmed`／`unconfirmed`／`failed`，等級一律是 `read-back`，並依 D3 到 D6 分步回報。`claim` 的結果另外帶一個狀態：`claimed`、`already-claimed`、`collision`、`not-takeable`。
五個新操作之中只有 `release` 有貼文，需要 `tool` 與 `model`；既有的 `create`、`update`、`close` 對 `tool` 與 `model` 的規定不變（缺 `tool` 不寫入，缺 `model` 省略該行並回報）。

`repo-pr-agent` 的介面不變。

## 資料流

```
使用者：「接下一張」
  └─ 目標 repo（resolve-repo）→ 選工具 → tool.check
      └─ issue.queue（讀完所有頁）──▶ 篩選（open、唯一 label ready-for-agent、無 assignee、blocker 清單完整且全部已關閉）──▶ 依編號排序
          └─ 第一張 → viewer.read → issue.read（重新確認四個條件）→ issue.assign（單項）→ issue.read（回讀）
               ├─ 只有自己 ──▶ claimed，回報票與正文中的 Dependencies
               ├─ 還有別人 ──▶ issue.unassign（單項）→ 回讀 → collision
               └─ 沒有自己 ──▶ failed

建立一張被擋住的新票：
  label.ensure → issue.create（不帶分流 label）→ issue.block × N → 回讀 → issue.label → 回讀

實作完成 → repo-pr create ──▶ 資格成立則說明寫 - Closes #N ──▶ 合併 ──▶ 平台關閉 #N ──▶（要回報時）回讀 PR 與 Issue
做不下去 → repo-issue release ──▶ 留言（回讀）→ 移除自己（單項，回讀）──▶ 票回到可接
```

## TDD 策略與測試邊界

這兩個 skill 沒有可執行的程式（`resolve-repo` 這次不改），行為由文字指示決定，所以沿用前兩個 change 的做法：

- **題庫**：`tests/acceptance/repo-issue.md`、`repo-pr.md`、`shared.md` 為每個行為新增案例（fixture、模擬回應、預期呼叫、禁止事項、判定），依 `tests/acceptance/README.md` 離線重播，結果寫在 Work Item。
- **文字斷言**：`tests/test_repo_handoff.sh` 檢查本文與參考檔——操作表包含新操作；本文出現的動作集合與每份工具參考檔的小節集合相等；本文沒有指令列；`shared-frame` 兩份逐位元相同；
  五個 label 名稱與說明在本文中各出現一次且與 D1 相同；`update`、`close` 的段落沒有 label／assignee 的寫入動作；`tool-gh.md` 的 assignee 與 label 小節使用單項端點、沒有 `gh issue edit --add-assignee` 之類整組寫回的指令；`Closes` 只出現在 `repo-pr` 的說明版面與資格表。
  現有的 `body_actions` 只認得 `tool|issue|comment|pr|compare` 開頭的動作，認不得 `viewer.read` 與 `label.ensure`；第一個 task 先擴充它，並附一個反例證明擴充後抓得到。
- **文字斷言只能證明「寫了」，不能證明「寫對了」**。所以每個行為切片另外指定一個**反例重播**：拿一份故意寫錯的指示（例如把 release 的移除放在留言之前、用整組 assignee 取代單項寫入、update 改成 `Closes` 時漏掉驗收的檢查），依題庫的案例重播，預期判定必須是不通過。反例與它被哪個案例擋下，記錄在 Work Item。
- **Red 的有效性**：每個 task 先加案例與斷言再改本文。Red 必須是「本文還沒有這個行為」造成的（例如操作表沒有 `claim`、動作集合不相等），不是測試路徑或語法錯誤。既有斷言在 Red 階段全部通過，作為對照。
- **順序：任何一個 task 結束並安裝後，已安裝的說明不互相矛盾。**
  - 每個操作在同一個 task 裡同時加入本文的段落與兩份工具參考檔的對應小節，所以「動作集合相等」在每個 task 結束時都成立。
  - 「Issue 之間的相依另外記錄為原生關係」這句共用區塊的說明，和 `create` 真的會建立原生關係的行為在同一個 task 加入。
  - `Closes` 分三步：先讓所有讀取端認得 `- Closes #N`（這時沒有任何入口會寫它，行為不變）；再改流程文件與上層政策的授權例外；最後在同一個 task 裡啟用寫入——共用區塊、`create` 的資格表、`update` 的切換與自動降級、`reply` 與 `close` 的說明、`repo-issue close` 的回報、PR 工具參考檔的輸入，一次到位。
  - 委派 agent 的定義在它所支援的操作都存在之後才更新。
- **既有案例**：被新規則取代的案例逐一點名修改（`repo-pr.md` 的 GP-107、`shared.md` 的 C-73 等，清單在 tasks），其餘既有案例維持原判定並通過。
- **無法自動化的部分**：對真實 repo 的寫入不在測試中執行。收尾時列出可重播的人工驗收步驟（在一個測試用的 Issue 上依序 `triage`、`next`、`claim`、`release`），預期結果先寫下，實際結果在使用者授權後補上；沒有授權就標明未執行。
- **完整檢查**：`rc=0; for t in tests/test_*.sh; do if [ "$t" = tests/test_agent_handoff.sh ]; then bash "$t" all || rc=1; else bash "$t" || rc=1; fi; done; exit $rc`。
- **不直接改已安裝的副本**：只改 `template/common/`，由 `bash scripts/skills/install.sh` 更新 `.claude/`、`.agents/`、`.codex/agents/`。

## Risks / Trade-offs

- **撞票**：先查再設不是原子操作。回讀加撤回確保不會兩邊都以為自己獨佔；先確認的一方可能已經開工，這是正確的結果。同帳號多 Session 無法偵測，列為已知限制。
- **誤關票**：`Closes` 需要完成全部範圍的正面證據（D7 第 6 項），依據寫在說明裡、可以合併之前重新判斷，update 只會自動往 `Refs` 修正。平台上其他的關票途徑不在 skill 的控制範圍，讀得到時回報。
- **在別人的 repo 建立 label**：第一次 `create` 或 `triage` 會建立缺少的 label。回報中明列；沒有權限時在寫入 Issue 之前停止。
- **平台或工具版本差異**：原生相依較新。能力在寫入前確認；沒有工具能做時回報，正文仍有紀錄。寫入時的 `404` 不當成缺少能力。
- **多幾次遠端呼叫**：單項端點、補讀 blocker、建立被擋住的新票時分四步寫入，都比整組寫入慢。換到的是不覆蓋別人的 assignee、不誤領被擋住的票。
- **`SKILL.md` 變長**：`repo-issue` 目前 732 行，新增五個操作。每個操作只寫判斷與順序，指令留在參考檔；長度的檢討不在這個 change。
- **MCP 能力有限**：官方 server 的 `issue_write` 是整組寫入，不符合單項契約；除非實際啟用的工具有等效的單項操作，否則佇列的寫入在 MCP 上屬於「工具缺少操作」。`gh` 的路徑不受影響。

## Migration Plan

1. 依 tasks 的順序修改 `template/common/` 與測試。
2. 執行 `bash scripts/skills/install.sh` 更新已安裝的副本。這次不改交接迴圈的 runtime，不需要執行 `scripts/handoff/install.sh`。
3. 既有的 Issue 與 PR 不需要轉換：沒有分流 label 的票不在可接清單中，要納入時用 `triage`；既有 PR 說明中的 `Refs` 維持原樣。
4. 回復：還原這個 change 的 commit 並重跑 installer。已建立的 label、assignee 與相依留在 GitHub 上，不影響舊版 skill（舊版不讀它們）。

## Open Questions

沒有未決事項。先前的三個問題已由使用者於 2026-11-30 確認（Work Item D-019）：

1. `create` 沒有指定分流狀態時預設加 `needs-triage`；明說不加時不加。第一次使用時會在 repo 建立缺少的 label，屬於該操作授權的一部分（D5）。
2. sub-issue 不在這次範圍（Non-Goals）。
3. 撞票時，觀察到撞票的一方撤回自己並回報，不自動改拿下一張；同帳號多 Session 無法分辨是已知限制，不引入鎖（D3）。

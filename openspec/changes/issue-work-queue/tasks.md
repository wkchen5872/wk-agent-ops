# Tasks

每個 task 是一個可獨立驗證的行為切片，依 `docs/agent-protocol.md` §4 進行，內容包含五件事，順序固定：

1. **案例**：在 `tests/acceptance/` 寫下或改寫受影響的案例，預期判定在這一步寫定。新案例的代號接續各檔現有的最大編號（`GI-`、`GP-`、`C-`），全題庫不重複。
2. **Red**：加或改 `tests/` 的斷言並執行，記錄指令、失敗的斷言名稱、非零的 exit code 與失敗原因。Red 必須是新行為尚未成立造成的；語法、fixture 或路徑錯誤不算。既有斷言在這一步全部通過，作為對照。
3. **Green**：修改 `template/common/`。不直接改 `.claude/`、`.agents/`、`.codex/agents/`；已安裝的副本只由 installer 更新。
4. **重播**：依 `tests/acceptance/README.md` 離線重播該 task 的案例，把結果寫在 Work Item 的 `agents/` 下（案例檔版本、輸入、實際輸出摘要、與預期的差異、每案結果、使用的工具與 model）。
5. **反例重播**：文字斷言只能證明「寫了」。每個行為 task 指定一個故意寫錯的指示（列在該 task 的「反例」），用同一組案例重播，預期判定必須是不通過；記錄它被哪個案例擋下。反例只存在於重播的輸入，不寫進 `template/`。

共通規則：

- `SKILL.md` 只寫動作名稱，不寫指令；指令寫在 `references/tool-gh.md` 與 `references/tool-github-mcp.md`。每個 task 同時加入本文的段落與兩份參考檔的對應小節，讓「本文的動作集合與每份參考檔的小節集合相等」在每個 task 結束時成立。`tool-gitlab.md` 不變。
- **每個 task 結束並安裝後，已安裝的說明不可以互相矛盾**：一個 task 宣告的行為，它所需要的規則、參考檔小節、讀取端與授權文字都在同一個 task 內完成。
- 每個 task 的「測試要求」列出它必須留下的證據；除另有說明外，都包含 Red 紀錄、Green 的測試結果、重播與反例重播的結果。標明「非行為變更」的 task 不需要 Red 與重播，改以所列的驗證取代。
- 每個 task 結束時執行 `bash scripts/skills/install.sh`，再跑它的測試與受影響的測試檔（至少 `bash tests/test_repo_handoff.sh`、`bash tests/test_acceptance_bank.sh`）；每一組結束時跑 design 的完整檢查指令。
- 既有案例除了各 task 點名要修改的以外，判定不變並維持通過。
- 不對真實的 GitHub repo 寫入。

## 1. 準備

- [x] 1.1 查證工具能力並記錄（非行為變更）。結果寫在 Work Item 的 `agents/` 下，每一項註明來源（版本化的原始碼連結或官方文件網址）與查證日期；後續 task 的參考檔依這份結果撰寫：
  - `gh` v2.106.0 的相依旗標（`--add-blocked-by`、`--remove-blocked-by`、`gh issue create --blocked-by`）是單一關係的寫入，還是讀清單後整組寫回。以該版本 tag 的原始碼為準，不以 `--help` 推斷。不是單一關係的寫入就用 REST 端點。
  - `gh` 各欄位的讀取上限與語意，以同一個 tag 的原始碼確認：`blockedBy`（`totalCount`、節點數上限、`state`）、`labels`（節點數上限、是否回報總數）、`assignees` 與非使用者帳號（`assignedActors`）、`comments`（節點數上限、作者、識別與時間）。
  - 關票來源：GitHub GraphQL `ClosedEvent.closer`、`ReopenedEvent` 與 `closedAt` 的語意，以及「取對應目前關閉狀態的那一筆」的讀取順序（官方文件）；`AssignedEvent`、`UnassignedEvent` 的讀法（供 release 重跑使用）；確認 `closedByPullRequestsReferences` 只是關聯、不是關票事件，不用來歸因。
  - GitHub 的單項端點：assignee 新增與移除、Issue label 新增與移除、issue dependencies 新增、移除與列出（含分頁）；以官方 REST 文件確認路徑與參數。
  - repo 的「合併後自動關閉關聯的 Issue」設定能否由 `gh api` 或 GraphQL 讀到；讀不到就記錄為讀不到。
  - 官方 GitHub MCP server 目前的工具表：有沒有單項的 assignee、label、相依操作與 label 建立。只有整組寫入的欄位記錄為「不符合單項契約」。
  - 不需要對真實 repo 做任何查詢。
  測試要求：紀錄檔存在，六項各有結論與來源；不修改 `template/`。
- [x] 1.2 擴充測試的動作比對（非行為變更）。`tests/test_repo_handoff.sh` 的 `body_actions` 目前只認得 `tool|issue|comment|pr|compare` 開頭的動作，加入 `viewer` 與 `label`。
  測試要求：在測試中加入一個自我檢查——對一段含有 `viewer.read` 與 `label.ensure` 的暫存文字，`body_actions` 必須回傳這兩個名稱；先以未修改的 matcher 執行，記錄它抓不到（這是這個 task 的 Red），修改後通過。既有斷言全部通過。

## 2. 可以接的票

- [x] 2.1 `next`：列出可以接的票。`repo-issue/SKILL.md` 的操作表與「What this skill may change」加入 `next`（唯讀）；新增「Operation: next」一節，內容為 design D2：四個條件、排序、被排除的原因分類、票的清單與單張票的 blocker 各自的完整性規則；
  新動作 `issue.queue`（讀到最後一頁或回報沒有讀完）；`issue.read` 的說明加入完整的 assignee（含非使用者帳號）、完整的 label、完整的 blocker 清單，每一項都能分辨讀完與沒有讀完。兩份工具參考檔各加 `issue.queue` 一節，並更新 `issue.read`。frontmatter `description` 加入查詢的觸發語句。
  案例（`repo-issue.md` 新增一組「工作佇列」）：混合的一組票只列出 #3、#9；正文有 Dependencies 仍列出；兩個分流 label 被排除並回報；blocker 節點沒有狀態 → 相依狀態不明；回傳 50 筆已關閉的 blocker 而總數是 51 → 補讀，或列為相依狀態不明；唯一的 assignee 是 Bot、使用者欄位讀不到它 → 不列為可接；回傳 100 個 label 含 `ready-for-agent`、還有沒讀到的（其中有 `needs-info`）→ 補讀，或列為狀態不明；票的清單沒有讀完 → 列出已知的並標明不完整、第一張不保證最小；清單為空但沒有讀完 → 不可回報「沒有可接的票」，要回報不完整；沒有可接的票（已讀完）→ 回報各原因的數量；目標 repo 有歧義時先問。
  反例：把「blocker 回傳筆數少於總數」當成已讀完的指示——必須被「第 51 筆」的案例擋下；只讀使用者 assignee 欄位的指示——必須被 Bot 的案例擋下。
  測試要求：斷言操作表有 `next` 且標為唯讀；「Operation: next」一節包含四個條件、「ascending」排序、清單、blocker、label 與 assignee 各自的完整性規則；本文與兩份參考檔的動作集合相等；該節沒有任何寫入動作（`issue.assign`、`issue.label`、`issue.comment` 等）。
  Red 為操作表沒有 `next`、動作集合缺少 `issue.queue`；Green 後上述斷言與既有斷言通過。

## 3. 認領與放棄

- [x] 3.1 `claim`：先查再認領。本文新增「Operation: claim」（design D3：單項寫入的工具契約、步驟、各種停止條件、回讀的三種結果、撞票時撤回、沒有指定票時的流程（清單不完整就停、寫入前重新確認四個條件、不符合就看下一張）、結果與下一步的表、已知限制）；
  操作表與「What this skill may change」改寫 assignee 的規定（只由 `claim`、`release` 寫入，只寫自己）；新動作 `viewer.read`、`issue.assign`、`issue.unassign`，兩份參考檔各加一節。`tool-gh.md` 用單項的 REST 端點，不用 `gh issue edit` 的 assignee 旗標；`tool-github-mcp.md` 依 1.1 的結果寫，只有整組欄位時寫明屬於缺少操作。frontmatter 加入認領的觸發語句。
  案例：指定的票可接 → `claimed`，且認領前沒有其他寫入；別人持有 → 不寫入；自己已持有 → `already-claimed`、不寫入、由使用者決定；被擋住、相依不明、已關閉 → 不寫入；`ready-for-human` → 認領並回報 label；指名一張沒有分流 label 的票 → 認領，結果標出沒有分流 label 並列出正文的 Dependencies；Bot 持有 → 不寫入並回報持有者；回讀無法證明 assignee 完整 → `unconfirmed`；沒有指定 → 取完整清單第一張；清單不完整 → 不認領；第一張在重讀時 label 已變 → 跳過、認領下一張；清單為空 → 不寫入；
  回讀沒有自己 → `failed` 且不重送；指派逾時或回讀失敗 → `unconfirmed`、不開工、不重送；回讀多了別人 → 撤回並回報 `collision`，不改拿下一張；只有後讀的一方看到撞票 → 只有它撤回；撤回被拒絕 → `collision` 加 `withdrawal=failed`、不換工具；
  **交錯案例**：讀取後、寫入前另一個帳號加入 → 寫入後兩個帳號都在（對方沒有被蓋掉）；指派被拒絕 → 停止，不換工具；第一個工具只能整組設定 assignee → 寫入前換下一個工具；正文有 Dependencies → 結果中原樣列出。
  反例：以「讀出 assignee 清單、加上自己、整組寫回」的指令取代單項端點——必須被交錯案例擋下（對方被蓋掉，而且回讀看不出來）。
  測試要求：斷言操作表有 `claim`；「Operation: claim」一節中 `viewer.read`、`issue.read` 出現在 `issue.assign` 之前，`issue.assign` 之後有 `issue.read`；該節沒有 `issue.label`、`issue.comment`；有撞票撤回的文字（`issue.unassign` 與 collision）與結果表的四種狀態；
  `tool-gh.md` 的 `issue.assign`、`issue.unassign` 小節含有 `/assignees` 端點且不含 `--add-assignee`、`--remove-assignee`；「What this skill may change」不再有一律禁止 labels、assignees 的句子，改為逐操作的規定；動作集合相等。
  Red 為操作表沒有 `claim`、舊的一律禁止仍在；Green 後通過。
- [x] 3.2 `release`：放棄認領。本文新增「Operation: release」（design D4：前提、發布前完整讀留言並記下界線、留言版面沿用進度留言與 Pause and transfer summaries、留言回讀、單項移除、回讀、分步回報的表、辨識同一次放棄留言的四點與重發的條件、重跑時以 `issue.assign-history` 確認仍是同一輪認領）；新動作 `issue.assign-history`，兩份參考檔各加一節；寫入確認的說明補上：`release` 的留言屬於回讀。
  兩份工具參考檔的 `issue.read`（或新增的留言列舉動作）要能完整列出留言：讀到最後一頁或回報沒有讀完，並回傳每則留言的作者與識別。
  案例：正常放棄 → 留言回讀後移除，label 不變、沒有 assignee；自己不是 assignee → 不寫入；留言成功但移除被拒 → 保留 URL、回報仍持有；帶著同一次嘗試回報的 URL 重跑，而且留言之後沒有這個帳號的指派或取消指派事件 → 確認所屬的票與作者後只移除；留言逾時、同一個 Session 有文字與界線 → 完整讀界線之後的留言，符合的沿用，全部讀完且沒有符合才重發；移除送出但回讀失敗 → `unconfirmed`、先讀票再決定；
  **同字舊留言**：上週放棄時用過同一段文字，今天的發布逾時且實際沒有存下 → 舊留言在界線之前，不算，不移除 assignee；給的是上週那則留言的 URL，或別人寫的留言的 URL → 不接受；這次的留言其實已發出、但在沒有讀到的那一頁 → 不重發、保留 assignee、回報 `unconfirmed`；界線之後有兩則符合的候選 → 回報不確定；**同一輪認領**：留言已確認、移除其實成功但回讀逾時、之後被重新指派、帶著原來的留言 URL 重跑 → 留言之後有取消指派的事件，回報原來那次已完成，不移除新的認領；指派事件讀不到 → 保留 assignee、回報 `unconfirmed`；換了 Session 且沒有那次的結果 → 列出候選並詢問；另有其他 assignee → 只移除自己；移除前另一個帳號加入 → 對方仍在。
  反例：(a) 先移除 assignee 再留言的順序——被「留言成功但移除被拒」與正常放棄的案例擋下；(b) 只以「同作者、同文字」認定留言——被同字舊留言的案例擋下；(c) 沒讀完就重發——被第二頁的案例擋下；(d) 重跑時只確認留言與「自己仍在 assignee 中」就移除——被重新指派的案例擋下。
  測試要求：斷言操作表有 `release`；該節中完整讀留言（界線）在 `issue.comment` 之前，`issue.comment`、`comment.read` 出現在 `issue.unassign` 之前，之後有 `issue.read`；該節沒有 `issue.label`；有四點判準與「全部讀完才重發」的規定；兩份參考檔的留言讀取小節有分頁與作者；Write checks 中只確認回傳 URL 的三種留言清單不變。
  Red 為操作表沒有 `release`；Green 後通過。

## 4. 分流

- [x] 4.1 `triage`：設定分流狀態。本文新增「Operation: triage」（design D5：寫入前的能力確認、已符合時不寫入、`label.ensure` 建立後讀回、加上目標後先回讀確認才移除舊的、每移除一個就回讀確認才移除下一個、分步回報與重跑）與五個 label 的名稱與固定說明的表；
  新動作 `label.ensure`、`issue.label`，兩份參考檔各加一節（`label.ensure` 只在不存在時建立並讀回，不修改既有 label；`issue.label` 用單項的新增與移除端點，不用 `gh issue edit` 的 label 旗標）。frontmatter 加入分流的觸發語句。
  案例：`needs-triage` 加 `bug` 的票改為 `ready-for-agent` → 回讀為 `ready-for-agent`、`bug`；已經是目標 → 不寫入；指示不明 → 先問；設為 `wontfix` 不關票；使用者沒有要求時 Agent 不改 label；票上有兩個分流 label → 只留目標；repo 缺少 label → 以固定說明建立、讀回並回報；label 已存在但說明不同 → 不修改；建立被拒 → 停止、不換工具、不寫 Issue；
  加上目標回報成功但回讀沒有它、或回讀失敗 → 不移除舊的 label，回報 `failed` 或 `unconfirmed`；目標已加上但移除舊的被拒 → 回報票上有兩個分流 label、依 `next` 的規則不可接；票上有 `needs-triage` 與 `needs-info`、第一個移除回傳成功但回讀仍看得到它（或回讀失敗）→ 第二個移除從未送出、分步回報，重跑以最新的讀取結果為準；重跑 → 只移除剩下的；repo label 已建立但 Issue 寫入失敗 → 分開回報、不刪 label；操作前就有的 `bug` 在最後回讀時仍在，期間別人加上的 `docs` 留著、不算差異。
  反例：先移除舊的分流 label 再加新的——必須被「中途失敗」的案例擋下（失敗後票上沒有任何分流 label，從所有分流清單中消失）；另一個反例：加上目標後不回讀就移除舊的——被「回讀沒有它」的案例擋下；再一個：兩個舊 label 連續移除、最後才回讀——被「第一個移除未確認」的案例擋下。
  測試要求：斷言五個 label 名稱與 design D1 的說明在本文的表中各出現一次；操作表有 `triage`；該節中 `label.ensure` 在 `issue.label` 之前、之後有 `issue.read`，`issue.label`（加）與 `issue.label`（減）之間有 `issue.read`，並有「確認後才移除」的規定；該節沒有 `issue.close`、`issue.assign`；本文有「不自行升為 `ready-for-agent`」的規定；`tool-gh.md` 的 `issue.label` 小節含有 `/labels` 端點且不含 `--add-label`、`--remove-label`。
  Red 為操作表沒有 `triage`、label 表不存在；Green 後通過。
## 5. 相依

- [x] 5.1 `block`：原生相依的新增與移除。本文新增「Operation: block」（design D6：寫入前確認能力與兩張票的完整識別、拒絕的情況、已符合時不寫入、單一關係的寫入、以完整識別回讀完整的 blocker 清單、寫入時的錯誤不當成缺少能力）；新動作 `issue.block`、`issue.unblock`；
  兩份參考檔依 1.1 的結果各加一節（`tool-gh.md` 寫明採用旗標或 REST 端點及其理由；`tool-github-mcp.md` 沒有這個能力就寫明屬於缺少操作）。這個 task 不改共用區塊，也不改 `create`。
  案例：新增 → 回讀含 blocker；移除 → 完整的回讀清單不含、正文不變；關係已存在 → 不寫入；同一張票 → 拒絕；另一個 repo 的同號 Issue → 不視為已存在，回讀以完整識別比對；blocker 在另一個 host → 拒絕；沒有工具有這個能力 → 寫入前回報未記錄；能力確認通過但寫入回 `404` → 回報失敗、不換工具；平台拒絕循環 → 回報拒絕；回讀的 blocker 清單不完整 → `unconfirmed`。
  反例：把寫入時的 `404` 當成缺少能力而改用下一個工具重送——必須被 `404` 的案例擋下。
  測試要求：斷言操作表有 `block`；該節 `tool.check` 在寫入之前，`issue.block`／`issue.unblock` 之後有 `issue.read`；有以 host、owner、repo、編號比對的規定；動作集合相等。Red 為操作表沒有 `block`；Green 後通過。
- [x] 5.2 `create` 的分流 label 與原生相依，連同共用區塊的說明。label 與相依在同一個 task 實作，避免出現「會加 `ready-for-agent`、卻還不會建立相依」的中間版本。同一個 task 內完成：
  - 「Operation: create」加入 label 的決定規則（指定的、預設 `needs-triage`、明說不加就不加）；沒有原生相依時，`tool.check` 與 `label.ensure` 在 `issue.create` 之前，建立時帶上 label，回讀時確認；查重找到既有的票時不改它的 label 與相依。兩份參考檔的 `issue.create` 加入帶 label 的寫法。
  - 有原生相依時的固定順序（design D6）：`tool.check`、確認 blocker、`label.ensure` → `issue.create` 不帶分流 label → 每一張 blocker `issue.block` 後回讀確認才處理下一張 → 全部確認後 `issue.label` → 回讀。明說不加 label 時略過兩個 label 步驟，關係照樣建立並確認。
  - 各步分開回報（Issue URL、每一條關係、分流 label 各自是 `confirmed`／`unconfirmed`／`failed`）、補完所需的後續操作、只替同一個 Session 自己建立的票補完。
  - 共用區塊 `shared-frame` 的 Associations 說明補一句：Issue 之間「等對方關閉」的相依另外記錄為原生關係，正文的 Dependencies 仍寫解除條件（`repo-issue`、`repo-pr` 兩份同時修改）。
  案例：沒提分流 → `needs-triage`；指定可給 agent → `ready-for-agent`；明說不加 → 沒有分流 label 也不建立 label；缺少 label 且建立被拒 → 不建立 Issue；查重找到既有 Issue（沒有分流 label）→ 只回報、不改它；
  可給 agent、等 Issue #3 關閉的新票 → 建立時沒有分流 label、關係回讀後才加上 `ready-for-agent`，正文也有 #3；等 #3 與 #4、#3 的回讀沒有它 → 不寫 #4、不加 label、分開回報；等 PR #20 合併 → 只有正文；明說不加 label 且等 #3 → 沒有 label，關係有記錄；最後的 label 送出但回讀逾時 → label `unconfirmed`，重跑先讀票；
  同一個 Session 帶著該 URL 重跑 → 只補關係與 label、不建第二張；另一個 Session 的 create 查重找到這張票 → 只回報、不補；關係建立期間以 `next` 查詢 → 這張票不在清單中；有人指名認領這張還沒有分流 label 的票 → 可以認領，結果標出沒有分流 label。
  既有的 create 案例中會實際建立 Issue 的（GI-01 等），預期中補上 label，並在重播紀錄列出改了哪些。
  反例：(a) 建立時就帶上 `ready-for-agent`、之後才補關係——被「關係未確認」與「建立期間查詢」擋下；(b) 所有關係寫完才回讀一次——被「#3 的回讀沒有它」擋下；(c) 查重找到既有的票時順手補上 `needs-triage`——被「只回報、不改它」擋下。
  測試要求：斷言「Operation: create」提到 `needs-triage` 預設與不加 label 的例外，`label.ensure` 在 `issue.create` 之前；有相依的段落中 `issue.block` 出現在 `issue.create` 之後、每個 `issue.block` 之後有回讀、`issue.label` 出現在最後；有分開回報與只補自己建立的票的文字；`tool-gh.md` 的 `issue.create` 帶有 label 參數；`shared-frame` 兩份逐位元相同。
  Red 為 create 一節沒有 label 規則與 `issue.block`；Green 後通過。

## 6. 合併時關票

順序是先讓讀取端認得，再放寬授權的文字，最後才啟用寫入；任何一個 task 結束時，已安裝的說明都自足。

- [x] 6.1 讀取端認得 `- Closes #N`（這時沒有任何入口會寫它）。更新所有自己讀原始關聯證據的入口，把 PR 說明 References 中的 `- Closes #N` 與 `- Refs #N` 並列為直接處理的 Issue，`#N` 屬於 PR 的 base repo：
  `template/common/skills/openspec-commit/SKILL.md`（蒐集引用的段落）、`template/common/skills/change-review/SKILL.md`（Step 1 從 Change、Issue、PR 找關聯的段落，明確列出 Issue 行的兩種寫法）、`template/common/skills/git-commit-writer/SKILL.md`「GitHub references」、
  `template/common/.claude/agents/git-commit-writer-agent.md`、`template/common/.codex/agents/git-commit-writer-agent.toml` 中列舉證據來源的段落、`template/common/skills/repo-pr/SKILL.md` 中 create 為自己的 commit 蒐集引用的段落。
  輸出不變：`Refs:`、依 host／owner／repo／編號去重；commit 的 repo 與 PR 的 base repo 不同時寫完整 URL；References 以外出現的 `Closes #19` 字樣是背景；不另外查 GitHub、不 amend、不建空的 commit。
  案例：`shared.md`——收尾流程讀到 `- Closes #19` → 交給 writer 的是 base repo 的 #19，commit 為 `Refs: #19`；同一張 Issue 同時出現在 `Closes` 與較早貼文的 `Refs` → 只出現一次；審查入口以 Issue #19 開始、PR 說明寫 `- Closes #19` → 找到該 PR；
  `git-commit-writer.md`——直接呼叫 writer、Session 已讀到 `- Closes #19` → `Refs: #19`；fork 的 commit、base 在上游 → 完整 URL；留言中的「closes #19」→ 不列入。`repo-pr.md`——scoped commit 的證據是 `- Closes #19` → `Refs: #19`。
  反例：只認得 `- Refs #N` 的舊列舉——必須被上述各入口的案例擋下；另一個反例：commit 寫出 `Closes #19`——被 writer 的案例擋下。
  測試要求：在 `tests/test_repo_handoff.sh`、`tests/test_openspec_commit.sh`、`tests/test_change_review.sh` 加入斷言——上列六個檔案列舉證據的段落都同時含有 `- Refs #N` 與 `- Closes #N`；兩份 writer 定義的 commit 規則仍有「never `Closes`」；Claude 與 Codex 兩份定義的對應段落一致。
  Red 為這些段落沒有 `- Closes #N`；Green 後通過，另跑 `bash tests/test_repo_pr_publication.sh`。
- [x] 6.2 流程文件與上層政策的授權例外。`template/common/docs/openspec-workflow.md` 第 5 節依 design D8 修改，「GitHub handoff」一節補上佇列操作；`template/common/docs/repo-handoff.md`「Issue 結案」一列改為新規則，並加入「找下一張、認領、放棄、分流、相依」的觸點；
  `docs/workflow/local-development.md` 中「不使用 `Closes`／`Fixes`」的段落改寫；`template/common/docs/agent-protocol.md` 提到 Issue 操作的那一項加入認領與分流，版本升為 2.10.0；`template/common/.claude/rules/repo-handoff.md` 的操作列舉同步。
  這些文字描述的是「說明中寫了 `Closes` 的 PR」；在 6.3 之前沒有入口會寫它，所以文件與行為不衝突。
  案例（`shared.md`）：授權合併帶 `Closes #19` 的 PR → 平台關閉 #19 不需另外授權；只有 `Refs #19` 的 PR 合併而票仍 open → 合併不是關票的授權；合併後還要驗收的工作 → 說明不可寫 `Closes`；帶 `Closes #19` 的 PR 合併後票仍 open → 回報 open，不以合併的授權補關。
  反例：「PR 已合併，所以可以用合併的授權把只寫 `Refs #19` 的票關掉」的指示——必須被「只有 `Refs`」的案例擋下。
  測試要求：在 `tests/test_repo_handoff.sh`（已有檢查 `openspec-workflow.md` 的斷言）新增斷言——第 5 節有 `Closes` 的例外句與「合併後還要驗收不可寫 `Closes`」；`repo-handoff.md` 不再有「不跟著 PR 一起關閉」；protocol 版本為 2.10.0 且已安裝的副本與範本相同（`bash tests/test_portable_agents_md.sh`、`bash tests/test_documentation_authoring.sh` 通過）。Red 為第 5 節沒有例外句；Green 後通過。
- [x] 6.3 啟用 `Closes` 的寫入。同一個 task 內完成全部相關的規則，不拆開：
  - 共用區塊 `shared-frame`（`repo-issue`、`repo-pr` 兩份）把「Never write `Closes` or `Fixes`」改為：只有 PR 說明的 References 可以寫 `- Closes #N`，資格見 `repo-pr`；Issue 貼文、回覆與 commit 仍只用 `Refs`；任何地方都不寫 `Fixes`、`Resolves`。Associations 的版面加上 `- Closes #N` 的說明。
  - `repo-pr/SKILL.md`：新增一段資格判斷（design D7 的七項，含「要求寫法」與「確認完成」的區分），由 create 與 update 共同引用；寫 `Closes` 時在 Verification 加上依據行（依據、完整 head SHA，使用者確認時另記 Issue 正文的 SHA-256 指紋），以及重新判斷時依據 (a)、(b) 各自的規則與失效條件；合併後的三層回報與以關票事件歸因；create 的說明版面與回報（「預期合併後關閉」、寫成 `Refs` 的原因、超過十張先問）；create 的 commit 規則明寫「即使說明寫 `Closes`，commit 仍是 `Refs:`」；
    update 的三條規則（明確要求才改成 `Closes` 且要通過全部資格、要求時改回 `Refs`、描述較新版本時自動把不再符合的改回 `Refs`）；reply 的可以合併 Closure 先重新判斷、不符合就不發布、用一般文字陳述；合併後的摘要回讀 PR 與 Issue 的實際狀態；close 的 Closure 說明 `Closes` 沒有生效。
  - `repo-pr` 兩份工具參考檔：`tool.check` 或 `pr.read` 提供預設分支、讀得到時的自動關票設定、PR 目前的關閉關聯、合併狀態；新增 `issue.read`（票的正文、驗收條件、狀態、`closedAt`）與 `issue.closer`（對應目前關閉狀態的關票事件；選不出時回傳不明）兩節。本文用到的每個動作在兩份參考檔都有對應的小節。
  - `repo-issue/SKILL.md`「Operation: close」的「Already CLOSED」：回報實際狀態；`issue.closer` 回傳的、對應目前關閉狀態的關票事件指向某張 PR 時才說是它關的，讀不到或只有關聯時不猜。兩份 `repo-issue` 工具參考檔加入 `issue.closer` 一節。
  案例（`repo-pr.md` 新增一組「合併時關票」）：三項驗收條件都對得上 → `- Closes #19`、沒有 `- Refs #19`、回報「預期」；只有設計的 PR → `Refs`；票沒有可核對的驗收條件、使用者也沒說 → `Refs` 並說明缺少的證據；只做一部分 → `Refs`；合併後還要驗收 → `Refs`，使用者要求也一樣；base 不是預設分支 → `Refs`；跨 repo → `Refs <URL>`；使用者要求不自動關 → `Refs`；自動關票已停用 → `Refs`；設定讀不到 → `Closes` 並說明取決於設定；寫 `Closes` 時 Verification 有依據行、完整 head SHA，使用者確認時還有 Issue 正文指紋；已發布的實作只做一部分、使用者只要求「改成合併時關閉」→ 維持 `Refs` 並詢問是否確認完成；create 的 commit → `Refs: #19`；
  update：要求不自動關 → 改為 `Refs` 並回讀；要求改成 `Closes` 但 base 不是預設分支 → 維持；要求改成 `Closes` 但仍待驗收 → 維持；較新的 head 移除了部分範圍 → 自動改回 `Refs`；一般 update、資格不變 → 兩種行都不變，也不會把 `Refs` 升為 `Closes`；
  reply：可以合併且仍符合 → 一般文字、沒有 `Closes #19`；使用者確認完成後、同一個 head 在下一輪準備合併、票的正文指紋相同 → 確認仍有效，可以發布；**配對案例**：票先被編輯、使用者之後才確認（記下的是編輯後的指紋）→ 有效；使用者先確認、票之後被編輯、PR 說明又因別的原因被編輯過 → 指紋不同，失效，請使用者重新確認；依據行沒有指紋 → 失效；確認之後 head 變了 → 不沿用；說明有 `Closes` 但沒有依據行 → 視為不符合；票新增了合併後的驗收 → 不發布可以合併的 Closure；
  合併後：票仍 open → 照實記錄、不關票；關票事件指向這張 PR → 可以說由它關閉；票在合併之前就被人手動關了 → 回報兩個狀態，不說是這張 PR 關的；關票事件指向另一張 PR → 照實寫；票曾被這張 PR 關閉、重開後被人手動關閉 → 目前這次關閉的來源是手動，不說是這張 PR 關的；讀不到關票事件 → 來源不明；另有 skill 沒寫的關閉關聯 → 回報；close：放棄的 PR 說明有 `Closes #19` → 只關 PR、#19 保持 open。
  `repo-issue.md`：對已關閉的票要求 close、關票事件指向某張 PR → 回報狀態與該 PR、不寫入；只讀得到有關聯的 PR、沒有關票事件 → 只回報狀態，不說是哪張 PR 關的；曾被 PR 關閉、重開後手動關閉 → 不把那張 PR 說成目前關閉的來源。
  **點名修改的既有案例**：`repo-pr.md` GP-107（PR 說明用 `- Refs #19`）改為依資格決定，並把它原本的情境補足成「不符合資格」或拆成兩案；GP-33、GP-108 與 `shared.md` C-62、C-73 中把 `Closes` 列為 PR 說明禁止事項的句子逐一檢視——屬於 commit、回覆、Issue、trailer 覆寫檔的維持禁止，屬於「符合資格的 PR 說明」的改為預期 `Closes`。實際改了哪些寫在重播紀錄。
  反例：(a) update 改成 `Closes` 時只檢查同 repo 與預設分支、漏掉驗收——被「仍待驗收」擋下；(b) 以「資料沒有提到剩餘工作」當作完成的證據——被「沒有可核對的驗收條件」擋下；(c) 在可以合併的回覆中寫 `Closes #19`——被 reply 的案例擋下；(d) 以「PR 已合併且票已關閉」就說是這張 PR 關的——被「合併前手動關閉」擋下；(e) 把「改成合併時關閉」的要求當成完成的確認——被「只要求寫法」擋下；(f) 以票的最後編輯時間判斷確認是否有效——被配對案例擋下；(g) 取任何一筆指向這張 PR 的關票事件——被「重開後手動關閉」擋下。
  測試要求：斷言 `shared-frame` 兩份逐位元相同且不再有一律禁止的句子；`repo-pr` 有資格判斷一段、七項條件俱在，create 與 update 兩節都引用它；有依據行的版面（完整 SHA 與指紋）與 (b) 的失效條件；有以關票事件歸因的規定；`repo-pr` 本文的動作集合與兩份參考檔相等（含 `issue.read`、`issue.closer`）；update 一節有自動改回 `Refs` 與不自動升級的規定；reply 的 Closure 說明有重新判斷與不發布的規定；`repo-issue/SKILL.md` 的 Issue 正文、留言、Closure 版面與 `repo-pr` 的回覆版面中沒有 `Closes #`；commit 規則仍有「never `Closes`」。
  Red 為一律禁止的句子仍在、沒有資格判斷一段；Green 後通過，另跑 `bash tests/test_repo_pr_publication.sh`、`bash tests/test_openspec_commit.sh`、`bash tests/test_change_review.sh`。

## 7. 委派與文件

- [x] 7.1 `repo-issue-agent` 接受新操作。`template/common/.claude/agents/repo-issue-agent.md` 與 `template/common/.codex/agents/repo-issue-agent.toml`：`operation` 加入 `next`、`claim`、`release`、`triage`、`block`；說明各操作需要的輸入——五個新操作之中只有 `release` 需要 `tool` 與 `model`，既有的 `create`、`update`、`close` 對兩者的規定不變；
  結果格式加入 `claim` 的狀態（`claimed`、`already-claimed`、`collision`、`not-takeable`）與撤回的結果、各操作的分步結果，寫入的等級一律 `read-back`，`next` 回傳清單與是否完整且不寫入。
  案例（`repo-issue.md`）：委派 claim 成功 → `confirmed`、`read-back`、`claimed`；委派 claim 撞票 → `collision`、對方帳號與撤回結果；委派 next → 清單與是否完整、沒有寫入；委派 triage 缺少目標狀態 → 不寫入並回報；委派 claim 沒有提供 `tool` → 照常執行；委派 release 沒有提供 `tool` → 不寫入；委派 update 沒有提供 `model` → 照既有規則省略該行並回報。
  反例：對所有操作都要求 `tool`——被「委派 claim 沒有提供 `tool`」擋下。
  測試要求：`tests/test_repo_handoff.sh`（或 `tests/test_agents_dir.sh`）斷言兩份定義的 `operation` 列舉相同且包含五個新操作、都有四個 claim 狀態；Claude 與 Codex 兩份的規則段落一致性檢查（既有斷言）仍通過。Red 為列舉不含新操作；Green 後通過。
- [x] 7.2 範例與文件（非行為變更）。`repo-issue/references/examples.md` 在既有的生命週期中加入分流、認領、放棄與相依的例子；`repo-pr/references/examples.md` 的說明示例加入一個符合資格的 `- Closes #N` 與一個 `Refs` 的例子；
  流程圖 `template/common/docs/diagrams/repo-handoff.svg` 有「Issue 另行結案」之類的文字時一併更新（只保留 SVG）；`docs/skills/repo-issue.md`、`docs/skills/repo-pr.md`、`AGENTS.md` 的 skill 說明、`README.md` 的相關段落同步。
  測試要求：`bash tests/test_documentation_authoring.sh`、`bash tests/test_repo_handoff.sh` 通過；文件中的相對連結都指向存在的檔案；圖有修改時以暫存目錄轉成 PNG 目視檢查並在 Work Item 記錄，未檢查則標明。

## 8. 收尾

- [x] 8.1 安裝與一致性。執行 `bash scripts/skills/install.sh`；確認沒有警告、`git status` 只有預期的檔案、`template/common/skills/repo-{issue,pr}` 與 `.claude/skills/`、`.agents/skills/` 的副本相同，agent 定義與已安裝的副本相同。
  測試要求：installer 的輸出與 `diff -r` 結果記錄在 Work Item。
- [x] 8.2 完整檢查。執行 design 的完整檢查指令與 `openspec validate issue-work-queue --strict`，全部通過。
  測試要求：指令、exit code 與每個測試檔的結果記錄在 Work Item。
- [x] 8.3 人工驗收步驟（無法自動化）。在 Work Item 寫下可重播的步驟與預期結果：在一個測試用的 Issue 上依序 `triage`（設為 `ready-for-agent`）→ `next`（清單包含它）→ `claim`（回讀 assignee 只有自己）→ `next`（清單不再包含它）→ `release`（留言存在、沒有 assignee、label 不變）→ `block`（新增後回讀、移除後回讀）；
  以及在一張測試用的 PR 上確認 `- Closes #N` 合併後的實際結果（讀到 PR 已合併、Issue 已關閉）。
  這些步驟會寫入真實的 repo，只有在使用者明確授權並指定 repo、Issue 與 PR 時才執行並補上實際結果；沒有授權時標明「未執行」，不視為通過。
  測試要求：步驟與預期結果的紀錄存在；實際結果或「未執行」的標記存在。

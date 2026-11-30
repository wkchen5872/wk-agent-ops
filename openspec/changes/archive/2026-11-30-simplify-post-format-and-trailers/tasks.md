# Tasks

每個 task 是一個可獨立驗證的行為切片，依 `docs/agent-protocol.md` §4 進行，內容包含四件事，順序固定：

1. **案例**：在 `tests/acceptance/` 寫下或改寫受影響的案例，預期判定在這一步寫定。
2. **Red**：加或改 `tests/` 的斷言並執行，記錄指令、失敗的斷言名稱、非零的 exit code 與失敗原因。Red 必須是新行為尚未成立造成的；語法、fixture 或路徑錯誤不算。
3. **Green**：修改 `template/common/`（或指定的 `scripts/`），讓斷言通過。不直接改 `.claude/`、`.agents/`、`.codex/agents/`。
4. **重播**：依 `tests/acceptance/README.md` 離線重播該 task 的案例，把結果寫在 Work Item 的 `agents/` 下（案例檔版本、輸入、實際輸出摘要、與預期的差異、每案結果、使用的工具與 model）。

共通規則：

- 禁止字樣的斷言只檢查「現行規則與版面」。標明為舊格式的 fixture、references 裡的舊格式範例，以及規則本身提到舊欄位的句子，以明確的允許清單排除，不放寬整個斷言。
- `tests/test_github_handoff.sh` 等測試錨定的案例代號保留代號、改寫內容。確實要刪除的案例，在同一個 task 更新測試錨點與「同 X-NN」的引用，並在 `tests/acceptance/README.md` 的去重對照記錄。
- 每個 task 的「測試要求」列出它必須留下的證據；除另有說明外，都包含上述 Red 紀錄、Green 的測試結果與重播結果。

## 1. 共用的 trailer 規則

- [x] 1.1 預設 trailer。在 `git-commit-writer`、`github-issue`、`github-pr` 三份 `SKILL.md` 加入內容相同的 `<!-- attribution-trailers:start -->`…`<!-- attribution-trailers:end -->` 區塊：
  預設兩行、Codex 與 Claude Code 的 email 對應、其他工具（含 Pi）只寫名稱、model 以寫入當下所知為準（啟動者告知的 model 只在沒有更新資訊時採用）、不明時省略該行並回報、
  人類直接發文不加、每次只記目前寫入的 Session。`git-commit-writer` 原本重複的規則改為指向區塊；`Committed-By`、`PI_MODEL`、`assisting_model` 留在區塊外。
  案例：`tests/acceptance/git-commit-writer.md` 與 `shared.md` 中既有的預設 trailer、未知 model、Pi 案例維持判定不變。
  測試要求：`tests/test_github_handoff.sh` 新增「三份區塊逐位元相同且非空」「區塊含兩行預設格式與兩個 email 對應」；Green 後 `bash tests/test_github_handoff.sh`、`bash tests/test_openspec_commit.sh` 通過；重播上述案例，判定與修改前相同。
- [x] 1.2 覆寫範本。在同一個區塊加入 design D2 的規則：`docs/agent-trailers.md` 恰有一個 fenced block；兩行署名各一且值未寫死；其他行只能是固定文字；保留 key 與不支援的佔位符使範本無效；
  key 不分大小寫比對（含重複的署名 key）；固定文字含本機絕對路徑、hostname、credential 或 Session 識別碼時範本無效；
  無效或讀不到時只有 trailer 退回預設並回報；只對這個 checkout 自己的 repo 生效，不透過網路讀取。
  案例（新增於 `shared.md`）：有效範本多一行 `Team: platform`；範本不帶 email；缺 `AI-Assisted-By`；工具被寫死；`SESSION-ID: example-id`；`Reviewed-By: {reviewer}`；`Refs:` 或 `Committed-By:` 行；
  `refs: #33`（大小寫變體）；`Co-Authored-By` 與 `co-authored-by` 各一行（重複）；`Source: /Users/example/private`；`Note: Fixes #19`（PR 說明仍用 `Refs`、不輸出該行）；`Team: platform fixes squad`（不含引用，仍有效）；沒有 block 或有兩個；對別的 repo 發 Issue；fork checkout 開 PR；檔案不存在。
  測試要求：斷言區塊提到覆寫檔路徑、兩行署名的限制、保留 key 清單與不分大小寫、不可揭露資料的四類與「關閉用語加引用」、無效時退回預設、只對自己的 repo 生效；三份區塊仍相同；重播上述案例，其中 `Team: platform` 一案必須仍被接受。
- [x] 1.3 commit 路徑採用覆寫。更新 `git-commit-writer/SKILL.md` 的 Step 5–6 與兩份 `git-commit-writer-agent` 定義（Claude `.md`、Codex `.toml`）：trailer 順序為 `Refs:`、署名各行、`Committed-By`（僅委派，一行）；
  root session 自己 commit 不加 `Committed-By`；無效覆寫不阻擋 commit。
  案例（新增於 `git-commit-writer.md`）：root commit 加三行範本；委派 commit 加三行範本且有 `Refs: #19`；無效覆寫且有 `Refs:`。
  測試要求：`tests/test_openspec_commit.sh` 與 `tests/test_agents_dir.sh` 斷言 skill 與兩份 agent 定義寫明上述順序與覆寫；Green 後兩個測試檔通過；重播新案例。
- [x] 1.4 `github-pr create` 的 scoped commit 的署名。把 `github-pr/SKILL.md` Step 5 硬寫的兩行 trailer 與對應表，改成「`Refs:` 之後接 `attribution-trailers` 區塊定義的 trailer」；root session 自己 commit，不加 `Committed-By`。
  這個 task 只改 commit 的署名，也只驗 commit 的結果；同一段裡「`Refs:` 的證據從哪裡讀」在 3.3 處理，「commit 與 PR 說明的署名相同」要等 PR 說明改為 trailer 後才能比對，放在 2.1。
  案例：改寫 `github-pr.md` 中 dirty checkout 的 create 案例（GP-90、GP-92 一類）對 commit 署名的預期，並新增「三行範本下，scoped commit 的 trailer 依序是 `Refs: #19`、三行署名，沒有 `Committed-By`，其他未提交檔案不動」（這一案的 #19 由使用者指示提供；不比對 PR 說明）。
  測試要求：`tests/test_github_pr_publication.sh` 斷言 Step 5 不再硬寫 email 對應而是指向區塊，且 `Refs:` 在署名之前；Green 後該測試檔與 `tests/test_github_handoff.sh` 通過；重播上述案例。
- [x] 1.5 installer 不碰覆寫檔。
  測試要求：在 `tests/test_github_handoff.sh` 的暫存安裝目標斷言——全新安裝後 `docs/agent-trailers.md` 不存在；先放自訂內容再重跑 installer，內容不變。
  這兩個斷言預期一開始就通過，記錄為「行為已存在」而非 Red；不需要改 installer，也沒有重播。

## 2. 貼文的 Author 區塊改為 trailer

- [x] 2.1 所有貼文寫入入口的署名一次改完。共同外框的 Author 規則被三種入口引用：Session 自己發文、委派給專用 agent 發文、記錄批准事件。三者在同一個 task 改，結束時每條路徑都只有一種預期輸出。
  - **共同外框與版面**：刪除 `## Author` 版面、`SESSION-ID`、`XIRP-SESSION-ID`、`Posted-By`、「原報告作者」代發規則與 Session 查找規則，改成「貼文最後一段是 trailer，前面空一行，不加標題」並指向 `attribution-trailers` 區塊。
    `github-issue/SKILL.md` 的 Issue 正文、進度留言、Checkpoint、Closure 版面，`github-pr/SKILL.md` 的 PR 說明、Review、Changes、Checkpoint、Closure 回覆版面與 Step 級的 Session 查找說明，以及兩份 `references/examples.md` 一併修改
    （Checkpoint 版面在 4.1 才移除，在那之前它也引用共同外框；人類直接發文沒有 trailer；model 不明只有 `Co-Authored-By`；新增覆寫範本的範例；刪除代發範例）。
  - **委派**：四份 GitHub agent 定義（`.claude/agents/github-{issue,pr}-agent.md`、`.codex/agents/github-{issue,pr}-agent.toml`）與兩個 skill 的「Dedicated agent」段落——輸入是呼叫端的 `tool` 與 `model`；
    刪除 `author_file`、Session ID、`Posted-By`；缺 `tool` 不寫入並回報；缺 `model` 省略 model 行並回報；不加自己的任何紀錄。`openspec-commit` 與 `change-review` 的委派段落與 references 改為傳自己的工具與 model。
  - **批准事件的外層**：`github-pr/references/approval-records.md` 與 `github-pr/SKILL.md`「Approval events」中描述外層的句子，由「Author 在後」改為「結尾是記錄者的 trailer」。事件正文的 `recorded_by` 與 provenance 表在 2.2 才改，這個 task 不動；
    在這之間，批准事件是「正文仍有舊的 `recorded_by`、外層結尾是 trailer」，這是唯一的預期輸出。
  - 這個 task 不動 Handoff 區塊（第 3 組）。
  案例：改寫 `github-issue.md`、`github-pr.md`、`shared.md` 中寫出 Author 的案例；新增「在舊格式 Issue 後新增留言」「在舊格式 PR 說明後新增回覆」，既有內容不動、新內容無 Author 區塊；
  新增「三行範本下，同一次 create 的 scoped commit 與 PR 說明署名相同」（1.4 已完成 commit 端）；
  GI-53 改為「委派貼文只帶呼叫端的 trailer」、GI-54 改為「呼叫端沒給 model，只寫 `Co-Authored-By` 並回報」、GI-55 改為「呼叫端沒給 tool，不寫入」，GP-93、GP-94 比照改寫；改寫 `openspec-commit.md`、`change-review.md` 中委派 Closure 與委派 Review 的案例；
  批准案例中外層署名的預期改為 trailer（正文欄位的預期在 2.2 才改）。
  測試要求：`tests/test_github_handoff.sh` 把要求舊 Author 欄位的斷言改為新斷言，範圍是兩份 `SKILL.md`（含「Dedicated agent」段落）、兩份 examples 與 `approval-records.md` 描述外層的句子：
  不含 `## Author`、`SESSION-ID`、`XIRP-SESSION-ID`、`Posted-By`、`原報告作者`；版面結尾是兩行 trailer；examples 涵蓋人類、model 不明、覆寫；上述案例代號的錨點仍通過。
  `tests/test_agents_dir.sh` 斷言四份定義要求 `tool`／`model`、不含 `author_file`、`Posted-By`、`SESSION-ID`，並寫明兩種缺值的處理；`tests/test_openspec_commit.sh`、`tests/test_change_review.sh` 斷言委派段落提到 `tool` 與 `model`。
  Green 後上述四個測試檔與 `bash tests/test_github_pr_publication.sh` 通過，外框比對通過。
  重播：除上述案例外，必須以這個 task 結束時的快照各重播一次「委派 PR 回覆」與「Session 直接記錄批准」，確認兩條路徑各只有一種預期輸出，且批准的核對（來源、範圍、版本、取代關係）、關聯與授權的判定與修改前相同。
- [x] 2.2 批准事件的正文。修改 `github-pr/references/approval-records.md`：`recorded_by` 改為 `Agent-Tool <工具>`；完整 provenance 表刪除 Session reference／type 與 `Machine-Alias`；
  新增一句說明舊事件（含 Session reference）照原樣有效，判定仍看來源、範圍、版本與取代關係。其餘欄位與規則不動。
  案例（`shared.md` 與 `github-pr.md` 的批准案例）：改寫新批准事件與取代事件正文的預期內容；新增「PR 上同時有舊格式批准與新格式取代事件，以新事件為準、舊事件不改」「最新有效事件是舊格式，仍可核對版本」。
  測試要求：`tests/test_github_handoff.sh` 斷言 `approval-records.md` 的事件版面沒有 Session reference、type 與 `Machine-Alias`，並仍有 status、approved_scope、artifact_revision、source_kind、source_ref、recorded_at、supersedes；重播上述案例。

## 3. Handoff 區塊改為兩種關聯寫法

順序是先讀後寫：3.1 至 3.3 先讓各讀取端同時接受新格式（References 行）與舊格式（Handoff 欄位），3.4 才改變寫入格式。這樣任何時點，讀取端都認得當時寫得出來的格式。

- [x] 3.1 Issue 的既有關聯辨識接受兩種格式。修改 `github-issue` create 與 update 的辨識步驟：關聯來自正文或留言的 `- OpenSpec change: <id>` 行，以及 Handoff 的 `openspec-change`；
  內文順帶提到的 Change 是背景；沒有關聯不代表是同一件工作；兩種格式指向不同 Change 時回報並詢問。這個 task 不改寫入版面，新寫的 Issue 仍是現行格式。
  案例（`github-issue.md`、`shared.md`）：保留「既有 Issue 的 Change 在 Handoff，重複 create 回傳它」；新增「既有 Issue 的 Change 在 References 行，重複 create 回傳它」
  「留言只順帶提到 Change，不算關聯」「留言以 References 行補上 Change」「兩種格式指向不同 Change，詢問」。
  測試要求：`tests/test_github_handoff.sh` 斷言辨識步驟列出兩種來源、背景的分界與衝突時詢問；重播上述案例。
- [x] 3.2 找既有 PR 的條件不變。修改 `github-pr` Step 4 的文字：只把「Handoff identifiers are only supporting evidence」改成「貼文的文字只是佐證」，不再點名 Handoff 的 `branch` 行；
  base branch、完整的 head（repo、owner、branch）、工作關聯與多候選時列出並詢問的規則一字不減；References 的 Change 行與 Handoff 的 `openspec-change`、`issue` 都可作為核對工作關聯的佐證。
  案例（`github-pr.md`）：「同一個 head 對 `main` 與 `release` 各有一個 open PR，選定 base 為 `main`，只取前者」「同一情況但沒有選定 base，列出兩者並詢問」
  「同名分支在不同 fork，依 head repo 與 owner 區分」「既有 PR 是舊格式，仍辨識為同一件工作」。
  測試要求：`tests/test_github_pr_publication.sh` 斷言 Step 4 仍要求核對 `baseRefName`、head 的 repo 與 owner、`isCrossRepository` 與多候選處理，且不再點名 Handoff 的 `branch`；重播上述案例。
- [x] 3.3 審查、完成與 commit 讀取關聯時接受兩種格式。修改 `change-review/SKILL.md` Step 1、`openspec-commit/SKILL.md` 收集直接引用的段落、`git-commit-writer/SKILL.md` 的 GitHub references 段落與兩份 commit agent 定義，
  以及 `github-pr/SKILL.md` Step 5 中 scoped commit「`Refs:` 的證據」那一段：證據來源是已讀過的貼文裡 References 的 `- OpenSpec change:` 與 `- Refs` 行，以及 Handoff 的 `openspec-change`、`issue`、`pull-request`；
  Dependencies 與背景提及不算直接引用；來源互相衝突時不猜、回報，不阻擋 commit；`openspec-commit` 仍不為補引用另外查 GitHub。
  案例：`change-review.md`——「從 References 記有 Change 的 Issue 啟動審查」「從舊格式 Issue 啟動審查」「Issue 只順帶提到 Change，回報無法解析」；
  `openspec-commit.md`、`git-commit-writer.md`——「已讀過的 PR 說明有 `- Refs #19`，commit 帶 `Refs: #19`」「舊格式 PR 的 `issue` 行仍被採用」「Dependencies 的 Issue 不列入」「本地完成不查 GitHub」；
  `github-pr.md`——「create 的 scoped commit：唯一的直接證據是 Issue #19 的 References 指名這個 Change，#21 只在 Dependencies 與內文出現，commit 只帶 `Refs: #19`」「證據來自舊格式 Handoff」「貼文之間對直接 Issue 的說法衝突，不帶引用並回報」。
  測試要求：`tests/test_change_review.sh`、`tests/test_openspec_commit.sh`、`tests/test_github_pr_publication.sh` 斷言四個 skill 與兩份 agent 定義列出兩種證據來源，且把 Dependencies 與背景排除；重播上述案例。
- [x] 3.4 Issue 與 PR 貼文改用新的關聯寫法。共同外框與兩邊引用它的所有版面（含 4.1 才移除的 Checkpoint 版面）在同一個 task 改完：刪除 `## Handoff` 區塊與 `branch`、`work-item`、`issue`、`pull-request`、`depends-on` 各行；
  已確認的 Change 寫成 References 的 `- OpenSpec change: <id>`；PR 直接處理的 Issue 寫 `- Refs #N`（跨 repo 寫完整 URL）；依賴寫在 `## Dependencies` 並說明解除條件；沒有關聯時什麼都不寫；保留「不寫 `Closes`／`Fixes`」。
  PR 的回覆不重述 PR、branch 與 Change。刪除舊格式的解讀段落，改為 design D4、D5 的規則（直接關聯、依賴、背景的分界；既有貼文不改寫）。兩份 `references/examples.md` 同步修改。
  案例（`github-issue.md`、`github-pr.md`、`shared.md`）：「Issue 從 Change 建立，References 有 Change 行、沒有 branch」「用新格式建立 Issue 後，對同一個 Change 再 create 一次，回傳剛建立的那一張」
  「Issue 從討論建立，沒有 Change 行也沒有說明句」「Issue 有依賴，寫在 Dependencies」「PR 說明用 `- Refs #19`，沒有 branch 行」「跨 repo 的 Issue 寫完整 URL」「回覆不重述 PR 與 Change」；
  貫穿案例：新版 Issue → Review → PR → completion，Change 與直接 Issue 在每一步一致。
  測試要求：`tests/test_github_handoff.sh` 斷言兩份 `SKILL.md` 的共同外框與版面、兩份 examples 不含 `## Handoff`、`- branch:`、`- work-item:`、`- depends-on:`，含 `- OpenSpec change:` 與 `- Refs #`；外框比對通過；
  `bash tests/test_github_pr_publication.sh`、`bash tests/test_change_review.sh`、`bash tests/test_openspec_commit.sh` 通過；重播上述案例，其中重複 create 一案必須回傳既有 Issue。
- [x] 3.5 PR update 的分類與處理。改寫 `github-pr/SKILL.md` 的 update 為 design D5 的三類判定（舊格式：有 Handoff 標題、Author 標題或舊 marker 任一；新格式：以上皆無且結尾是 trailer；一般：以上皆無且沒有 trailer）：
  舊格式——工作段落就地修改，新關聯加成 References 行，舊區塊、人工附註、批准證據逐位元不變，不補 trailer；新格式——結尾 trailer 換成更新者的；一般——不補 trailer。
  References 的位置依 D5：可編輯的範圍是 marker 之間或整份正文；範圍內已有 References 就加在裡面，否則新增在範圍內第一個出現的 Next actions 標題、Author 標題或結尾 trailer 之前，都沒有時放在範圍最後。
  寫明邊界不清楚時詢問、已知有其他寫入者時先確定單一寫入者、回讀不變。
  案例（`github-pr.md`、`openspec-commit.md`）：新格式說明的常規 update；舊格式說明含人工附註與舊批准證據；只有一對 marker、沒有任何標題的說明（References 加在 marker 內的最後，marker 外不寫）；
  只有 Goal 的手寫說明（References 加在正文最後，不加 trailer）；已有 References 區段（加在裡面，不新增第二個）；marker 破損或重複時詢問；`openspec-commit` 呼叫 update 於舊格式說明。
  每案核對：只改被授權的範圍、References 的位置、有沒有 trailer、舊內容逐位元保留、回讀。
  測試要求：`tests/test_github_handoff.sh` 斷言 update 段落寫明三類判定與各自的做法、「只替換不新增 trailer」、References 的放置規則、不整份取代；`tests/test_openspec_commit.sh` 仍通過；重播上述案例。

## 4. Checkpoint 併入進度留言

- [x] 4.1 刪除 `github-issue` update 與 `github-pr` reply 的 Checkpoint 類型與版面，把它的要求移到進度留言：因暫停、轉交或多輪重大討論而寫時，要有現況、已確認的決策或結果、未決問題、
  已發布的版本或尚未發布的工作、證據與 Next actions；連結正式任務而不複製；例行進度維持精簡。保留讀取端的要求：對照摘要之後的事件與目前版本；重疊的摘要互相矛盾時提出來，不用時間戳裁決；
  既有的 Checkpoint 貼文照一般摘要讀取。`github-pr` 的回覆類型改為 Review、Changes、進度、Closure。同步更新兩個 skill 的 frontmatter 說明與 `references/examples.md`。
  案例（`github-issue.md`、`github-pr.md`、`shared.md`）：改寫既有的 Checkpoint 案例為進度摘要；新增「另一個環境沒有 Work Item，憑摘要接續」「摘要之後有新決策或新 head，接手者以後者為準」
  「只有部分工作已發布，摘要標明 head 與未發布部分」「兩則摘要矛盾，提出協調」。
  測試要求：`tests/test_github_handoff.sh` 斷言兩個 skill 沒有 `## Checkpoint` 版面與 Checkpoint 回覆類型，進度留言的說明含寫入端六項與讀取端兩項；Green 後該測試檔與 `bash tests/test_acceptance_bank.sh` 通過；重播上述案例。

## 5. `change-review` 的本地報告與結果通知

- [x] 5.1 本地報告的版面。改寫 `change-review/SKILL.md` Step 4 的報告格式與 `references/examples.md`：本地報告與 PR 回覆用同一份 Review 版面（受審版本或快照、Review-ID、結論、穩定 ID 的 Finding、Verification、Next actions），
  結尾是審查者的 trailer；不要求 Handoff、Author 與 Session ID；保留 Work Item 規範對本地審查紀錄要求的欄位（Reviewer、審查範圍、版本依據、未提交內容、實際執行的檢查）。trailer 依共用規則，迴圈內外相同。
  案例（`change-review.md`）：「沒有 PR 的本地審查，報告有快照基線與指紋、穩定 Finding ID，結尾是兩行 trailer，沒有 Author 與 Session ID」「迴圈中的審查，交件單指向的報告用同一份版面」
  「本地報告之後補發到 PR，不需要刪掉任何欄位」。
  測試要求：`tests/test_change_review.sh` 斷言 Step 4 與 examples 的報告版面不含 `## Handoff`、`## Author`、`SESSION-ID`，結尾是 trailer，且仍列出 Work Item 規範的欄位；`review-identity` 區塊與 `github-pr` 的比對仍通過；重播上述案例。
- [x] 5.2 結果通知。改寫 `change-review/SKILL.md` 的 Step 6 為 design D7：在迴圈內，審查者自己不送訊息，交件單與路由全依現行迴圈規則（這次不改）；不在迴圈內，依 D7 的表格決定，各列互斥；只有報告位置已確認的列才送，表中沒有對應的狀態一律不送。
  訊息含結論、報告位置、受審版本或快照、Finding ID、下一步；`pass` 與審查者自身環境造成的 `blocked` 只告知結果、不要求修正。
  識別碼照使用者給的原樣交給接受它的 Session 工具，不轉換種類；無法對應到唯一 Session 時回傳完整訊息並說明。刪除從 Author 讀取與核對實作者身分的步驟。
  同步更新 frontmatter 說明、Inputs、Step 5、「Inside a handoff loop」中提到 Step 6 的文字、`references/examples.md` 與 `references/review-loop.svg` 的對應文字。
  案例（`change-review.md`）：不在迴圈內，D7 表格每一列各一案（含「只排除通知、沒指定 Session，不送也不問」「只說 local-only 又指定 Session，詢問」「明確說不發 GitHub 但送給指定 Session，送一則」
  「指定 Session 而 PR 查找失敗，送一則並寫明查找結果不明，不說成沒有 PR」「允許本機送出但本地報告無法儲存或回讀，不送並把內容回傳給使用者」）；
  另加「指定 Session、結論 pass，送一則且不要求修正」「指定 Session、審查者缺環境的 blocked」「指定的識別碼工具無法解析，未送達」「舊貼文仍有 `SESSION-ID`，不拿來選對象」；
  在迴圈內：「指定了 Session，仍不自己送，寫交件單」「迴圈加明確排除通知，交件單 `blocked`」「迴圈加 PR 回覆未回讀，交件單 `blocked`」「完成流程呼叫的 final-version review，不寫交件單」。
  刪除依 Session ID 找實作者的案例時，依共通規則處理錨點與引用。
  測試要求：`tests/test_change_review.sh` 斷言 Step 6 區分迴圈內外、含表格的各種情況（包含 PR 查找不明與報告無法儲存）與「送一則」，skill 的現行規則不含 `SESSION-ID`、`XIRP-SESSION-ID` 與從 Author 辨識實作者的步驟，
  且「Inside a handoff loop」保留現行四種交件單結果；`bash tests/test_agent_handoff.sh all` 仍通過；重播時以假的 Session 工具回覆，逐案記錄「問或不問、交件單狀態（迴圈內）、零則或恰好一則」，送達狀態與本機結果分開。

## 6. 交接迴圈的角色 prompt 與兩層安裝

- [x] 6.1 修改 `scripts/handoff/lib/handoff.sh` 的 `ho_author()`：輸出改為「這個角色啟動時的工具與範本 model」，並要求 GitHub 回覆與報告的結尾依所用 skill 的 trailer 規則寫；
  文字要表明範本 model 是啟動資訊、以寫入當下所知為準，不提 `handoff-author`、Session ID、`## Author`。`{author}` 佔位符、`ho_render` 的介面、交件單與 routing log 的欄位都不變。
  同步更新 `roles.example.yaml` 的註解。
  案例（`shared.md`）：「角色啟動後換了 model，PR 回覆的 trailer 寫目前的 model」「角色只有範本 model，trailer 寫範本 model」「repo 有三行範本，迴圈中的回覆用三行」。本地報告的輸出由 5.1 的案例驗證。
  測試要求：`tests/handoff/start.sh`、`tests/handoff/route.sh`、`tests/handoff/pi.sh` 以實際渲染出的 prompt 斷言含工具與範本 model、含「依 skill 的 trailer 規則」、不含 `handoff-author`；
  並斷言交件單與 routing log 的欄位與修改前相同；Green 後 `bash tests/test_agent_handoff.sh all` 通過；重播上述案例。
- [x] 6.2 不再提供 `handoff-author`，並偵測不支援的升級狀態。從 template 刪除 `agent-handoff/scripts/handoff-author` 與 `agent-handoff/SKILL.md` 的「Author block」小節。
  `scripts/skills/install.sh` 新增兩個警告，印出後仍以成功結束：使用者層的 `~/.config/wk-workflow/handoff/lib/handoff.sh` 存在且仍提到 `handoff-author` 時，
  警告 runtime 過舊、升級前不要啟動迴圈，並印出 `bash scripts/handoff/install.sh`；這個 repo 的任一 worktree（以 `git worktree list` 列出，和 runtime 找迴圈的範圍相同）有 `.agent-handoff/*/loop.yaml` 時，警告有進行中的迴圈並指出所在的 worktree，應先完成或清理再重新啟動。不刪除已安裝的 `handoff-author`。
  在 `scripts/handoff/README.md` 寫明 design D8 的支援表（含不支援的狀態可能讓該輪發不出回覆而停在 `blocked`）、升級與回復順序，以及「舊 skill 加新 runtime」無法偵測、要靠重跑 installer。
  測試要求：`tests/handoff/skill.sh`、`tests/handoff/pi.sh` 中測 `handoff-author` 輸出的斷言改為「template 沒有這支腳本、`SKILL.md` 不提它」；
  在暫存 `HOME` 與暫存安裝目標上斷言——舊 runtime（既有 repo 與全新 repo 各一）印出 runtime 警告且 exit 0；安裝目標本身有 `loop.yaml` 時印出迴圈警告；`loop.yaml` 只在 linked worktree、從主工作樹安裝時，同樣印出警告並指出該 worktree；新 runtime 且沒有迴圈、以及沒有安裝 runtime 時都沒有警告；已安裝的 `handoff-author` 沒有被刪。
  升級路徑：在暫存環境先放舊版 runtime 與舊版 skill 的 fixture，依序執行 `scripts/handoff/install.sh`（以暫存 `HOME`）與 `scripts/skills/install.sh`，斷言沒有警告、
  新渲染的角色 prompt 不含 `handoff-author` 且含啟動工具與 model、四份 GitHub agent 定義接受 `tool`／`model` 而沒有 `author_file`。這個 task 沒有 Agent 決策，不需要重播。
- [x] 6.3 回復演練。回復需要變更前的整份來源，不放進常態測試。實作前先在 Work Item 寫定步驟與預期結果：在暫存 `HOME` 與一個已升級的暫存 repo 上，
  用變更前 commit 的工作樹依序執行 `scripts/handoff/install.sh` 與 `scripts/skills/install.sh`；預期 template 版的 `handoff-author` 回到兩個安裝位置、舊版渲染的 prompt 指向它且可執行、
  四份 agent 定義重新接受 `author_file`。實作完成後照步驟執行一次。
  測試要求：Work Item 中有執行前寫定的步驟與預期、實際執行的指令與輸出摘要、每項預期的結果；與預期不符時回到 6.2 或 design 的 Migration Plan 處理。

## 7. 文件

- [x] 7.1 更新 managed 的 `template/common/docs/github-handoff.md` 與 `template/common/docs/diagrams/github-handoff.svg`：各階段傳入與回傳的資訊不再提 Author、Session、Checkpoint；
  審查階段改寫為「結果留在 PR，通知只經迴圈或指定的 Session」；關聯的寫法指向入口 skill。
  測試要求：`tests/test_github_handoff.sh` 斷言文件不含 `SESSION-ID`、`Checkpoint`、`## Author`，仍不含貼文版面；SVG 轉成 PNG 到暫存目錄目視檢查，不提交 PNG；文件沒有 Agent 決策，不需要重播。
- [x] 7.2 更新本 repo 自己的文件：`AGENTS.md`（github-issue／github-pr、agent-handoff、git-commit-writer-agent 各段）、`docs/skills/github-issue.md`、`docs/skills/github-pr.md`、`docs/skills/agent-handoff.md`、
  `docs/workflow/local-development.md`、`scripts/handoff/README.md`（含兩層的升級順序）、`docs/hooks/index.md`、`docs/diagrams/` 中提到 Session 交接的 SVG，並說明 `docs/agent-trailers.md` 的用法與限制。
  測試要求：`bash tests/test_documentation_authoring.sh`、`bash tests/test_portable_agents_md.sh` 通過；`grep -rn "handoff-author\|Posted-By\|XIRP-SESSION-ID" AGENTS.md docs/skills docs/workflow docs/hooks` 的每一筆結果都是說明舊格式或升級的句子，逐筆列出。

## 8. 安裝與整體驗證

- [x] 8.1 確認本 repo 沒有進行中的交接迴圈後，依序執行 `bash scripts/handoff/install.sh` 與 `bash scripts/skills/install.sh`。
  測試要求：專案 installer 沒有印出 runtime 過舊或迴圈進行中的警告；`diff -r template/common/skills .claude/skills` 與 `.agents/skills` 的差異只有第三方 skill 與已安裝位置殘留的 `handoff-author`，逐筆列出；`git status` 只列出預期的檔案。
- [x] 8.2 跑完整檢查，任何一個失敗即非零：
  `rc=0; for t in tests/test_*.sh; do if [ "$t" = tests/test_agent_handoff.sh ]; then bash "$t" all || rc=1; else bash "$t" || rc=1; fi; done; exit $rc`
  測試要求：記錄每個測試檔的結果與整體 exit code，必須為 0；失敗時記錄失敗的斷言與輸出，修正後重跑。
- [x] 8.3 驗證規格：`openspec validate simplify-post-format-and-trailers` 必須 exit 0；`openspec validate simplify-post-format-and-trailers --strict` 的輸出必須沒有 ERROR，
  且 WARNING 只有 design 列出的兩個既有長度警告（`change-review` 的「Reports use the review format and the PR reply entry」、`git-commit-writer` 的「Emit tool attribution and model metadata」）。
  測試要求：記錄兩個指令的輸出；出現其他警告或錯誤即未通過。
- [x] 8.4 整體掃描舊字樣：`grep -rnE "SESSION-ID|Posted-By|author_file|handoff-author|原報告作者|## Handoff|## Author|## Checkpoint" template tests/acceptance scripts/handoff`。
  測試要求：逐筆列出每個結果屬於哪一類允許的內容（標明的舊格式 fixture 或範例、提到舊欄位的現行規則、測試中的否定斷言、升級相容說明）；不屬於任何一類的即為漏改，回到對應的 task 處理。

## Workflow follow-up

- 設計需經使用者確認後才開始實作。
- 實作完成後以 `change-review` 做 implementation review；各 task 的重播結果作為證據之一，審查者可抽樣重播。結果只記在 Work Item 或 PR。
- 審查通過後以 `openspec-commit` 封存並提交。

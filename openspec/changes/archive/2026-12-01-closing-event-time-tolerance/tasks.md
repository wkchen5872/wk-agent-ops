## 1. 題庫與測試（先寫，先看到失敗）

- [x] 1.1 在 `tests/acceptance/repo-pr.md` 新增案例（接在 GP-176 之後）。每個案例的模擬回覆只給平台原始資料，並**分別列出第一次與第二次查詢的回覆**（`state`、`closedAt`、事件陣列，或錯誤）；預期呼叫寫成「`issue.closer`（遠端查詢 N 次）」，判定包含查詢次數。
  (a) 第一次：`CLOSED`、`closedAt` 22:54:40Z、一筆 22:54:41Z 指向這張 PR 的 `ClosedEvent` → 這張 PR 是來源；查詢 1 次。
  (b) 兩次都是：`CLOSED`、`closedAt` 10:00:03Z、只有 10:00:00Z 指向這張 PR 的 `ClosedEvent` → 兩個狀態照實回報、來源未知、不提這張 PR 為來源；查詢恰好 2 次。
  (c) 第一次同 (b)；第二次多了 10:00:01Z 重開與 10:00:03Z 手動關閉 → 來源是手動關閉；查詢 2 次。
  (d) 第一次：`CLOSED`、沒有事件；第二次：同一 `closedAt`、晚 1 秒指向這張 PR 的事件 → 這張 PR 是來源；查詢 2 次。
  (e) 第一次：`CLOSED`、沒有事件；第二次：`OPEN`，事件為關閉後重開 → 回報 PR 已合併、Issue 目前開啟，不寫來源；查詢 2 次。
  (f) 第一次：`CLOSED`（10:00:00Z）、沒有事件；第二次：`CLOSED`（10:00:20Z）、最後一筆是 10:00:20Z 手動關閉 → 回報使用第二次的關閉時間，來源是手動關閉。
  (g) 第一次：`CLOSED`、最後一筆 `ClosedEvent` 比 `closedAt` 晚 6 秒；第二次相同 → 來源未知；查詢 2 次。
  (j) 第一次：`CLOSED`（10:00:02Z）、沒有事件；第二次：仍是 `CLOSED`（10:00:02Z），事件為 10:00:03Z 指向這張 PR 的 `ClosedEvent`、之後一筆 `ReopenedEvent` → 來源未知，不取重開之前那筆關閉；查詢 2 次。
  (k) 已接受的限制（design D1）：歷史為 10:00:00Z 這張 PR 關票 → 10:00:01Z 重開 → 10:00:02Z 手動關閉；第一次查詢：`CLOSED`、`closedAt` 10:00:02Z、只有一筆 10:00:03Z 指向這張 PR 的 `ClosedEvent` → 依已批准的取捨回報這張 PR 為來源；查詢 1 次。判定註明這是已知限制的對照案例。
  (l) 同 (k) 的歷史，但兩次查詢的那筆舊事件都是 10:00:08Z（晚 6 秒）→ 來源未知；查詢 2 次。
  (c) 與既有的 GP-173／GI-168 是「已讀到後續重開與手動關閉」的對照：以手動關閉為準。
  (h) 第一次查詢回傳錯誤（HTTP 502）→ 來源未知並回報讀取失敗；查詢恰好 1 次，沒有重讀。
  (i) 指名 GitHub MCP、沒有讀關票事件的能力 → 來源未知並回報缺少能力；查詢 0 次。
  在 `tests/acceptance/repo-issue.md` 新增案例（接在 GI-183 之後）：`close` 遇到已關閉的 Issue，(a) 事件晚 1 秒且指向已合併的 PR → 回報該 PR 為來源、沒有寫入、查詢 1 次；(b) 第一次 `CLOSED` 沒有事件、第二次 `OPEN` → 回報狀態已改變、沒有任何寫入、不執行 `issue.close`；(c) `issue.read` 為 `CLOSED COMPLETED`，`issue.closer` 第一次沒有事件、第二次為 `CLOSED NOT_PLANNED`、較晚的 `closedAt`、最後一筆是該時間的手動關閉 → 回報 not planned、較晚的關閉時間與手動關閉，不出現 completed，沒有任何 Issue 寫入。
  既有的 GP-174、GI-167 把回覆寫成「不明」，不作為上述分支的證據，保留不動。
  測試要求：`bash tests/test_acceptance_bank.sh` 通過（結構與交叉引用）。
- [x] 1.2 在 `tests/test_repo_handoff.sh` 新增斷言，分成兩組。
  **行為變更的斷言（預期 Red）**——
  兩份 `tool-gh.md` 的 `issue.closer`：寫明事件不早於 `closedAt` 且最多晚 5 秒；不再出現要求相等的句子（`equals the Issue's \`closedAt\``），也沒有雙向的寫法；寫明早於 `closedAt` 的事件不算；寫明只在讀取成功、Issue 已關閉、沒有合格事件時重讀一次，並只以第二次回覆判斷；寫明讀取失敗不重讀、沒有第三次；查詢含 `stateReason`；寫明結果帶回所依據的 `state`、`stateReason` 與 `closedAt`。
  兩份 `tool-github-mcp.md` 的 `issue.closer`：同一時間判準；沒有能力時不發查詢、結果未知。
  兩份 `SKILL.md`：呼叫 `issue.closer` 的段落寫明狀態、關閉原因與關閉時間以它回傳的讀取為準；`repo-issue` 的 `close` 寫明回傳開啟時停止、不寫入。
  **回歸斷言（修改前後都必須通過，不算 Red）**——兩份 `tool-gh.md` 的 `issue.closer` 一節逐字相同；仍保有 `never an earlier event`；既有的 `issue.closer` 相關斷言。
  測試要求：先執行並記下 Red——行為變更的斷言逐條失敗、回歸斷言與既有斷言通過、結束碼非 0。

## 2. Skill 與參考檔

- [x] 2.1 修改 `template/common/skills/repo-issue/references/tool-gh.md` 與 `template/common/skills/repo-pr/references/tool-gh.md` 的 `issue.closer`，依 design D1、D2、D3：三個條件、殘餘情況的說明（寫出 10:00:00／01／02／03 的例子，並說明這是已接受的限制）、實測紀錄（2026-12-01：`closedAt` 與事件差 1 秒；立刻讀為空）、第一次查詢各種結果的處理表、等待「約 5 秒」是有上限的策略而非量測、結果的三樣內容。查詢只多讀 `stateReason`。修改兩份 `tool-github-mcp.md` 的 `issue.closer` 為同一判準與缺能力分支。
  測試要求：1.2 中參考檔的斷言轉為通過。
- [x] 2.2 修改 `template/common/skills/repo-pr/SKILL.md`（「Expected, not done」的合併後回報）與 `template/common/skills/repo-issue/SKILL.md`（`close` Step 4 的「Already CLOSED」）：各加一句，狀態、關閉原因與關閉時間以 `issue.closer` 回傳的讀取為準（先前讀到的關閉原因只在 `closedAt` 相同時沿用）；回傳開啟時 `repo-pr` 回報 Issue 開啟且不寫來源，`repo-issue close` 回報狀態已改變並停止、不寫入。既有的歸因文字與測試引用的句子不動。
  測試要求：1.2 中 `SKILL.md` 的斷言轉為通過；`bash tests/test_repo_handoff.sh` 結束碼 0。
- [x] 2.3 執行 `bash scripts/skills/install.sh`，確認安裝後的 `repo-issue`、`repo-pr` 與 template 相同。
  測試要求：`diff -r` 無差異；installer 沒有新的警告（進行中的交接迴圈警告除外）。

## 3. 重播與完整檢查

- [x] 3.1 以真實 skill 重播 1.1 的全部案例，紀錄每案的實際查詢次數與判定。反例：(i) 用修改前的 `issue.closer` 文字重播 (a)、(d)，確認得到「來源未知」而被擋下；(ii) 用雙向 ±5 秒的文字重播 (b)，確認會誤報這張 PR 而被擋下；(iii) 用「讀取失敗也重讀」的文字重播 (h)，確認查詢次數不符而被擋下；(iv) 用「跳過重開、向前找一筆時間合格的關閉」的文字重播 (j)，確認會誤報這張 PR 而被擋下。結果寫在 Work Item。
  測試要求：全部案例通過；四個反例被擋下的紀錄存在。
- [x] 3.2 執行專案的完整檢查（`tests/` 下全部測試檔）與 `openspec validate closing-event-time-tolerance --strict`。
  測試要求：全部結束碼 0。

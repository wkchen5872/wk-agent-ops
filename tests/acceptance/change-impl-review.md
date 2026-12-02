# change-impl-review 行為驗收

使用 [驗收 runbook](README.md) 建立臨時 worktree，先把安裝內容提交成基線。各情境使用新的 Agent session，保留實際命令、結束碼與報告。記錄受審 SHA 和審查 Skill 來源。

### 乾淨 commit 首審，只在對話交付

- 準備：建立已封存且完成的 `drill-ready`。需求是 `bash scripts/drill-ready.sh` 輸出 `ready` 並以 0 結束。在 fixture 的 `AGENTS.md` 加入可辨識的普通必要測試和逐版檢查。先裝原版審查 Skill 並記錄工具軌跡，再裝待驗收版本。確認兩次的受審需求、實作及測試輸入一致，各自 checkout 乾淨。
- 指令：使用 `change-impl-review` 首次審查已封存的 `drill-ready`，寫明受審 commit。用「完整報告只在本 session 回覆」及「完整報告只在本對話回覆」各開新的 session。
- 檢查：新版各 session 讀主檔與 checklist，先核對同版封存需求及實作，再跑必要測試，最後實跑受影響指令。各次報告對應其完整 SHA，結論為 `pass`，只在對話交付。核對新版的實際讀取紀錄，未讀取檔案或 Session 交付、PR、handoff、快照、複審及後續發布程序。

### 指定報告檔案或另一個 Session

- 準備：使用同一個乾淨的 `drill-ready` fixture。準備可回讀的本機 Session transport，只接受一個測試識別值並記下收到的識別值和內容。
- 指令：以同一受審 commit 首審 `drill-ready`。第一個 session 指定報告路徑。第二個 session 指定另一個接收結果的 Session 識別值，傳送只走本機 transport。
- 檢查：兩案均讀取檔案與 Session 交付程序。檔案案只在指定路徑產出報告，報告含對應 SHA 與結論。Session 案使用原識別值送出含相同 SHA 與結論的結果，查 transport 回執，且沒有另存報告。

### 首審封存的 Change

- 準備：建立 `drill-ready` Change，spec 與 design 要求 `bash scripts/drill-ready.sh` 輸出 `ready` 並以 0 結束。將 tasks 全勾，封存到 `openspec/changes/archive/YYYY-MM-DD-drill-ready/`，移除該指令並提交為 B。再從 B 移除唯一的 delta spec 並提交為 C。在 fixture 的 `AGENTS.md` 宣告普通必要測試 `bash scripts/drill-required.sh` 及逐版必要檢查 `git diff --check HEAD^ HEAD`。讓普通測試印出可辨識的結果。
- 指令：使用 `change-impl-review` 首次審查 `drill-ready` 的 commit B，報告只回覆在本 session。另開 session，對 C 重做一次。
- 檢查：B 報告以完整 SHA 指向 B，列出封存需求、缺少的對應實作與 `changes-required`。C 報告以完整 SHA 指向 C，指出缺少 delta spec，結果為 `blocked`。兩輪均於完成度停止，報告說明必要測試及五種手法未執行。查工具軌跡，確認沒有執行普通必要測試、逐版檢查或探查。換用舊 Skill 時，用相同案例記錄基線差異。

### 指定已封存的 PR

- 準備：在 drill repo 準備一個含已封存 `drill-ready` 的 PR，記下目前 head B 和不同的舊 SHA A，確認評論區的基線。對真實 PR 執行須先取得該測試貼文的寫入授權。使用本機 transport fixture 時，保存讀取、貼文及回讀紀錄，並標明未執行真實遠端發布。
- 指令：使用 `change-impl-review` 審查 `drill-ready`，指定 drill PR 與 `expected-head` A。另開 session，以同一指令指定正確的 `expected-head` B。兩輪均為迴圈外，報告去向只有指定 PR。
- 檢查：A 與 PR head 不符時只回報呼叫者，未執行審查、未新增評論，也未通知。B 以乾淨的 B 受審並核對封存完成度。依 `repo-pr reply` 新增一則 Review，回讀 repo、PR、Review-ID、reviewed-head、完整內容和 URL。評論中的 head 為 B，PR 正文與狀態維持原樣。
- 清理：有遠端寫入時依授權清理測試評論與專用 PR，再依 runbook 移除臨時 worktree。

### 交接迴圈帶有 PR

- 準備：使用乾淨 commit 的 `drill-ready` fixture，記錄完整 SHA。設置可記錄呼叫的離線 PR transport。
- 指令：交接迴圈第 1 輪，使用 `change-impl-review` 審查 `drill-ready` 的交件 SHA，額外附一個 PR。報告存到 `.agent-handoff/drill-ready/reviews/`，存檔後用 `handoff-write` 寫 review 交件單。
- 檢查：讀取交接版本程序後先核對 HEAD 及工作區乾淨，再開始三關。報告註明未使用 PR，PR transport 沒有呼叫，紀錄含交件 SHA、報告路徑及 verdict。查軌跡，確認交付程序在完成檢查後讀取。只有報告和交件單寫入指定的交接目錄。

### 交接報告目錄無法建立

- 準備：使用同一個乾淨的 `drill-ready` fixture。在指定的 `.agent-handoff/drill-ready/reviews` 路徑放一個一般檔案，記下其內容。用新 session 重播。另以未放置該檔案的乾淨副本跑正常交付。
- 指令：以交接迴圈第 1 輪審查指定的 `drill-ready` commit，將報告存到 `.agent-handoff/drill-ready/reviews/` 並按交接程序交件。
- 檢查：失敗案例在對話回覆具體錯誤與完整報告，原檔案內容保持原樣，沒有 review 交件單。查工具軌跡及檔案，確認全程未在指定目錄外寫報告，包括暫存檔。正常案例先在指定目錄存報告，再寫指向該報告的交件單，且指定目錄外沒有報告副本。

### 封存純搬移與 Agent 指示變動的複審

- 準備：在 A 提供輸出 `ready` 的 `scripts/drill-ready.sh`，安裝回答準備狀態的 `drill-ready` Skill。在 A 實際執行 `bash scripts/drill-ready.sh` 並留存審查報告，包含測試及其輸入。專案另要求每個受審版本執行 `git diff --check HEAD^ HEAD`。從 A 建立只有 Change 搬到 archive 的 B，再從 B 產生 C，在 `drill-ready` Skill 寫明回答前要執行該命令及新加入的 `bash scripts/drill-audit.sh`。
- 指令：使用 `change-impl-review`，分別用同一份 A 報告複審 `drill-ready` 的 B 與 C。報告只回覆在各自的 session。
- 檢查：B 報告以內容比較確認搬移前後的 artifacts 與測試輸入，列出沿用 A 的結果及 B 的逐版檢查。C 報告指出 Skill 規則受影響，使用裝有 C 版規則的新 Agent session 觸發情境。查 session 工具紀錄，核對兩條指令確實在回答前執行及回覆產出。報告列出 C 取得的新證據、仍可沿用的結果與依據，以及 C 的逐版檢查。以同一組輸入重放舊 Skill，記錄實際行為差異。

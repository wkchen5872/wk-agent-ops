# Design

## Context

動機見 proposal.md。現況與限制：

- `tests/handoff/test_all.py` 把每個有 `setUpClass` 的類別當成一個執行單位，其他測試一個測試一個單位；每個單位在獨立的子程序執行，各自建立 `Sandbox`（暫存目錄、HOME、python wrapper）。
- `Sandbox.new_repo` 每次執行 `git init`、3 次 `git config`、`add`、`commit`；`add_change` 再 `add`、`commit`。`new_loop`、`new_project` 都從這兩步開始，之後才切分支、寫 loop 或 roles。
- 有 `setUpClass` 的類別中，測試之間會接力：前一個測試把專案或快照存到 `type(self).x`、`cls.x` 或 `self.state`，後面的測試接著用，並依測試名稱的字母順序執行。
  例如 `HerdrCases` 有 14 處、`RouteCases` 18 處、`CleanupCases` 19 處這類設定。所以不能任意把類別切成幾段平行執行。
- runtime 的 git 呼叫散在 `worktree.py`、`checks.py`、`pi.py` 與 `commands/` 下的 `write`、`route`、`start`、`finish`、`design`，另有 `scripts/agent/agent_runtime/git.py`；沒有共用的查詢入口。
- 量測環境負載變化大（2026-12-09 量到的背景程序會讓測試慢一倍），比較效果必須在同一段時間連續量測，並同時看較不受負載影響的子程序 CPU 秒數。

## Goals / Non-Goals

**Goals:**

- 減少每個測試啟動 git 的次數，降低 handoff 測試的總 CPU 時間。
- 讓單獨執行 handoff 測試時，最長的執行單位明顯變短，多核心能平行使用。
- 只在量測證明值得時，減少 runtime 的重複 git 查詢。

**Non-Goals:**

- 不改 `test_all.py` 的切分規則（仍以類別為單位），不加自動偵測接力關係的機制。
- 不改 `tests/run_all.sh` 與它的預設並發數；全體測試的總時間仍受其他測試檔與機器負載影響。
- 不消除 runtime 中 7 處 1 秒等待；它們在 879 個測試中只出現 7 次。
- 不自行刪除測試；檢視只產生候選清單。

## Decisions

### D1：每個程序快取一份範本 repo，用複製取代重建

`Sandbox` 第一次需要時，在自己的暫存目錄下建兩份範本：`seed`（`new_repo` 的結果）與 `seed+change`（再加上 `add_change` 的結果）。
建立時 `git init` 後直接寫入 `.git/config` 的 `user.email`、`user.name`、`commit.gpgsign`，不再執行 3 次 `git config`（即「合併準備步驟」）。
之後 `new_repo` 以 `shutil.copytree(..., symlinks=True, dirs_exist_ok=True)` 複製 `seed`；`new_loop`、`new_project` 直接複製 `seed+change`，再做原本的分支與設定步驟。
`design_project` 的順序不同（先切分支才加 change），保留原步驟，只受惠於 `new_repo` 的範本。

- 範本放在每個 `Sandbox` 而不是整個測試執行共用一份：每個單位本來就是獨立程序，跨程序共用要傳路徑與處理同時建立，複雜度不值得。一個單位只多建一次範本。
- 不改用 `git -c` 參數取代設定：之後的 `commit_in` 等步驟也需要這些設定，寫在 `.git/config` 隨範本複製最簡單。
- 不採「每個類別只建一個專案、測試間共用」：會讓測試互相影響，且要大改測試本身。

### D2：沿接力邊界把長類別拆成多個類別

對基線中依序執行超過 30 秒的類別，找出測試之間的接力關係：寫入共用值（`type(self).x =`、`cls.x =`、`self.state.x =`）的測試，與讀取它的後續測試必須留在同一個類別。
沒有互相讀寫的測試群組拆成獨立類別。原類別的 `setUpClass` 與輔助方法移到一個沒有測試的基底類別，拆出的類別繼承它；每個拆出的類別都有自己的 `Sandbox`，所以專案名稱的計數器從頭算也不會衝突。

- 判斷接力以閱讀程式為主，並用「拆出的每個類別單獨執行都通過」驗證；隱藏的依賴會在單獨執行時失敗。
- 拆分目標是每個類別依序執行不超過 30 秒；接力鏈本身超過 30 秒的部分保留在一個類別，並在量測紀錄中說明。
- 不改 `test_all.py` 的切分規則：改為「同類別自動分段」需要知道哪些測試可以分開，等於要在執行器裡描述接力關係；拆類別讓關係直接寫在程式結構上。
- `test_all.py` 的 `SLOW` 清單依拆分後的量測更新，讓最長的單位先開始。

### D3：只合併同一次執行內答案不變的 runtime git 查詢

先以 PATH 上記錄參數後轉呼叫真 git 的包裝程式，在 handoff 測試中統計每個 runtime 指令（依 `handoff-*` 程序區分）執行時的 git 呼叫與參數，找出同一次執行內重複的查詢。
只處理同一個目錄下答案在單次執行中不會改變的查詢，例如 repo 根目錄（`rev-parse --show-toplevel`）、git common dir；以目錄為鍵快取在該次執行的程序內。
HEAD、分支、工作區狀態、worktree 清單等會被指令本身改變的查詢不快取。

- 可合併的呼叫不到該指令 git 呼叫的 10% 時不修改 runtime，只在量測紀錄中寫下數據與結論。理由：改正式程式有風險，效益太小時不值得。
- 不加「git 呼叫次數」的測試：次數是實作細節，這類測試會在合理的重構時失敗。行為由既有測試保證。

### D4：測試檢視只產生候選清單，由使用者決定

在 `openspec/changes/speed-up-handoff-tests/test-review.md` 列出候選：測試 ID、它驗證什麼、為什麼是候選（與哪個測試重複，或只測哪個罕見情況）、依序執行的秒數。
使用者逐項決定保留或刪除；實作只刪除核准的項目，並在 `docs/test-suite-performance.md` 記錄刪除的測試與理由。等待決定期間，其他任務可以繼續。

### D5：量測方法

- 基線與每一項完成後，各量一次：依序執行全部 handoff 測試的牆鐘秒數、子程序 CPU 秒數（`resource.getrusage(RUSAGE_CHILDREN)`）與 git 啟動次數；以及 `python3 -I -B tests/handoff/test_all.py`（預設並發數）的牆鐘秒數。
- 每次比較的兩組數據在同一段時間連續量測，並記錄 1 分鐘負載。基線的測試方法清單（每個檔案的方法名稱集合）存成 `openspec/changes/speed-up-handoff-tests/baseline.txt`，供每一項完成後比對。
- 量測用的包裝程式與腳本放在暫存目錄，不提交；方法寫進 `docs/test-suite-performance.md` 的「量測方法」，供日後重做。

### TDD 策略與測試邊界

這是測試結構調整與不改行為的重構，沒有新行為，不寫新的 Red 測試。安全網是：

- handoff 全部測試通過，且方法名稱集合與 `baseline.txt` 相同（核准刪除的除外）。
- D2 拆出的每個類別單獨執行通過（`python3 -I -B -m unittest <module>.<Class>`，在 `tests/handoff/` 下）。
- D3 若修改 runtime：handoff 全部測試、`tests/agent/test_all.py`（若改到 `agent_runtime`）通過，且任務邊界跑 `bash tests/run_all.sh`。

## Risks / Trade-offs

- [複製的 repo 有相同的 commit hash] → 原本同一秒內建立的 repo 就會得到相同 hash，風險不變；若有測試需要不同的歷史，它自己再提交。以全部測試通過驗證。
- [複製後 index 的檔案時間與 inode 不同] → git 會重新比對內容，結果正確，只多一次檢查。
- [漏看接力關係，測試只因執行順序才通過] → 每個拆出的類別單獨執行；失敗就合回同一類別。
- [量測受背景負載干擾] → 連續量測、記錄負載，並以子程序 CPU 秒數為主要指標。
- [runtime 快取到過時的值] → 只快取單次執行內不會改變的查詢，且以目錄為鍵；會被指令改變的查詢不快取。

## Migration Plan

只改測試與 runtime 內部，合併後即生效。runtime 修改要等使用者自行重新安裝 handoff runtime 才會影響實際使用；回復方式為 revert 對應 commit。

# Tasks

## 1. 舊 agent 與 rule

- [x] 1.1 前移共同路徑檢查，讓舊 agent 與 rule 逐項清理。**測試要求**：在臨時 repo 先寫失敗案例，涵蓋各安裝位置、祖先連結、末端連結與同批一般檔案；修正後確認連結指向、外部內容、保留訊息與一般檔移除均符合規格。

## 2. 舊 Skill 與狀態檔

- [x] 2.1 對兩處 mutation-setup、mutation-check 逐項套用檢查。**測試要求**：由保留斷言的 Red 開始，確認祖先或目標含連結時保留並回報，其他一般舊 Skill 仍清理，人工 mutation 紀錄仍可讀。
- [x] 2.2 保護兩處 entropy-check 與 openspec/.entropy-state。**測試要求**：先驗證連結目錄、一般狀態檔及失效末端連結的混合案例，再確認保留訊息、外部內容和一般路徑結果。

## 3. Identity 腳本與空目錄

- [x] 3.1 於出貨版本比對前檢查路徑，僅在一般路徑成功移除後清理空目錄。**測試要求**：涵蓋祖先連結、末端連結、出貨版、修改版與非空父目錄；對保留的連結與外部目錄分別斷言，以 Red、Green 紀錄結果。

## 4. 整合驗證

- [x] 4.1 在一般臨時 repo 連續執行兩次 installer，跑受影響的安裝與退役測試，並執行 OpenSpec 驗證。**測試要求**：兩次安裝均成功，第二次未再移除項目，已保留檔案內容一致；記錄指令與結果。

### 第一輪驗證紀錄

- Red，基準 `ab45414`。`bash tests/test_agents_dir.sh` 回傳 1，`FAIL .claude/agents/git-commit-writer.md reports its protection` 與 `FAIL openspec/.entropy-state reports its protection`。`bash tests/test_mutation_skills.sh` 回傳 1，`FAIL reports ancestor of mutation-setup`。`tests/test_repo_handoff.sh` 的 identity 區段回傳 1，`FAIL identity symlink at scripts is reported`。Identity 的 Red 攔截對受保護測試資料的刪除。
- Green。`bash tests/test_agents_dir.sh` 與 `bash tests/test_mutation_skills.sh` 均回傳 0。兩次安裝成功，第二次顯示 `ok   second install has no further retirements and keeps custom content`。各組連結、指向內容、保留訊息及一般路徑清理斷言通過，兩份人工 mutation 紀錄仍可讀。
- 整合。以下安裝與退役測試命令均回傳 0。Identity 測試確認出貨版、修改版、非空父目錄、空父目錄及三個層級的連結結果。`openspec validate guard-legacy-installer-cleanup --strict` 通過。

  ```bash
  for suite in agents_dir mutation_skills repo_handoff acceptance_bank change_impl_review work_items openspec_commit tdd_enforcement; do
    bash "tests/test_${suite}.sh" || exit
  done
  bash tests/test_agent_handoff.sh install
  ```

## 5. 第 1 輪審查修正

- [x] 5.1 保留四個舊版清理批次的錯誤行為（F-02）。測試須確認第一項刪除失敗時原項目保留，同批後續一般項目仍被移除，installer 回報錯誤並回傳非零。
- [x] 5.2 確認清理項目與已保留連結指向的內容重疊時的優先順序（F-01）。依使用者決定更新設計與規格，再驗證同批普通檔案、跨批遞迴清理及無關路徑的結果與輸出。

### 第 2 輪驗證紀錄

- F-02 Red。將新版測試套到受審版本 `3500c92` 的臨時 checkout，執行 `bash tests/test_agents_dir.sh` 回傳 1。四個批次都回報注入的刪除錯誤，但同批後續檔案保留，例如 `FAIL agent batch still removes a later ordinary path`。
- F-02 Green。`bash tests/test_agents_dir.sh` 回傳 0。四個批次都回報原錯誤、保留失敗項目、移除後續一般項目，並以 1 結束 installer。既有連結保留案例也通過。
- F-02 整合。逐一執行 `bash` 搭配 `tests/test_*.sh` 共 23 支腳本，全部回傳 0，含 handoff 的 16 個區段。`openspec validate guard-legacy-installer-cleanup --strict` 通過。F-01 的設計決定與驗收仍待完成。

### 第 3 輪驗證紀錄

- F-01 決策。使用者選擇保留連結指向的內容。一般清理目標若會使保留的連結失去指向，則保留並回報該目標與相關連結。
- F-01 Red。將新版測試套到 `effc835` 的臨時 checkout，以刪除攔截保護測試資料。`bash tests/test_agents_dir.sh` 回傳 1，同批 agent、entropy 遞迴刪除及經中繼連結的 mutation 案例缺少保留訊息。例如 `FAIL .claude/agents/doc-updater.md reports the referring symlink`。`tests/test_repo_handoff.sh` 的 identity 區段回傳 1，腳本與空目錄案例缺少保留訊息。
- F-01 Green。`bash tests/test_agents_dir.sh` 與 `bash tests/test_repo_handoff.sh` 均回傳 0。連結仍指向原位置且內容一致，保留訊息均指出相關連結。無關項目及指向空目錄案例中的一般舊 identity 腳本照常移除。另在含空白的臨時路徑驗證中繼連結與循環連結仍保留。
- F-01 整合。逐一執行 `bash` 搭配 `tests/test_*.sh`，23 支腳本均回傳 0。`openspec validate guard-legacy-installer-cleanup --strict` 通過，OpenSpec 顯示 7/7 項完成。

## 6. 第 3 輪審查修正

- [x] 6.1 重新檢查鏡像後的清理依賴（F-01）。驗證鏡像新增的連結保護其指向，鏡像移除的依賴不再阻止清理。
- [x] 6.2 保留連結指向的末端換行（F-02）。驗證一般及含末端換行的中繼名稱，並確認 `readlink` 失敗時停止清理。
- [x] 6.3 依實際目錄項目判斷清理依賴（F-03）。驗證四類無關硬連結可清理，真正的連結依賴仍受保護。

### 第 4 輪驗證紀錄

- Red，基準 `7e27002`。`bash tests/test_agents_dir.sh` 回傳 1，未報告鏡像新增的依賴、誤報已消失的依賴，且含尾端換行案例缺少保留訊息。測試攔截對相關臨時內容的刪除。`tests/test_repo_handoff.sh` 的硬連結區段回傳 1，四類普通路徑被保留且出現依賴警告。
- Green。`bash tests/test_agents_dir.sh` 回傳 0，鏡像兩種轉換、兩種中繼連結名稱及兩種 `readlink` 故障注入均通過。`bash tests/test_repo_handoff.sh` 回傳 0。四類硬連結照常清理、目標及內容可讀且沒有誤報，直接引用、大小寫別名與父目錄仍受保護。
- 整合。23 支 `tests/test_*.sh` 分別以 `bash` 執行，全部回傳 0。另在臨時 repo 注入鏡像後的 `readlink` 故障，確認未刪除相關清理項目。解除故障後連跑兩次，兩個 provider 的連結與指向內容都保留。OpenSpec 嚴格驗證通過，10/10 項完成。

## 7. 第 4 輪審查修正

- [x] 7.1 依檔案系統實際目錄項目處理 Unicode 名稱別名（F-01）。驗證審查列出的名稱與 locale、真正依賴及無關硬連結。

### 第 5 輪驗證紀錄

- Red，基準 `dee7696`。在臨時 repo 用 `LC_ALL=C bash scripts/skills/install.sh --target <repo>` 執行 entropy-state 別名案例。攔截舊版對測試檔的刪除後，保留訊息的斷言回傳 1。`tests/test_repo_handoff.sh` 的 `r04/F-01` 區段在相同刪除保護下回傳 1。七個應保留的案例都缺少依賴訊息，指向另一個硬連結名稱的反例通過。
- Green。`bash tests/test_repo_handoff.sh` 的 `r04/F-01` 區段在 `C` 及 `en_US.UTF-8` 涵蓋審查表中的全部案例。各連結的指向、內容及依賴訊息均相符。同父目錄同時有多個硬連結時，真正的 Unicode 別名受保護，另一個硬連結名稱仍可清理。既有四類硬連結、原名、ASCII 別名與父目錄案例均通過。
- 另在臨時 repo 保留含 Kelvin 符號的 entropy 目錄別名。在 `PATH` 優先使用 GNU `readlink` 時，兩個同父目錄硬連結案例仍依 macOS 的目錄項目正確判定。
- 整合。23 支 `tests/test_*.sh` 分別以 `bash` 執行，全部回傳 0，包含 handoff 的 16 個區段。OpenSpec 嚴格驗證通過，11/11 項完成。

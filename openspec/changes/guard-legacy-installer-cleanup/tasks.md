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

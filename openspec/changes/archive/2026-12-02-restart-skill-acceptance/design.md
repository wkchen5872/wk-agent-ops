# Design

## Context

動機見 proposal.md。現況：

- `docs/conventions.md` 第 7 節把 skill 的內容分成三種：腳本（一般測試）、結構（靜態檢查）、agent 遵守的指令（`tests/acceptance/` 的重播案例）。前兩種不變。
- 重播是請 agent 描述它會提出的呼叫，沒有真的執行。
- `tests/test_acceptance_bank.sh` 檢查舊格式的五個欄位、全題庫唯一代號與「同 X-NN」引用；另外五支測試以舊案例標題當回歸錨點。
- `handoff-drill`（`wkchen5872/handoff-drill`）是有真實 remote 的小型 repo，已安裝 skills 與 `openspec/`，原本用來演練交接迴圈。

## Goals / Non-Goals

**Goals:**

- 行為驗證的證據來自真的執行結果。
- 每個 skill 的案例少到改 skill 時願意全部重跑。
- 建立與清理測試場地是一個指令，不靠 agent 逐步手動操作。

**Non-Goals:**

- 不把真實執行放進 pre-commit 或 CI；它花 token、結果有隨機性，只在改到 skill 時手動執行。
- 不做「有 skill 與沒有 skill」的對照評分，也不做 skill 觸發測試。
- 不為舊案例逐一轉換；舊題庫直接刪除。
- 不為每個 skill 預先補案例；只放入一個 `git-commit-writer` 案例證明流程可行，其餘在各 skill 下次被修改時寫。
- 不做 LLM 評分器。檢查能用指令判定的就用指令，其餘由執行者閱讀判定。

## Decisions

### 1. 場地：`handoff-drill` 的 worktree，由一支輔助腳本建立與移除

`tests/acceptance/drill-worktree` 提供兩個子命令：

```
drill-worktree create   -> 建立 worktree、安裝目前 repo 的 skills，印出 worktree 路徑
drill-worktree remove <path>  -> 移除該 worktree 與它的暫時分支
```

- drill repo 的位置由環境變數 `HANDOFF_DRILL_DIR` 指定。沒設定、路徑不存在或不是 Git checkout 時直接結束並回報，不猜測位置。
- `create` 用 `git worktree add` 在暫存目錄建立新分支的 worktree，再執行 `scripts/skills/install.sh --target <worktree>`。
- `remove` 只移除 `create` 建立的 worktree 與分支；drill 的主 checkout 不被修改。
- worktree 與主 checkout 共用同一個 remote，所以會寫 GitHub 的 skill 也用同一個做法，不另外設計。

替代方案：整個 repo `git clone` 到暫存目錄。本機 clone 的 `origin` 會指向本機路徑，`repo-issue`、`repo-pr` 的 repo 推斷會失真，所以不採用。

替代方案：不寫腳本，把步驟寫在 README 讓 agent 照做。建立與清理是機械動作，交給測試過的腳本比較不會留下殘餘的 worktree。

### 2. 執行者用自己的工具

README 記錄每個工具的 headless 指令（Claude Code、Codex）與所需的權限設定。確切旗標在實作時查當下的官方文件並實際跑過才寫入，不憑記憶。

交接迴圈中實作者與審查者通常是不同工具，各自在自己那一輪跑，就會留下兩種工具的結果；規範不強制一次跑兩種。

### 3. 案例格式

每個案例一個 `### <標題>`，底下三個欄位：

| 欄位 | 內容 |
|---|---|
| 準備 | worktree 裡要先做出的狀態（建立或修改哪些檔案） |
| 指令 | 交給 agent 的那句話 |
| 檢查 | 執行後要成立的事；能用指令判定的寫出指令與預期輸出 |

不再有代號、模擬回覆、禁止清單與跨案例引用。會寫 GitHub 的案例，在「檢查」之後加一行清理動作（例如關閉建立的 Issue）。

### 4. 舊題庫一次刪除

八份案例檔清空重寫；本次只留新的 `git-commit-writer.md`（一案），其餘檔案刪除，待各 skill 下次被修改時再建立。README 的去重對照表與移除紀錄表一併刪除。

其他測試中引用舊案例標題的檢查直接刪除，不改寫成新的文字比對（`docs/conventions.md` 既有規則）。

### 5. `test_acceptance_bank.sh` 保留的檢查

- 每個案例檔的每個案例都有準備、指令、檢查三欄。
- 出貨的 skill 目錄不含案例檔，也不指向案例檔（既有需求，不變）。
- installer 退役舊 `references/acceptance-cases.md` 副本的檢查（既有行為，不變）。

移除：代號唯一、「同 X-NN」引用可解析、去重對照表格式。

### TDD 策略與測試邊界

- `drill-worktree` 以 test-first 開發，測試檔 `tests/test_drill_worktree.sh`。測試自己建立一個暫存的 Git repo 當作 drill，不碰真正的 `handoff-drill`，也不連網。涵蓋：未設定環境變數時停止、路徑不是 Git repo 時停止、`create` 後 worktree 存在且已安裝 skill、`remove` 後 worktree 與分支消失且主 checkout 無變更。
- `test_acceptance_bank.sh` 的新格式檢查先寫出會失敗的案例（缺欄位的暫存案例檔），再改檢查。
- 真實執行本身不屬於自動測試。它的驗收是：照 README 在真正的 `handoff-drill` 跑通 `git-commit-writer` 的第一個案例，結果記在 Work Item。

## Risks / Trade-offs

- [真實執行結果有隨機性，同一案可能偶爾失敗] → 失敗時重跑一次並如實記錄兩次結果；持續失敗才視為 skill 的問題。
- [刪除舊題庫後，部分 skill 暫時沒有案例] → 舊案例不會自動執行，刪除不減少實際保護；skill 下次被改到時依新規範寫 1 到 3 案。
- [刪除其他測試的錨點檢查，可能連帶刪掉仍有價值的結構檢查] → 只刪引用案例標題或案例檔內容的斷言；同一支測試裡的腳本行為與結構檢查保留，全部測試須維持通過。
- [headless 執行需要事先放行權限，設定過寬有風險] → 只在暫存 worktree 內執行，README 寫明最小需要的工具清單。
- [`handoff-drill` 的 remote 會留下測試用的 Issue／PR] → 寫入 GitHub 的案例必須帶清理步驟；這是專用的測試 repo。

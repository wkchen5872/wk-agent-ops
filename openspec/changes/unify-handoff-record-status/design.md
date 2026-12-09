# Design

## Context

動機與範圍見 `proposal.md`。這裡只記影響做法的現況：

- 交件單由 `commands/write.py` 寫出。`role` 是 `review` 時才接受並要求 `--verdict` 與 `--report`，`--note` 選填。
- `model.Record` 把交件單讀成 `role`、`status`、`verdict` 等欄位；`route.decide()` 是純函式，依這三個欄位決定下一步。
- 另有三處不經 `Record`，直接從檔案讀 `verdict`：`commands/finish.py`（是否有通過的審查）、`commands/cleanup.py`（設計迴圈是否通過）、`commands/role.py`（`handoff-set` 換實作者時是否要立刻交付修正輪）。
- 通知事件有自己的 `verdict` 欄位（`pass`、`changes-required`），由 `commands/route.py` 依走了哪一步填入，不是從交件單複製。通知端據此顯示「審查通過」或「審查退回」。
- runtime（`scripts/handoff/install.sh`，裝在使用者家目錄）與 Skill（`scripts/skills/install.sh`，裝在各專案）分開升級。專案 installer 已有一段「runtime 過舊」的警告，做法是檢查已安裝 runtime 的檔案內容。
- 內建任務文字在 `prompts.py`，後續輪次的訊息在 `commands/route.py`；兩者都寫著 `handoff-write` 的參數。迴圈啟動時任務文字會存進 `loop.yaml`，所以進行中的迴圈拿到的是舊文字。

使用者確認的原則：值的名稱用 `done`、`failure`、`blocked`；`note` 必填；`report` 只在 `failure` 時必填；常見路徑優先，少見情況手動處理。

## Goals / Non-Goals

**Goals:**

- 交件單的結果只有一個欄位，任何階段都用同一組值。
- 讀交件單結果的程式只有一處，其他地方都經過它。
- 升級前啟動的迴圈可以走完。

**Non-Goals:**

- 不改階段的名稱、數量與輪數算法。`failure` 目前只開放給 `review`，等自訂階段的 change 再改成「workflow 設了 `failure` 去向的階段」。
- 不改通知事件的欄位與文字。通知的 `verdict` 是通知端自己的詞彙，留到自訂階段時一起處理。
- 不改任務文字的存放位置，只改其中 `handoff-write` 的參數。
- 不提供 `--verdict` 的相容別名。

## Decisions

### D1 結果只存在 `status`，由 `Record` 統一讀出

`Record` 移除 `verdict` 欄位，`status` 的值是 `done`、`failure`、`blocked`。`Record.from_kv` 是唯一把檔案內容轉成 `status` 的地方，`finish.py`、`cleanup.py`、`role.py` 改用 `Record`，不再自己讀欄位。

不採用的做法：保留 `verdict` 當唯讀欄位給這三處用。這樣判斷仍散在四個地方，下一個 change 要再改一次。

### D2 舊交件單在 `Record.from_kv` 依固定對應讀成 `status`

檔案裡有 `verdict` 鍵就是舊交件單，依序判斷：

| 舊內容 | 讀成 |
|---|---|
| `status: blocked`，或 `verdict: blocked` | `blocked` |
| `verdict: changes-required` | `failure` |
| 其他（`verdict: pass`） | `done` |

這與現在 `decide()` 的判斷順序相同，所以舊迴圈的去向不變。舊檔不改寫。這個對應永久保留，因為歸檔的交件單也是舊格式；它只有幾行，不值得為了移除而訂日期。

### D3 writer 的檢查

`handoff-write` 的規則改成：

- `--status` 接受 `done`、`failure`、`blocked`。
- `--status failure` 只接受 `--role review`，其他角色拒絕。
- `--note` 必填，去掉空白後不能是空的。
- `--report` 任何角色都可以給；給了就必須是 worktree 內存在的檔案（沿用現有檢查）；`--status failure` 時必填。
- 收到 `--verdict` 時拒絕，訊息列出對應：`pass` 改 `--status done`、`changes-required` 改 `--status failure`、`blocked` 改 `--status blocked`。

交件單的欄位順序是 `change`、`round`、`role`、`status`、`head`、有給才寫的 `report`、`note`、`at`。

不採用的做法：把 `--verdict` 當別名接受。進行中迴圈的角色會照舊文字帶 `--verdict`，拒絕訊息就是它們的遷移說明：writer 拒絕時不寫檔，角色依訊息重跑即可。接受別名則要永久維護兩套參數。

### D4 路由依 `role` 與 `status` 判斷，步驟與順序不變

`decide()` 的檢查順序不動（HEAD、工作區、Pi、finish、blocked、implement、退回、通過），只把條件換掉：

| 現在的條件 | 改成 |
|---|---|
| `status == blocked` 或 `verdict == blocked` | `status == blocked` |
| `verdict == changes-required` | `role == review` 且 `status == failure` |
| `verdict == pass` | `role == review` 且 `status == done` |

`commands/route.py` 填通知事件的 `verdict` 的方式不變（依走了哪一步），所以通知內容與 `routing.log` 的動作名稱都和現在相同。

### D5 沒有報告的審查交件單不算「上一輪報告」

`report` 不再是審查交件單的必填欄位，所以找上一輪報告時跳過沒有 `report` 的審查交件單，取最新一張有報告的。現在的程式假設每張都有，遇到空值會組出一個不存在的路徑並告訴審查者「無法取得」。

內建的審查任務仍要求審查者存報告並附上，所以常見路徑下每張審查交件單都有報告。收尾任務讀「最新一份通過的審查報告」的行為不變。

### D6 文字與 Skill 一起改成新參數

- `prompts.py` 的內建任務與 `commands/route.py` 的後續訊息：`handoff-write` 的範例一律帶 `--note`；審查相關文字說明結論對應的 `--status`。
- `commands/design.py` 替作者寫第 1 輪交件單時帶固定的 note。
- `agent-handoff` Skill：指令格式、欄位表、各角色何時寫、範例。
- `change-impl-review` 的 `references/handoff-delivery.md` 與 `change-design-review` 的迴圈交付說明：寫明 `pass`、`changes-required`、`blocked` 各用哪個 `--status`。審查報告本身仍寫審查結論，不改。
- `openspec-commit` 的收尾說明：`done` 也要帶 `--note`。

範本改在 `template/common/`，再以 `scripts/skills/install.sh` 安裝到本 repo。

### D7 專案 installer 偵測仍接受 `--verdict` 的 runtime

在現有的「runtime 過舊」警告串加一個分支：已安裝的 `handoff_runtime/commands/write.py` 的參數表仍含 `verdict` 時，警告 runtime 早於單一 `status` 的交件單，並列出 `bash scripts/handoff/install.sh`。沿用現有做法（讀已安裝檔案的內容、只警告、不擋安裝）。

反方向（runtime 已升級、專案 Skill 還是舊的）不另外偵測：角色照舊 Skill 帶 `--verdict` 會被 writer 拒絕，訊息已說明新參數。

### D8 TDD 策略與測試邊界

- **`decide()` 與 `Record`**（`tests/handoff/test_route.py`、`test_model.py`）：單元測試。新格式的三種 `status` 各一條去向；舊格式三列對應各一條。
- **writer**（`tests/handoff/test_write_cases.py`）：黑箱執行 `handoff-write`，檢查結束碼與是否寫檔。拒絕的情境只斷言結束碼、沒有寫檔，以及訊息指出的參數名稱（`--status`、`--note`、`--report`），不比對整句文字。
- **指令**（`test_finish_cases.py`、`test_cleanup_cases.py`、`test_set_cases.py`、`test_design_cases.py`、`test_task_cases.py`、`test_route_cases.py`）：共用的寫交件單輔助函式（`handoffcases.py`、`loopfixture.py`）改用新參數後，既有情境就是「去向不變」的回歸測試。另加用舊格式檔案直接放進迴圈目錄的情境，驗證 D2。
- **installer**（`tests/installer/`）：以假的家目錄放一份含 `verdict` 參數的 runtime，驗證警告與結束碼；放新 runtime 與沒有 runtime 時沒有警告。
- **Skill 與文件的文字**不寫斷言測試；以 `installed_sync` 確認範本與安裝結果一致，並以實際迴圈驗收。
- **實際迴圈驗收**（無法自動化的部分）：角色是否照新文字寫出正確的交件單，要用真的 Agent 跑一輪才知道。步驟與預期結果寫在 `tasks.md`，結果記在 Work Item 或 PR。

實作順序讓每個 task 結束時測試都通過：先讓讀取端同時懂新舊格式（D1、D2、D4），再換 writer 與測試輔助函式（D3），最後改文字、Skill 與 installer。

## Risks / Trade-offs

- [進行中的迴圈拿到舊文字，第一次寫交件單會被拒絕] → 拒絕訊息說明新參數，角色重跑即可；專案 installer 既有的「有迴圈進行中」警告仍會提醒先走完或重開。文件的升級段落寫明這一點。
- [`note` 必填後，角色可能填沒有資訊的字] → Skill 說明要寫這一輪做了什麼；不在 writer 檢查內容品質。
- [審查通過不強制附報告，收尾找不到「通過的審查報告」] → 內建審查任務與審查 Skill 仍一律存報告並附上；只有自訂任務文字且不附報告時才會發生，收尾任務會因為讀不到報告而照自己的規則停下回報。
- [專案 Skill 先升級、runtime 沒升級] → D7 的警告。這時角色帶 `--status failure` 會被舊 writer 拒絕，迴圈停在該角色，升級 runtime 後請角色重寫交件單。
- [`failure` 寫死只給 `review`] → 這是暫時的；自訂階段的 change 會改成依 workflow 設定判斷，屆時 writer 需要讀 `loop.yaml`。

## Migration Plan

1. 走完或清理進行中的迴圈（建議，非必要）。
2. `bash scripts/handoff/install.sh` 升級 runtime。
3. 在各專案執行 `bash scripts/skills/install.sh` 升級 Skill。
4. 自訂了 `workflows.yaml` 階段 `prompt` 的專案，若文字裡寫了 `--verdict`，改成對應的 `--status` 並加上 `--note`。

回退：從前一版重裝兩層。升級期間寫下的新格式交件單（`status: failure`、沒有 `verdict`）舊 runtime 讀不懂，回退前先清理迴圈（`handoff-cleanup <change-id> --abandon`）。

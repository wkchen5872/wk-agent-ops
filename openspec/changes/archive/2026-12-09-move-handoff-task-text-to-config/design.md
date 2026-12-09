# Design

## Context

現況，以 `main`（`6461da4`）為準：

- `handoff_runtime/prompts.py` 的 `STAGE_PROMPTS` 有六段任務文字：`implement`、`review`、`finish`、`design_review`、`task_implement`、`task_review`。階段沒寫 `prompt` 時，`compose()` 取用對應的內建文字。
- `handoff_runtime/workflows.py` 的 `BUILTIN` 內建三個 workflow。`load()` 在 `workflows.yaml` 不存在時使用它；測試會比對它與範例檔相同。
- `stage_roles()` 把每個階段的角色範本寫進 `loop.yaml`，其中 `prompt` 是「階段文字＋角色的 `instructions`」。設計迴圈只寫審查者，且一律用內建的 `design_review` 文字；任務迴圈以 `"task_" + 階段名` 選內建文字。
- 角色的 Session 第一次開啟時收到上述 `prompt`。之後的輪次由 `commands/route.py` 的 `_review_text()` 與 `_repair_text()` 產生另一套訊息，各依 `phase`（一般、`design`、`task`）有三種寫法。設計迴圈的作者是啟動的 Session，沒有角色範本，只收得到 `_repair_text()`。
- `prompts.retool()` 會把 prompt 開頭的 Skill 呼叫，以及 `/git-commit-writer`，換成角色所用工具的語法。
- 專案安裝程式在 `roles.yaml` 不存在時從範例複製，但從不建立 `workflows.yaml`。

限制：Python 3.9 標準函式庫；runtime 是使用者層級安裝，Skill 與範例是專案層級安裝，兩者分開升級；`.agent-handoff/` 下的設定檔不進版控，安裝程式不得修改既有檔案。

階段名稱固定為 `implement`、`review`、`finish` 這件事不在這次範圍，由下一個 change 處理。

## Goals / Non-Goals

**Goals:**

- runtime 不含任何任務文字與 workflow 定義。
- 一個階段只有一段文字，每一輪都用它。
- 「做什麼」寫在階段的 `prompt`，「怎麼做、用哪個 Skill」寫在角色的 `instructions`。
- 缺少設定時拒絕啟動並指出缺什麼，不補上任何內容。

**Non-Goals:**

- 不放寬階段名稱、數量或走向（下一個 change）。
- 不改交件單格式、路由判斷、通知種類。
- 不自動改寫使用者既有的 `workflows.yaml` 或 `roles.yaml`。
- 不改 `handoff-start --role` 單獨開啟角色的行為。
- 不改寫其他規格中只在情境標題提到「built-in workflow」而行為不變的條文（`agent-handoff-routing` 的 "Design pass with the built-in workflow"、`agent-handoff-design-loop` 的 "Limit from the built-in workflow" 與 "Pass with the built-in workflow"）。這些情境之後以範例檔的 workflow 驗證。

## Decisions

### D1 訊息的組成只有一種

交給某個階段的訊息固定是三段，以一個空白相接：

1. 階段的 `prompt`
2. 該階段角色的 `instructions`（沒有就省略；由 starter 擔任的階段沒有角色，也省略）
3. runtime 加上的結尾（D2）

開啟 Session 與傳訊給已開啟的 Session 都用同一個函式產生。`_review_text()`、`_repair_text()` 與 `launch.open_role()` 的 `extra` 參數刪除。

送出訊息的出口共有這些，全部改用同一個函式：

| 出口 | 位置 |
|---|---|
| 啟動時開啟實作者 | `commands/start.py` |
| 開啟或傳訊給審查者 | `commands/route.py` 的 `to_reviewer()` |
| 傳訊給實作者，或開啟替換後的實作者 | `commands/route.py` 的 `to_implementer()` |
| 開啟收尾者 | `commands/finish.py` 的 `open_finish()` |
| 重試停住的收尾：傳訊給還在的 Session，或重開 | `commands/finish.py` 的 `retry()` |
| 設計迴圈的作者 | `commands/route.py` 的 `to_implementer()`（D7） |

收尾重試現在對還在的 Session 送一段寫死的 `openspec-commit` 指示。改成送收尾階段的訊息，`{record}` 是那張 `finish/blocked` 交件單，上次停在哪裡由角色讀它的 note。重試的條件與「同一張交件單只送一次」不變。

`loop.yaml` 的角色範本照舊記錄「`prompt`＋`instructions`」這段合併後的文字，佔位符在每次送出時才填入。這樣迴圈進行中改動 `workflows.yaml` 不影響已啟動的迴圈，與現在相同。

替代方案：第一輪與後續輪各寫一段 `prompt`。使用者已決定只寫一段。

### D2 結尾由 runtime 產生，只講迴圈規則

結尾在送出時產生，不存進 `loop.yaml`，內容依階段決定：

| 階段 | 結尾說明的指令 |
|---|---|
| `implement` | `<writer> --change <id> --role implement --status done --head HEAD --note "<…>"`；無法完成或需要使用者決定時用 `--status blocked` |
| `review` | `<writer> --change <id> --role review --status <done\|failure\|blocked> --head <受審 commit 的完整 SHA> --report <報告路徑> --note "<…>"`，並說明三種結論各對應哪個 status |
| `finish` | `<writer> --change <id> --role finish --status <done\|blocked> --head HEAD --note "<…>"` |

`--head` 是 writer 對每個角色的必填欄位。實作與收尾記錄自己做完後的版本，所以寫 `HEAD`。審查記錄的是受審版本，結尾直接填入這一輪交過來的 commit 的完整 SHA（與 `{head}` 同值），不寫 `HEAD`：審查期間 checkout 若被移動，交件單仍然指向實際受審的版本。角色只需要補上 status、報告路徑與 note。

之後接一句「下一步由 handoff hook 處理，不要自己傳訊給其他角色」。由角色擔任的階段再接現有的啟動資訊句（`prompts.author()`：工具與範本 model）。

這是 runtime 裡唯一留下的固定文字。它說的是迴圈規則，與任務內容無關，而且漏掉它迴圈就會停住，所以不交給寫 workflow 的人負責。

### D3 佔位符

現有的 `{change}`、`{head}`、`{report}`、`{handoff_write}`、`{author}` 照舊填入。

`{round}` 的規則寫明為「收到訊息的階段將要寫的那張交件單的輪次」：審查與收尾是交過來那張交件單的輪次；實作階段收到退回的審查時是該輪次加一。第 1 輪審查退回，實作者收到的 `{round}` 是 2。現在兩條路徑不一致：替換後重開的實作者拿到加一後的值，已開啟的 Session 收到的舊訊息寫的是被退回的那一輪。統一成加一，因為範例的 `engineer` 依「第一輪或修正輪」決定 commit 的 subject，而且角色接下來寫的交件單就是這個輪次。設計迴圈的作者也收到同一個數字。

替換實作者（`handoff-set … --replace`）後，新角色收到的訊息與原角色會收到的相比：階段文字、輪次、受審 commit、報告與交件單相同；`{author}` 與結尾的啟動資訊取自新角色的範本，換了工具或 model 就會不同。新增 `{record}`：這次交過來的交件單的絕對路徑；迴圈啟動時交給第一個階段的那一輪沒有交件單，填空字串。

保留 `{handoff_write}` 與 `{author}` 是為了讓使用者既有的自訂 prompt 繼續可用，不需要多寫檢查。範例檔不再使用它們，因為結尾已經包含。

`{report}` 的取值規則不變，包含「上一輪報告已不存在」時的說明文字。那段文字描述的是佔位符的值，不是任務。

### D4 prompt 與 instructions 照原文送出

刪除 prompt 的 Skill 呼叫轉換：`retool()` 只保留 Session 名稱的分支，`EMBEDDED_SKILLS`、`skill_prefix()`、`compose()` 的轉換步驟刪除。範例的 `instructions` 用文字寫「使用 `change-impl-review` Skill」，不寫任何一種工具的呼叫語法。

理由：Skill 改寫在 `instructions` 之後，prompt 開頭不再是 Skill 呼叫，轉換沒有對象。`instructions` 從來不會被轉換，若只轉 prompt 不轉 instructions，行為更難預期。

`agent-handoff-antigravity` 的條文原本要求 override 成 agy 後 Skill 呼叫使用斜線，一併修改：runtime 只儲存與傳送原文，角色實際用什麼語法呼叫 Skill 由 prompt 與 instructions 的文字決定。`harness.py` 中只為轉換存在的各工具語法定義一併刪除。

替代方案：把轉換擴大到 `instructions`。這需要辨識文字中哪些字是 Skill 呼叫，比現在更容易誤判，不採用。

### D5 workflow 只來自 `workflows.yaml`

`BUILTIN`、`BUILTIN_SOURCE` 刪除。`workflows.load()` 在檔案不存在時丟出錯誤，訊息包含缺少的路徑、範例檔路徑（`.agents/skills/agent-handoff/workflows.example.yaml`）與「重跑專案安裝程式會建立它」。`handoff-start --role` 不讀 workflow，不受影響。

`handoff-doctor` 沿用同一個 `load()`，所以得到相同訊息。

### D6 每個階段必填 `prompt`

`_REQUIRED` 的三個階段都加入 `prompt`。`_NOT_WITH_STARTER` 改為：實作階段不得設 `name`、`blocked`；審查階段不得設 `max_round`。兩個階段都要有 `prompt`。

檢查在讀檔時對整個檔案進行，與現在其他檢查相同：檔案中任一個 workflow 不完整，整個檔案都不被接受。

### D7 由 starter 擔任的階段

設計迴圈的實作階段沒有角色範本。`loop.yaml` 新增 `implement_template` 區段，只寫 `prompt`（階段的 `prompt`，沒有 `instructions`）。審查退回時，作者收到這段文字加上 D2 的結尾，不含啟動資訊句。

設計迴圈的審查階段改用 workflow 的 `prompt` 與角色的 `instructions`，`stage_roles()` 的設計迴圈分支不再有自己的文字來源。非設計迴圈的 `loop.yaml` 目前會多寫一個 `design_review` 區段，其 `prompt` 來自內建文字；這個區段改為不寫 `prompt`，實作時確認它是否還有讀取者，沒有就整段刪除。

### D8 任務迴圈

`workflows.yaml` 新增頂層鍵 `task_default`。`_tree()` 接受它；`parse()` 檢查它指向已定義的 workflow，並以現有的 `task_error()` 檢查該 workflow 適合任務迴圈。`handoff-start --name` 在沒有 `--workflow` 時使用它，檔案沒設就拒絕。

`stage_roles()` 的 `task` 參數不再用來選文字。任務迴圈的 `{change}` 本來就是迴圈名稱，所以 prompt 可以用 `.agent-handoff/{change}/task.md` 指到任務檔，不需要新的佔位符。

### D9 範例檔的內容

`workflows.example.yaml` 的 prompt（實作時可調整措辭，結構如下）：

```yaml
default: coding-review-flow
task_default: task-review-flow

coding-review-flow:
  implement:
    prompt: "實作 OpenSpec change {change}，這是第 {round} 輪。若有上一張交件單，在 {record}，先讀它的 note；若有審查報告，在 {report}。"
  review:
    prompt: "審查 {change} 第 {round} 輪的實作，受審版本為 commit {head}。上一張交件單在 {record}；若有上一輪報告，在 {report}。"
  finish:
    prompt: "收尾 {change}：審查已通過，上一張交件單在 {record}。"

design-review-flow:
  implement:
    role: starter
    prompt: "{change} 的設計審查要求修改，受審版本為 commit {head}，報告在 {report}，審查的交件單在 {record}。請依報告修正 planning artifacts 並在本機 commit，不要 push；這會是第 {round} 輪送審。"
  review:
    prompt: "審查 {change} 第 {round} 輪的設計，受審版本為 commit {head}。上一張交件單在 {record}；若有上一輪報告，在 {report}。"

task-review-flow:
  implement:
    role: task_engineer
    prompt: "任務迴圈 {change} 第 {round} 輪的實作。任務寫在 .agent-handoff/{change}/task.md。若有上一張交件單，在 {record}；若有審查報告，在 {report}。"
  review:
    role: task_reviewer
    prompt: "任務迴圈 {change} 第 {round} 輪的審查，受審版本為 commit {head}。任務寫在 .agent-handoff/{change}/task.md。上一張交件單在 {record}；若有上一輪報告，在 {report}。"
```

`roles.example.yaml` 的 `instructions` 接手原本內建文字中「怎麼做」的部分：

| 角色 | `instructions` 要涵蓋 |
|---|---|
| `engineer` | 使用 `openspec-apply-change` Skill；測試通過後以 `git-commit-writer` Skill 提交，第一輪 subject 為 `feat(<change>): <摘要>`，修正輪為 `fix(<change>): address <review-id>`，不 push；需要改動 design.md 已核准的決策時不自行修改，記 `blocked`；既有的「常見路徑」原則 |
| `reviewer` | 使用 `change-impl-review` Skill；報告存到 `.agent-handoff/{change}/reviews/`；既有的「常見路徑」原則 |
| `closer` | 使用 `openspec-commit` Skill；有待同步的 delta spec 時直接同步後封存；未完成的 task 若都列在最新通過報告的「尚待最後驗收」則照常封存並在 note 註明，否則停下回報 |
| `design_review` | 使用 `change-design-review` Skill；報告存到 `.agent-handoff/{change}/reviews/` |
| `task_engineer` | 依任務檔實作；以 `git-commit-writer` Skill 提交，不 push，不切換分支 |
| `task_reviewer` | 依任務檔審查 `loop.yaml` 的 `base` 之後到受審 commit 的變更；報告存到 `.agent-handoff/{change}/reviews/` |

### D10 專案安裝程式

- 建立檔案：在現有建立 `roles.yaml` 的同一個條件下（含 `WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED`），`workflows.yaml` 不存在時從範例複製並回報。
- 警告一，既有檔案缺 `prompt`：以現有的 awk 做法數非註解行中縮排的 `role:` 與 `prompt:`，前者較多就警告，指向 `handoff-doctor` 與 `docs/agent-handoff/configure.md`。這只是提醒，準確的判定由 `handoff-doctor` 給出。
- 警告二，runtime 太舊：已安裝的 `handoff_runtime/workflows.py` 仍有以 `BUILTIN = ` 開頭的行時，加入現有的 runtime 版本警告鏈。舊 runtime 不認得 `task_default`，會拒絕新的範例檔。

### D11 升級前啟動的迴圈

- 由角色擔任的階段：`loop.yaml` 已有合併後的 prompt（舊的內建文字）。之後的輪次送出它加上結尾，可以繼續走完，只是訊息裡寫交件單的說明會出現兩次。
- 設計迴圈：`loop.yaml` 沒有實作階段的 prompt。審查退回時不把修正任務交給作者，交件單以 `user:no-stage-prompt` 停下並通知使用者一次。這是 `route.decide()` 之外、交付時的檢查，放在 `commands/route.py` 的 `to_implementer()`。

  這是一次「停下」，所以照既有規則處理 starter：寫出這張交件單的審查階段設了 `blocked: starter` 時（舊範例正是如此），作者同時是 starter，會收到一則狀態報告，內容是停下的原因與下一步，不含寫交件單的指令；設 `blocked: user` 時作者收不到任何訊息。同一張交件單已標記處理後再次路由，不再通知也不再報告。「修正任務」與「狀態報告」是兩件事，前者不送，後者照 `blocked` 的設定。

不為舊迴圈保留舊文字。安裝程式現有的「有進行中的迴圈」警告已經涵蓋提醒。

### D12 TDD 策略與測試邊界

行為變更，全部 test-first。測試以送出的訊息內容與結束碼為準，不比對任務文字的措辭：測試自己提供短的 prompt（例如 `Round {round} of {change}`），再檢查假 host 收到的訊息。

- 既有測試中只因內建文字措辭而成立的斷言直接刪除，不改寫。
- `tests/handoff/` 的測試環境目前依賴內建 workflow。`loopfixture.py`／`handoffcases.py` 改為在測試 repo 放入範例檔的複本，這一步與刪除 `BUILTIN` 必須在同一個 task，否則整套測試無法啟動。
- 範例檔本身的檢查只有結構：能被 `parse()` 接受、與範例角色檔一起能通過 `stage_roles()`。不檢查措辭。
- 各角色是否真的照 `instructions` 使用 Skill，只能用真的 Agent 驗收（tasks 第 7 組），自動測試不涵蓋。

task 的順序以「每個 task 結束時 `tests/handoff` 全綠」為準：先加新的組成方式與 `{record}`（新舊並存），再讓範例檔帶 prompt，最後才刪內建內容並改成必填。

## Risks / Trade-offs

- **用文字寫的 Skill 名稱可能不觸發 Skill** → 三種工具都依描述載入 Skill，但沒有呼叫語法時較不確定。以第 7 組的實際迴圈驗收；若某個工具不可靠，在該角色的 `instructions` 改寫成那個工具的呼叫語法，不恢復轉換程式。
- **每輪重複整段訊息，後續輪次的訊息變長** → 可接受；prompt 本身很短，主要長度來自 `instructions`。
- **自訂 prompt 沒寫 `{head}` 或 `{report}` 時，角色拿不到該輪的事實** → 不由 runtime 補。範例檔示範完整寫法，文件說明各佔位符。
- **既有的 `workflows.yaml` 與 `roles.yaml` 升級後要手動修改** → 安裝程式警告缺 `prompt` 的情況；`roles.yaml` 缺 Skill 說明的情況無法機械判斷，只寫在文件的升級步驟。
- **範例文字日後更新，各 repo 不會自動跟上** → 使用者已接受。
- **runtime 與 Skill 只升級其中一邊** → 新 runtime 配舊專案：沒有 `workflows.yaml` 時拒絕並指向安裝程式。舊 runtime 配新專案：安裝程式警告二。

## Migration Plan

1. 完成或清理進行中的迴圈，並備份 `.agent-handoff/workflows.yaml` 與 `roles.yaml`（它們不進版控）。
2. 升級 runtime：`bash scripts/handoff/install.sh`。
3. 在每個使用迴圈的 repo 重跑專案安裝程式。沒有 `workflows.yaml` 的 repo 會得到一份範例的複本。
4. 已有 `workflows.yaml` 的 repo：依 `docs/agent-handoff/configure.md` 為每個階段補上 `prompt`，需要任務迴圈時加上 `task_default` 與 `task-review-flow`。
5. 已有 `roles.yaml` 的 repo：把範例中各角色的 `instructions` 併入，並加上 `task_engineer`、`task_reviewer`。
6. 執行 `handoff-doctor` 確認。

回復：把 runtime 與專案 Skill 一起裝回前一版，並把 `workflows.yaml`、`roles.yaml` 換回步驟 1 的備份。

沒有備份時，舊 runtime 會因為以下三處拒絕整份 `workflows.yaml`（任一處不符，檔案中所有 workflow 都無法啟動），要手動刪除，其餘自訂內容可保留：

- 頂層的 `task_default` 那一行。
- 每個 `implement.role: starter` 的 workflow 中，implement 階段的 `prompt`。
- 同一個 workflow 中，review 階段的 `prompt`。

其他階段的 `prompt` 舊 runtime 本來就接受，`task-review-flow` 也可以留著。原本由安裝程式建立、沒有改過的檔案可以直接刪除，舊 runtime 會用內建的 workflow。`roles.yaml` 新增的 `instructions` 與角色舊 runtime 都接受，不必回復。

## Open Questions

無。

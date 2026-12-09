# Design

## Context

現況，以 `main`（`fb1047c`）為準。固定的三個階段出現在：

- `workflows.py`：`STAGES`、`_KEYS`（每個階段名稱各一組可用的鍵與允許的走向）、`_REQUIRED`、`start` 必須是 `implement`。
- `model.py`：`Role` enum（`IMPLEMENT`／`REVIEW`／`FINISH`）與它到 `loop.yaml` 區段名稱的對應（`implementer`、`reviewer`、`finish`、`<x>_template`）。`Loop.roles`、`Loop.templates` 以 `Role` 為鍵。
- `route.py`：`decide()` 依角色名稱分支；`Step` 有 `TO_REVIEWER`、`TO_IMPLEMENTER`、`OPEN_FINISH`、`FINISH_DONE`；輪數上限只看 `implement` 與 `review`。
- `commands/route.py`：`to_reviewer()`、`to_implementer()`、`to_finish()` 三個交付函式，各有不同的 worktree 準備、預設結果與通知種類。
- `commands/write.py`：角色只接受三個名稱；`failure` 只給 `review`；輪次是 `implement` 交件單的數量。
- `worktree.py`：交件單檔名的樣式只認三個名稱；`placement()` 依角色決定 `-review`、`-finish` 兩種 worktree。
- `commands/finish.py`：整個檔案是收尾專用，包含接管分支、`blocked` 後重試、封存檢查。
- `commands/{start,role,cleanup,design,doctor}.py`、`harness.py`、`launch.py`、`hosts/herdr.py`、`hosts/herdr_app.py`、`pi.py`：以 `Role` 或三個區段名稱迭代。
- 通知：`handoff:implement`、`handoff:review`、`handoff:finish` 三種，在 `scripts/notify/` 各有開關與範本。

限制：Python 3.9 標準函式庫；runtime、通知 hook 是使用者層級安裝，Skill 是專案層級安裝；`.agent-handoff/` 下的檔案不進版控。

使用者已決定的事：不新增 `kind`；有 `failure` 的階段是關卡；輪數以階段計算；`handoff-finish` 只是開角色的捷徑；`worktree: new` 受 git「一個分支只能在一個 worktree 取出」的規則約束，移不過去就停下；`blocked` 後不提供重送指令；通知依結果分三種；`--impl`／`--review` 改成 `--set`。

## Goals / Non-Goals

**Goals:**

- workflow 的階段名稱與數量由設定檔決定，runtime 不以階段名稱決定行為。
- 一個階段的行為只由它設定的鍵決定。
- 範例的三個 workflow 與任務迴圈的行為不變。

**Non-Goals:**

- 不提供平行階段、條件分支或一個階段交給多個階段。`next` 與 `failure` 各指向一個目標。
- 不讓升級前啟動的迴圈在新版繼續。
- 不改交件單的欄位（`status`、`note`、`report`、`head`）。
- 不提供每個階段各自的通知開關。
- 不改 `handoff-start --role` 單獨開啟角色的行為。

## Decisions

### D1 workflow 的形狀與檢查

```yaml
auto-deployment:
  start: deployment
  end: starter
  deployment:
    role: deployer
    prompt: "…"
    next: log
    max_round: 3
  log:
    role: logger
    prompt: "…"
    next: end
    failure: deployment
```

階段的鍵對所有階段相同：`role`、`prompt`、`next`（必填）；`failure`、`max_round`、`worktree`、`name`、`blocked`（選用）。`_KEYS` 與 `_REQUIRED` 不再以階段名稱分組。

檢查，全部在讀檔時進行，任一項不符整個檔案不被接受（與現在相同）：

1. 階段名稱是小寫英數與連字號，不得是 `end`、`starter`、`user`，也不得與 workflow 層級的鍵（`start`、`end`、`host`）同名。
2. 至少兩個階段；`start` 是已定義的階段。
3. `next` 是已定義的階段或 `end`；`failure` 是已定義的階段。
4. 從任何一個階段出發只沿著 `next` 走，一定會走到 `end`，中途不重複經過同一個階段。迴圈只能由 `failure` 形成。這條檢查對每個階段都做，包含只有經由 `failure` 才到得了的階段。
5. 每個階段都能從 `start` 沿 `next` 或 `failure` 到達。
6. 被任何 `failure` 指向的階段必須設 `max_round`，否則退回沒有上限。
7. `start` 階段不得設 `worktree`（它的 worktree 由 `handoff-start` 決定，與現在的 `implement` 相同）。
8. `start` 階段不得設 `failure`。關卡記錄的是交過來的 commit，迴圈開始時沒有東西交過來。

`failure` 不能指向 `end`（規則 3）。保留的名稱合併為一份清單：`end`、`starter`、`user`、`start`、`host`。

規則 4 到 6 取代現在「`implement` 必填 `max_round`」「`review.next` 只能是 `finish` 或 `end`」這類以名稱寫的限制。

替代方案：允許 `next` 形成迴圈並以 `max_round` 限制。這會讓「做完一輪又回到開頭」成為合法流程，但使用者的需求沒有這個，而且迴圈何時完成會變得不明確，不採用。

### D2 階段的行為由鍵決定

| 鍵 | 行為 |
|---|---|
| 有 `failure` | 交件單可以是 `failure`，必須附 `--report`；記錄的 `head` 是交過來的 commit |
| 沒有 `failure` | 交件單只能是 `done` 或 `blocked`；`head` 是自己做完後的 `HEAD` |
| `max_round` | 這個階段最多跑幾次（D4） |
| `worktree: new` | 這個階段在自己的 worktree 工作（D6） |
| `role: starter` | 只能用在 `start` 階段，使迴圈成為設計迴圈（D9） |

關卡階段記錄交過來的 commit，沿用 `move-handoff-task-text-to-config` 的做法：審查期間 checkout 被移動也不會記錯版本。附帶的限制是**關卡階段不 commit**；它若 commit，`HEAD` 與交件單的 `head` 不同，路由會以現有的「HEAD 不符」停下。需要「先判斷再修改」的流程，拆成一個關卡階段加一個一般階段。

`prompts.record_line()` 依「階段有沒有 `failure`」產生結尾的指令，不再比對階段名稱。

### D3 交件單與輪次

`handoff-write --role <階段>` 接受迴圈的 workflow 中任何階段名稱，檔名 `NN-<階段>.yaml`。`worktree.RECORD` 的樣式改成接受任何合法的階段名稱；`--role` 是否屬於這個迴圈由 writer 讀 `loop.yaml` 檢查。參數名稱保留 `--role`，交件單的欄位也仍叫 `role`，避免再改一次所有 Skill 與既有紀錄的讀法。

輪次改為：**這個階段自己的交件單數量，含正在寫的這一張**。現在是「`implement` 交件單的數量」，審查與收尾沿用實作的輪次。在實作與審查交替的流程中兩種算法得到相同的數字，所以範例 workflow 中實作與審查的輪次、以及輪數上限的停點都不變。有兩處顯示的數字會不同，停點不受影響：`coding-auto-flow` 的收尾階段從「沿用實作的輪次」變成自己的第 1 輪（範例的收尾 prompt 沒有使用 `{round}`）；某個階段寫過 `blocked` 再重寫時，它的輪次比對面的階段多。

`{round}` 佔位符沿用上一個 change 的規則「收到訊息的階段將要寫的那張交件單的輪次」，現在可以直接算：接手階段已有的交件單數量加一。

每個迴圈最多 99 張交件單的上限不變。

### D4 路由

`route.decide()` 的檢查順序：

1. worktree 的 `HEAD` 與交件單的 `head` 不同 → 停下。
2. worktree 有未提交的變更，且交件單不是 `blocked` → 停下。（現在只豁免 `finish/blocked`；改成豁免所有 `blocked`，因為它本來就要停下等使用者。）
3. Pi 角色與範本不符 → 停下。
4. 交件單的階段不在 workflow 中 → 停下（`user:unknown-record`）。
5. `blocked` → 停下。
6. `failure` → 目標是這個階段的 `failure`；`done` → 目標是 `next`。
7. 目標是 `end` → 迴圈完成（D8 的「迴圈完成」通知，依 `end` 告知 starter）。
8. 目標階段設了 `max_round`，且它已有的交件單數量達到上限 → 停下（`user:round-limit`），訊息指出 `handoff-set <change> <階段> --max-round <n>`。
9. 否則交給目標階段。

`Step` 縮成三種：`HAND_OVER`（帶目標階段）、`END`、`STOP`。

輪數上限的對照，以 `implement.max_round: 3` 為例：第 3 次審查退回時，`implement` 已有 3 張交件單，達到上限而停下；第 2 次審查退回時只有 2 張，照常退回。與現在的停點相同。

### D5 單一的交付流程

`to_reviewer()`、`to_implementer()`、`to_finish()` 合併為一個 `hand_over(stage)`：

1. `loop.yaml` 沒有這個階段的 prompt → 停下（沿用上一個 change 的規則）。
2. 這個階段的 host 指令不存在 → 不處理這張交件單（沿用現有行為）。
3. 準備 worktree（D6）。
4. 這個階段沒有 Session，或上次開啟停在對話框 → 開啟角色；否則傳訊給已開啟的 Session。
5. 送達 → 結果 `delivered`；無法確認 → 停下並留下未確認的標記；失敗 → `retry`。

現在三個函式的差異如何處理：

| 現在的差異 | 處理 |
|---|---|
| 審查開在 `-review`、收尾開在 `-finish` | 統一為 D6 |
| 給實作者的預設結果是 `stop`，給審查者的是 `retry` | 統一：送不出去是 `retry` |
| 通知種類依函式而定 | 依結果（D8） |
| `to_finish()` 的收尾前檢查 | 移除（D7） |
| 上一輪報告只找 `-review.yaml` | 改成找「設了 `failure` 的階段」寫的交件單中，最新一張有報告的 |

### D6 worktree 與分支

- 迴圈有一個起始 worktree，由 `handoff-start` 決定（現有的 `--worktree` 選項不變）。沒設 `worktree` 或設 `shared` 的階段都在這裡工作。
- 設 `worktree: new` 的階段在 `<起始 worktree>-<階段名稱>` 工作，第一次交給它時建立。
- **分支跟著工作走**：交給某個階段時，若分支目前不在它的 worktree，系統先確認來源與目標 worktree 都乾淨，把來源留在它目前的 commit（不再持有分支），再讓目標取出分支。分支此時指向交件單的 `head`。
- 分支在哪個 worktree 不記在 `loop.yaml`，需要時向 git 查詢（`git worktree list`）。這樣沒有第二份狀態要和 git 保持一致，也就沒有「git 搬完了、紀錄只寫了一半」的情況。
- 搬移的順序：向 git 查出分支所在 → 確認兩邊乾淨 → 來源離開分支 → 目標取出分支。目標取出分支失敗時，先讓來源取回分支再停下，所以停下時分支仍在原處。
- 開啟角色或傳訊之前，接手階段的 worktree 的 `HEAD` 必須等於交件單的 `head`，共用 worktree 與獨立 worktree 都檢查。不相等就停下通知使用者，不送任務、不動那個 worktree。這涵蓋「分支已搬過去但訊息沒送到，重試前接手端又前進了」的情況。
- 任一步做不到（worktree 不乾淨、git 拒絕、無法建立 worktree）→ 停下通知使用者，分支留在原處。不嘗試其他做法，也不自動重試。使用者排除原因後，請寫那張交件單的階段再寫一張新的交件單，迴圈由此繼續。

這條規則取代現在的兩種特例：審查的「不持有分支的複本」與收尾的「接管分支並讓實作者離開分支」。`worktree.placement()` 不再依角色分支。

設計迴圈與任務迴圈不接受 `worktree: new`（與現在相同）：前者在作者的 checkout 審查，後者在目前的 checkout 工作。

Pi 的限制「一個 worktree 最多一個 Pi 角色」不變，改以階段表述。

### D7 `handoff-finish` 與收尾專用機制

`handoff-finish <change>` 改為捷徑：在 git 回報「分支目前取出於」的那個 worktree 裡，執行等同 `handoff-start --role closer --prompt <change>` 的動作。不帶分支參數，所以不建立 worktree、不搬移分支；分支留在最後一個階段自己的 worktree，或迴圈以 `--worktree here` 在非預設路徑啟動時，closer 都開在分支實際所在的地方。第一則訊息依單獨開啟角色的既有規則：角色的 `instructions` 在前，change 名稱在後。角色名稱 `closer` 寫在這個捷徑裡；`roles.yaml` 沒有這個角色時拒絕並說明。找不到迴圈、或沒有任何 worktree 取出這個分支時拒絕。它不檢查交件單與工作區的狀態，開的角色不屬於迴圈。

`commands/finish.py` 只剩這個捷徑。移除：`finish_check()`、`open_finish()`、`finish_worktree()` 的分支接管、`retry()` 與 claim 目錄、`finish.retried_for`、封存檢查、`legacy_delivery_check()`。

範例的 `coding-review-flow` 改成只有 `implement` 與 `review` 兩個階段。`coding-auto-flow` 的 `finish` 是一般的第三個階段，沒有特殊處理。

`blocked` 之後怎麼繼續，對所有階段相同：使用者到那個 Session 請它繼續並寫新的交件單；Session 不在時用 `handoff-set <change> <階段> <override> --replace` 換一個角色接手（現有功能）。設計迴圈不能換人（現有規則，不改），Session 不在時以 `handoff-cleanup <change> --abandon --yes` 放棄後重新啟動設計審查。

封存相關的判斷寫進範例 `closer` 的 `instructions`。

任務迴圈沒有 OpenSpec change，`handoff-finish <迴圈名稱>` 維持拒絕。

### D8 通知

| 種類 | 何時 | 開關 | 範本 |
|---|---|---|---|
| `handoff:next` | `done`，已交給 `next` 的階段 | `NOTIFY_HANDOFF_NEXT` | `handoff-next` |
| `handoff:failure` | `failure`，已交給 `failure` 的階段 | `NOTIFY_HANDOFF_FAILURE` | `handoff-failure` |
| `handoff:end` | `done` 且 `next` 是 `end` | `NOTIFY_HANDOFF_END` | `handoff-end` |
| `handoff:attention` | 不變 | 不能關 | `handoff-attention` |

事件多帶兩個值：寫交件單的階段與接手的階段，範本用 `{stage}`、`{target}` 顯示；「迴圈完成」與「需要你處理」的 `{target}` 是空的。舊種類的事件不送出，警告不修改使用者的設定與檔案。原本的 `verdict` 值不再需要。

舊的三個開關與三個範本名稱不保留別名。安裝通知 hook 時，若使用者的設定檔還有舊開關，或 `~/.config/ai-notify/templates/` 還有舊檔名的自訂範本，印出警告並指出新名稱。

「迴圈完成」現在在 `review → end` 的流程是以「需要你處理」的種類發出（`user:pass-end`）；改為 `handoff:end`，可以用開關關掉。設計審查通過（`user:design-pass`）仍是「需要你處理」，因為接下來要使用者指示是否實作。

### D9 設計迴圈與任務迴圈

- **設計迴圈**：`start` 階段的 `role` 是 `starter` 的 workflow。`role: starter` 用在其他階段時拒絕。這個 workflow 的任何階段都不得設 `worktree: new`，`start` 階段不得設 `name`、`blocked`。啟動時系統替作者寫第 1 張 `start` 階段的交件單（現有行為）。走到 `end` 時以「需要你處理」通知，不自動進入實作。
- **任務迴圈**：可用任何「沒有階段設 `worktree: new`、`start` 不是 `starter`」的 workflow，並執行它的全部階段。現在會丟掉 `finish` 階段的做法（`for_task()`）移除。因此 `coding-auto-flow` 也能用在任務迴圈，它的收尾階段會照常執行；workflow 適不適合任務迴圈由寫設定的人負責，runtime 不判斷。
- 設計 workflow 不再限制只有兩個階段，也不再禁止非起始階段設 `max_round`。設計迴圈的輪數上限與一般迴圈走同一條路由規則：審查階段設了上限且已跑滿時，作者再交件也會停下通知使用者，調高上限後那張交件單只交付一次。

### D10 `loop.yaml`

區段改以階段名稱命名，取代 `implementer`／`reviewer`／`finish` 與 `Role` 的對應：

| 用途 | 現在 | 改為 |
|---|---|---|
| 階段的走向與上限 | `stage_<階段>` | 不變 |
| 角色範本 | `implement_template` 等 | `template_<階段>` |
| Session 狀態 | `implementer`、`reviewer`、`finish` | `session_<階段>` |

另記錄 `start`。分支所在的 worktree 不記錄（D6）。設計迴圈的 `phase: design` 保留，清理與歸檔的命名仍用它。交件單 `verdict` 欄位的舊讀法保留不動。

讀 `loop.yaml` 區段的其他程式要一起改，包括 Pi 的信任設定（`pi.py`）；它的規格條文不變。

`Loop.from_kv()` 中為「workflow 出現之前的迴圈」合成三個階段的分支移除。新版讀到沒有 `start` 的 `loop.yaml` 時，路由以「需要你處理」停下，說明這個迴圈是舊版啟動的，要用 `handoff-cleanup --abandon` 清理後重新啟動。

### D11 指令

- `handoff-start`：`--set <階段>=<override>` 可重複；`--session <階段>=<session>` 讓非起始階段沿用既有的 Session。`--impl`、`--review`、`--reviewer-session` 拒絕並指出新寫法。
- `handoff-set <change> <階段> …`：接受迴圈中的任何階段。`--max-round` 適用任何階段；`--worktree new` 適用任何非起始階段。換人之後把等待中的交件單交給新角色，改走 D5 的 `hand_over()`，不再解析 `routing.log` 中的 `reviewer:` 字樣。
- `handoff-cleanup`：迴圈完成的條件改為「最新的交件單是 `done`，且它的階段的 `next` 是 `end`」。其餘不變。
- `handoff-doctor`：檢查預設 workflow 每個階段的角色；有進行中的迴圈時檢查它記錄的每個階段。

`routing.log` 的動作名稱改為 `<階段>:opened`、`<階段>:messaged` 等。

### D12 hosts

`hosts/herdr.py` 與 `hosts/herdr_app.py` 中以三個區段名稱迭代、或把 `implementer` 對應成 `impl` 的地方，改成迭代迴圈的階段並直接使用階段名稱。

### D13 TDD 策略與測試邊界

行為變更，test-first。

- 路由是純函式，先寫 `decide()` 的表格式測試：以 `auto-deployment` 與一個四階段的 workflow 涵蓋 D4 的每個分支。
- workflow 的檢查（D1）每條規則各一個接受與一個拒絕的案例。
- 以假 host 的迴圈測試驗證 `auto-deployment` 的完整走向與 D6 的分支移動。
- Red 只用在行為真的改變的地方，例如新的階段名稱走完整個迴圈、非起始的接手階段達到上限、舊選項被拒絕。範例 workflow 行為不變的確認（停點、通知則數）是回歸檢查，直接執行既有測試，不要求先失敗。
- 既有測試多數以 `implementer`／`reviewer` 區段名稱寫成。`tests/handoff/handoffcases.py` 與 `loopfixture.py` 的共用工具先改成以階段名稱運作，各測試檔再跟著改；只因舊區段名稱而成立的斷言直接改成新名稱，不保留舊名稱的相容測試。
- 範例 workflow 的行為不變，用既有的迴圈測試當回歸：交件順序、輪數上限的停點、通知的則數。
- task 的順序以「每個 task 結束時 `tests/handoff` 全綠」為準。預計的順序：資料模型與 `loop.yaml`（D10）→ workflow 檢查（D1）→ 交件單（D3）→ 路由（D4）→ 交付與 worktree（D5、D6）→ 指令（D7、D11）→ 通知（D8）→ 設計與任務迴圈（D9）。

`speed-up-handoff-tests` 會改同一批測試檔。兩個 change 錯開實作，後做的那個以先合併的結果為準。

## Risks / Trade-offs

- **改動範圍大，幾乎涵蓋整個 runtime** → 以 D13 的順序分段，每段結束時整套測試通過；範例 workflow 的既有測試是主要的回歸保護。
- **關卡階段不能 commit**（D2）→ 寫在範例檔與文件。違反時路由以現有的「HEAD 不符」停下，不會默默出錯。
- **目標取出分支失敗，來源也取不回分支**（D6）→ 罕見的雙重失敗，不另外處理；通知中說明分支目前沒有任何 worktree 持有，由使用者手動取出。
- **分支在 worktree 之間移動時，原 worktree 的 Session 還開著**（D6）→ 現在的收尾就是這樣運作。它的下一輪工作交回來時分支會移回去。
- **升級前啟動的迴圈無法繼續**（D10）→ 安裝程式現有的「有進行中的迴圈」警告已經涵蓋；新版遇到時明確停下並說明。
- **通知的開關與自訂範本要改名**（D8）→ 安裝通知 hook 時警告。
- **`handoff-finish` 開的收尾不再有交件單與通知**（D7）→ 使用者已接受；需要的人用 `coding-auto-flow`。
- **`coding-review-flow` 審查通過的通知可以被關掉**（D8）→ 開關預設開啟。

## Migration Plan

1. 完成或清理進行中的迴圈。
2. 升級 runtime（`scripts/handoff/install.sh`）與通知 hook。
3. 在每個使用迴圈的 repo 重跑專案安裝程式。
4. `workflows.yaml`：`coding-review-flow` 的 `finish` 階段要刪除（它現在沒有任何階段會走到，新版會拒絕）。其餘既有的 workflow 不用改。
5. 通知：三個開關改成新名稱；自訂過的範本改成新檔名。
6. 習慣用 `--impl`、`--review` 的指令改成 `--set`。
7. 執行 `handoff-doctor` 確認。

回復：把 runtime、通知 hook 與專案 Skill 一起裝回前一版，並還原步驟 4、5 的修改。

## Open Questions

- `handoff-finish` 的捷徑把角色名稱 `closer` 寫在程式裡。使用者表示這個捷徑之後可以隨時移除，所以先不做成可設定。

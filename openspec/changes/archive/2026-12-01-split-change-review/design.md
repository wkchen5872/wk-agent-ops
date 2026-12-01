# Design

## Context

動機見 `proposal.md` 的 Why。這裡只列影響做法的現況。

- `template/common/skills/change-review/SKILL.md` 約 26KB。設計與實作不同的內容只有 Step 3 的一段與 `references/checklists.md`；其餘是共用的目標解析、版本固定、發布與通知。
- 由程式或其他 skill 呼叫 `change-review` 的位置都是實作審查：交接迴圈的審查者指令（`roles.example.yaml`）、`scripts/handoff/handoff-route` 的審查訊息、`openspec-commit` 的最終版本複審。設計審查都是使用者或另一個 session 以自然語言啟動。
- 交接迴圈只有第一次開啟審查者時使用範本指令。之後各輪，既有的審查者收到的是 `handoff-route` 內固定的訊息，內容只有 Change、輪次、commit、worktree 與寫交件單的要求。
- 這個 repo 的慣例是每個入口 skill 自足。跨 skill 共用的規則以「各持有一份、測試比對逐位元相同」維持。
- 安裝程式有兩個退役步驟，依序執行：先逐檔移除三個 skill 的舊題庫參考檔（名單含 `change-review`），再以 `retired-rename-manifest.txt` 做整個目錄的比對。`roles.yaml` 仍寫舊名稱時只警告、不修改。
- 指令型 skill 沒有可執行的程式。現有測試是對 skill 文字的合約斷言（`tests/test_*.sh`），加上 `tests/acceptance/` 的離線重播題庫。本 repo 沒有啟用 pre-commit hook。

## Goals / Non-Goals

**Goals:**

- 兩個 skill 各自只含自己階段需要的流程與檢查。
- 審查 skill 不再判斷來源與去向；呼叫端把這些寫進指令。
- 既有呼叫端改用新名稱後行為不變，除了 specs 明列的改變。

**Non-Goals:**

以下維持現狀，本次不處理：

- `openspec-verify-change` 本身。
- 封存後的最終版本複審。它只在 PR 交付時發生，沿用既有的兩條需求；本次只改它呼叫的 skill 名稱。前三輪設計審查對它提出的強化（核對通過報告涵蓋的內容、以內容判斷差異是否只是收尾、push 前確認證據、略過規格同步、發布失敗時擋住收尾）記在 Work Item，留給之後的 change。
- 交接迴圈的 `finish.trigger`。審查通過後是通知使用者還是自動收尾，照迴圈的設定，預設是通知。
- 列出實作期間設計文件的變更。本次只要求把出在設計本身的問題標為設計缺口。
- 「審某個版本、報告貼到另一個 PR」的組合。指定 PR 就是審那個 PR 的版本。
- 由 skill 檢查「一個 change 一個審查 session」。這是使用者與交接迴圈安排 session 的方式，寫在 `docs/skills/` 當作使用建議，skill 不檢查也不拒絕。
- 撰寫方送審前的自查，以及舊案例的品質重播（只作為觀察項目，見 D8）。

## Decisions

### D1：規格分成一份共用契約與兩份階段規格

`change-review` 這個 capability 保留，內容改為兩個審查共用的契約（受審目標、來源與去向、版本、Finding、報告、輪次界線、迴圈紀錄）。新增 `change-design-review` 與 `change-impl-review` 兩個 capability，只放各階段專屬的檢查。

- 理由：29 條既有需求中多數對兩個階段都成立。全部搬到新 capability 會產生大量「移除再新增」的 delta。
- 沒採用：刪除 `change-review` capability、兩份規格各寫一套。共用需求會重複兩次。

### D2：兩個自足的 skill 目錄，共用段落以區塊標記維持一致

```
template/common/skills/
├── change-design-review/
│   ├── SKILL.md
│   └── references/{checklist.md, examples.md, design-review-flow.svg}
└── change-impl-review/
    ├── SKILL.md
    └── references/{checklist.md, examples.md, implementation-review-flow.svg}
```

兩份 `SKILL.md` 都有一段 `<!-- review-common:start -->` 到 `<!-- review-common:end -->`，內容逐位元相同，涵蓋：受審 Change 的指定與兩種自動採用、來源與去向、失敗時的回報、開始前的公告、未提交內容的快照、Finding 的三條寫法、結論的三種值、複審範圍。既有的 `review-identity` 區塊由兩份變成三份（`repo-pr` 與兩個審查 skill）。兩種區塊都由測試比對。

- 沒採用：把共用段落放進第三個目錄讓兩個 skill 引用。skill 之間沒有可靠的相對引用方式。

### D3：skill 的輸入一律寫在啟動的請求裡

| 輸入 | 沒給時 |
| --- | --- |
| Change | 只有一個進行中的 change 時採用；實作審查另可由同名分支採用；否則詢問 |
| 受審版本（commit） | 目前工作區；未提交內容記快照 |
| PR | 不讀 PR，也不發布到 PR |
| 報告位置（Work Item、目錄或檔案路徑） | 不寫檔 |
| 回傳的 session | 不傳訊 |
| 上一輪報告（複審時） | 同一個 session 內沿用對話中的上一輪 |

- **指定 PR 就是審那個 PR 的 head，報告寫回該 PR。** 同一個請求又要求審另一個 commit 或未提交的內容時，兩者不相符，skill 指出並詢問要審哪一個。所有與 PR 有關的規則只適用於迴圈輪次以外：迴圈輪次的指令即使帶了 PR，也不讀取、不發布（D5）。`openspec-commit` 的最終版本複審不是迴圈輪次，照常讀取並發布。
- 沒有指定去向時，完整報告只在回覆中交付。指定的去向失敗時如實回報，不改走其他去向。
- 指定的報告路徑所在目錄不存在時，skill 建立該目錄並只寫入報告檔。這不算建立 Work Item。
- skill 不再讀 `.agent-handoff/<change>/loop.yaml` 判斷自己是否在迴圈內。是否為迴圈輪次、受審 commit、報告目錄、是否寫交件單，全部來自收到的指令。

### D4：`SKILL.md` 的章節配置

| 章節 | `change-design-review` | `change-impl-review` |
| --- | --- | --- |
| 共用區塊（D2） | 有 | 有 |
| 固定版本 | commit 或未提交快照；指定 PR 時為 PR head | commit；迴圈外指定 PR 時為 PR head；迴圈輪次一律是交件的 commit，核對 HEAD 與工作區 |
| 輸入確認 | `openspec status` 與 `openspec validate --strict`；缺少即 `blocked` | 無 |
| 檢查 | 六種手法 | 完成度檢查、完整測試、五種手法，依序且可提早結束 |
| 階段專屬 | 設計 `pass` 與人類批准的界線、批准紀錄的讀法 | 最後驗收的 task、設計缺口、迴圈交件、最終版本複審（沿用現行內容）、事後把本機報告發到 PR（沿用現行內容） |
| 審查識別區塊 | 有 | 有 |
| 交付 | 依指定去向 | 依指定去向；迴圈輪次寫交件單 |

從現行 `SKILL.md` 移除、兩邊都不保留的內容：Step 1 的 PR 與 Issue 解析、PR 的三種查找狀態、Step 5 依狀態分流、Step 6 的九列通知表、迴圈內 local-only 與通知排除的處理、迴圈輪次發布到 PR。

完成度檢查（`openspec-verify-change`）只適用於封存前的審查。封存後 Change 已不在進行中，該 skill 讀不到它，最終版本複審不執行這一步。

### D5：交接迴圈每一輪都收到完整的指令

唯一的腳本調整是訊息內容。迴圈審查報告存到審查者所在 worktree 的 `.agent-handoff/<change>/reviews/`。這個目錄屬於迴圈自己的紀錄區，已被 Git 忽略；`handoff-cleanup` 封存時整個迴圈目錄一起複製。

| 時機 | 來源 | 內容 |
| --- | --- | --- |
| 第一次開啟審查者 | `roles.yaml` 的 review 範本 | `$change-impl-review {change}`、迴圈第 `{round}` 輪、受審 commit `{head}`、報告目錄、以 `{handoff_write}` 寫交件單、不自行傳訊 |
| 以 `handoff-start --reviewer-session` 重用既有 session 的第一輪 | `handoff-route` 的訊息 | Change、輪次、受審 commit、worktree、報告目錄、寫交件單 |
| 之後各輪（同一個審查者） | `handoff-route` 的訊息 | 同上一列，另帶上一輪報告的絕對路徑 |
| 審查者被換成另一個工具（第 2 輪以後） | 範本，重新開啟 | 同第一列，輪次與 commit 為當輪的值，另帶上一輪報告的絕對路徑 |

- **迴圈輪次一律不讀取、不發布到 PR。** 專案自訂的範本即使寫了 PR，審查者也不使用，並在報告註明。報告只存在迴圈目錄，由交件單傳給實作者。發布到 PR 發生在收尾階段。63 份迴圈審查報告都沒有 PR。既有需求「發布未確認時擋住路由」因此移除。
- 上一輪報告的路徑取自最新一份 `review` 紀錄的 `report` 欄位，換算成絕對路徑。換手的審查者靠它沿用原本的 Finding ID 並逐項重驗。報告檔已不存在時，指令寫明無法取得，審查者把該輪當成首輪並在報告註明。
- 報告無法寫入指定目錄時，審查者不寫交件單，在回覆中說明寫入失敗與原因並附上完整報告。`handoff-write` 本來就拒絕不存在的報告路徑。
- 既有規格中描述 `status: blocked` 搭配技術結論的情境（`agent-handoff-records` 與 `agent-handoff-routing`）不修改。它們規定的是交件單的狀態如何路由，對任何原因的 `blocked` 都成立；情境名稱裡的「publication」是歷史用詞。
- 沒採用：報告繼續存到 Work Item。找不到 Work Item 時要建立，與「不為交付建立 Work Item」衝突。
- 影響：迴圈審查報告的位置從 `work-items/WI-*/reviews/` 改為 `.agent-handoff/<change>/reviews/`。

### D6：最後驗收的 task 與設計缺口

**最後驗收的 task。** 一個 task 同時符合以下三點時，不影響結論：

1. 內容要求人工操作或真實環境。
2. `tasks.md` 與 `design.md` 沒有寫明後面的 task 依賴它。
3. 它尚未完成的原因不是實作缺漏。

其他 task 都完成、程式正確、必要測試通過時，結論為 `pass`，報告列出尚待最後驗收的 task，由使用者進行驗收。例如 16/17 完成、剩一項人工驗收。報告不寫收尾何時開始：交接迴圈照既有的 `finish.trigger`，`ask`（預設）通知使用者，`auto` 直接開始收尾。有寫明相依時，被依賴的 task 未完成，依賴它的 task 不算通過。必要的自動化測試因缺少憑證或環境而無法執行，屬於缺少檢查，結論為 `blocked`。`openspec-verify-change` 對未勾選 task 的分級照錄在報告裡，審查結論依本條決定。

**設計缺口。** 問題的原因出在已核准的設計本身時，Finding 標為設計缺口並指出設計的文字。屬於細節或方向由使用者決定，審查不自行送回設計審查。

### D7：舊名稱的退役

- 逐檔移除舊題庫參考檔的名單拿掉 `change-review`，只保留 `openspec-commit` 與 `git-commit-writer`。`change-review` 目錄一律由整目錄比對處理，其中的題庫參考檔視為「曾在該路徑出貨的檔案」。改過的目錄在第一次與第二次安裝都整個保留。
- `scripts/skills/gen-retired-rename-manifest.sh` 加入 `change-review` skill 目錄，重新產生 manifest。
- `roles.yaml` 含 `change-review` 的 skill 呼叫（`$`、`/`、`/skill:` 三種寫法）時警告，指出審查角色應改用 `change-impl-review`。兩個新名稱都不包含 `change-review` 這個字串，不會誤報。沒有 `roles.yaml` 時，建立的範例已是新名稱。
- 只改名稱的舊審查範本缺少 D5 第一列要的報告目錄、`{report}` 與寫入器。審查範本呼叫 `change-impl-review` 卻缺 `.agent-handoff/{change}/reviews/`、`{report}` 或 `{handoff_write}` 時也警告，並指示把範例的審查 prompt 整行覆蓋過去、保留其他設定（Claude Code 把 `$` 改成 `/`；Pi 用去掉註解、保留縮排的 `/skill:` 行）。只看角色的 prompt 行：註解與其他角色的 prompt 不算；缺欄位只檢查審查角色。檔案仍不修改。
- 交接 runtime（`scripts/handoff/install.sh`）與專案 skill 要一起升級。既有的「runtime 過舊」警告加入對審查訊息舊名稱的檢查。

### D8：TDD 策略與測試邊界

| 層 | 內容 | Red 的形式 |
| --- | --- | --- |
| 合約斷言 | `tests/test_change_design_review.sh`、`tests/test_change_impl_review.sh`：frontmatter、章節、必做手法的名稱、共用區塊與審查識別區塊逐位元相同、已移除的判斷不存在、三處安裝副本一致 | 先寫斷言並執行，因 skill 尚未存在或文字尚未寫入而失敗 |
| 題庫結構 | `tests/test_acceptance_bank.sh` | 新檔名與新代號尚未存在時失敗 |
| 交接迴圈 | `tests/handoff/*.sh`：各輪訊息與指令的內容 | 以假 CLI 重播，新斷言在腳本修改前失敗 |
| 其他呼叫端 | `tests/test_openspec_commit.sh`、`tests/test_repo_handoff.sh` 中的名稱 | 先改斷言，失敗後再改來源 |
| 安裝 | 退役與警告，以暫存專案的 fixture 執行 | 見下表 |
| 離線重播 | `tests/acceptance/` 的案例由一般啟動的 agent session 重播 | 無法自動化；步驟與預期結果寫在案例裡，實際結果記在 Work Item |

全套測試以逐檔執行並彙整失敗的方式進行。`bash tests/test_*.sh` 只會執行第一個檔案，其餘變成它的參數，不得使用。

```bash
rc=0; for t in tests/test_*.sh; do
  if [ "$t" = tests/test_agent_handoff.sh ]; then bash "$t" all; else bash "$t"; fi || { echo "FAILED: $t"; rc=1; }
done; exit $rc
```

安裝測試的 Red 與回歸：

| 斷言 | 類別 |
| --- | --- |
| 未修改的舊 `change-review` 目錄被整個移除並回報 | Red |
| 改過的舊目錄整個保留（含未修改的題庫參考檔），回報兩個取代的名稱；第二次執行結果相同 | Red（目前會先刪參考檔） |
| `roles.yaml` 含舊的 skill 呼叫時印出警告，檔案不變 | Red |
| 沒有 `roles.yaml` 時建立的範例使用 `change-impl-review` | Red |
| `roles.yaml` 已是新名稱時不警告；沒有 `roles.yaml` 時不警告 | 回歸（目前就成立） |
| 路徑含 symlink 時不移除 | 回歸 |
| `openspec-commit` 與 `git-commit-writer` 的逐檔清理 | 回歸 |

題庫的處理：

- `tests/acceptance/change-review.md` 改名為 `change-impl-review.md`。保留的案例沿用 `CR-NN` 代號與標題。
- 對應已移除需求的案例（PR 查找與三種狀態、從 Issue 解析 Change、local-only 與通知排除的組合、本機交接的各種情況、迴圈輪次發布到 PR）刪除。
- 新增 `tests/acceptance/change-design-review.md`，代號 `CD-NN`。
- 共同題庫 `tests/acceptance/shared.md`：C-73、C-78、C-162 改為新 skill 與明確指定的輸入；C-191（審查入口以 Issue 開始）改寫為「只給 Issue 時詢問 Change」。

驗收的界線：必要驗收是上表各層全數通過，以及保留與新增的重播案例符合預期。以舊 change 的第 1 輪版本重跑設計審查只是觀察項目，不寫成 task 的勾選框。

### D9：文件與圖稿

- `template/common/skills/change-review/references/review-loop.svg` 由兩張新圖取代，各放在對應 skill 的 `references/`。圖的可見文字與替代描述（`<desc>`）必須一致，並符合 D3（不查找 PR；指定 PR 就是審該 PR 的版本）與 D5（迴圈輪次不發布到 PR）。
- `docs/diagrams/local-development-review.svg`、`change-review-workflow.svg`、`agent-handoff-loop.svg` 同步更新。
- `docs/skills/change-review.md` 拆成兩份，各自加上使用建議：一個 change 用一個審查 session，換 change 就換 session；交接迴圈已經這樣安排。改用新名稱的文件：`docs/workflow/local-development.md`、`docs/workflow/guide.md`、`docs/architecture.md`、`docs/README.md`、`docs/diagrams/README.md`、`README.md`、`AGENTS.md`、`scripts/handoff/README.md`，以及 managed 文件（`agent-protocol.md`、`repo-handoff.md`、`openspec-workflow.md`、`template/common/AGENTS.md`、`.claude/rules/repo-handoff.md`）。`agent-protocol.md` 內容變更時依其慣例遞增版本。

## Risks / Trade-offs

- [沒有指定去向時報告只存在於對話，session 關閉後消失] → 開始前的公告明說「只在回覆中交付」；文件與範例都示範指定路徑。
- [迴圈內原本的 local-only、通知排除與發布到 PR 不再有效] → 在 `docs/skills/` 與 `scripts/handoff/README.md` 說明；列為 **BREAKING**。
- [迴圈審查報告的位置改變] → 文件說明新位置；交件單的 `report` 欄位仍指向實際路徑。
- [已安裝的專案升級後 `roles.yaml` 仍呼叫 `change-review`] → 安裝程式警告，並說明迴圈在更新前不應啟動。
- [迴圈設成自動收尾時，有待最後驗收 task 的 `pass` 也會開始收尾] → 這是迴圈既有的設定行為，預設是通知使用者；報告與交件單指向的報告都列出待驗收的 task。要自己決定收尾時機的專案維持預設。
- [最終版本複審的已知缺口繼續存在] → 不在本次範圍，清單記在 Work Item。
- [共用區塊從兩份變三份、另有一段新的共用區塊] → 合約測試比對逐位元相同。
- [D6 的判斷依賴 task 文字] → 報告一律列出被視為最後驗收的 task 與理由。
- [實作審查在測試未通過時提早結束，問題可能晚一輪浮現] → 使用者已接受這個順序。

## Migration Plan

1. 交接迴圈的訊息調整先完成，此時仍使用舊 skill 名稱，既有測試維持通過。
2. 新增兩個 skill 與其測試、題庫，舊 skill 暫時並存。
3. 呼叫端改用新名稱：交接迴圈的範例與訊息、`openspec-commit`、`repo-pr` 的區塊說明。
4. 移除舊 skill 的來源與其專屬測試；安裝程式加入退役與警告。
5. 更新文件與圖稿。
6. 在本 repo 執行 `scripts/skills/install.sh` 與 `scripts/handoff/install.sh`，確認安裝結果，並把範例的審查 prompt 整行覆蓋到本機 `.agent-handoff/roles.yaml`（只改名稱不夠，見 D7）。

回復方式：這是文字與腳本的變更，沒有資料遷移；還原 commit 並重新安裝即可。

# Proposal

## Why

`change-review` 用同一份流程處理設計審查與實作審查，並自行判斷報告要送去哪裡。回顧 17 個 change、87 份審查報告後有三個發現：

- 找到問題的手法都不在 skill 裡。實作審查 121 列 Finding 中 99 列來自審查者自己設計的檢查，`openspec-verify-change` 佔 20 列，選用的品質 skill 為 0。設計審查的 Finding 同樣來自清單沒有列的手法。
- 多輪審查主要不是首輪漏看。第 2 輪以後的 142 個問題中，首輪漏看約 8%，修正引入約 47%，修不完整約 42%。修不完整的 60 個裡，47 個的完成條件只點名一處。
- skill 有大段篇幅在判斷有沒有 PR、有沒有 Work Item、要不要通知哪個 session。這些判斷充滿例外，與審查品質無關。

設計審查在現行 skill 裡是掛在實作流程上的例外路徑：仍要執行完整的實作對照，再解釋哪些分級不適用。

這次變更有三個目的：把兩種審查的權責分開，讓各自容易維護；任務的來源與去向由指令明確指定，不用猜；把實際有效的審查做法寫進流程。

## What Changes

- **BREAKING** `change-review` skill 拆成兩個：`change-design-review`（設計審查）與 `change-impl-review`（實作審查，含 OpenSpec 驗收與程式碼品質）。舊名稱不保留。
- **BREAKING** 審查 skill 只負責審查與寫報告。受審的 Change、要讀的 PR、報告的去向都由啟動的指令指定：
  - 指定 PR 就是審那個 PR 的版本，報告寫回該 PR；指定 Work Item 或路徑才寫入；指定 session 才回傳。
  - 沒有指定去向時，只在回覆中交付報告。指定的去向失敗時如實回報，不改走其他去向。
  - 沒有指定 Change 時，只在「只有一個進行中的 change」或「實作審查的分支與 change 同名」時自動採用，否則詢問。
  - 不再查找 PR、不再區分「確認沒有 PR」與「查不到」、不再處理 local-only 與通知排除的組合、不再從 Issue 或 PR 貼文找出 Change。
- **BREAKING** 交接迴圈的審查輪次不讀取、不發布到 PR。報告存到迴圈自己的 `.agent-handoff/<change>/reviews/`，由交件單傳給實作者。
- 設計審查首輪必做六種手法；不執行完整的 `openspec-verify-change`，只確認 Change、artifacts、格式驗證與 tasks 進度，有缺就 `blocked`。
- 實作審查依序做完成度檢查（`openspec-verify-change`）、完整測試、五種手法；前兩項未通過時提早結束本輪。完成度檢查只適用於封存前的審查。
- 兩個審查共用的報告規則：一類問題列出所有受影響位置；完成條件寫成可逐項核對的清單；修訂建議只寫要達到的結果；複審時把上一輪之後新增或改寫的內容當成首輪來審；選用的品質 skill 不是固定步驟。
- 實作審查不因「排在最後驗收的人工或真實環境 task」尚未完成而無法通過；結論為 `pass` 時列出尚待最後驗收的 task，由使用者進行驗收。後面的 task 依賴它時仍會阻擋。迴圈何時開始收尾照既有的 `finish.trigger`，預設是通知使用者。
- 實作審查把出在設計本身的問題標為設計缺口。屬於細節或方向由使用者決定。
- 交接迴圈每一輪給審查者的訊息都帶報告目錄；第 2 輪以後與換工具時另帶上一輪報告的路徑。審查者指令、路由訊息與 `openspec-commit` 的最終版本複審改用 `change-impl-review`。
- 安裝程式退役舊的 `change-review` skill 目錄（只移除未修改的副本），並在 `roles.yaml` 仍寫舊名稱時提出警告。

不在範圍內：由 skill 檢查「一個 change 一個審查 session」（改為文件中的使用建議）；封存後最終版本複審的行為（只改呼叫的名稱）；交接迴圈的 `finish.trigger`；列出實作期間設計文件的變更；撰寫方或實作者送審前的自查；`openspec-verify-change` 本身；Codex 端由其他外掛自動載入的寫作類 skill。

## Capabilities

### New Capabilities
- `change-design-review`: 設計審查的輸入確認、首輪必做的審查手法，以及設計審查結論與人類批准的界線。
- `change-impl-review`: 實作審查的檢查順序、完成度檢查、必做的審查手法、最後驗收 task 的處理，以及設計缺口的標示。

### Modified Capabilities
- `change-review`: 改為兩個審查共用的契約。受審目標與報告去向改由指令指定；移除 PR 查找、本機交接、local-only 與通知排除的判斷，以及迴圈輪次的 PR 發布；新增一次修完的 Finding 規則與複審範圍。
- `github-pr`: 與審查整合的需求改用兩個新的 skill 名稱。
- `agent-crew-launcher`: 審查者指令範例改用 `change-impl-review`。
- `agent-handoff-routing`: 給審查者的各輪訊息帶報告目錄與上一輪報告的路徑。
- `install-profile-cli`: 新增舊 `change-review` skill 的退役與 `roles.yaml` 舊名稱的警告；逐檔清理舊題庫參考檔的範圍不再包含 `change-review`。

## Impact

- **Skill**：`template/common/skills/change-review/` 移除；新增 `change-design-review/`、`change-impl-review/`（各含 `SKILL.md` 與 `references/`）。審查識別區塊由 `repo-pr` 與兩個審查 skill 各持有一份，內容逐位元相同。
- **交接迴圈**：`scripts/handoff/handoff-route` 給審查者的訊息；`template/common/skills/agent-handoff/roles.example.yaml` 的審查者指令。迴圈審查報告的位置由 Work Item 改為 `.agent-handoff/<change>/reviews/`。
- **其他呼叫端**：`template/common/skills/openspec-commit/SKILL.md`、`template/common/skills/repo-pr/`。
- **安裝**：`scripts/skills/install.sh`、`scripts/skills/retired-rename-manifest.txt` 與其產生腳本。已安裝的專案升級後，`roles.yaml` 需由使用者改成新名稱。
- **政策與文件**：`template/common/docs/agent-protocol.md`、`repo-handoff.md`、`openspec-workflow.md`、`template/common/AGENTS.md`、`.claude/rules/repo-handoff.md`、`docs/skills/`、`docs/workflow/local-development.md`、`docs/workflow/guide.md`、`docs/architecture.md`、`README.md`、`AGENTS.md`，以及三張流程圖。
- **測試**：`tests/test_change_review.sh`、`tests/acceptance/change-review.md` 依兩個 skill 拆分，移除已不存在的判斷所對應的案例；`tests/test_repo_handoff.sh`、`tests/test_acceptance_bank.sh`、`tests/handoff/` 中引用舊名稱的斷言；共同題庫 `tests/acceptance/shared.md` 的 C-73、C-78、C-162、C-191。
- **支援的工具**：Claude Code、Codex、Antigravity；Pi 透過交接迴圈的 `/skill:` 呼叫。本次不涉及 Hook 腳本。
- **驗收條件**：兩個 skill 可分別由各工具呼叫；重播題庫中保留與新增的案例全部符合；全套測試通過；升級安裝會移除未修改的舊 skill 並保留修改過的副本；交接迴圈以新名稱完成一輪實作、審查與收尾。效果不明確的優化以現行行為為基準，不列為必要驗收。

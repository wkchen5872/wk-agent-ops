# Tasks

每個 task 的來源變更、測試與文件在同一個 task 完成。來源一律改 `template/common/` 與 `scripts/`，再以 `bash scripts/skills/install.sh` 安裝到 `.claude/`、`.agents/`、`.codex/agents/`；交接 runtime 以 `bash scripts/handoff/install.sh` 安裝。不直接編輯安裝目標。

**全套測試**一律用下列命令，任何一支失敗都使整體為非零。`bash tests/test_*.sh` 只會執行第一個檔案，不得使用。每個 task 結束時全套測試須通過。

```bash
rc=0; for t in tests/test_*.sh; do
  if [ "$t" = tests/test_agent_handoff.sh ]; then bash "$t" all; else bash "$t"; fi || { echo "FAILED: $t"; rc=1; }
done; exit $rc
```

**Red 的共通要求**：先寫或先改斷言並執行，記錄命令、失敗的斷言名稱、非零結束碼，以及失敗原因是目標行為尚未成立。在修改前就會通過的斷言列為「回歸」，不算 Red。

## 1. 交接迴圈的訊息

這一組完成時仍使用舊的 skill 名稱。

- [x] 1.1 `handoff-route` 送給審查者的各輪訊息（含 `handoff-start --reviewer-session` 重用既有 session 的第一輪）加入：這是迴圈輪次、報告目錄 `.agent-handoff/<change>/reviews/`、以交接寫入器記錄結果；第 2 輪以後另帶上一輪報告的絕對路徑。審查者被換成另一個工具時，由範本重新開啟並帶入當輪的輪次、commit 與上一輪報告的絕對路徑；該報告已不存在時指令寫明無法取得。訊息與指令都不提 PR。更新 `scripts/handoff/README.md`。
  - 測試要求：Red 為「第 2 輪訊息含報告目錄與第 1 輪報告的絕對路徑，目錄和第 1 輪相同」「重用既有 session 的第 1 輪訊息本身就含報告目錄與寫入器」「換工具後第 3 輪的指令含當輪的 commit 與第 2 輪報告的絕對路徑，報告在另一個 worktree 時路徑仍可讀」「上一輪報告檔不存在時指令寫明無法取得」。回歸為訊息含 Change、輪次、commit 且不含報告內容。

## 2. 設計審查 skill

- [x] 2.1 新增 `template/common/skills/change-design-review/SKILL.md`：frontmatter、共用區塊（`review-common`，內容依 design D2、D3 與 `change-review` delta 的新增需求）、審查識別區塊、固定版本、交付。新增 `tests/test_change_design_review.sh`。
  - 測試要求：Red 為「skill 檔存在且 `name: change-design-review`」「共用區塊含指定 Change、兩種自動採用、去向、指定 PR 即審該 PR 的版本、PR 與另一個版本不符時詢問、失敗回報、公告、快照、Finding 三條」「不含 PR 查找、local-only、通知排除的文字，也不檢查 session 是否審過其他 Change」。Green 後確認安裝到 `.claude/skills/` 與 `.agents/skills/` 的副本與來源相同。
- [x] 2.2 在同一個 skill 加入輸入確認與六種手法，新增 `references/checklist.md`、`references/examples.md`（一份完整的設計審查報告，示範列出所有受影響位置與可核對的完成條件），以及設計 `pass` 與人類批准的界線。
  - 測試要求：Red 為六種手法的名稱各一條斷言、「不執行 openspec-verify-change 的實作對照」「缺輸入即 blocked」「pass 不是批准」。確認 `SKILL.md` 提到的每個 `references/` 檔案都存在。
- [x] 2.3 新增 `tests/acceptance/change-design-review.md`（代號 `CD-NN`），涵蓋 `change-design-review` 規格的每個 scenario 與共用需求中適用於設計審查的 scenario；更新 `tests/acceptance/README.md` 的檔案表。
  - 測試要求：Red 為 `tests/test_acceptance_bank.sh` 對新檔案與 `CD-` 代號的結構斷言。每個案例含 Fixture、模擬回覆、預期呼叫、禁止、判定。
- [x] 2.4 新增 `docs/skills/change-design-review.md`（含「一個 change 用一個審查 session」的使用建議），並把 Work Item 的設計審查流程圖放到 `template/common/skills/change-design-review/references/design-review-flow.svg`，拿掉「提案」標記。
  - 測試要求：`tests/test_documentation_authoring.sh` 通過；以 `rsvg-convert` 渲染後開啟，確認文字不溢出、不重疊、箭頭方向清楚。從圖的文字核對：可見節點與 `<desc>` 一致；不出現查找 PR；指定 PR 的節點寫明是審該 PR 的版本並寫回（design D3）。

## 3. 實作審查 skill

- [x] 3.1 新增 `template/common/skills/change-impl-review/SKILL.md`：frontmatter、與 2.1 逐位元相同的共用區塊、審查識別區塊、固定版本、依序執行的完成度檢查與完整測試與五種手法、交付。新增 `tests/test_change_impl_review.sh`。
  - 測試要求：Red 為「skill 檔存在且 `name: change-impl-review`」「共用區塊與設計審查逐位元相同」「三個步驟的順序與提早結束」「五種手法的名稱」「每個新版本都執行完整測試」「完成度檢查只適用於封存前的審查」。Green 後確認安裝副本與來源相同。
- [x] 3.2 加入最後驗收 task 的處理與設計缺口的標示（design D6），新增 `references/checklist.md` 與 `references/examples.md`（含一份帶「尚待最後驗收」清單的 `pass` 報告與一份標示設計缺口的報告）。
  - 測試要求：Red 為「排在最後驗收的 task 不影響結論，pass 並列出」「報告不寫收尾何時開始」「有相依時阻擋」「缺憑證的自動化測試仍為 blocked」「設計缺口的標示」「不自行決定回到設計審查」。
- [x] 3.3 加入迴圈輪次：依指令核對受審 commit、不計算 diff 指紋、不查詢也不讀取或發布到 PR、報告存到指令指定的目錄、寫交件單、不自行傳訊、報告無法寫入時不寫交件單；收到上一輪報告的路徑時沿用原 Finding ID 逐項重驗，指令寫明無法取得時當成首輪並註明。
  - 測試要求：Red 為「迴圈輪次不計算指紋」「不查詢、不讀取、不發布到 PR，即使分支有開啟的 PR，或指令本身帶了 PR」「不讀 loop.yaml 判斷是否在迴圈內」「報告寫入失敗時不寫交件單」「換手後依上一輪報告沿用 Finding ID」「上一輪報告無法取得時當成首輪並註明」。既有的 commit 核對列為回歸。
- [x] 3.4 把現行 skill 中最終版本複審與事後把本機報告發到 PR 的內容原樣移入，不改行為。
  - 測試要求：全部列為回歸：`tests/test_change_review.sh` 中對這兩段的既有斷言改指向新檔後仍通過。
- [x] 3.5 把 `tests/acceptance/change-review.md` 改名為 `change-impl-review.md`：保留的案例沿用 `CR-NN` 代號與標題；刪除對應已移除需求的案例；為 `change-impl-review` 規格與共用新增需求的每個 scenario 補上案例，包含指定 PR 與另一個版本不符時詢問、迴圈輪次在分支有 PR 或指令帶了 PR 時都不讀不發、最後驗收的四種情況（有待驗收、有下游相依、全數完成、必要測試缺環境），以及有待驗收的 `pass` 在迴圈 `ask` 與 `auto` 兩種設定下的預期（報告內容相同，路由依既有行為）。同步更新以案例標題為錨點的測試。
  - 測試要求：先列出刪除與保留的案例清單並記在 Work Item。Red 為 `tests/test_acceptance_bank.sh` 對新檔名的斷言。刪除後以 `rg` 搜尋被刪案例的標題，確認其他測試沒有殘留的錨點。
- [x] 3.6 處理共同題庫 `tests/acceptance/shared.md`：C-73、C-78、C-162 改為新 skill 名稱與明確指定的輸入；C-191 改寫為只給 Issue 時詢問 Change。
  - 測試要求：Red 為 `tests/test_acceptance_bank.sh` 與引用這四個案例標題的測試先改斷言後失敗。
- [x] 3.7 新增 `docs/skills/change-impl-review.md`（含同一條使用建議），並把 Work Item 的實作審查流程圖放到 `template/common/skills/change-impl-review/references/implementation-review-flow.svg`，拿掉「提案」標記。
  - 測試要求：同 2.4，另核對：迴圈輪次的路徑寫明不讀取、不發布到 PR，只有迴圈外才讀取指定的 PR（design D5）。

## 4. 呼叫端改用新名稱

- [x] 4.1 `template/common/skills/agent-handoff/roles.example.yaml` 的審查者指令（Codex 與 Pi 兩種寫法）改為 `change-impl-review`，內容依 design D5 的第一列；`scripts/handoff/handoff-route` 的審查訊息改用新名稱；同步更新 `scripts/handoff/README.md` 與 `docs/skills/agent-handoff.md`。
  - 測試要求：Red 為 `tests/handoff/` 中對審查指令與訊息名稱的斷言先改成新名稱後失敗（`start`、`herdr`、`happ`、`harness`、`install`、`lib` 中引用舊名稱的位置）。1.1 建立的斷言，以及 `pass` 在 `ask` 與 `auto` 下的既有路由，列為回歸；不新增待驗收欄位或收尾條件。
- [x] 4.2 `template/common/skills/openspec-commit/SKILL.md` 的最終版本複審改為呼叫 `change-impl-review`，在請求中寫明 Change、交付後的 head 與 PR，其餘不變；同步更新 `docs/skills/openspec-commit.md` 與 `tests/acceptance/openspec-commit.md` 中的名稱。
  - 測試要求：Red 為 `tests/test_openspec_commit.sh` 對新名稱的斷言。其餘既有斷言列為回歸。
- [x] 4.3 `template/common/skills/repo-pr/SKILL.md` 的審查識別區塊標記改為三處相同，並更新 `references/examples.md` 與 `docs/skills/repo-pr.md` 中的名稱。
  - 測試要求：Red 為 `tests/test_repo_handoff.sh` 改成比對三份區塊後失敗。Green 後三份逐位元相同。

## 5. 移除舊 skill 與升級處理

- [x] 5.1 移除 `template/common/skills/change-review/` 與 `tests/test_change_review.sh`；把後者仍有效的斷言移到 2.1 至 3.4 建立的測試。安裝後確認 `.claude/skills/change-review/` 與 `.agents/skills/change-review/` 不再由安裝程式產生。
  - 測試要求：移除前對照 `tests/test_change_review.sh` 的每一條斷言，標記為「已由新測試涵蓋」「對應已移除的需求」或「移到新測試」，清單記在 Work Item。移除後全套測試通過，且 `rg -n 'change-review' template scripts tests` 只剩退役處理與歷史說明。
- [x] 5.2 安裝程式的退役（design D7）：逐檔清理的名單拿掉 `change-review`；`scripts/skills/gen-retired-rename-manifest.sh` 納入 `change-review` 目錄並重新產生 manifest；`roles.yaml` 含舊的 skill 呼叫時警告；交接 runtime 過舊的警告加入對審查訊息舊名稱的檢查。
  - 測試要求：以暫存專案的 fixture 執行，依 design D8 的表分成兩類。Red：原樣的歷史 `change-review` 目錄（含題庫參考檔）整個移除並回報；同版加本地檔、同版修改題庫參考檔時整個目錄保留，兩次安裝後兩個 skill 位置的檔案清單都不變，並回報兩個取代的名稱；`roles.yaml` 含舊呼叫時警告且檔案不變；沒有 `roles.yaml` 時建立的範例使用 `change-impl-review`。回歸：已是新名稱或沒有 `roles.yaml` 時不警告；路徑含 symlink 時不移除；`openspec-commit` 與 `git-commit-writer` 的逐檔清理。

## 6. 政策文件與圖稿

- [x] 6.1 managed 文件與規則改用兩個新名稱：`template/common/docs/agent-protocol.md`（依慣例遞增版本）、`template/common/docs/repo-handoff.md`、`template/common/docs/openspec-workflow.md`、`template/common/AGENTS.md`、`template/common/.claude/rules/repo-handoff.md`。安裝後確認 `docs/` 與 `.claude/rules/`、`.agents/rules/` 的副本一致。
  - 測試要求：Red 為 `tests/test_repo_handoff.sh`、`tests/test_portable_agents_md.sh`、`tests/test_workflow.sh` 中對入口名稱的斷言先改成新名稱後失敗。
- [x] 6.2 更新 `docs/workflow/local-development.md`、`docs/workflow/guide.md`、`docs/architecture.md`、`docs/README.md`、`docs/diagrams/README.md`、`README.md`、`AGENTS.md`，以及 `docs/diagrams/` 的 `local-development-review.svg`、`change-review-workflow.svg`、`agent-handoff-loop.svg`；移除 `docs/skills/change-review.md`。
  - 測試要求：文件測試通過；`rg -n 'change-review' docs README.md AGENTS.md` 只剩升級說明與歷史資料；文件間的連結可開啟；三張圖渲染後開啟確認可讀，節點使用的入口名稱與文字一致，且審查輪次不發布到 PR（design D5）。

## 7. 整合驗證

- [x] 7.1 執行 `openspec validate split-change-review --strict` 與全套測試命令，並以 `diff -r` 確認 `template/common/` 與三個安裝位置的受管理內容一致。另以「第二支才失敗」的暫存 fixture 確認全套測試命令會回報非零並列出失敗的檔案。記錄命令與結果。
- [x] 7.2 以一般啟動的 agent session 重播兩個題庫與共同題庫中保留、改寫與新增的案例，逐項比對預期呼叫、禁止與判定；記下使用的工具與模型，結果寫在 Work Item。出現任何禁止項目即回到對應的 task 修正。
- [x] 7.3 在本 repo 的實際工作目錄執行 `scripts/skills/install.sh` 與 `scripts/handoff/install.sh`，確認未修改的舊 skill 目錄被移除、本機 `.agent-handoff/roles.yaml` 的舊名稱被警告，再依 `scripts/handoff/README.md` 的「Upgrading the review prompt」把範例的審查 prompt 整行覆蓋到該檔（Claude Code 把 `$` 改成 `/`；Pi 用去掉註解、保留縮排的 `/skill:` 行；只改名稱時安裝程式仍會警告缺少報告目錄與 `{report}`），重跑安裝確認不再警告。這一步需要真實的工作目錄，屬於最後驗收。
- [ ] 7.4 以新名稱實跑一輪交接迴圈（實作、審查、收尾各一次），確認審查者把報告存到迴圈的 `reviews/` 並寫交件單。這一步需要真實的 session 環境，屬於最後驗收。

**封存後驗收：** 7.3、7.4 保持未勾選，由使用者於合併至 main 後在實際工作目錄與真實 session 環境完成驗收。

**7.3 驗收結果（2026-12-01）：** 合併至 main 後在主工作目錄執行兩個 installer，皆 exit 0。首次執行印出 runtime 過舊與 `roles.yaml` 舊名稱的警告，角色檔未被修改；升級 runtime 並改寫審查指令後重跑，兩則警告消失。舊 skill 目錄的退役在本 repo 觀察不到，因為安裝目標受 Git 追蹤、合併時已刪除；該行為只有暫存專案的測試證據。7.4 尚待驗收。

## Workflow follow-up

- 使用者確認設計後才開始實作。
- 7.3 與 7.4 是最後驗收，實作審查不因它們尚未完成而無法通過；由使用者進行驗收。
- 觀察項目，不是完成條件：在隔離的 worktree 以 `follow-ssh-config-includes` 的 commit `e623789` 重跑設計審查，記錄報告是否列出缺少同一前提的三個正向場景。尚未觀察時不影響審查與收尾。
- 升級其他已安裝的專案時，把各自 `roles.yaml` 的審查指令改成 `change-impl-review`。

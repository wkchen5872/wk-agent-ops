# Design

## Context

起點為 main 的 abb743d。Issue 實作以合併來源 6a3736a 的已提交檔案查證，當時 main 正在整合。Issue 的分組 reference、已安裝入口與測試中的 issue_op 讀取方式提供可沿用的模式。

以 o200k_base 對每個 UTF-8 檔案分別編碼再加總。普通已知格式的 gh 操作只計主檔、所需操作文件及 tool-gh.md。Issue 舊版為 18,413 tokens，新版 update 為 14,462，next 為 15,382。PR 普通 reply 的舊基準為 16,947（主檔 14,914 加 gh 2,033）。這是文件量，不含遠端回傳、session 對話、快取或計費。Issue 分組能省下無關上下文，但共用入口與工具文件仍占相當篇幅。

## Goals / Non-Goals

使用者仍只需指名 PR 及操作。讀者可從單一入口找到需要的授權、格式與完成證據。保留現有發布流程、所有歷史格式、確認層級與工具選擇；本輪集中在閱讀方式，不擴充命令、後端或 verifier。

## Decisions

- 主檔保留四操作表、工具 action 索引、共用目標／工具、文字外框與署名的逐位元一致區塊。Step 1–4 仍保留各操作需要的前置條件；只屬 create 的發布檢查和只屬 Closure 的事後判讀跟隨各自 reference。修正 description 的「每次都回讀」；明示工具拒絕、結果未知與嚴格確認優先。
- 以 references/create.md、update.md、reply.md、close.md 對應四個既有操作。區分改正文與新增留言。create 保留 Step 2a 的先後及部分發布恢復；update 原樣保留舊格式、人類段落及 trailer 限制。reply 管寫作格式與確認層級，保留 review-identity 標記區塊與兩個 review Skill 的一致性。close 定點引用 reply 的 Closure 版型，自行管理關閉授權、重讀與恢復。
- references/closing-eligibility.md 持有既有七條資格與合併後回報依據。create/update 需判斷 Closes 時載入；ready-to-merge 與合併後 Closure 定點載入相關段落，普通 progress 無此依賴。保留 approval-records、examples 及每個工具各自的 reference；若跨檔移動造成相對連結改變，依最終檔案位置修正。
- Claude 與 Codex 委派規則同時改用操作路由，保留代發時的作者、實際目標、回傳 URL、確認層級。採一步直達各操作，比照 Issue 分成兩大組會讓普通留言仍載入關閉或發布操作。
- 契約測試從「全文找到字串」改為檢查已安裝操作路徑及其可達規則。test_repo_pr_publication.sh 的 create_part 改讀新來源；test_repo_handoff.sh 保留 shared-frame、target-and-tool、review-identity 與相關全文一致性檢查，並驗證 repo-issue 的分組。

## Risks / Trade-offs

- 搬檔可能漏掉 Closure 的跨操作依賴。用「普通 progress」「混合 Review/Changes」「ready-to-merge 的資格失效」「合併後來源未知」「關閉已被取代的 PR」演練各自停點。比較文字量時兩端都計相同工具、等價案例與所有必讀檔案。
- main 的合併可能改動同一批測試或文件。實作前對照已完成整合的 main，沿用 Issue 新版 installer 與共用 helper。按新位置修正測試，不以刪除斷言解除衝突。

## Migration Plan

在 feature worktree 修改 template，執行既有 installer 同步兩個 Skill 目錄與委派入口。先讓新路由的回歸測試失敗，再搬動規則；以乾淨安裝、重裝及離線案例確認。回退時同步回復 template、委派入口及測試，重新配送。

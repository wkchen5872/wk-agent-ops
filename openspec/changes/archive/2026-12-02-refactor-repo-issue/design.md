# Design

## Context

template/common/skills/repo-issue/SKILL.md 把八項操作放在同一份文件。兩份 repo-issue-agent 要求讀完整入口。tests/test_repo_handoff.sh 以章節擷取驗證操作規則，另有跨 Skill 的 target-and-tool、shared-frame 及署名一致性檢查。installer 的 sync_dir 目前逐份複製 skills 樹，tests/test_repo_resolver.sh 直接呼叫 Issue template 內的副本。

## Goals / Non-Goals

一個 Issue 入口可支援直接與委派操作，且使用者能從入口看出授權及完成條件。閱讀量以相同操作所需文件估算；不承諾計費或 token 降幅。PR 的操作流程、既有平台寫入、來源歧義與重跑處理沿用原契約。

## Decisions

1. **閱讀路徑。** SKILL.md 留八操作表、工具 action 索引、目標、授權、確認層級、共用貼文與署名規則。references/issue-lifecycle.md 收 create/update/close，references/issue-queue.md 收 next/claim/release/triage/block。兩個委派定義改讀入口及所選分組。保持共用區塊與 PR 的一致性測試；gh／MCP 命令仍只在 tool reference。create 有 blocker 時定點引用關係確認，release 引用入口的交接摘要格式。兩組優於八份小檔，因為同一組操作共用狀態與恢復語意。
2. **唯讀資料流。** gh 或 MCP → 依該工具 reference 分頁補讀 → 以 JSON 將觀察與證據經 stdin 交給 scripts/queue-next → stdout 回傳清單及診斷 → Agent 報告。輸入帶清單是否抵達末頁，每票編號、標題、URL、狀態、標籤及其總數或五種分流標籤的個別答案、全類型 assignee 的筆數與涵蓋證據、原生 blocker 的筆數與狀態。保留缺欄與空集合的差別。能力缺失由取數端在前置檢查回報；中斷與欄位不完整按既有 unknown 規則處理。輸出含數值升冪的候選、外層完整性、逐票排除原因與計數，並保留持有人或 blocker 身分。輸入格式損壞應明確失敗。可用標準函式庫處理 JSON，實作時須記載所需 runtime。腳本只計算，不選平台、不取憑證、不執行寫入。
3. **證據與重用。** 只有可證明的排除原因才可使用；缺少標籤不可當成沒有分流標籤，讀漏 bot 不可當成無人認領。不完整票不入選。未指定票的 claim 可以重用 next 結果，但須重讀並確認四條件；指定票按既有規則處理。文章措辭、分流意圖、取消原因及恢復判斷由 Agent 負責。
4. **resolver 配送。** 選用 template/common/shared-scripts/resolve-repo 作為唯一維護來源，保留程式內容與可執行權限。installer 在既有 skills 複製步驟後將來源配送到兩個 provider 各兩個 Skill 的 scripts/resolve-repo。配送實體檔可讓任一 Skill 單獨使用。同步調整依賴舊 template 路徑的測試、出貨檔案比對及文件。歷史封存紀錄保留原路徑。

## Risks / Trade-offs

- 只改測試搜尋路徑可能掩蓋缺漏 → 從兩個已安裝入口驗證八條路由、必要 reference、action 清單、兩種確認等級及被拒絕／結果未知的停點。
- gh 與 MCP 的分頁證據不同 → 以兩種工具形狀的本機樣本導出相同觀察，重播比較結果；另測缺頁、總數不符、缺 blocker 狀態、bot、雙分流標籤與空清單。
- 與進行中的 installer 清理有重疊 → 整合時以合併後的 installer 重驗乾淨安裝及重裝，確認既有退役處理仍有效。

## Migration Plan

分別為閱讀路由、queue-next 及 resolver 配送先建立會因目前行為而失敗的測試，再修改 template 與 installer。透過 installer 同步管理目標，執行相關測試並比較代表操作的閱讀清單。回退時還原同一組來源、installer 與契約測試，再以原 installer 配送。

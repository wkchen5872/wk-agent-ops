# Design

## Context

Installer 從 common 安裝 Skills 與 provider 設定；另有 managed 文件清單、整棵 docs 的 seed 複製，以及從目標 .claude/rules 到 .agents/rules 的鏡像。現有退役 manifest 以歷代出貨路徑、Git blob 及可執行位辨認舊檔。

## Goals / Non-Goals

新裝不帶協作時點，既有安裝能安全收斂。範圍限於配送與指引；Skill 內容、agents、hook、handoff runtime、歷史封存紀錄與團隊自訂流程維持原有職責。

## Decisions

1. 從 template 移除 Rule、指南及圖，從 managed 清單移除兩份文件。單改清單仍會走 docs seed 複製。以 installer 更新本 repo 的安裝產物。
2. 沿用退役檔案比對與 manifest 產生器。覆蓋兩個 provider 的 github-handoff.md、repo-handoff.md，以及 docs/github-handoff.md、docs/diagrams/github-handoff.svg、docs/repo-handoff.md、docs/diagrams/repo-handoff.svg、docs/repo-handoff/README.md 與其 diagrams/repo-handoff.svg。按原路徑比對歷史出貨內容與執行位，逐檔處理，目錄內其他資料保留。升級訊息標為已退役。將兩代退役 Rule 檔名排除於 provider 鏡像，防止先覆蓋另一邊的自訂內容，或在第二次安裝時重新複製。
   刪除前先找出經 symlink 指向實體檔的退役候選。其他候選路徑若指向同一實體檔，也一起保留並回報保護它的 symlink。這涵蓋共用規則目錄、逐檔連結及跨版指南與圖。同步現行規則與鏡像時，逐層處理目錄，只用 rsync 傳送該層的非目錄項目，以保留所有既有目的目錄的模式、擁有者與群組。遇到無法更新的位置時，回報該路徑並停止。
   每層同步在建立目錄或傳送檔案前，沿目的地的實體父目錄逐層比對原始來源根的檔案身分。大小寫別名與檔名中的換行不影響判定。同一層已共用實體目錄時，直接略過該層同步。
3. 更新共用 AGENTS seed、agent-protocol 與 openspec-workflow 的現行引用。可直接指出使用者要求 GitHub 操作時適用的 Skill。既有專案的根指示只回報舊指標，不自動改寫。清理 README、索引與 Skill 使用說明中的失效連結。本 repo 的 local-development 文件及階段圖保留開立規格、實作、審查、收尾；刪除跨階段安排開票、發 PR 的示例。
4. 保留測試中對 Skills 與 agents 的獨立檢查。TDD 以暫存 Git repo 實跑 installer；文件則以引用、圖檔渲染與四階段內容核對。無需遠端帳號。

## Risks / Trade-offs

- 本地自訂 Rule 可能仍被載入 → 回報具體路徑，讓專案維護者決定去留。遇到 symlink（含祖先）不沿連結移除。
- 同名檔案可能是團隊資產 → 不整目錄刪除，保留無法確認的檔案。
- 並行 change 可能也修改收尾流程圖 → 整合時保留最新版的本地收尾語意，只調整本次協作指引。

## Migration Plan

發布後由各專案重跑 installer，檢查保留檔與舊引用提示。回復配送時可還原本次變更再安裝；下游自訂內容由其專案版本控制管理。

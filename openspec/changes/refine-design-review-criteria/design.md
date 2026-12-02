# Design

## Context

現行 Skill 在選版前包含輸入、PR、交付、通知與快照的共用段落。主檔與 checklist 均描述六種手法。此次沿用這六種取證方法，把三個判準用於解讀證據，避免增加每次審查的固定步驟。

## Goals / Non-Goals

設計者從 Finding 能知道哪個決定需要補上、什麼後果需要排除，同時保有解法選擇權。技術 pass 限於受審版本；實作授權仍依既有流程。維持既有報告、Finding ID、輸入與交付契約。

## Decisions

1. **主檔負責執行順序。** description 聚焦選用時機。先固定版本、確認必要 artifacts、執行 strict validation、記錄任務進度，再執行六種手法、判定及交付。必要資料缺失或必要查證無法進行時回報 blocked。文件齊全但顯示重大取捨未決時，已足以提出 changes-required。
2. **既有 checklist 負責方法細節及判定。** 三個判準適用於取捨、風險及架構觀察；保留規格矛盾、無效 Red 與錯誤工具假設等既有 Finding。每個必修交代位置、後果及完成條件。SOLID 或 Clean Code 可提示檢查方向，仍須指出對現有契約或已知變更的影響。
3. **依輸入載入程序。** 首審在對話回覆只讀主流程與判定依據。選版時辨識 PR、expected head 或未提交設計；選到工作區快照時才讀指紋程序。複審載入前輪 Finding 與變更範圍，交付時依指定目的地讀程序。把整段共用文字搬到每次必讀的檔案無法減少閱讀量。
4. **以真實審查紀錄驗收。** 同一個設計 fixture 只改「客戶是否已承擔維運」；固定其餘條件，觀察結論能否從 pass 轉成 changes-required。另設資安、耦合與缺必要 artifact 案例。以首次對話案例的實際工具讀取及操作紀錄驗證載入邊界。

## Risks / Trade-offs

共用段落的一致性斷言與進行中的 streamline-implementation-review-context 有重疊。實作時先查看已整合版本的測試，只處理本案拆分造成失效的斷言，保留 review-identity 與 installer 契約。驗收用獨立 session，以實際輸出記錄證據；單次審查結果只代表該次執行。

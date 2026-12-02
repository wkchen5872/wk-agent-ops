# Design

## Context

現行主檔的複審、必要測試及最終版模式分別定義沿用條件。封存 Change 的資料仍在 Git，但一般 verifier 使用 active Change 的 status 與 apply context。

## Goals / Non-Goals

統一實作審查對版本與證據的判定。沿用現有自然語言輸入、三種 verdict、Finding ID、人工驗收例外與交付契約。載入結構另案處理。

## Decisions

1. 先固定版本。進行中的 Change 實際呼叫 verifier 並保留原始分級；封存時以同一 commit 的 archive proposal、delta specs、tasks、design（依該 Change 現有 artifacts）對照實作與驗收。單憑勾選任務無法證明功能存在。
2. 複審以已審 A、指定 B、前輪報告和實際內容差異建立證據鏈。路徑與 diff 統計只用於定位；測試、設定、依賴或指令變更也可能影響舊結果。無法證明可沿用則取得新證據。每個既有 finding 仍核對受影響行為。
3. 變更 Agent 指示時，使用安裝 B 版規則的新 session，製造應觸發該規則的輸入，依需求核對實際動作與產出。檢查文件字句或跑一般程式測試無法回答這個問題。
4. 退役 PR 交付觸發，保留使用者指定 PR 的版本、發布與回讀契約。設計審查及收尾 Skill 均不需修改。

## Risks / Trade-offs

取錯版本的封存目錄會誤判完整性；在固定的 B 中解析 Change，缺必要資料即回報 blocked。以同一個封存缺漏與規則變更 fixture 先在舊 Skill 記錄差異，再以新 Skill 真實驗收；結果存 Work Item 或 PR。

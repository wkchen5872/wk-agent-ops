# Tasks

前置依賴：將 revise-implementation-review-evidence 已完成的實作整合進本案基線，保留該案的驗收案例。

## 1. 一般審查與情境入口

- [x] 1.1 用乾淨 commit、指定 Change、只在對話交付的 fixture 記錄原版讀取路徑；精簡 description 與主檔，分離特殊情境、集中 checklist 判定。測試要求：安裝新版後在新的 Agent session 重播，核對讀取紀錄、三關順序、受審 SHA、判定與去向。
- [x] 1.2 核對 PR、handoff、工作區快照、複審與通知入口各自在適當時機載入，更新範例和流程圖。測試要求：實跑指定 PR head 不符與 handoff 帶 PR 的案例，核對停止點、PR 讀取紀錄和交付範圍；以第一案規則變更案例確認複審輸出。
- [x] 1.3 對照拆分後的載入方式更新指南及共用區塊說明，刪除被本次重構打破的舊措辭斷言，安裝並核對出貨副本。測試要求：跑受影響的設計／實作審查、安裝及識別契約測試，核對引用路徑與既有 review/finding ID。

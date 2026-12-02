# Tasks

## 1. Issue 入口與閱讀分組

- [x] 1.1 修正 description 與操作表的完成證據。測試要求：先讓現行「每次寫入均回讀」文案觸發回歸失敗，再驗一般 update 的 returned-url、release 留言與 Closure 的 read-back 及結果不明的處理。
- [x] 1.2 把生命週期與佇列細節移入兩份 references，更新範例連結與兩個委派 Agent 的閱讀路由。測試要求：先驗證八操作能導向正確分組，更新 test_repo_handoff.sh 依新位置檢查原行為；驗證 action 清單、共用區塊及兩個 provider 一致。記錄 update 與 next 實際需要的文件清單，與舊主檔在同口徑下比較文字量。

## 2. 可重播的 next 判定

- [x] 2.1 先建立 stdin/stdout fixture 契約，再實作唯讀 queue-next。測試要求：涵蓋 2 與 10 的排序、一般標籤、雙分流標籤、bot、開啟／已關閉 blocker、排除原因計數、缺頁／缺 state／總數不符、外層未讀完且零候選、破損輸入；確認正常與錯誤情境均無寫入。
- [x] 2.2 在兩個工具 reference 說明取數、補頁與證據欄位，在 queue reference 接上腳本並更新使用條件。測試要求：gh 與 MCP 等價樣本產生相同結果；未指定票 claim 遇不完整外層清單停下，對完整清單重新確認候選；指定票仍沿用原規則。

## 3. 同源配送 resolver

- [x] 3.1 移到單一 template 來源，調整 installer、舊來源路徑的呼叫及維護文件。測試要求：先驗證唯一來源與乾淨安裝，安裝後以 cmp 及執行權限檢查四個副本，重裝後重驗；舊安裝升級成功，單獨複製任一安裝 Skill 可解析測試 repo。
- [x] 3.2 將 tests/test_repo_resolver.sh 接到新來源並驗證交付版本。測試要求：原 resolver 行為測試全數通過，CLI 的欄位、狀態碼與目的地解析相容。

## 4. 整合驗證

- [x] 4.1 在 feature worktree 執行 installer 同步受管理產物並檢查最終差異。測試要求：跑新增 fixture、tests/test_repo_handoff.sh、tests/test_repo_resolver.sh、受影響的安裝與驗收案例契約，執行 OpenSpec strict validation；以已安裝 Skill 離線演練一般 update 與 release 並記錄讀取範圍、確認等級與停止點。

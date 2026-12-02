# Tasks

## 1. 閱讀入口與發布

- [ ] 1.1 從完成整合的 main 核對 PR、Issue 共用區塊與既有 installer，再建立四操作路由與 Claude／Codex 委派入口的測試。測試要求：記錄舊入口在普通 progress 必須讀全文及 description 宣稱一律回讀的失敗證據，改為按需讀取及按種類確認。
- [ ] 1.2 把 create、update 移入各自的 reference，提取 closing-eligibility 並修正相對連結、工具 action 對照及發布測試的讀取來源。測試要求：在 test_repo_pr_publication.sh 與 test_repo_handoff.sh 保留目的地檢查、只由 create 發布 Git、未知寫入先核對、舊正文保護、七項資格與 Verification 裡的依據。

## 2. 回覆與關閉

- [ ] 2.1 拆出 reply、close，將 Closure 版型、資格與批准紀錄定點連結。測試要求：普通 Changes/progress 核對回傳 URL，混合或未分類留言、Review、批准與 Closure 回讀；重查失格時停止，沒有關閉事件時保留未知來源，close 保留 Issue、分支及部分成功恢復。
- [ ] 2.2 更新直接呼叫與委派範例、維護文件及跨 Skill 比對。測試要求：逐一追蹤模板與安裝後的連結，共用文字與 review identity 在正確位置逐位元一致；確認沒有依賴失效的舊標題。

## 3. 安裝與驗收

- [ ] 3.1 執行既有 installer 同步受管理產物。測試要求：乾淨安裝與重裝後核對兩個 provider 的 PR Skill、Claude/Codex agent、既有 resolver 與 trailer；執行受影響的 handoff、publication、安裝與驗收案例契約測試，並通過 OpenSpec strict validation。
- [ ] 3.2 用已安裝 Skill 離線演練四個操作，包含普通 progress、具 Closes 的正文與前後兩種 merge Closure。測試要求：記錄各案例實際選讀檔案、授權範圍與完成證據；相同 gh 路徑按 design 的 o200k_base 方法計數，確認普通 reply 低於 16,947 tokens 且不需其他操作全文。區分規劃中的預期、離線結果與真實遠端驗收。

# Tasks

## 1. 停止配送與退役舊安裝

- [ ] 1.1 在 installer 的新裝測試先驗證四個 GitHub／審查 Skills 與專用 agents 可用，兩處 Rule、指南與 SVG 均未出貨。移除對應 template 與 managed 清單項，調整要求舊檔存在的測試。測試要求：記錄行為 Red，修正後在乾淨暫存 repo 新裝通過。
- [ ] 1.2 更新退役 manifest 產生器、manifest、鏡像排除與逐檔清理；涵蓋 design 列出的歷代路徑，保護雙方 Rule 各自的內容。測試要求：先重現原版殘留及鏡像覆寫；驗證跨版本原版移除、兩邊混合或相異自訂副本、執行位不同、連結與連結祖先、同目錄其他檔，以及連續兩次安裝。
- [ ] 1.3 更新 installer 的保留檔提示與安裝說明，遇到根指示仍引用退役文件時指出路徑。測試要求：以既有專案 AGENTS.md 或生效的 AGENTS.override.md 測試舊引用，回報後檔案內容逐位元不變。

## 2. 整理現行說明

- [ ] 2.1 更新共用指示來源、README、專案索引、架構及相關說明的入口。保留指定操作時直接使用 Skill 的說明。執行專案 installer 同步安裝產物。測試要求：檢查新裝後的有效連結，執行 tests/test_repo_handoff.sh 及 tests/test_portable_agents_md.sh；確認四個 Skill、專用 agents 的來源與安裝內容均無本次變更。
- [ ] 2.2 精簡 local-development.md 與其配圖，保留四階段的本機輸入、操作與產出；去除安排 Issue／PR 的分支、註腳與階段產物。調整 tests/test_openspec_commit.sh 中舊連結的要求。測試要求：渲染修改的 SVG 並與正文核對，執行文件及收尾測試；掃描現行入口確認無失效引用，保留遷移辨識與歷史紀錄。

## 3. 整體驗證

- [ ] 3.1 執行專案必要檢查與 openspec validate retire-repo-handoff-guidance --strict；檢視最終 diff，確認變更限於指引退役與四階段文件。測試要求：記錄各檢查結果與任何受阻項目。

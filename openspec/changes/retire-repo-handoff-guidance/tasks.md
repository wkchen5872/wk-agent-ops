# Tasks

## 1. 停止配送與退役舊安裝

- [x] 1.1 在 installer 的新裝測試先驗證四個 GitHub／審查 Skills 與專用 agents 可用，兩處 Rule、指南與 SVG 均未出貨。移除對應 template 與 managed 清單項，調整要求舊檔存在的測試。測試要求：記錄行為 Red，修正後在乾淨暫存 repo 新裝通過。
- [x] 1.2 更新退役 manifest 產生器、manifest、鏡像排除與逐檔清理；涵蓋 design 列出的歷代路徑，保護雙方 Rule 各自的內容。測試要求：先重現原版殘留及鏡像覆寫；驗證跨版本原版移除、兩邊混合或相異自訂副本、執行位不同、連結與連結祖先、同目錄其他檔，以及連續兩次安裝。
- [x] 1.3 更新 installer 的保留檔提示與安裝說明，遇到根指示仍引用退役文件時指出路徑。測試要求：以既有專案 AGENTS.md 或生效的 AGENTS.override.md 測試舊引用，回報後檔案內容逐位元不變。

## 2. 整理現行說明

- [x] 2.1 更新共用指示來源、README、專案索引、架構及相關說明的入口。保留指定操作時直接使用 Skill 的說明。執行專案 installer 同步安裝產物。測試要求：檢查新裝後的有效連結，執行 tests/test_repo_handoff.sh 及 tests/test_portable_agents_md.sh；確認四個 Skill、專用 agents 的來源與安裝內容均無本次變更。
- [x] 2.2 精簡 local-development.md 與其配圖，保留四階段的本機輸入、操作與產出；去除安排 Issue／PR 的分支、註腳與階段產物。調整 tests/test_openspec_commit.sh 中舊連結的要求。測試要求：渲染修改的 SVG 並與正文核對，執行文件及收尾測試；掃描現行入口確認無失效引用，保留遷移辨識與歷史紀錄。

## 3. 整體驗證

- [x] 3.1 執行專案必要檢查與 openspec validate retire-repo-handoff-guidance --strict；檢視最終 diff，確認變更限於指引退役與四階段文件。測試要求：記錄各檢查結果與任何受阻項目。

## 驗證紀錄

- Red：先在原版執行 `bash tests/test_repo_handoff.sh`，exit 1。行為失敗包含 `FAIL fresh install omits .claude/rules/repo-handoff.md`、`FAIL upgrade removes shipped docs/repo-handoff.md`、`FAIL both providers keep their own rules on AGENTS.md install` 與 `FAIL stale pointer in AGENTS.override.md is reported`。
- Red：加入 Claude Rules 祖先連結案例後，以同一測試的退役區段重現 `FAIL Claude rules symlink and shipped file behind it are preserved`，exit 1。另一次暫存 repo 安裝重現來源已清空的舊文件目錄覆蓋目標 symlink。兩處同步在退役檢查前保留連結。
- Green：`bash tests/test_repo_handoff.sh` exit 0。新裝未配送歷代路徑，兩套 provider 都安裝四個 Skills，及 Claude／Codex 專用 agents。升級確認逐檔比對、雙方自訂 Rule、執行位、檔案與祖先 symlink、同目錄檔案、重裝及根指示提示。
- 文件：`test_portable_agents_md.sh`、`test_documentation_authoring.sh`、`test_openspec_commit.sh` 通過。四張流程圖經 `xmllint` 檢查，以 `rsvg-convert` 渲染並逐張對照正文。檢查現行 Markdown／SVG 連結、共用指示與安裝副本。Git diff 確認四個 Skill 與專用 agents 的來源和安裝內容均無修改。
- 整體：22 套 shell 測試的案例通過。交接迴圈的 install 區段初跑時讀到正在編輯的 installer，獨立重跑 `bash tests/test_agent_handoff.sh install` 通過。變異測試的文件斷言改讀現行 Template Profiles，重跑通過。另通過 `bash -n`、`git diff --check` 與 `openspec validate retire-repo-handoff-guidance --strict`。
- OpenSpec 實作核對：4 個新增或修改的需求均有安裝測試或既有 Skill 證據。2 個移除需求對照主規格原文，現行指示與四階段均已移除對應行為。GitHub 寫入與遠端驗證沿用離線測試，本輪未操作遠端。

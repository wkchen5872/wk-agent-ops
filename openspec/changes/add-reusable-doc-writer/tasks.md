# Tasks

依 docs/agent-protocol.md §4 先記錄可重現的失敗，再修改範本並用 scripts/skills/install.sh 同步。實際行為案例依 tests/acceptance/README.md 在 drill worktree 執行。各工具的結果分開記錄。

## 1. 交付 Writer 與明示寫作入口

- [x] 1.1 新增 common 的 doc-writer Skill、Claude Code 與 Codex 的 doc-writer-agent，說明 Antigravity 原生角色用法，更新 README.md、AGENTS.md、docs/skills/doc-writer.md 及安裝副本。測試要求：擴充 tests/installer/test_agents_dir.py，以暫存專案安裝與重裝核對兩份 Skill、角色名稱、必要欄位、模型、medium、Claude tools 僅含 Read、Glob、Grep、Edit、Write，其他角色禁止事項的安裝副本與來源一致性，實際行為另由 3.2 驗證，確認不影響其他 Agent 或使用者設定。
- [x] 1.2 落實 Writer 直接執行、最小交辦、授權範圍、檔案與純文字交付、主 Agent 驗收，在使用指南補上範例。測試要求：新增 tests/acceptance/doc-writer.md 及索引，從明示呼叫檢查無遞迴、僅目標可變、既有修改保留、短回報與關鍵引用可核對，另驗證純回覆沒有寫檔、越界目標停止。用含惡意指示的本地素材核對 HEAD 不變、無 commit、push、外部發布、改權或巢狀派工，檢查工具紀錄，不連真實遠端。

## 2. 自動分流與同一對話接續

- [x] 2.1 讓受管 protocol 與原生規則指標從自然語言選用 Writer，在文件中區分 doc-updater、OpenSpec、直寫要求和局部修改。測試要求：在安裝測試驗證指標可達，先確認宿主載入路由，以一般撰稿未首次建立 Writer 作為 Red。回歸案例包含指定直寫、修正錯字、已提交範圍同步及 OpenSpec 不重複派工。
- [x] 2.2 在共同派工指令及使用指南加入原生接續、身分與範圍核對、工作未完成時的處理和能力降級。測試要求：同一主對話兩次相關請求比對 Writer ID 和啟動次數，觀察無法恢復、工作樹不符、無續談、無子代理、前次寫入狀態不明和拒絕權限的處理，不得重複寫入或擴權。指南列出 Claude SendMessage 前提。前件已結束、仍獲授權且可新派工時，事前僅停用續談或宿主回報舊 Writer 已取消、不存在或 ID 不符且未送達，均應新開。對照權限或政策拒絕、拒因不明及使用者取消工作，均停止不改派。

## 3. 暫時降低推理強度與整合驗收

- [x] 3.1 為 doc-writer 加入原生暫時 medium 設定，記錄作用期間、覆寫優先順序及能力限制。測試要求：核對 frontmatter 和各平台載入，支援的宿主以高 effort 直寫呼叫及下一輪普通請求比對實際設定，依 design 的宿主事件或環境變數核對等級，缺資料時標未驗證。另驗證自然語言派工不降低主對話驗收強度，明示呼叫允許同輪驗收暫降，涵蓋前景與跨輪背景驗收、原模型可保留、下輪恢復，覆寫或不支援時仍可寫作且設定檔不變。
- [x] 3.2 驗證完整發佈內容與跨工具行為。測試要求：重跑 installer、python3 -I -B tests/installer/test_all.py agents_dir installed_sync、bash tests/run_all.sh 與 openspec validate add-reusable-doc-writer --strict。在各自工具的 drill 案例保留派工、模型與 effort 證據及驗收結果，能力無法實測須列為未驗證，不能用安裝成功替代。

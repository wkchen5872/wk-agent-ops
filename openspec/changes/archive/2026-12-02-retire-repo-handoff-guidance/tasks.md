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

## 第 2 輪修正驗證

依 `codex-retire-repo-handoff-guidance-r01` 修正，以 `a932092` 為對照。先執行 `tests/test_repo_handoff.sh` 的指引退役區段，exit 1。再重跑同一套測試檔，涵蓋既有退役 agent 與整套 Skill 的案例。

- F-01（1.2）。Red 出現 `FAIL guide with mode 0654 is preserved`、`FAIL guide with mode 0645 is preserved` 與 `FAIL guide is preserved after full hash failure`。比對改讀磁碟上三組執行位，並要求 hash 命令成功且回傳完整 SHA-1。Green 確認三組單獨增加的執行位各自保留。Hash 無輸出、部分輸出及印出完整值後失敗時，皆保留並回報比對未完成。整套舊 Skill 遇到單一檔案的 hash 失敗時完整保留，正常 hash 仍可退役原版。
- F-02（1.2）。Red 出現 `FAIL install from inside sha256 removes only the shipped guide`。Git 雜湊固定使用與 manifest 相同的 SHA-1，不從呼叫目錄找 repository。Green 確認從兩種 object format 的目標 repo 根目錄安裝及用 `--target` 重裝，皆移除原版並保留自訂 Rule。
- F-03（1.2、2.1）。Red 出現 `FAIL first linked install delivers .claude/rules/work-items.md` 與 Antigravity 的對應失敗。現行共用 Rule 同步至連結所指目錄，再鏡像給 Antigravity。兩次安裝皆保留 symlink、退役檔與自訂檔，補齊缺檔並更新過時的共用 Rule。斷鏈保留，指令回傳非零並列出受影響 provider 與共用 Rule。
- F-04（1.3）。Red 出現 `FAIL only the stale reference from the active AGENTS.md is reported` 與備份檔誤報。Green 確認目錄入口、指定 README 與片段連結皆會提示，`README.md.bak` 與 `README.md:copy` 不提示。兩個根指示檔逐位元保留，override 優先順序不變。
- 完整離線測試 22 套通過。加入冒號檔名案例並修正路徑切分後，重跑受影響的 10 項檢查，均 exit 0，包含 `test_repo_handoff.sh` 與交接套件的 install 區段。OpenSpec 嚴格驗證、Bash 語法檢查與 `git diff --check` 也通過。

## 第 3 輪修正驗證

依 `codex-retire-repo-handoff-guidance-r02` 修正。以 `1ff9614` 執行 `tests/test_repo_handoff.sh` 的退役區段，exit 1。

- 原 F-03（1.2、2.1）。Red 出現 `FAIL first install preserves github-handoff.md shared through .claude`，另一方向與新名稱也失敗。依實體目錄識別兩個 provider 的共用檔案，從兩條路徑都保留並回報實際 symlink。涵蓋兩種連結方向、兩代規則和重裝。
- 原 F-04（1.3）。Red 在 `AGENTS.md` 和生效的 `AGENTS.override.md` 各漏報英文句點及中文句號參照。由純文字路徑詞去除句尾標點，Markdown 目的地仍按完整檔名比對。涵蓋目錄入口、片段、`.bak`、`:copy` 和帶標題的 Markdown 連結指向句點結尾檔名，根指示逐位元保留。
- 本輪 F-01（1.2、2.1）。Red 確認共用規則與鏡像都會把目的目錄的 `0700` 改成 `0755`。補驗證也確認本機 openrsync 即使關閉權限傳輸，傳送來源根目錄的項目時仍會把不可寫的 `0500` 目錄改為 `0700`。因此只同步來源目錄內的項目，並先從鏡像清單排除兩代退役 Rule。Green 確認兩個 provider 在初裝、重裝時均保留 `0700`，已補齊缺檔並更新過時的現行 Rule。唯讀 `0500` 的案例回傳非零、回報受阻路徑，保留模式、symlink 與自訂檔。
- 完整離線測試 22 套通過。調整規則同步方式後，重跑會呼叫 installer 的 10 項檢查，包括交接套件的 install 區段，皆 exit 0。`bash -n`、`git diff --check` 與 OpenSpec 嚴格驗證通過。

## 第 4 輪修正驗證

依 `codex-retire-repo-handoff-guidance-r03` 修正兩項阻擋。以 `e64b0c8` 執行 `tests/test_repo_handoff.sh` 的退役區段，exit 1，修正後重跑同區段 exit 0。

- F-01（1.2）。Red 出現 `FAIL first install preserves .claude/rules/github-handoff.md and its shipped target`，反向連結、另一代 Rule、README 和 SVG 也都失敗。清理改為先辨識連結，再依實體檔比對其他候選。Green 核對兩種方向的兩代 Rule 和跨版本 README／SVG 初裝與重裝都可解析，目標逐位元保留，兩條路徑均回報保護它們的連結。其他獨立原版仍可退役，自訂檔保留。
- F-02（1.2、2.1）。Red 確認一般及連結的 Antigravity 規則目錄內，`0500` 子目錄都被放寬並寫入。同步改為逐層建立缺少的目錄，用 rsync 只傳輸該層的非目錄項目。Green 核對兩種 `0500` 配置均保留原內容與模式、回報受阻的 `.agents/rules/team` 並回傳非零。恢復子目錄可寫後，初裝與重裝都收到來源規則且三個目錄模式維持 `0750`、`0750`、`0700`。既有根目錄測試仍通過。另以暫存 repo 確認鏡像目的地位於來源目錄內時回報錯誤，沒有建立重複的子目錄。
- 22 套離線測試均 exit 0，含整套 installer 與本機 handoff 測試。Installer 與測試的 Bash 語法檢查、`git diff --check` 及 OpenSpec 嚴格驗證通過。本輪範圍為報告列出的兩項阻擋。

## 第 5 輪修正驗證

依 `codex-retire-repo-handoff-guidance-r04/F-01` 修正（1.2、2.1）。以 `a45c324` 執行 `tests/test_repo_handoff.sh` 的來源樹重疊區段，exit 1。指回來源根或兄弟子目錄的兩個 fixture 都回傳成功，且全來源樹的逐位元比較失敗。

鏡像的每一層都沿用原始來源實體根，在建立目錄或傳送規則前檢查目的位置。目的地與當層來源已是同一實體目錄時，略過同步。修正後聚焦區段 exit 0，來源根、兄弟子目錄及頂層重疊在兩次安裝均停止並回報連結、解析後位置與來源根。五個佈局的符號連結與完整來源樹均保留，獨立外部目的目錄及同一對應目錄的安裝成功。

22 套離線測試均 exit 0，包含前輪的唯讀與可寫子目錄、退役檔保護、installer 及本機 handoff。Bash 語法檢查、`git diff --check` 與 OpenSpec 嚴格驗證通過。

## 第 6 輪修正驗證

依 `codex-retire-repo-handoff-guidance-r05` 補齊原 F-01 的路徑別名保護（1.2、2.1）。以 `258f9fc` 執行 `tests/test_repo_handoff.sh` 的來源重疊區段，exit 1。實體目錄的大小寫別名與來源名稱末尾含 LF 的兩個反例，初裝及重裝都成功退出，完整來源樹比較失敗。

各層改用檔案身分逐一比較原始來源根與目的地的實體父目錄。重疊診斷以 shell 可辨識的方式引用路徑，保留名稱中的換行資訊。修正後聚焦區段 exit 0。本機大小寫不敏感的 volume 與 LF 反例在兩次安裝均回傳非零、回報目的連結及重疊位置，並保留原連結與完整來源。來源根、兄弟子目錄及頂層重疊仍被拒絕。同層共用、獨立外部目錄及同前綴的獨立外部目錄均正常完成安裝。

以含空白的暫存根目錄重跑同一聚焦區段也通過，確認重疊診斷仍能完整指明位置。

22 套離線測試均 exit 0，包含唯讀目錄、可寫目錄、退役檔保護及本機 handoff。Bash 語法檢查、`git diff --check` 與 OpenSpec 嚴格驗證通過。

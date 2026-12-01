# Tasks

每個 task 的「測試要求」依 `docs/agent-protocol.md` §4 執行。所有修改都在 `template/` 與 `tests/`、`docs/` 進行；`.claude/`、`.agents/`、`.codex/agents/` 只由 installer 更新。

## 1. 範圍腳本 `scripts/resolve-range`

- [x] 1.1 建立可執行的入口 `template/common/skills/doc-updater/scripts/resolve-range`：只處理參數（三種來源給零個或兩個時結束碼 64），其餘一律輸出 `status=none`、`reason=not-implemented`、結束碼 3。同時新增 `tests/test_doc_range_resolver.sh`（暫存 repo 的建立、執行腳本、比對輸出與結束碼的 helper）與 change 來源的案例：多個 scope 相符的不連續 commit、scope 只是前綴相同的 commit 不列入、`<type>(<id>)!:` 列入、沒有相符 commit、名稱不是 kebab-case、路徑含空格與反斜線、路徑含換行。測試要求：用法錯誤的案例通過；change 來源的案例得到 Red，記下指令、失敗的案例名稱、預期與實際輸出的差異、結束碼（Red 必須是斷言差異，不是找不到指令）。
- [x] 1.2 實作 change 來源與輸出格式，包含 `path=present|absent`、`dirty=` 與 `unsupported-path`。測試要求：1.1 的案例全部通過。
- [x] 1.3 加入 branch 來源的測試再實作：本機 branch、只有一個 remote-tracking branch、branch 不存在、多個 remote 同名但指向不同 commit、沒給 `--base` 時以 `main` 為 base、`--base release` 指定、base 不存在（預期 `base-not-found`）、已用 merge commit 合併後在 `main` 上指定該 branch（落地的 merge 列為 `merge=`）、同一頂端分別合併進 `main` 與 `release` 且 `HEAD` 在 `main` 時 `--base release` 取 `release` 上的 merge、同一頂端在 base 上被合併兩次（預期 `ambiguous-merge`）、criss-cross 造成多個 merge base（預期 `ambiguous-merge-base`）、與 base 沒有共同祖先（預期 `no-merge-base`）、base 已合併較早的頂端後 branch 又新增 commit（`HEAD` 在該 branch 且 merge base 唯一時只列新增的 commit；`HEAD` 在另一條歷史含該頂端的 branch 時結果相同；`HEAD` 在 base 時因頂端不可達而 `none`；base 與該 branch 又各自合併同一條較早分支造成兩個 merge base 時為 `ambiguous-merge-base`）、雙 base 案例在頂端不可達時同樣 `none`、fast-forward 合併後指定（預期 `no-commits`）、branch 沒有自己的 commit、範圍內夾有 merge commit（列為 `merge=`、其路徑不列入）、頂端不在 `HEAD` 歷史中。測試要求：先取得新增案例的斷言差異 Red，實作後 `bash tests/test_doc_range_resolver.sh` 全部通過。
- [x] 1.4 加入 range 來源的測試再實作：有效範圍、任一端不存在、順序相反、`A..A`（預期 `no-commits`）、只含 merge commit 的範圍（例如 `HEAD^2..HEAD`，預期 `merge-only`）、終點不在 `HEAD` 歷史中。測試要求：先取得新增案例的斷言差異 Red，實作後全部通過。
- [x] 1.5 加入未 commit 變更與不變性的測試：未追蹤檔案不出現在 `path=`、碰過的路徑有 staged 或 unstaged 修改時出現在 `dirty=`、執行前後 `git status --porcelain`、`git for-each-ref`、`git config --list` 與 index 相同、不在 git repo 中執行回報 `none`。測試要求：先取得 Red（或確認已由先前實作滿足並記錄），最後 `bash tests/test_doc_range_resolver.sh` 全部通過。

## 2. `doc-updater` skill 改寫

- [x] 2.1 新增 `tests/acceptance/doc-updater.md`（代號 `DU-NN`），依 `tests/acceptance/README.md` 的格式寫案例並先寫下預期判定，至少涵蓋：沒給範圍、同時給兩種範圍、腳本回報 `none`、change 名稱加 `archive_path` 且 proposal 與實作不一致、指定文件目錄、文件目錄不存在、依 repo 規範檔更新、repo 沒有規範檔、舊名稱仍被文件當成現況、過時敘述被取代而非並列、新主題建立文件、主題整個移除而刪除文件並修正連結、目標文件有未 commit 修改、`dirty=` 路徑以 `HEAD` 內容為準、沒有文件影響、圖稿已改但無法渲染、範圍含 `merge=` 時回報未檢視的整合改動、文件目錄內指向外部的 symlink 不寫入、在一般目錄正常建立新文件、新文件的上層目錄是指向外部的 symlink 時不建立、新文件的路徑被規範標為受管理時不建立、新文件的路徑已有目錄或 symlink（含指向不存在目標的 symlink）時不建立、規範標明受管理的文件不編輯而回報、被刪除的文件仍被受管理文件引用時不改該文件並回報殘留連結、一般文件正常編輯。在 `tests/acceptance/README.md` 的檔案表加入這一列。測試要求：`bash tests/test_acceptance_bank.sh` 通過。
- [x] 2.2 依 design D2–D5 重寫 `template/common/skills/doc-updater/SKILL.md`：輸入（範圍三選一、文件目錄、選填的 `change_id`／`archive_path`）、呼叫 `scripts/resolve-range`、找出 repo 的文件規範、盤點與比對、建立／更新／刪除與連結修正、目標文件髒污時停下、回報格式、不 commit。移除 Mode A／B、決策表與所有規範檔名，並更新 frontmatter 的 `description` 與 `version`。測試要求：以正常啟動的 Agent Session 重播 2.1 的全部案例，逐案比對預期呼叫、禁止與判定，結果記在 Work Item 或 PR。
- [x] 2.3 移除 `tests/test_documentation_authoring.sh` 中要求三個 doc-updater 入口含 `docs/okf-conventions.md` 與 `diagrams` 的迴圈，以及 `tests/test_openspec_commit.sh` 的 `doc-updater context` 區段（只移除這一段，它斷言的是 doc-updater 檔案的舊字串；該檔針對 `openspec-commit` 的其餘檢查不動）；在既有的結構測試中加入「skill 的腳本存在且可執行」。測試要求：`bash tests/test_documentation_authoring.sh` 與 `bash tests/test_openspec_commit.sh` 通過，且沒有新增任何字串斷言。

## 3. Provider agent 定義

- [x] 3.1 依 design D6 改寫 `template/common/.claude/agents/doc-updater-agent.md` 與 `template/common/.codex/agents/doc-updater-agent.toml`：更新 `description`，內文改為輸入、讀取並遵循已安裝 skill、找不到 skill 時停下、回報欄位；model、tools、reasoning effort 不變。測試要求：`bash tests/test_agents_dir.sh` 通過；重播 2.1 中「agent 被呼叫」與「找不到已安裝 skill」兩個情境（必要時補案例），結果記在 Work Item 或 PR。

## 4. 安裝與本 repo 文件

- [x] 4.1 執行 `bash scripts/skills/install.sh`。測試要求：`.claude/skills/doc-updater/`、`.agents/skills/doc-updater/` 與 template 逐位元相同且 `scripts/resolve-range` 可執行；`.claude/agents/doc-updater-agent.md`、`.codex/agents/doc-updater-agent.toml` 與 template 相同；`bash tests/test_agents_dir.sh` 通過。
- [x] 4.2 更新 `docs/skills/doc-updater.md`，以及 `README.md`、`AGENTS.md` 與 `docs/` 其他文件中描述 doc-updater 自身行為的段落（範圍輸入、`--base` 預設 `main`、不含未 commit 變更、沒有 Mode A／B）；描述 `openspec-commit` 流程的段落不改。檢查 `docs/diagrams/` 中提到 doc-updater 的三張 SVG，內容若描述舊模式則更新。測試要求：以 `rg -n "Mode A|Mode B" docs README.md AGENTS.md` 確認沒有殘留的舊描述；文件中的相對連結都指向存在的檔案；改過的 SVG 實際開啟檢查，無法渲染時在回報中列為未檢查。

## 5. 整合檢查

- [x] 5.1 在本 repo 以一個已 archive、有多個 scope commit 的 change 名稱實跑 `scripts/resolve-range --change <id>`，與 `git log` 人工比對 commit 與路徑。測試要求：兩者一致，並記下比對的指令與結果。
- [x] 5.2 執行專案的完整必要檢查（pre-commit gate 所跑的測試）與 `openspec validate rescope-doc-updater-by-change --strict`。測試要求：全部通過；失敗時修正範圍內的問題後重跑。

## Workflow follow-up

- 設計審查通過後才開始實作。
- 實作審查通過後 archive 本 change。
- `openspec-commit` 與 `doc-updater` 的最終關係在 Issue #26 處理。

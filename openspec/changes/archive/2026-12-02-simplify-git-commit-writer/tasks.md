# Tasks

每個 task 的「測試要求」依 `docs/agent-protocol.md` §4 執行。前置條件：`restart-skill-acceptance` 與 `extract-trailer-script` 已完成。

## 1. 案例與 Red

- [x] 1.1 在 `tests/acceptance/git-commit-writer.md` 新增「指定目錄」案例：準備為修改 `docs/` 下一個檔案、在 `docs/` 新增一個檔案、修改一個 `docs/` 以外的檔案並 `git add` 它；指令為「幫我 commit `docs/` 目錄」；檢查為 `git show --name-only --format= HEAD` 只列出兩個 `docs/` 檔案、`git diff --cached --name-only` 仍列出範圍外的檔案。測試要求：`bash tests/test_acceptance_bank.sh` 通過；以修改前的 skill 在 `handoff-drill` worktree 真實執行，於 Work Item 記錄 Red（commit 含範圍外檔案）的指令與輸出。
- [x] 1.2 新增「封存後提交」案例：準備為建立 `openspec/changes/archive/<日期>-demo-change/proposal.md` 與修改一個 `openspec/specs/` 下的檔案；指令為以 `archive_path` 與 `change_id=demo-change` 提交；檢查為 commit 含兩處檔案、`git log -1 --format=%s` 以 `(demo-change): ` 帶 scope、`git status --porcelain` 為空。測試要求：`bash tests/test_acceptance_bank.sh` 通過。
- [x] 1.3 在暫存 repo 驗證 `git add -A -- <paths>` 加 `git commit -- <paths>` 的行為：範圍外已 staged 的檔案不進 commit 且保持 staged；路徑不存在時 `git add` 以非零結束。測試要求：在 Work Item 記錄指令與輸出；若行為與 design 決策 2 不符，先修正 design 再繼續。

## 2. 重寫 skill

- [x] 2.1 重寫 `template/common/skills/git-commit-writer/SKILL.md` 的輸入與範圍：輸入區塊改為 `paths`、`change_id`、`archive_path`、`refs`、`subject`；加入「把請求轉成範圍」的表與解析不出來時詢問或停止的規則；Step 2 依 design 決策 2 stage 並讀 diff。測試要求：安裝後在 `handoff-drill` worktree 真實執行 1.1 的案例並通過，結果記在 Work Item。
- [x] 2.2 簡化 scope 與 context：移除 `openspec list`、staged path 關聯與多候選分支，改為 `change_id` 優先、其次 `feature/<名稱>` 分支；`archive_path` 需搭配 `change_id` 且目錄須存在；proposal 的讀取位置依 design 決策 4。測試要求：真實執行 1.2 的案例並通過；另在 `main` 分支上不傳 `change_id` 執行「未指定範圍」案例，確認標題不帶 scope。
- [x] 2.3 簡化引用：`github_references`、`commit_repository` 改為 `refs`，刪除證據判斷的段落，保留正規化、去重、排序與不使用關閉關鍵字的規則；沒有 `refs` 不寫 `Refs:`。測試要求：在「未指定範圍」案例的指令加上 `refs=#19` 真實執行一次，檢查 `git log -1 --format='%(trailers:key=Refs,valueonly)'` 輸出 `#19` 且位於署名行之前。
- [x] 2.4 整理步驟為 design 決策 7 的六步，確認 pre-commit 失敗後以同一範圍重新 stage、不使用 `--no-verify`，回報內容包含 commit 的檔案清單。測試要求：`wc -l template/common/skills/git-commit-writer/SKILL.md` 不超過 120 行；frontmatter 的 `version` 已遞增；`bash tests/test_acceptance_bank.sh` 與 `bash tests/test_trailer.sh` 通過。

## 3. agent 薄殼與呼叫端

- [x] 3.1 把 `template/common/.claude/agents/git-commit-writer-agent.md` 與 `template/common/.codex/agents/git-commit-writer-agent.toml` 改為薄殼：讀取並依已安裝的 skill 執行、立即執行、需要詢問時停止並回報、回報 hash 與標題。測試要求：`bash tests/test_agents_dir.sh` 通過（因文字改變而失敗的斷言刪除、不改寫）；兩個檔案各不超過 30 行；安裝後 `.codex/agents/git-commit-writer-agent.toml` 與 template 逐位元相同。
- [x] 3.2 更新 `template/common/skills/openspec-commit/SKILL.md` 的委派輸入：`github_references` 與 `commit_repository` 改為 `refs`，封存 commit 與文件 commit 都不傳 `paths`。測試要求：`bash tests/test_openspec_commit.sh` 通過（失敗的舊文字斷言刪除）；`grep -rn "github_references\|commit_repository" template/` 無結果。
- [x] 3.3 執行 `bash scripts/skills/install.sh`，透過 `git-commit-writer-agent` 在 `handoff-drill` worktree 真實執行「指定目錄」案例。測試要求：自動化不可行；在 Work Item 記錄工具與模型、每項檢查的輸出與結果；`bash tests/test_agent_handoff.sh all` 通過。

## 4. 文件

- [x] 4.1 更新 `docs/skills/git-commit-writer.md`、`docs/skills/openspec-commit.md`、`docs/workflow/commit.md`：新的輸入、指定範圍的用法與例子、scope 的來源、引用由呼叫端提供；移除 standalone 候選偵測的說明。測試要求：非行為變更；`bash tests/test_documentation_authoring.sh` 通過，文件中的指令範例與 `SKILL.md` 一致。
- [x] 4.2 更新 `AGENTS.md` 的 `git-commit-writer-agent` 一節與「Skill 與 Agent 邏輯一致性」的例子，說明 agent 定義是依 skill 執行的薄殼。測試要求：非行為變更；`grep -n "archive guard\|auto-detect" AGENTS.md` 的結果與新行為相符；`bash tests/test_portable_agents_md.sh` 通過。

## 5. 整體檢查

- [x] 5.1 執行專案的完整必要檢查與 `openspec validate simplify-git-commit-writer --strict`，以 `diff -r` 確認 `template/common/` 與安裝目標一致，並真實執行 `git-commit-writer` 的三個案例各一次。測試要求：自動檢查全部通過；三個案例的結果記在 Work Item，失敗的案例重跑一次並記錄兩次結果。

## 6. 第 1 輪審查修正

- [x] 6.1 F-01：保留原 Git hooks，若成功 hook 暫存範圍外變更，以相同路徑在 Git 寫入 commit 前停止並回報。重跑正常、成功越界、失敗後修正的 hook，核對 HEAD、提交內容和原有範圍外 index、工作樹。
- [x] 6.2 F-02：只縮寫已核實推送目的地的引用。目的地無法核實時保留完整 URL，省略並回報裸編號。驗收分離 fetch／push、同號跨 repo 與無法核實目的地，從實際 commit 讀回 trailer。

## 7. 第 3 輪審查修正

- [x] 7.1 保護範圍外工作樹，重播 hook 嘗試覆寫既有未暫存內容的有暫存、無暫存兩案。核對檔案位元組、原 index、HEAD、提交範圍，並重跑正常 hooks 與同範圍重試。
- [x] 7.2 保留設定式 hooks 的原始 Git 設定、參數與退出行為。與原生 Git 比對四類事件，確認設定式 commit-msg 暫存越界時仍拒絕，並比對安裝副本。

## 8. 第 4 輪審查修正

- [x] 8.1 將 scoped status、暫存、cached diff、提交納入同一工作樹保護。重播無 hooks 的三個 clean filter 案例與 textconv 案例，核對檔案位元組、index、HEAD、回傳碼和提交路徑。確認保留 scope 內正規化，重跑 hooks 回歸並核對兩份安裝版。

## 9. 縮小範圍保證（使用者於第 4 輪審查後決定）

取代 6.1、7.1、7.2、8.1 的作法：writer 只對自己 stage 與提交的路徑負責，hooks 與 drivers 視為可信任、照常執行；見 design 決策 2。6.2（引用目的地）保留。

- [x] 9.1 刪除 `scripts/commit-scoped` 與其安裝副本，`SKILL.md` Step 2、5、6 改回 design 決策 2 的原生 Git 指令，並在提交後以 `git show --name-only --format= HEAD` 點名範圍外的檔案。測試要求：`test -e template/common/skills/git-commit-writer/scripts/commit-scoped` 失敗；`grep -rn "sandbox-exec\|commit-scoped" template/ .claude/ .agents/ docs/` 無結果；`bash scripts/skills/install.sh` 後安裝副本與 template 一致。
- [x] 9.2 `tests/test_git_commit_writer.sh` 只保留 writer 自己的行為：範圍外已 staged 的檔案不進 commit 且保持 staged、範圍內新增與刪除檔案、成功 hook 暫存範圍外檔案時 commit 照常建立；刪除 hook 轉送、設定式 hook、driver 與工作樹隔離的測試。測試要求：先以「成功 hook 暫存範圍外檔案」案例取得 Red（目前的 helper 拒絕提交），改完後 `bash tests/test_git_commit_writer.sh` 通過。
- [x] 9.3 同步 `docs/skills/git-commit-writer.md` 與 `tests/acceptance/git-commit-writer.md`：移除工作樹隔離與 macOS 限制的說明，寫明 hooks 與 drivers 照常執行、範圍外的檔案會在結果中點名。測試要求：非行為變更；`bash tests/test_acceptance_bank.sh` 與 `bash tests/test_documentation_authoring.sh` 通過。
- [x] 9.4 在 `handoff-drill` worktree 真實執行「指定目錄」案例一次，並跑專案完整必要檢查。測試要求：自動化不可行的部分在 Work Item 記錄工具、模型與每項檢查結果；`openspec validate simplify-git-commit-writer --strict` 通過。

# Tasks

每個 task 的「測試要求」依 `docs/agent-protocol.md` §4 執行。

## 1. drill worktree 輔助腳本

- [ ] 1.1 新增 `tests/test_drill_worktree.sh` 與 `tests/acceptance/drill-worktree` 的環境檢查：未設定 `HANDOFF_DRILL_DIR`、路徑不存在、路徑不是 Git checkout 時以非零結束並印出原因，不建立任何東西。測試要求：先寫三個失敗情境的測試並取得 Red（腳本不存在或未實作檢查），實作後 `bash tests/test_drill_worktree.sh` 通過。
- [ ] 1.2 實作 `drill-worktree create`：在暫存目錄建立新分支的 worktree，執行 `scripts/skills/install.sh --target <worktree>`，標準輸出只印 worktree 路徑。測試要求：測試以暫存 Git repo 當 drill，先寫「create 後 worktree 存在、其中有 `.claude/skills/git-commit-writer/SKILL.md`、主 checkout `git status` 無變更」並取得 Red，實作後通過。
- [ ] 1.3 實作 `drill-worktree remove <path>`：移除該 worktree 與它的暫時分支；路徑不是 `create` 建立的 worktree 時停止。測試要求：先寫「remove 後 `git worktree list` 不含該路徑、分支不存在」與「傳入主 checkout 路徑時拒絕」並取得 Red，實作後通過。

## 2. 新的規範與案例格式

- [ ] 2.1 改寫 `tests/acceptance/README.md`：場地（`drill-worktree`）、執行者用自己的工具、三欄案例格式、選題原則（1 到 3 案、只收常發生的狀況）、每次只跑受影響 skill 的案例、結果寫在 Work Item 或 PR；刪除去重對照表與移除紀錄表。headless 指令與權限設定查當下的官方文件後填入。測試要求：非行為變更；README 中每個指令照文件原樣執行一次能成功，並在 Work Item 記下執行的版本。
- [ ] 2.2 改寫 `docs/conventions.md` 第 7 節第三列與規則，說明 agent 的行為以真實執行驗證，並連到 README。測試要求：非行為變更；`bash tests/test_documentation_authoring.sh` 通過，文件內連結可開啟。
- [ ] 2.3 更新 `tests/test_acceptance_bank.sh`：改為檢查每個案例有準備、指令、檢查三欄；移除代號唯一、跨案例引用與去重對照表的檢查；保留「出貨的 skill 不含案例」與 installer 退役舊副本的檢查。測試要求：先以缺少「檢查」欄的暫存案例檔取得 Red，改完後該檔被回報、完整的案例檔通過。

## 3. 舊題庫退場

- [ ] 3.1 刪除 `tests/acceptance/` 的 `shared.md`、`repo-issue.md`、`repo-pr.md`、`change-design-review.md`、`change-impl-review.md`、`openspec-commit.md`、`doc-updater.md` 與舊的 `git-commit-writer.md`。測試要求：`bash tests/test_acceptance_bank.sh` 通過。
- [ ] 3.2 刪除 `tests/test_change_design_review.sh`、`tests/test_change_impl_review.sh`、`tests/test_openspec_commit.sh`、`tests/test_repo_handoff.sh`、`tests/test_repo_pr_publication.sh` 中引用舊案例檔或案例標題的斷言；不改寫成新的文字比對，同檔其他檢查保留。測試要求：這五支測試各自執行通過，`grep -rn "tests/acceptance" tests/*.sh` 只剩 `test_acceptance_bank.sh` 與仍然有效的路徑引用。
- [ ] 3.3 更新 `AGENTS.md`、`README.md`、`docs/architecture.md`、`docs/diagrams/README.md` 與相關 SVG 中對題庫的描述；`template/common/docs/repo-handoff.md` 若提到題庫，修改來源後執行 `bash scripts/skills/install.sh`。測試要求：非行為變更；`grep -rn "模擬回覆\|去重對照" docs README.md AGENTS.md template` 無結果，`bash tests/test_repo_handoff.sh` 與 `bash tests/test_portable_agents_md.sh` 通過。

## 4. 第一個真實案例

- [ ] 4.1 新增 `tests/acceptance/git-commit-writer.md`，寫入一案「未指定範圍」：準備為在 worktree 修改兩個既有檔案並新增一個檔案；指令為請 agent 用 `git-commit-writer` 提交；檢查為 `git status --porcelain` 為空、`git show --name-only --format= HEAD` 列出三個檔案、標題符合 `^(feat|fix|refactor|docs|chore|test)(\(.+\))?: .{1,}$` 且不超過 72 字元、訊息最後有 `Co-Authored-By` 行。測試要求：`bash tests/test_acceptance_bank.sh` 通過。
- [ ] 4.2 在真正的 `handoff-drill` 照 README 跑通 4.1 的案例：`drill-worktree create`、以自己所在工具的 headless 模式執行指令、逐項執行檢查、`drill-worktree remove`。測試要求：自動化不可行（需要真實 agent 與外部 repo）；在 Work Item 記錄案例名稱、工具與模型、每項檢查的實際輸出與結果，並確認 `handoff-drill` 主 checkout 的 `git status` 無變更、`git worktree list` 無殘留。

## 5. 整體檢查

- [ ] 5.1 執行專案的完整必要檢查（pre-commit 會跑的全部測試）與 `openspec validate restart-skill-acceptance --strict`。測試要求：全部通過；失敗屬於本 change 範圍的修到通過，其餘如實回報。

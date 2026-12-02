# Tasks

每個 task 的「測試要求」依 `docs/agent-protocol.md` §4 執行。前置條件：`restart-skill-acceptance` 已完成。

## 1. trailer 腳本

- [x] 1.1 新增 `tests/test_trailer.sh` 與 `template/common/skills/git-commit-writer/scripts/trailer`，實作對照表與兩行輸出：`Claude Code`、`Codex` 帶 email，其他工具只有名稱，工具名稱比對不分大小寫。測試要求：先寫這四種輸入的逐位元輸出比對並取得 Red（腳本不存在），實作後 `bash tests/test_trailer.sh` 通過。
- [x] 1.2 實作 model 省略與錯誤處理：沒有 `--model` 或值為空只印一行；沒有 `--tool`、值為空或有未知參數時無標準輸出、結束碼非零。測試要求：先為這五種情況寫測試並取得 Red，實作後通過。
- [x] 1.3 實作 Pi：沒有 `--model` 且 `PI_CODING_AGENT=true` 時用 `PI_MODEL`；`PI_MODEL` 為空時只印一行；不在 Pi 時忽略環境中的 `PI_MODEL`；明確傳入的 `--model` 優先。測試要求：先為這四種情況寫測試並取得 Red，實作後通過。
- [x] 1.4 複製腳本到 `repo-issue/scripts/trailer` 與 `repo-pr/scripts/trailer`，在 `tests/test_trailer.sh` 加入三份逐位元相同與可執行權限的檢查。測試要求：先寫比對並取得 Red（副本不存在），複製後通過；`bash scripts/skills/install.sh` 後 `.claude/skills/*/scripts/trailer` 與 `.agents/skills/*/scripts/trailer` 存在且可執行。

## 2. git-commit-writer 改用腳本

- [x] 2.1 `git-commit-writer/SKILL.md`：`attribution-trailers` 區塊改為引用 `scripts/trailer` 的簡短說明；移除 `tool_name`、`assisting_model` 輸入、Pi root／subagent 與 `Committed-By` 的段落、覆寫範本的段落，以及 Step 1、Step 6 中重複的 model 規則；Step 6 的 commit 範例改為 `Refs:` 後接腳本輸出。測試要求：先在 `tests/acceptance/git-commit-writer.md` 既有案例加上檢查「訊息最後的署名行等於以執行者工具與 model 執行 `scripts/trailer` 的輸出，且沒有 `Committed-By`」；`bash tests/test_acceptance_bank.sh` 通過。因文字改變而失敗的既有斷言刪除、不改寫。
- [x] 2.2 `git-commit-writer-agent.md` 與 `.toml`：移除 Delegated commit record、Repository trailer override 兩節與 `assisting_model` 相關規則，改為以自己的工具與完整 model ID 執行腳本；輸出不再有 `Committed-By`。測試要求：`bash tests/test_agents_dir.sh` 通過（失敗的舊文字斷言刪除）；`.codex/agents/git-commit-writer-agent.toml` 安裝後與 template 逐位元相同。
- [x] 2.3 `openspec-commit/SKILL.md`：commit 步驟不再解析或傳遞 `tool_name`、`assisting_model`，委派輸入只留 archive context 與引用。測試要求：`bash tests/test_openspec_commit.sh` 通過（失敗的舊文字斷言刪除）；`grep -rn "tool_name\|assisting_model" template/common/skills template/common/.claude template/common/.codex` 無結果。
- [x] 2.4 執行 `bash scripts/skills/install.sh` 後，在 `handoff-drill` worktree 真實執行 `git-commit-writer` 的案例兩次：root session 直接用 skill，以及透過 `git-commit-writer-agent`。測試要求：自動化不可行；在 Work Item 記錄兩次的工具與模型、commit 訊息結尾與每項檢查結果，確認委派那次的 `AI-Assisted-By` 是 agent 自己的 model。

## 3. repo-issue 與 repo-pr 改用腳本

- [x] 3.1 `repo-issue/SKILL.md` 與 `repo-pr/SKILL.md`：`attribution-trailers` 區塊換成與 `git-commit-writer` 相同的簡短說明，移除覆寫範本的段落；`repo-pr` 的 `create` commit 步驟改用腳本輸出。測試要求：`tests/test_repo_handoff.sh` 中三份區塊相同的檢查通過；因文字改變而失敗的斷言刪除；`bash tests/test_repo_pr_publication.sh` 通過。
- [x] 3.2 `repo-pr-agent` 與 `repo-issue-agent`（`.md` 與 `.toml`）：移除 `tool`、`model` 輸入與 Caller identity 規則，改為以自己的身分執行腳本；收到已帶 trailer 的內容時換成自己的、只留一組。測試要求：`bash tests/test_agents_dir.sh` 通過；`grep -n "caller-supplied\|Caller identity" template/common/.claude/agents template/common/.codex/agents -r` 無結果。
- [x] 3.3 更新 `repo-issue`、`repo-pr`、`change-design-review`、`change-impl-review` 的 `references/examples.md` 與 `repo-pr/references/approval-records.md` 中的 trailer 範例，移除 `Committed-By` 與覆寫範本的例子。測試要求：非行為變更；`grep -rn "Committed-By\|agent-trailers" template/` 無結果，相關結構測試通過。
- [x] 3.4 新增 `tests/acceptance/repo-issue.md`（一案：建立 Issue，檢查正文以腳本輸出的兩行結尾，結束時關閉該 Issue）與 `tests/acceptance/repo-pr.md`（一案：對既有測試 PR 發一則進度回覆，檢查回覆以兩行 trailer 結尾），並在 `handoff-drill` worktree 真實執行。測試要求：`bash tests/test_acceptance_bank.sh` 通過；自動化不可行的部分在 Work Item 記錄工具與模型、貼文 URL、結尾內容與每項檢查結果，並確認建立的 Issue 已關閉。

## 4. 文件

- [x] 4.1 更新 `AGENTS.md`：移除「署名原則」的「現況尚未符合」註記；改寫 `git-commit-writer-agent`、`repo-issue／repo-pr`、`agent-handoff` 與「Skill 與 Agent 邏輯一致性」各節中關於 root-session model、`Committed-By`、覆寫範本與呼叫端身分的敘述。測試要求：非行為變更；`grep -n "Committed-By\|agent-trailers\|assisting_model\|root-session" AGENTS.md` 只剩「署名原則」中說明不使用 `Committed-By` 的一句；`bash tests/test_portable_agents_md.sh` 通過。
- [x] 4.2 更新 `docs/skills/git-commit-writer.md`、`docs/skills/repo-issue.md`、`docs/skills/agent-handoff.md`、`docs/workflow/commit.md`、`scripts/handoff/README.md`、`README.md`、`docs/README.md`：說明腳本的用法與「誰執行就記誰」，移除覆寫範本、`Committed-By` 與 Pi root／subagent 區分的說明。測試要求：非行為變更；`bash tests/test_documentation_authoring.sh` 通過，文件中的 `trailer` 指令範例照寫執行後輸出與文件一致。

## 5. 整體檢查

- [x] 5.1 執行專案的完整必要檢查與 `openspec validate extract-trailer-script --strict`，並以 `diff -r` 確認 `template/common/` 與 `.claude/`、`.agents/`、`.codex/agents/` 的安裝結果一致。測試要求：全部通過；屬於本 change 範圍的失敗修到通過，其餘如實回報。

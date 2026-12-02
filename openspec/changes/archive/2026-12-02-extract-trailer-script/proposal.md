# Proposal

## Why

署名 trailer 的規則現在以文字寫在 `git-commit-writer`、`repo-issue`、`repo-pr` 三個 skill 各一份逐位元相同的區塊裡（每份約 70 行），另有摘要散在三組 agent 定義中。規則靠 agent 逐條讀懂後照做，內容包含從未有 repo 使用的覆寫範本（`docs/agent-trailers.md`）、區分「呼叫端」與「執行者」兩個身分的 `assisting_model`／`tool_name`／`Committed-By`，以及 Pi root 與 subagent 的特例。

兩行固定格式的輸出不需要這麼多規則。把機械的部分交給一支測試過的腳本，並把身分簡化成「誰執行就記誰」，三個 skill 的署名說明可以各縮成幾行。

## What Changes

- 新增 `trailer` 腳本，隨 `git-commit-writer`、`repo-issue`、`repo-pr` 各附一份逐位元相同的副本。`trailer --tool "Claude Code" --model "Claude Opus 5.5"` 印出：

  ```text
  Co-Authored-By: Claude Code <noreply@anthropic.com>
  AI-Assisted-By: Claude Opus 5.5
  ```

  工具對 email 的對照、未知工具不帶 email、沒有 model 就不印第二行，都由腳本決定。
- **BREAKING** 署名改為記錄實際執行寫入的 agent：`Co-Authored-By` 是它的工具，`AI-Assisted-By` 是它的 model。由 subagent 執行時記錄 subagent 自己，不再記錄呼叫端。commit、Issue、PR 同一規則。
- **BREAKING** 移除 `Committed-By` trailer。
- **BREAKING** 移除 `git-commit-writer` 的 `tool_name`、`assisting_model` 輸入，以及 `repo-pr-agent`、`repo-issue-agent` 的 `tool`、`model` 輸入；`openspec-commit` 不再解析或傳遞這些值。
- **BREAKING** 移除 `docs/agent-trailers.md` 覆寫機制。既有的檔案會被忽略，installer 不處理它。
- Pi 的 root／subagent 區分消失：沒有傳 `--model` 且在 Pi 中執行時，腳本讀該 session 自己的 `PI_MODEL`。
- 三個 skill 的 `attribution-trailers` 區塊由規則條文改為「呼叫腳本、把輸出原樣接在結尾」的簡短說明；三份相同的檢查改為比對腳本。
- 依新的測試規範，為 `repo-issue`、`repo-pr` 各寫第一個真實案例，並重跑 `git-commit-writer` 的案例。

不變的部分：人類自己寫、自己發的內容不加 trailer；trailer 不含 session ID、機器、路徑或憑證；`Refs:` 的規則與位置；更新既有 PR 說明時只替換既有結尾 trailer 的規則。

前置條件：`restart-skill-acceptance` 已完成（本 change 的行為驗證依它的規範進行）。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `attribution-trailers`: 署名由隨附腳本產生；記錄執行寫入的 agent；移除覆寫機制的七條需求；一致性檢查的對象改為腳本。
- `git-commit-writer`: 移除身分輸入、Pi root／subagent 區分與 `Committed-By` 的需求；署名改為執行者自己。
- `openspec-commit`: commit 步驟不再解析或傳遞工具與 model；移除 coordinator 的署名解析需求。
- `github-pr`: 委派的 PR 操作記錄執行貼文的 agent；`create` 的 commit 不再有覆寫與 `Committed-By`。
- `github-issue`: 委派的 Issue 操作記錄執行貼文的 agent。
- `github-change-handoff`: 貼文的來源紀錄由「root session 的 model」改為「貼文 agent 的 model」，範例依腳本署名。
- `agent-handoff-records`: 角色的 PR 回覆使用腳本產生的署名，忽略既有的覆寫檔。

## Impact

- Skills：`template/common/skills/{git-commit-writer,repo-issue,repo-pr}/SKILL.md` 與各自新增的 `scripts/trailer`；`openspec-commit/SKILL.md`；五個 skill 的 `references/examples.md` 與 `repo-pr/references/approval-records.md` 中的範例。
- Agents：`template/common/.claude/agents/` 與 `template/common/.codex/agents/` 下的 `git-commit-writer-agent`、`repo-pr-agent`、`repo-issue-agent`。
- 測試：新增 `tests/test_trailer.sh`；`tests/test_repo_handoff.sh`、`tests/test_agents_dir.sh`、`tests/test_openspec_commit.sh`、`tests/test_repo_pr_publication.sh` 中比對舊署名文字的斷言刪除。
- 文件：`AGENTS.md`（含移除「現況尚未符合」的註記）、`README.md`、`docs/skills/{git-commit-writer,repo-issue,agent-handoff}.md`、`docs/workflow/commit.md`、`scripts/handoff/README.md`。
- 行為影響：由輕量 model 的 agent 代為 commit 或貼文時，`AI-Assisted-By` 會是該 agent 的 model（例如 haiku），不是呼叫端對話使用的 model。既有 commit 與貼文不改寫。
- 已安裝本專案 skill 的 repo 在重跑 installer 後套用新行為；交接迴圈 runtime 不傳遞身分輸入，不需同步升級。

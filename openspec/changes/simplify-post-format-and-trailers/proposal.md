# Proposal

## Why

`github-issue` 和 `github-pr` 是照「工作交接」設計的：每則貼文開頭有 Handoff 區塊（branch、Change、Work Item、依賴），結尾有 Author 區塊
（工具、model、兩種 Session ID、委派貼文的 `Posted-By`），`change-review` 再從 Author 裡的 Session ID 找本機的實作者 Session 交回修正。
使用者確認這個定位是錯的：Issue 是工作佇列，Issue 和 PR 要回到本來的用途，讓任何人或 Agent 讀了就能接手，不需要追蹤是哪個 Session 寫的。

交接欄位帶來三個實際問題：

- 兩個 skill 分別是 667 行與 910 行，其中 Handoff、Author、Session 查找、代發與舊格式相容的規則占了很大一部分，每次呼叫都載入。
- 署名規則有三份而且不一致：commit 的 `Co-Authored-By` 帶 provider email，Issue 和 PR 明文不帶；想調整格式的 repo 沒有地方設定。
- 貼文裡重複 GitHub 本來就顯示的資訊（PR 的 head branch、Issue 與 PR 的交叉引用）。

這是把 Issue／PR skill 改為佇列導向的三個 change 中的第一個，只做刪除與簡化。平台中立化（改名、指令抽層、推斷 repo、回讀分級）
和工作佇列本身（label、assignee、認領、原生相依、`Closes`）是後續兩個 change，不在這次範圍。

## What Changes

- **署名改為兩行 trailer，commit、Issue、PR 共用同一份規則。** Agent 寫入的內容結尾都是
  `Co-Authored-By: <工具> <email>` 與 `AI-Assisted-By: <model>`（例：`Co-Authored-By: Claude Code <noreply@anthropic.com>`、
  `AI-Assisted-By: Claude Opus 5.5`）。email 沿用 commit 現有的已驗證對應表，未知工具只寫名稱；model 不明時省略該行並回報。
- **repo 可以覆寫 trailer 格式。** 內建預設寫在 skill 裡；repo 內有 `docs/agent-trailers.md` 時改用它的範本。覆寫檔進 git、由該 repo 自己維護，
  installer 不建立也不覆寫。這一版的覆寫只能做三件事：調整行的順序、決定 `Co-Authored-By` 帶不帶 email、加上固定文字的行。
  兩行署名必須保留且不得寫死值；不支援其他佔位符，也不能加回 Session ID、`Posted-By` 或 `Refs`、`Committed-By` 這類另有規則的行（key 不分大小寫）；固定文字不得含本機路徑、hostname、credential。
  不合格的範本視為無效，改用內建預設並回報，寫入照常完成。覆寫只對該 checkout 自己的 repo 生效。
- **BREAKING** Issue 和 PR 貼文不再有 `## Author` 區塊。移除 `SESSION-ID`、`XIRP-SESSION-ID`、`Posted-By`、「原報告作者」代發規則，
  以及查找 Session ID 的步驟。人類直接發文仍然不加 trailer。
- **BREAKING** Issue 和 PR 貼文不再有 `## Handoff` 區塊，也不再寫 `branch`、`work-item`、`issue`、`pull-request`、`depends-on` 各行。
  - 已確認的 OpenSpec Change 寫成 `## References` 裡的一行 `- OpenSpec change: <id>`，選填；Issue 建立時通常沒有，就不寫。
  - PR 直接處理的 Issue 寫成 `- Refs #N`；依賴寫在 `## Dependencies`，仍要說明解除條件。其他提及一律視為背景。
  - 讀取關聯的流程（`change-review`、`openspec-commit`、`git-commit-writer`、Issue 與 PR 的查找）改讀這兩種行，並繼續接受舊貼文 Handoff 區塊的
    `openspec-change`、`issue`、`pull-request`。
  - 這次不解禁 `Closes`／`Fixes`，也不改用 GitHub 原生相依，兩者留給佇列的 change。
- **Checkpoint 不再是獨立的貼文類型。** 暫停或轉交時需要的現況摘要，改由一般進度留言承擔；摘要該有的內容與「接手者要對照之後的事件與目前版本」的要求都保留。Closure 保留。
- **批准紀錄不再記 Session。** 新的設計批准事件的 `recorded_by` 只寫記錄的工具，其餘欄位（來源、範圍、版本、時間、取代關係）不變；舊事件照原樣有效。
- **更新既有的 PR 說明時不轉換格式。** 舊的 Handoff 與 Author 區塊保持逐位元不變，只改被授權的段落，新確認的關聯加在 References。update 只會替換既有的結尾 trailer，從不新增。
- **找既有 PR 的條件不變。** 移除的只有貼文裡的 `branch` 行；base、完整的 head 與工作關聯仍然都要核對。
- **本地審查報告與 PR 回覆用同一份版面。** 結尾是 trailer，不再要求 Handoff、Author 與 Session ID；Work Item 規範要求的欄位保留。
- **BREAKING** `change-review` 不再從貼文找實作者，也不再主動通知實作者 Session。審查結果留在 PR 上（或本地報告）。
  啟用交接迴圈時仍由 hook 轉交；沒有迴圈時，只有使用者明確指定接收結果的 Session 才送出一則本機訊息，任何結論都送，通過時不要求修正。
- **不再提供 `handoff-author` 腳本與 `author_file` 參數。** 它的用途是讓 shell 代抄 Session ID，Session ID 移除後不再需要；
  交接迴圈的角色 prompt 改為告知該角色啟動時的工具與範本 model，實際的 trailer 仍依寫入當下的共用規則決定。
  runtime（使用者層）與 skill（專案層）要一起升級，只支援兩層同版；升級前先完成或結束進行中的迴圈。專案 installer 發現 runtime 過舊或有進行中的迴圈時提出警告；已安裝的舊腳本不刪除。
- **委派貼文只帶呼叫端的兩行 trailer。** `github-issue-agent`、`github-pr-agent` 照抄呼叫端提供的工具與 model，不加自己的紀錄。
  commit 的 `Committed-By` 不在這次範圍，維持現狀。
- **既有貼文不改寫。** 舊貼文的 Handoff 與 Author 區塊照原樣讀取，其中已確認的 Change 仍可用來辨識同一件工作；
  詳細的舊欄位解讀規則（`null`、`方式`、`人類` 等）移除。

驗收條件：

- 用新版 skill 建立的 Issue、PR 說明與每一種回覆，都沒有 `## Handoff`、`## Author`、Session ID 或 `Posted-By`，結尾是兩行 trailer。
- 三個 skill（`git-commit-writer`、`github-issue`、`github-pr`）裡的 trailer 規則逐位元相同，測試會比對。
- repo 有合格的 `docs/agent-trailers.md` 時，commit（含 `github-pr create` 自己做的 commit）與貼文都照它的範本寫；範本不合格時改用預設並回報。
- 從 Issue、Change 或 PR 啟動的審查與完成流程，對新格式與舊格式的貼文都能找到同一個 Change 與直接處理的 Issue。
- 對同一個 Change 重複執行 Issue create，仍回傳既有 Issue，不建立第二張。
- `change-review` 在沒有交接迴圈、使用者也沒指定對象時，不送出任何 Session 訊息。
- `bash tests/test_github_handoff.sh`、`tests/test_change_review.sh`、`tests/test_openspec_commit.sh`、`tests/test_agents_dir.sh`、
  `tests/test_github_pr_publication.sh`、`tests/test_acceptance_bank.sh`、`tests/test_agent_handoff.sh all` 全部通過；受影響的驗收案例離線重播結果與預期一致。

這次不涉及 Hook 腳本的行為；交接迴圈的 Stop hook 只改角色 prompt 的文字。

## Capabilities

### New Capabilities

- `attribution-trailers`: Agent 寫入 commit、Issue、PR 時共用的署名 trailer——預設的兩行格式、工具對應 email 的規則、repo 內的覆寫範本，以及各 skill 持有相同規則的要求。

### Modified Capabilities

- `github-issue`: 貼文不再有 Handoff 與 Author 區塊；關聯改為選填的 References 行；Checkpoint 併入進度留言；委派貼文不加 `Posted-By`。
- `github-pr`: 同上；移除 Session ID 的寫入、查找與讀取規則，以及 `Posted-By` 相關規則。
- `github-change-handoff`: 共同外框改為「內容加 Next actions 加 trailer」；出處紀錄只留工具與 model；新增關聯的統一寫法與舊格式的讀取；Checkpoint 要求改為「暫停與轉交的摘要」；新批准紀錄不帶 Session；Review 回覆不再帶 Session。
- `change-review`: 移除從 Author 辨識實作者與主動通知的要求；結果只送給使用者指定的 Session；從 Issue 解析 Change 時讀新舊兩種關聯。
- `git-commit-writer`: trailer 可被 repo 的覆寫範本調整；`Committed-By` 接在署名各行之後。
- `agent-handoff-records`: 移除 `handoff-author` 的要求；角色 prompt 改為提供啟動時的工具與 model；專案 installer 對過舊的 runtime 提出警告。
- `openspec-commit`: 委派 Closure 的出處只記完成 Session 的工具與 model。

## Impact

- **Skill 來源**（都在 `template/common/skills/`）：`github-issue`、`github-pr`、`change-review`、`git-commit-writer`、`openspec-commit`、`agent-handoff`，
  包含各自的 `references/examples.md`。
- **Agent 定義**：`template/common/.claude/agents/` 與 `template/common/.codex/agents/` 的 `github-issue-agent`、`github-pr-agent`、`git-commit-writer-agent`。
- **交接迴圈**：`scripts/handoff/lib/handoff.sh` 的角色 prompt、`template/common/skills/agent-handoff/scripts/handoff-author`（從 template 刪除）、`roles.example.yaml` 的註解。
- **安裝腳本**：`scripts/skills/install.sh` 新增對過舊 handoff runtime 的警告。
- **測試與題庫**：`tests/test_github_handoff.sh`、`tests/test_change_review.sh`、`tests/test_openspec_commit.sh`、`tests/test_agents_dir.sh`、
  `tests/handoff/{skill,start,route,pi}.sh`、`tests/acceptance/` 的六份題庫。
- **文件**：`template/common/docs/github-handoff.md`、`docs/skills/`、`docs/workflow/local-development.md`、`scripts/handoff/README.md`、`AGENTS.md`、相關 SVG。
- **已安裝的 repo**：升級順序是先重跑 `scripts/handoff/install.sh`（使用者層的 runtime），再重跑 `scripts/skills/install.sh`（專案層的 skill）。之後新貼文改用新格式；舊貼文不動。
  已有 `.agent-handoff/roles.yaml` 的 repo 不用改，因為角色 prompt 的署名指示由 runtime 產生，不在該檔案裡。
- **不影響**：commit 的 `Committed-By`、交件單（`.agent-handoff/*.yaml`）的欄位、迴圈的路由、Work Item 規範。

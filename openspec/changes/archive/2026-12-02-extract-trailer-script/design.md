# Design

## Context

動機見 proposal.md。現況：

- `git-commit-writer`、`repo-issue`、`repo-pr` 的 `SKILL.md` 各有一段 `<!-- attribution-trailers:start -->` 到 `end` 的區塊，三份逐位元相同，`tests/test_repo_handoff.sh` 以 `trailer_of()` 取出後比對。
- `repo-issue` 與 `repo-pr` 已各附一份逐位元相同的 `scripts/resolve-repo`，`SKILL.md` 以「`scripts/resolve-repo`（在本 skill 自己的目錄）」的方式引用。這是隨 skill 出貨腳本的既有做法。
- 身分目前分兩層：`Co-Authored-By`／`AI-Assisted-By` 記 root session，`Committed-By` 記實際執行 commit 的委派 agent；`repo-pr-agent`、`repo-issue-agent` 則以呼叫端傳入的 `tool`、`model` 署名，不記錄自己。
- `AGENTS.md` 的「署名原則」一節已記下新的方向，並註明現況尚未符合。

## Goals / Non-Goals

**Goals:**

- 署名格式只有一個實作（腳本），三個 skill 用同一句話引用它。
- 一個身分：執行寫入的 agent。
- 三個 skill 與三組 agent 定義中的署名說明各縮到幾行。

**Non-Goals:**

- 不改 `Refs:` 的規則、位置與判斷依據。
- 不改 `git-commit-writer` 的 staging 範圍、OpenSpec context 偵測或 agent 檔的整體結構；那是 `simplify-git-commit-writer` 的範圍。本 change 只動其中與署名有關的段落。
- 不改寫既有 commit 與貼文。
- 不由腳本偵測目前是哪個工具；工具名稱由呼叫它的 agent 傳入。
- 不提供新的自訂格式機制取代覆寫範本。

## Decisions

### 1. 腳本介面

```text
trailer --tool <工具名稱> [--model <model 名稱>]
```

| 情況 | 輸出 | 結束碼 |
|---|---|---|
| `--tool "Claude Code" --model X` | `Co-Authored-By: Claude Code <noreply@anthropic.com>`、`AI-Assisted-By: X` | 0 |
| `--tool Codex --model X` | `Co-Authored-By: Codex <noreply@openai.com>`、`AI-Assisted-By: X` | 0 |
| 其他工具 | `Co-Authored-By: <工具>`（不帶 email）、`AI-Assisted-By: X` | 0 |
| 沒有 `--model` 或值為空 | 只有 `Co-Authored-By` 一行 | 0 |
| 沒有 `--tool` 或值為空 | 無輸出，錯誤訊息到 stderr | 非零 |
| 未知的參數 | 無輸出，錯誤訊息到 stderr | 非零 |

標準輸出只有 trailer 行，讓 agent 可以原樣接在訊息結尾。工具名稱比對對照表時不分大小寫，輸出用對照表的標準寫法。

Bash 實作，遵循 `docs/conventions.md`，不依賴 `jq` 等外部工具。

### 2. 腳本放在每個 skill 自己的 `scripts/` 下

三份副本：`template/common/skills/{git-commit-writer,repo-issue,repo-pr}/scripts/trailer`，由測試比對逐位元相同。

替代方案：安裝到單一共用位置。skill 就不再自足，目標 repo 只安裝其中一個 skill 時會找不到腳本，也與 `resolve-repo` 的既有做法不一致。

### 3. Pi 的 model 由腳本讀取

沒有 `--model` 且 `PI_CODING_AGENT=true` 時，腳本以 `PI_MODEL` 作為 model；`PI_MODEL` 為空則視為未知。不看 `PI_SUBAGENT_PARENT_SESSION`，因為 root 與 subagent 現在同一規則：`PI_MODEL` 就是該 session 自己的 model。

不在 Pi（沒有 `PI_CODING_AGENT=true`）時，即使環境裡有 `PI_MODEL` 也不使用。

替代方案：在三個 skill 各寫一句「在 Pi 中把 `$PI_MODEL` 傳給 `--model`」。那是同一條機械規則的三份文字副本，放進腳本只多一個條件判斷，且能被測試。

替代方案：完全移除 Pi 的 model 紀錄。Pi 不在 prompt 中告知 model，移除後 Pi 的 commit 會失去 `AI-Assisted-By`，是使用者沒有要求的功能退步。

### 4. 身分規則：執行寫入的 agent 傳入自己的工具與 model

- skill 中的說明固定為：執行 `scripts/trailer`，`--tool` 是你正在執行的工具，`--model` 是你自己的 model；不知道 model 就不傳 `--model` 並在結果中回報；把輸出原樣接在結尾。
- 以別名定義 model 的 agent（例如 Claude agent 的 `model: haiku`）使用 runtime context 中的完整 model ID，不用別名。這一句保留在 skill 說明中。
- `git-commit-writer` 移除 `tool_name`、`assisting_model` 輸入；`repo-pr-agent`、`repo-issue-agent` 移除 `tool`、`model` 輸入與「缺 tool 不寫入」的規則。呼叫端仍傳入時忽略。
- 委派的貼文 agent 收到已帶 trailer 的內容時，換成自己的 trailer，只留一組。

### 5. 區塊標記保留，內容換成腳本說明

三個 `SKILL.md` 保留 `attribution-trailers:start`／`end` 標記與其中的簡短說明（約十行以內），讓三份說明仍然可以整段比對。區塊內保留兩條無法交給腳本的規則：人類自己寫、自己發的內容不加 trailer；trailer 不累加前幾輪的署名。

`git-commit-writer` 中重複敘述 model 規則的段落（Optional input、Step 1 的 Attribution context、Step 6）刪到只剩一處引用。

### 6. 移除覆寫機制不留相容層

skill 不再讀 `docs/agent-trailers.md`。installer 原本就不建立、不修改它，所以不需要退役邏輯；目標 repo 若有此檔，留在原處且不生效。

### 7. 規格標題沿用

`openspec-commit` 的需求「Commit delegation carries the archive and attribution context」標題沿用以便以 MODIFIED 表達，內容改為只傳 archive context。標題更名留給之後整理規格時處理。

### TDD 策略與測試邊界

- **腳本（自動）**：`tests/test_trailer.sh`，test-first，逐列涵蓋決策 1 的表格、決策 3 的 Pi 情境（在 Pi、不在 Pi 但有 `PI_MODEL`、`PI_MODEL` 為空），以及三份副本逐位元相同。
- **結構（自動）**：三個 `SKILL.md` 的 `attribution-trailers` 區塊相同；各 skill 的 `scripts/trailer` 存在、可執行並被 installer 安裝到 `.claude/skills/` 與 `.agents/skills/`。
- **舊的文字斷言**：因署名文字改變而失敗的斷言直接刪除，不改寫（`docs/conventions.md` 第 7 節）。
- **Agent 行為（真實執行）**：依 `restart-skill-acceptance` 的規範，在 `handoff-drill` worktree 執行：`git-commit-writer` 既有案例加上「最後兩行等於 `scripts/trailer` 以執行者身分產生的輸出、沒有 `Committed-By`」；`repo-issue` 與 `repo-pr` 各一個新案例，檢查貼文結尾的 trailer 並在結束時關閉建立的 Issue／PR。結果記在 Work Item。

## Risks / Trade-offs

- [委派給輕量 model 時，commit 與貼文顯示的是輕量 model，看不出主要對話用的 model] → 這是已確認的語意；`AGENTS.md` 的署名原則與 `docs/skills/git-commit-writer.md` 明確寫出。
- [agent 不知道自己的 model 或傳入別名] → 腳本無法判斷真偽；skill 說明要求用 runtime 的完整 ID，不知道就省略，真實案例的檢查包含這一行。
- [三份腳本副本可能被單獨修改] → 測試比對逐位元相同，pre-commit 會擋下。
- [刪除大量文字斷言後，`test_repo_handoff.sh` 對署名的保護來自腳本測試與真實案例，而非逐句比對] → 這是 `docs/conventions.md` 既定方向；腳本測試覆蓋格式的全部決策。
- [已安裝舊版 skill 的 repo 與新版 agent 定義混用] → skill 與 agent 由同一次 `install.sh` 一起更新；`AGENTS.md` 提醒重跑 installer。

## Migration Plan

1. 先落腳本與其測試，三個 skill 尚未引用時不影響現有行為。
2. 逐一把 skill 與對應 agent 定義改為引用腳本，每改完一個 skill 就執行受影響的測試。
3. 更新 `openspec-commit` 的委派輸入。
4. 執行 `bash scripts/skills/install.sh` 更新本 repo 的安裝目標，跑真實案例。

回退：還原本 change 的 commit 後重跑 installer。期間產生的 commit 與貼文保留新格式，不需處理。

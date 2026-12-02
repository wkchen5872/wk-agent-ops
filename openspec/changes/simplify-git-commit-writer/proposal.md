# Proposal

## Why

`git-commit-writer` 的目的只有兩個：確認要 commit 的範圍，以及產生符合規範的 commit 訊息。現況與這兩個目的有落差：

- 範圍只有一種：一律 `git add -A`。「幫我 commit `docs/` 目錄」會把整個工作區都提交。
- skill 與兩份 agent 定義（Claude `.md`、Codex `.toml`）各自重寫一遍相同的七個步驟，改一處要改三處。
- writer 自己從分支、`openspec list` 與 staged path 推導 OpenSpec context 的候選集合，還要處理多個候選；實際上呼叫端都已經知道是哪個 change。
- GitHub 引用帶著約 40 行「什麼證據才算確認」的規則，但判斷依據在呼叫端讀過的貼文裡，不在 writer。

## What Changes

- 新增選用輸入 `paths`：指定時只 stage 並提交這些路徑的變更，其餘變更留在工作區；未指定時維持提交全部變更。
- 使用者以自然語言指定範圍時（某個目錄、某個 change、剛剛修改的檔案、更新的 skills），執行 skill 的 session 先解析成路徑；解析不出來就詢問，不改為提交全部。
- **BREAKING** `change_id` 可以單獨傳入（提交未封存 change 的內容時使用）；`archive_path` 仍需搭配 `change_id`，並在 staging 前確認目錄存在。
- **BREAKING** 移除 standalone 的候選集合偵測：不再讀 `openspec list`、不再從 staged path 推導 change，也不再有「多個候選」的分支。沒有 `change_id` 時，分支恰為 `feature/<名稱>` 就以該名稱為 scope，否則不帶 scope。
- **BREAKING** `github_references`（URL 加 evidence）與 `commit_repository` 改為 `refs`：呼叫端傳入已確認的 Issue／PR，writer 只負責正規化並寫成一行 `Refs:`；沒有傳就不寫，writer 不自行判斷關聯。
- `git-commit-writer-agent` 的 Claude 與 Codex 定義改為薄殼：讀取並依已安裝的 `git-commit-writer` skill 執行，不再重寫步驟。
- `openspec-commit` 的委派輸入改用 `refs`；封存 commit 與文件 commit 都不傳 `paths`。
- 補上兩個真實案例：指定目錄、封存後提交。

不變的部分：Conventional Commits 的 type 與訊息格式、`subject` 輸入、不經確認直接提交、pre-commit 失敗時修正後重試且不使用 `--no-verify`、`Refs:` 的正規化與不使用關閉關鍵字、署名（由 `extract-trailer-script` 定義）。

前置條件：`restart-skill-acceptance` 與 `extract-trailer-script` 已完成。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `git-commit-writer`: 新增以 `paths` 限定 commit 範圍；scope 的來源簡化為 `change_id` 或 feature 分支名稱；staging 依範圍進行；引用由呼叫端提供，writer 不判斷證據。

## Impact

- Skills：`template/common/skills/git-commit-writer/SKILL.md`（重寫步驟，預期由約 390 行降到 120 行以內）；`template/common/skills/openspec-commit/SKILL.md` 的委派輸入。
- Agents：`template/common/.claude/agents/git-commit-writer-agent.md`、`template/common/.codex/agents/git-commit-writer-agent.toml`（各約 20 行）。
- 測試：`tests/acceptance/git-commit-writer.md` 新增兩案；`tests/test_agents_dir.sh`、`tests/test_openspec_commit.sh` 中因文字改變而失敗的斷言刪除。
- 文件：`AGENTS.md`、`docs/skills/git-commit-writer.md`、`docs/skills/openspec-commit.md`、`docs/workflow/commit.md`。
- 呼叫端：`openspec-commit`（改傳 `refs`）；交接迴圈的實作者範本只使用 `subject`，不受影響。`repo-pr create` 自己執行 commit，不經過 writer，不受影響。
- 行為影響：在 `feature/<名稱>` 分支上 standalone 提交時一律帶該名稱為 scope，即使提交的檔案與該 change 無關；不在 feature 分支且沒有 `change_id` 時不帶 scope。

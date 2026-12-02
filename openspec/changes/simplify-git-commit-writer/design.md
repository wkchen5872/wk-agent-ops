# Design

## Context

動機見 proposal.md。本 change 在 `extract-trailer-script` 之後進行，屆時署名已是一行腳本呼叫，`tool_name`、`assisting_model`、`Committed-By` 與覆寫範本都已移除。剩下的 `SKILL.md` 內容是：選用輸入、GitHub 引用規則、七個步驟。

呼叫端現況：

- `openspec-commit`：封存後傳 `archive_path`、`change_id` 與 `github_references`，要求工作區在開始前是乾淨的，所以「提交全部」正好等於封存目錄加上同步後的 `openspec/specs/`。
- 交接迴圈的實作者範本：以 `/git-commit-writer` 提交並傳 `subject`。
- 使用者直接呼叫：以自然語言描述要提交什麼。
- `repo-pr create` 自己執行 `git commit ... -- <pr-paths>`，不經過 writer。

## Goals / Non-Goals

**Goals:**

- writer 的步驟只剩：決定範圍、stage、寫訊息、commit、回報。
- 步驟只寫在 `SKILL.md` 一處。
- 指定範圍時，範圍外的變更（包含已經 staged 的）不會進入 commit。

**Non-Goals:**

- 不改 commit type 的判斷、訊息格式、`subject` 輸入與署名。
- 不改 `Refs:` 的正規化規則（同 repo 用 `#N`、其他用完整 URL、去重、排序、不用關閉關鍵字）。
- 不把範圍解析或引用正規化寫成腳本。
- 不改 `repo-pr create` 的 commit 步驟。
- 不處理把一批變更拆成多個 commit；一次呼叫產生一個 commit。

## Decisions

### 1. 輸入

```text
paths=<選用；一個或多個路徑>
change_id=<選用；作為 scope>
archive_path=<選用；需搭配 change_id，staging 前確認存在>
refs=<選用；#N 或 Issue／PR URL，可多個>
subject=<選用；原樣作為標題>
```

沿用既有的 `change_id`、`archive_path` 名稱，`openspec-commit` 只需要改引用那一項。

### 2. 範圍：先 add 再以路徑限定 commit

```bash
# 有 paths
git add -A -- <paths>
git diff --cached --quiet -- <paths> && { echo "Nothing to commit"; exit 0; }
git commit --cleanup=verbatim -m "<message>" -- <paths>

# 沒有 paths
git add -A
git diff --cached --quiet && { echo "Nothing to commit"; exit 0; }
git commit --cleanup=verbatim -m "<message>"
```

`git add -A -- <paths>` 讓新增與刪除的檔案進入 index；`git commit -- <paths>` 只提交這些路徑，所以範圍外原本已 staged 的變更不會被帶進去，也不會被取消 staging。讀取 diff 以產生訊息時同樣加上 `-- <paths>`。

替代方案：只做 `git add -- <paths>` 後直接 `git commit`。範圍外已 staged 的變更會一起被提交，違反「只提交指定範圍」。

替代方案：先 `git stash` 範圍外的變更。多一個會失敗且需要還原的步驟，沒有必要。

pre-commit 失敗後的重試以同一組路徑重新 stage。路徑不存在時 `git add` 會回報錯誤，writer 停止並回報該路徑。

### 3. 自然語言範圍由執行 skill 的 session 解析

`SKILL.md` 開頭用一張短表說明如何把請求轉成 `paths`：

| 請求 | paths | change_id |
|---|---|---|
| 沒有指定 | 不傳 | 依決策 4 |
| 某個目錄或檔案 | 該路徑 | 依決策 4 |
| 未封存的 change | `openspec/changes/<id>/` | `<id>` |
| 已封存的 change（由 `openspec-commit`） | 不傳 | `<id>`，並帶 `archive_path` |
| 剛剛修改的範圍 | 本 session 編輯過的檔案 | 依決策 4 |
| 更新的 skills／agent 設定 | 有變更的 `template/`、`.claude/`、`.agents/`、`.codex/agents/` 等安裝目錄 | 依決策 4 |

解析不出來時詢問使用者；不能詢問時停止並回報。不退回「提交全部」。

封存不傳 `paths`：封存的 commit 除了 archive 目錄還有同步後的 `openspec/specs/`，`openspec-commit` 以「開始前工作區乾淨」保證「全部變更」就是正確範圍。

「剛剛修改的範圍」只有執行工作的 session 知道，所以由它解析成路徑後才交給 writer；被委派的 commit agent 只收路徑，不猜。

### 4. scope 的來源只有兩個

1. 有 `change_id` 就用它。
2. 否則分支恰為 `feature/<名稱>` 就用 `<名稱>`。
3. 都沒有就不帶 scope。

讀 proposal 取得意圖：有 `archive_path` 讀 `<archive_path>/proposal.md`；否則 `openspec/changes/<scope>/proposal.md` 存在就讀；不存在就只看 diff。

移除的行為：`openspec list --json`、由 staged path 關聯 active change 或 archive、多個候選時詢問或停止。

替代方案：保留由 staged path 推導 change。這是候選集合邏輯存在的原因，而實際的呼叫端（`openspec-commit`、使用者指定 change）都會明確傳入 `change_id`；本 repo 的開發流程在 `feature/<change-id>` 分支上進行，分支名稱已涵蓋 standalone 的情況。

### 5. 引用由呼叫端決定，writer 只排版

`refs` 的每個值是 `#N` 或完整的 Issue／PR URL。writer 以 `git remote get-url origin` 判斷 URL 是否屬於本 repo：是就寫成 `#N`，否則保留 URL；之後照既有規則去重與排序。不是 `#N` 也不是 Issue／PR URL 的值略過並回報。

移除 `commit_repository` 輸入與 `evidence` 欄位。哪些 Issue 算直接處理的判斷留在 `openspec-commit`（它的 `SKILL.md` 已有這段規則）與 `repo-pr`。

`origin` 不存在或無法解析時：`#N` 原樣保留，URL 原樣保留，不做轉換。

### 6. agent 定義改為薄殼

`git-commit-writer-agent.md` 與 `.toml` 的內容縮為：

- frontmatter（名稱、說明、model、工具）不變。
- 讀取已安裝的 `git-commit-writer` skill（`.claude/skills/` 或 `.agents/skills/`）並完整依它執行。
- 立即執行，不詢問；沒有互動工具，需要詢問的情況改為停止並回報給呼叫端。
- 結果回報 commit hash 與標題。

這與 `repo-pr-agent`、`doc-updater-agent` 的既有寫法一致。

### 7. `SKILL.md` 的結構

```
選用輸入（一個區塊）
把請求轉成範圍（決策 3 的表）
Step 1  檢查輸入（archive_path 與 change_id）
Step 2  stage 範圍並讀 diff
Step 3  決定 scope 與 type
Step 4  寫訊息（標題、內文、Refs、署名腳本）
Step 5  commit（含 pre-commit 失敗的處理）
Step 6  回報
```

### TDD 策略與測試邊界

本 change 沒有新增腳本，改動的是 agent 遵守的指令，依 `restart-skill-acceptance` 的規範驗證：

- **Agent 行為（真實執行）**：實作前先在 `tests/acceptance/git-commit-writer.md` 寫下兩個新案例與預期檢查，並以現有 skill 跑「指定目錄」案例，記錄它失敗（提交了範圍外的檔案）作為 Red 證據；實作後三個案例都通過。檢查都是 `git` 指令：`git show --name-only --format= HEAD`、`git status --porcelain`、`git log -1 --format=%s`。
  1. 未指定範圍（既有）。
  2. 指定目錄：工作區另有範圍外的變更，其中一個已 staged。
  3. 封存後提交：帶 `archive_path` 與 `change_id`，commit 含 archive 目錄與 `openspec/specs/` 的變更，標題 scope 為 change 名稱。
- **結構（自動）**：`tests/test_agents_dir.sh`（agent 定義存在、frontmatter、Codex 安裝結果與 template 相同）、`tests/test_acceptance_bank.sh`（案例格式）。
- **舊的文字斷言**：因步驟文字改變而失敗的斷言刪除，不改寫。
- 決策 2 的 git 指令組合在實作前先於暫存 repo 手動驗證一次（範圍外已 staged 的檔案不進 commit、仍保持 staged），結果記在 Work Item。

## Risks / Trade-offs

- [在 `feature/<名稱>` 分支提交與該 change 無關的檔案時仍帶該 scope] → 呼叫端可傳 `subject` 覆寫標題；這是以簡單規則換掉候選集合邏輯的取捨。
- [不在 feature 分支又沒傳 `change_id` 時，提交 change 內容不再自動帶 scope] → 「把請求轉成範圍」的表要求指定 change 時同時傳 `change_id`。
- [`git commit -- <paths>` 與 pre-commit hook 的互動：hook 看到的是暫時的 index] → 以真實案例 2 驗證；本 repo 的 pre-commit 只跑測試、不改檔案。
- [薄殼 agent 多一次讀取 skill 檔案] → 單一來源換來的成本；`repo-pr-agent` 已是同樣做法。
- [交接迴圈的 runtime 內嵌 `git-commit-writer` 的呼叫方式] → 它只用 `subject`，介面不變；實作時以 `tests/test_agent_handoff.sh all` 確認。
- [「剛剛修改的範圍」由 session 自行回想，可能漏檔或多檔] → writer 回報 commit 包含的檔案清單，使用者可立即核對。

## Migration Plan

1. 先寫案例並取得「指定目錄」的 Red。
2. 重寫 `SKILL.md`，再把兩份 agent 定義改為薄殼。
3. 更新 `openspec-commit` 的委派輸入。
4. 執行 `bash scripts/skills/install.sh`，跑三個真實案例與受影響的測試。

回退：還原本 change 的 commit 後重跑 installer。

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

### 2. 範圍：先 add 再以路徑限定 commit，提交後回報檔案清單

```bash
# 有 paths
GIT_LITERAL_PATHSPECS=1 git add -A -- <paths>
GIT_LITERAL_PATHSPECS=1 git diff --cached --quiet -- <paths> && { echo "Nothing to commit"; exit 0; }
GIT_LITERAL_PATHSPECS=1 git diff --cached -- <paths>
GIT_LITERAL_PATHSPECS=1 git commit --cleanup=verbatim -m "<message>" -- <paths>
git show --name-only --format= HEAD   # 列出 commit 的檔案，範圍外的逐一點名

# 沒有 paths
git add -A
git diff --cached --quiet && { echo "Nothing to commit"; exit 0; }
git commit --cleanup=verbatim -m "<message>"
```

`git add -A -- <paths>` 把範圍內的新增、修改與刪除放入 index；`git commit -- <paths>` 只提交這些路徑，範圍外原本已 staged 的變更不會被帶進去，也不會被取消 staging。

**writer 只對自己做的事負責。** hooks 與 `.gitattributes` 的 drivers 是 repo 主人設定的程式碼，`git commit` 本來就會執行它們；writer 把它們視為可信任，照常執行，不攔截、不隔離，也不承諾它們不改動範圍外的檔案。這個界線與 Git 本身一致。

writer 唯一的防線是提交後的檢查：比對 commit 的檔案清單與 `paths`，有範圍外的檔案就在結果中逐一點名，交給使用者決定。writer 不 amend、不 reset，也不自動復原。

替代方案：只做 `git add -- <paths>` 後直接 `git commit`。範圍外已 staged 的變更會一起被提交，違反「只提交指定範圍」。

替代方案：先 `git stash` 範圍外的變更。多一個會失敗且需要還原的步驟，沒有必要。

替代方案（第 1 至 4 輪實作過，已放棄）：以 macOS `sandbox-exec` 隔離工作樹、自行轉送每一種 hook、以候選 index 比對範圍外項目。它只能在 macOS 執行，違反多工具相容要求；而 hooks 與 drivers 執行使用者程式碼的路徑沒有窮盡，每補一條就出現下一條。

pre-commit 失敗時，能修正的範圍內問題先修正，再以同一組路徑重新 stage，重試仍執行 hooks，不使用 `--no-verify`。路徑不存在時 `git add` 會回報錯誤，writer 停止並回報該路徑。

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

`refs` 的每個值是 `#N` 或完整的 HTTPS Issue／PR URL。以 `git remote get-url --push --all <remote>` 的唯一可解析 URL 確認 commit repo。呼叫端有指明目的地時，要求該目的地能用本機設定核實。其他情況依 `branch.<branch>.pushRemote`、`remote.pushDefault`、`branch.<branch>.remote`、唯一設定的 remote 找推送目的地。缺少資料、結果不唯一或與明示目的地衝突時視為未核實。此查驗只讀本機設定。

F-02 的 fetch／push 分離情境以 push URL 的 host、owner、repo 比對。相符的引用縮成 `#N`，其他保留完整 URL。依 host、owner、repo、編號去重，先依數值排本 repo 編號，再依字典順序排其餘 URL。無效值略過並回報。

移除 `commit_repository` 輸入與 `evidence` 欄位。哪些 Issue 算直接處理的判斷留在 `openspec-commit`（它的 `SKILL.md` 已有這段規則）與 `repo-pr`。

目的地無法核實時，保留有效的完整 URL，省略裸 `#N` 並回報。封存與文件提交都使用同一規則。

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
- 引用：保留分離 fetch／push、同號跨 repo、無法核實目的地的驗收（r01/F-02 的修正）。
- 範圍：只驗收 writer 自己的行為與提交後的回報——成功 hook 暫存範圍外檔案時，commit 照常建立且結果點名該檔案。不為 hooks 或 drivers 改動工作樹寫測試。

## Risks / Trade-offs

- [在 `feature/<名稱>` 分支提交與該 change 無關的檔案時仍帶該 scope] → 呼叫端可傳 `subject` 覆寫標題；這是以簡單規則換掉候選集合邏輯的取捨。
- [不在 feature 分支又沒傳 `change_id` 時，提交 change 內容不再自動帶 scope] → 「把請求轉成範圍」的表要求指定 change 時同時傳 `change_id`。
- [hook 或 driver 可能把範圍外的變更帶進 commit，或改動範圍外的檔案] → 這是 repo 自己的程式碼，與一般 `git commit` 相同；writer 提交後點名範圍外的檔案，由使用者處理。
- [薄殼 agent 多一次讀取 skill 檔案] → 單一來源換來的成本；`repo-pr-agent` 已是同樣做法。
- [交接迴圈的 runtime 內嵌 `git-commit-writer` 的呼叫方式] → 它只用 `subject`，介面不變；實作時以 `tests/test_agent_handoff.sh all` 確認。
- [「剛剛修改的範圍」由 session 自行回想，可能漏檔或多檔] → writer 回報 commit 包含的檔案清單，使用者可立即核對。

## Migration Plan

1. 先寫案例並取得「指定目錄」的 Red。
2. 重寫 `SKILL.md`，再把兩份 agent 定義改為薄殼。
3. 更新 `openspec-commit` 的委派輸入。
4. 執行 `bash scripts/skills/install.sh`，跑三個真實案例與受影響的測試。

回退：還原本 change 的 commit 後重跑 installer。

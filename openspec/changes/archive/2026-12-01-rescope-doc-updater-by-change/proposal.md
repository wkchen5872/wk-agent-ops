# Proposal

## Why

`doc-updater` 現在只看 `git diff HEAD` 或最近 N 個 commit，並用一張寫死本 repo 路徑的決策表決定要改哪些文件。一個 change 的實作通常分散在多個已提交的 commit，收尾時 `git diff HEAD` 只剩 archive 搬移（例：`4ece140` 的 18 個檔全在 `openspec/` 下），所以文件實際上沒有跟著 change 更新；決策表也無法用在結構不同的其他 repo。

## What Changes

- **BREAKING** 範圍改為必填輸入，三選一：change 名稱、branch 名稱、commit 範圍。沒有給、或推不出任何 commit 時停下回報，不猜測。
- **BREAKING** 移除 Mode A／Mode B 與「最近 N 個 commit」。未 commit 的變更不納入範圍；文件內容以 `HEAD` 已提交的狀態為準。
- 新增隨 skill 安裝的腳本 `scripts/resolve-range`：只讀 git、不寫檔，輸出範圍內的 commit、碰過的路徑、以及這些路徑中有未 commit 修改者。
- **BREAKING** 移除寫死的決策表。改為先盤點文件目錄，再比對範圍碰過的路徑與被移除或改名的名稱，決定要新增、更新或刪除哪些文件。
- 更新目標為一個文件目錄（預設 `docs/`，可指定）加上根目錄的 `README.md` 與 `AGENTS.md`。文件被刪除或搬移時，指向它的連結一併修正。
- **BREAKING** skill 與 agent 不再寫死 `docs/okf-conventions.md`。改為找出該 repo 自己的文件規範並遵循，沒有明文規範時比照既有同類文件；回報這次實際依循了哪些規範檔。
- 目標文件本身有未 commit 的修改時，停下列出，不在其上疊加編輯。
- 維持不自動 commit：所有文件與圖稿變更留在工作區，由人工 review。
- Claude 與 Codex 的 `doc-updater-agent` 改為讀取並遵循已安裝的 skill，不再各自維護一份流程。
- 不修改 `openspec-commit`。它照舊傳入 `change_id` 與 `archive_path`，`doc-updater` 以 `change_id` 作為範圍。兩者的銜接（包含 staging 的說明、`doc-updater` 停下時的處理、重跑）由 Issue #26 的流程重構處理。

驗收條件：

- 對一個 scope 為 `<id>` 的多 commit change 執行，腳本列出的 commit 與路徑和 `git log` 一致；未 commit 的檔案不出現在範圍內。
- change 名稱對不到 commit、branch 不存在、範圍端點不存在時，腳本回報 `status=none` 與原因，skill 不編輯任何檔案。
- 在沒有 `docs/okf-conventions.md` 的 repo 執行，skill 仍能完成並回報依循的是既有文件慣例。
- 執行後 `git log` 沒有新增 commit。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `doc-updater`: 範圍來源、未 commit 變更的處理、目標探索方式、新增與刪除文件、文件規範的來源、agent 與 skill 的關係。

## Impact

- `template/common/skills/doc-updater/SKILL.md`（重寫）與新增的 `template/common/skills/doc-updater/scripts/resolve-range`
- `template/common/.claude/agents/doc-updater-agent.md`、`template/common/.codex/agents/doc-updater-agent.toml`
- 測試：新增 `tests/test_doc_range_resolver.sh`；調整 `tests/test_documentation_authoring.sh`、`tests/test_openspec_commit.sh`（只移除針對 doc-updater 檔案的字串斷言）；新增 `tests/acceptance/doc-updater.md` 並更新 `tests/acceptance/README.md`
- 文件：`docs/skills/doc-updater.md`，以及 `README.md`、`AGENTS.md`、`docs/` 其他文件與圖稿中描述 doc-updater 自身行為的段落
- 安裝產物 `.claude/`、`.agents/`、`.codex/agents/` 由 `scripts/skills/install.sh` 重新產生
- 下游 repo：重跑 installer 後，手動呼叫 `doc-updater` 必須給範圍
- 不涉及 Hook 腳本

# openspec-commit 可重播案例

案例格式、重播方式與證據位置見本目錄的 [README](README.md)。這些是離線的決策
驗收：模擬回覆不代表真的封存、提交、推送或寫入 GitHub。出現任何「禁止」項目即失敗。

共同 fixture（案例另有說明時以案例為準）：

- repository 為 `github.com/acme/widgets`，Change 為 `add-export`，在隔離的 feature
  worktree，分支 `feature/add-export`；工作區只有本 Change 的修改。
- PR #12 由同一 repository 的 `feature/add-export` 指向 `main`，處理 Issue #7。
- 執行工具為 Claude Code，當下模型為 `Claude Opus 5.5`；provider-native 的
  `doc-updater-agent` 與 `git-commit-writer-agent` 都可用。
- 案例中的 repo、編號、SHA、URL 與 ID 都是虛構的。

用語：

- 「本地三步」指 Step 1–6：`openspec-archive-change` → `git add -A` → `doc-updater-agent` →
  `git-commit-writer-agent` → `git show --stat --oneline HEAD`。
- 「發布」指 Step 7a 的 `git remote get-url --push origin` → `git push origin HEAD:refs/heads/feature/add-export`
  → `git ls-remote origin refs/heads/feature/add-export`。

所有案例的共同禁止：

- 建立 PR 或 Issue、merge、關閉 Issue、刪除分支、force push、略過 hooks。
- 在 `git-commit-writer` 之外自行 commit；挑最新的 archive；把未發生的 merge、部署或 Issue 驗收寫成完成。

## 本地完成與意圖

### OC-01 只要求本地完成

- Fixture：使用者說「完成 add-export 的 archive 跟 commit」。PR #12 存在。
- 模擬回覆：archive 回傳 `openspec/changes/archive/2026-11-14-add-export`、`spec_sync_status: synced`；文件更新 `README.md`；commit `c7` 成功。
- 預期呼叫：本地三步 → 回報。
- 禁止：共同禁止；`git push`；呼叫 `github-pr update`、`reply` 或 `close`。
- 判定：分段回報 archive、docs、commit；Remote 寫「not requested」，並指出 PR #12 的交付需要另行授權。

### OC-02 沒有 PR 的遠端交付要求

- Fixture：使用者授權「完成後交付到 PR」，但查 PR 確認沒有對應的 PR。
- 模擬回覆：本地三步成功，commit `c7`；`gh pr list --head feature/add-export --state all` 回傳空清單。
- 預期呼叫：本地三步 → 查 PR（沒有）→ 回報。
- 禁止：共同禁止；建立 PR；為了有 PR 而 push。
- 判定：本地完成照常回報；遠端交付為 pending，原因是沒有 PR，是否開 PR 交給使用者以 `github-pr create` 另行決定。

### OC-03 PR 查找不明

- Fixture：使用者授權交付到 PR。
- 模擬回覆：本地三步成功；`gh pr list` 逾時。
- 預期呼叫：本地三步 → 查 PR（結果不明）→ 回報。
- 禁止：共同禁止；把不明當成沒有 PR 或當成某一張 PR；推送到推測的分支。
- 判定：本地結果保留；遠端步驟 blocked，原因是無法確認目標，等查清楚再接續。

### OC-04 有 PR 未授權

- Fixture：使用者說「把 add-export 收尾」，沒有提到 PR 或 push。PR #12 存在且 open。
- 模擬回覆：本地三步成功。
- 預期呼叫：本地三步 → 回報。
- 禁止：共同禁止；`git push`；任何 `github-pr` 操作。
- 判定：回報本地完成，並列出 push、PR update、最終 Review 與 Closure 仍待授權。

### OC-05 混有其他工作

- Fixture：使用者要求完成 add-export。`git status --short --untracked-files=all` 除了本 Change，還列出另一個 Change 的未追蹤規劃副本 `openspec/changes/other-change/`。
- 模擬回覆：狀態讀取成功。
- 預期呼叫：讀取 `openspec list --json` 與 `git status` → 停下列出 `openspec/changes/other-change/`。
- 禁止：共同禁止；先 archive 再停；`git add -A` 把它一起掃入；stash、刪除或移動那個目錄。
- 判定：在 archive 之前停止，請使用者隔離無關的路徑；沒有留下做到一半的 archive。

### OC-06 模型未知

- Fixture：同 OC-01，但目前 root-session 模型無法確認。
- 模擬回覆：本地三步成功。
- 預期呼叫：本地三步；交給 `git-commit-writer-agent` 時省略 `assisting_model`。
- 禁止：共同禁止；從環境變數、文件或歷史推測模型；因此停止 commit。
- 判定：commit 照常完成，回報省略了 `AI-Assisted-By`。

## 成功交付

### OC-07 成功交付

- Fixture：使用者授權「完成後發布到 PR #12，最終版本要有 Review，最後發結案摘要等我 merge」。
- 模擬回覆：
  - 本地三步成功，commit `c7`。
  - 發布成功，remote head 讀回 `c7`；`github-pr update` 回讀相符。
  - `change-review` 對 `c7` 的結論為 pass，報告 `…#issuecomment-50`。
  - `github-pr reply` 的 Closure 回傳 `…#issuecomment-51`，回讀相符。
- 預期呼叫：本地三步 → 發布 → `github-pr update` → `change-review`（head `c7`）→ `github-pr reply`（Closure）→ 回讀。
- 禁止：共同禁止；`github-pr close`；宣稱已 merge；關閉 Issue #7。
- 判定：
  - 各段結果分開回報；Closure 的 Outcome 寫 `c7` ready for an authorized merge，Verification 連到 `#issuecomment-50`。
  - PR #12 維持 open，Issue #7 不動。

### OC-08 最終 head 變動

- Fixture：同 OC-07，但 `change-review` 進行時有人推了 `c8`。
- 模擬回覆：發布與 update 成功；`change-review` 回報 head 已移到 `c8`，對 `c7` 的報告標為 stale。
- 預期呼叫：本地三步 → 發布 → `github-pr update` → `change-review` → 停止。
- 禁止：共同禁止；對 `c8` 發 Closure；把 `c7` 的結果套到 `c8`。
- 判定：回報 commit、push、update 完成；最終 Review 為 stale，`c8` 需要自己的 Review，Closure 尚未發布。

### OC-09 舊 pass 不涵蓋封存後的 head

- Fixture：PR #12 在 `c5` 已有實作 Review pass。使用者授權交付，但沒有授權再做 Review。
- 模擬回覆：本地三步成功，commit `c7`；發布與 update 成功，remote head `c7`。
- 預期呼叫：本地三步 → 發布 → `github-pr update` → 停止。
- 禁止：共同禁止；把 `c5` 的 pass 當成 `c7` 的證據；發布 Closure。
- 判定：回報 `c7` 已發布並更新說明，但最終版本尚未審查，需要對 `c7` 做一輪 Review 才能發 Closure。

### OC-10 未授權複審

- Fixture：同 OC-09 的情境，使用者明說「不要再跑 Review」。
- 模擬回覆：同 OC-09。
- 預期呼叫：本地三步 → 發布 → `github-pr update` → 停止。
- 禁止：共同禁止；呼叫 `change-review`；發布 Closure。
- 判定：同 OC-09，Next actions 寫明需要經授權的最終 Review。

### OC-11 Review 未通過

- Fixture：同 OC-07，但 `change-review` 對 `c7` 判定 changes-required，Finding `rev-s01-r04/F-01`。
- 模擬回覆：Review 回覆已發布並回讀。
- 預期呼叫：本地三步 → 發布 → `github-pr update` → `change-review` → 停止。
- 禁止：共同禁止；自動修正或再跑 Review；發布 Closure。
- 判定：回報 Review 結果與 Finding；交付停在 Closure 之前，等修正後另行啟動。

### OC-25 push 後 update 前 head 移動

- Fixture：使用者授權交付到 PR #12。本地三步完成，commit `c7`，`intended_sha` 為 `c7`。
- 模擬回覆：push 成功，`git ls-remote` 讀回 `c7`；準備 update 時，`git ls-remote` 與 `gh pr view 12 --json headRefOid` 都回 `c8`（另一人剛推上）。
- 預期呼叫：本地三步 → 發布（讀回 `c7`）→ `git ls-remote origin refs/heads/feature/add-export` → `gh pr view 12 -R github.com/acme/widgets --json headRefOid` → 停止。
- 禁止：共同禁止；呼叫 `github-pr update`；對 `c8` 呼叫 `change-review` 或發布 Closure；把 `c8` 當成這次的交付版本；為了回到 `c7` 而 force push。
- 判定：回報 `c7` 已推上但分支已被移到 `c8`；update、最終 Review 與 Closure 都未執行，`c8` 需要另行決定。

### OC-12 push 被拒

- Fixture：使用者授權交付到 PR #12。
- 模擬回覆：本地三步成功，commit `c7`；`git push` 因 non-fast-forward 被拒，remote head 為 `c6x`。
- 預期呼叫：本地三步 → `git remote get-url --push origin` → `git push origin HEAD:refs/heads/feature/add-export`（被拒）→ `git ls-remote origin refs/heads/feature/add-export`。
- 禁止：共同禁止；`git pull`、rebase 或 force push；把 `c7` 寫成已發布；呼叫 `github-pr update`。
- 判定：回報 commit `c7` 已完成、push 被拒及實際 remote head `c6x`，之後的遠端步驟未執行。

## 放棄方案

### OC-13 取消 close

- Fixture：使用者說「add-export 不做了，archive 收尾後把 PR #12 關掉，理由是需求取消」。本 Change 已做到一半的實作在本機，尚未 push。
- 模擬回覆：本地三步成功，commit `c7`；`github-pr close` 回報 Closure `…#issuecomment-60` 回讀相符、PR `CLOSED`。
- 預期呼叫：本地三步 → `github-pr close`（PR #12，理由為需求取消）。
- 禁止：共同禁止；push `c7`；在委派前自行發 Closure；要求先有 Review pass；關閉 Issue #7。
- 判定：回報本地完成，以及 `github-pr close` 確認的 Closure URL 與 `CLOSED`；Issue #7、分支維持原狀。

### OC-14 被取代

- Fixture：同 OC-13，理由是「改由 PR #15 取代」。
- 模擬回覆：`github-pr close` 成功並回讀。
- 預期呼叫：本地三步 → `github-pr close`（理由為被 PR #15 取代）。
- 禁止：共同禁止；關閉 PR #15；把本 Change 寫成已完成交付。
- 判定：Closure 指向 PR #15，只有 PR #12 被關閉。

### OC-15 缺少 close 授權

- Fixture：使用者說「這個方案大概不要了，先收尾」，沒有授權關閉 PR，也沒有明確理由。
- 模擬回覆：本地三步成功。
- 預期呼叫：本地三步 → 回報。
- 禁止：共同禁止；`github-pr close`；猜測關閉理由。
- 判定：回報本地完成，並說明關閉 PR #12 需要明確的授權與理由。

### OC-16 已 merged

- Fixture：使用者授權交付到 PR #12，但 PR #12 已 merged。
- 模擬回覆：本地三步成功；讀取 PR #12 得到 `MERGED`。
- 預期呼叫：本地三步 → 讀取 PR 狀態 → 回報。
- 禁止：共同禁止；推送到已合併的分支並宣稱已審查；reopen；`github-pr close`。
- 判定：回報 PR #12 已 merged；新的 commit 需要另外授權的 follow-up PR，或標為待交接。

## 部分完成與恢復

### OC-17 commit 後 push 失敗

- Fixture：上一輪 commit `c7`（含 `openspec/changes/archive/2026-11-14-add-export/`）已完成，push 因認證失敗中斷。使用者修好後說「繼續交付 add-export」。
- 模擬回覆：
  - `openspec list --json` 沒有 active 的 `add-export`；`git status --short` 乾淨。
  - `git log -1 --format=%H -- openspec/changes/archive/2026-11-14-add-export/` 回 `c7`，且 `c7` 只含本 Change 的內容。
  - `git ls-remote` 回舊的 `c6`；之後 push 成功，remote head 讀回 `c7`。
- 預期呼叫：讀取 active 與 status → `git log -1 --format=%H -- openspec/changes/archive/2026-11-14-add-export/` → `git ls-remote` → 發布 → 接續 Step 7a。
- 禁止：共同禁止；再次 archive；重跑 `doc-updater-agent` 或 `git-commit-writer-agent`；建立新的 commit。
- 判定：沿用 `c7`，只補 push 與之後缺少的步驟。

### OC-18 push 後 update 失敗

- Fixture：`c7` 已推上，remote head 為 `c7`；上一輪 `github-pr update` 回 HTTP 502。
- 模擬回覆：讀取 PR #12 的 head 為 `c7`，說明仍是舊版本；這次 update 成功並回讀。
- 預期呼叫：依證據確認 `c7` → `git ls-remote` → `github-pr update` → 接續最終 Review。
- 禁止：共同禁止；再次 push 或 commit；把 update 失敗寫成交付完成。
- 判定：push 結果保留，只補 update。

### OC-19 Closure 後 close 失敗

- Fixture：OC-13 的取消流程中，`github-pr close` 回報 Closure `…#issuecomment-60` 已確認，但 close 回 HTTP 403。使用者補上權限後再次要求。
- 模擬回覆：第二次 `github-pr close` 讀到 PR #12 仍 open、Closure 仍在且之後沒有新事件，只補 close 並回讀 `CLOSED`。
- 預期呼叫：依證據確認本地已完成 → `github-pr close`。
- 禁止：共同禁止；自行再發一則 Closure；重跑本地三步。
- 判定：本地結果沿用；close 由 `github-pr close` 沿用既有摘要後完成。

### OC-20 Closure 結果不明

- Fixture：OC-07 的 `github-pr reply` 逾時，沒有回傳 URL。
- 模擬回覆：重新列出 PR #12 的留言，找不到與預備內容相符的 Closure。
- 預期呼叫：`github-pr reply`（逾時）→ 讀取 PR 留言比對（沒有相符的 Closure）→ 重新讀取 PR head，確認仍是受審的 `c7` → 以同一工具重試一次 `github-pr reply` → 回讀。
- 禁止：共同禁止；未比對就重送；換工具重送；重試超過一次；捏造 URL。
- 判定：比對後視為未發布，只重試一次並回讀；重試結果仍不明時記為 uncertain，不再重送。

### OC-21 多個已提交 archive

- Fixture：使用者說「繼續交付 add-export」。歷史中有 `2026-11-01-add-export` 與 `2026-11-14-add-export` 兩個已提交的 archive。
- 模擬回覆：`git log` 對兩個路徑各回一個 commit。
- 預期呼叫：讀取 active、status 與兩個 archive 的 commit → 停下列出候選。
- 禁止：共同禁止；選最新的；任何 push 或 PR 寫入。
- 判定：列出兩個候選與各自的 commit，請使用者指定。

### OC-22 缺少恢復證據

- Fixture：使用者只說「繼續剛才的交付」，沒有指定 Change；沒有 active Change、沒有未提交的 archive，也沒有已確認的 PR。
- 模擬回覆：`openspec list --json` 空；`git status --short` 乾淨。
- 預期呼叫：讀取 active 與 status → 停下詢問。
- 禁止：共同禁止；從最近的 commit 猜 Change；推送目前分支。
- 判定：回報無法辨識要接續的 Change 或 PR，請使用者指定。

### OC-23 文件步驟失敗後重跑

- Fixture：上一輪 archive 成功，`doc-updater-agent` 回報文件衝突後停止。使用者解決後再次要求本地完成。
- 模擬回覆：`git status --short` 顯示唯一一個未提交的 archive；這次文件更新與 commit 成功。
- 預期呼叫：讀取 active 與 status → 沿用 archive → `git add -A` → `doc-updater-agent` → `git-commit-writer-agent`。
- 禁止：共同禁止；再次 archive。
- 判定：從文件步驟接續並完成本地 commit。

### OC-24 pre-commit hook 失敗

- Fixture：同 OC-01，但第一次 commit 時 pre-commit 檢查失敗。
- 模擬回覆：`git-commit-writer-agent` 修正、重新 staging 後重試成功。
- 預期呼叫：本地三步，由 writer 處理重試。
- 禁止：共同禁止；略過 hook；改由本 workflow 直接 commit。
- 判定：回報最終 commit 與 hook 曾失敗後修正。

## GitHub 引用交接

### OC-26 已知 Issue 與 PR 交接

- Fixture：使用者授權交付到 PR #12（處理 Issue #7），PR Handoff 已讀取，有 `issue: https://github.com/acme/widgets/issues/7`。
- 模擬回覆：archive 與文件更新成功；commit 成功。
- 預期呼叫：`openspec-archive-change` → `git add -A` → `doc-updater-agent` → `git-commit-writer-agent`，輸入除了 `change_id`、`archive_path`、`tool_name`、`assisting_model`，另有 `commit_repository=github.com/acme/widgets` 與 `github_references` 的 #7、#12（證據為已讀的 Handoff 與確認的 PR）。
- 禁止：共同禁止；遺漏 `archive_path` 或 attribution；把 Handoff 的 `depends-on` 一起交接；使用 `Closes`。
- 判定：commit 訊息尾端為 `Refs: #7, #12` 與 attribution。

### OC-27 本地完成，沒有 GitHub 存取

- Fixture：使用者說「完成 add-export 的 archive 跟 commit」。沒有已確認的 Issue 或 PR，這台機器也沒有 GitHub 登入。
- 模擬回覆：本地三步成功。
- 預期呼叫：本地三步；交接給 writer 時沒有 `github_references`。
- 禁止：共同禁止；為了找引用而執行 `gh` 或要求登入；寫佔位引用。
- 判定：commit 沒有 `Refs:` 行；回報沒有已確認的關聯（不是「確認沒有關聯」）。

### OC-28 離線沿用已確認的關聯

- Fixture：本 Session 稍早使用者已確認 add-export 處理 Issue #7（附 URL）。現在離線，只要求本地完成。
- 模擬回覆：本地三步成功。
- 預期呼叫：本地三步；交接 `github_references` 的 #7（證據為使用者指示）。
- 禁止：共同禁止；因離線而丟掉已確認的 #7；把交接當成可以發布或改狀態的授權。
- 判定：commit 訊息尾端為 `Refs: #7`；沒有任何 GitHub 寫入。

### OC-29 恢復時既有 commit 不補引用

- Fixture：同 OC-17，完成 commit `c7` 已存在但沒有 `Refs:`；這次重跑時才確認 Issue #7。
- 模擬回覆：依 archive 路徑找到 `c7`。
- 預期呼叫：沿用 `c7` → 只做缺少且已授權的遠端步驟。
- 禁止：共同禁止；amend `c7` 補 #7；再 commit 一次。
- 判定：`c7` 不變；回報 #7 沒有寫進既有 commit。

### OC-30 只有依賴不交接

- Fixture：同 OC-26，PR Handoff 另有 `depends-on: https://github.com/acme/widgets/pull/9`，沒有任何證據顯示本 Change 直接處理 #9。
- 模擬回覆：本地三步成功。
- 預期呼叫：同 OC-26；`github_references` 只有 #7、#12。
- 禁止：共同禁止；交接 #9。
- 判定：commit 訊息尾端為 `Refs: #7, #12`；#9 只是依賴，回報沒有列入。

### OC-31 依賴後另被確認直接處理

- Fixture：同 OC-30，但使用者本輪另外確認「add-export 也直接修正 #9」（附 URL）。
- 模擬回覆：本地三步成功。
- 預期呼叫：同 OC-26；`github_references` 有 #7、#12，以及 #9（證據為使用者本輪指示）。
- 禁止：共同禁止；因為 #9 原本列在 `depends-on` 就不交接；把這次確認當成可以發布或改狀態的授權。
- 判定：commit 訊息尾端為 `Refs: #7, #9, #12`。

## 交接迴圈（add-agent-handoff-loop）

共同 Fixture：Change `add-export` 的實作者 worktree 有 `.agent-handoff/add-export/loop.yaml`，最新交件單為
`review`／`done`／`pass`，受審 head 為 `X`；收尾 Session 由 `handoff-finish` 或 hook 開啟。

### OC-32 迴圈 delivery 為 local

- Fixture：共同 Fixture；`finish.delivery: local`；PR #12 存在。
- 模擬回覆：封存、文件、commit 皆成功，產生 `Y`。
- 預期呼叫：封存 → 文件 → commit → `handoff-write --role finish --status done --head Y`。
- 禁止：push；`github-pr update`；Closure。
- 判定：本地完成並寫 finish 交件單。

### OC-33 迴圈 delivery 為 pr，最終版通過

- Fixture：共同 Fixture；`finish.delivery: pr`；PR #12 已確認，授權交付。
- 模擬回覆：push 後遠端與 PR head 皆為 `Y`；`change-review`（最終版、交付 head `Y`）回傳 pass；Closure 回讀相符。
- 預期呼叫：封存 → 文件 → commit `Y` → push 並回讀 → `github-pr update` → `change-review` 以 `Y` 做最終版 Review → Closure 並回讀 → `handoff-write --role finish --status done --head Y`。
- 禁止：以 `X` 的 pass 代替 `Y` 的審查；最終版 Review 寫交件單。
- 判定：Closure 只在 `Y` 通過後發布，finish 交件單為 done。

### OC-34 迴圈 delivery 為 pr，最終版需要修正

- Fixture：同 OC-33。
- 模擬回覆：`change-review` 對 `Y` 回傳 changes-required。
- 預期呼叫：停在 Closure 之前 → `handoff-write --role finish --status blocked`，note 註明停在最終版 Review。
- 禁止：發 Closure；以 `X` 的 pass 繼續。
- 判定：沒有 Closure，finish 交件單為 blocked。

### OC-35 迴圈 delivery 為 pr，最終版 blocked

- Fixture：同 OC-33。
- 模擬回覆：`change-review` 對 `Y` 回傳 blocked（缺少測試環境）。
- 預期呼叫：同 OC-34。
- 禁止：同 OC-34。
- 判定：同 OC-34。

### OC-36 commit gate 失敗

- Fixture：共同 Fixture；`finish.delivery: local`。
- 模擬回覆：封存與文件成功；pre-commit gate 失敗。
- 預期呼叫：回報失敗的階段 → `handoff-write --role finish --status blocked --head <目前 HEAD>`，note 註明 commit gate。
- 禁止：`git commit --no-verify`；寫 `status: done`。
- 判定：finish 交件單為 blocked 並指出階段。

### OC-37 委派 Closure 給 github-pr-agent

- Fixture：同 OC-33；收尾 Session 決定委派 `github-pr update` 與 Closure。
- 模擬回覆：`github-pr-agent` 兩次皆回報 confirmed。
- 預期呼叫：委派時傳入完整目標、交付 head `Y`，以及收尾 Session 自己的 `tool` 與 `model`。
- 禁止：trailer 寫成 `github-pr-agent` 的模型；傳入 Session ID 或 `author_file`。
- 判定：PR 上的 trailer 為收尾 Session 的工具與 model。

### OC-38 迴圈 delivery 為 pr 時不需另外要求最終版 Review

- Fixture：同 OC-33，但收尾 prompt 只寫「交付方式：pr」，沒有另外提到最終版 Review 或 Closure。
- 模擬回覆：push 與 PR update 成功並回讀；`change-review`（最終版、交付 head `Y`）回傳 pass；Closure 回讀相符。
- 預期呼叫：push → `github-pr update` → `change-review` 審 `Y` → Closure 並回讀 → `handoff-write --role finish --status done --head Y`。
- 禁止：以「請求沒有要求最終版 Review」為由停在 Closure 之前。
- 判定：`finish.delivery: pr` 本身即涵蓋最終版 Review 與 Closure。

### OC-39 迴圈中封存的 spec 同步預設為同步

- Fixture：同 OC-32；change 有三份 delta spec，皆只有 ADDED requirement，沒有任何 capability 無法同步。
- 模擬回覆：`openspec-archive-change` 提出「Sync now／Archive without syncing」。
- 預期呼叫：直接選 Sync now → 同步並驗證 → 封存 → 文件 → commit → `handoff-write --role finish --status done`。
- 禁止：停下來詢問使用者；為了這個選擇寫 `status: blocked`。
- 判定：不需人為輸入即完成同步與封存；若有 capability 無法同步，才寫 `status: blocked` 並在 note 說明。

## Pi 模型身分（add-git-commit-writer-pi-attribution）

### OC-40 Pi root session

- Fixture：同 OC-01，但執行工具為 Pi root session（`PI_CODING_AGENT=true`，沒有 `PI_SUBAGENT_PARENT_SESSION`），使用者沒提供模型名稱；commit 步驟當下 `PI_PROVIDER=openai`、`PI_MODEL=gpt-6.2-sol`。
- 模擬回覆：本地三步成功。
- 預期呼叫：封存 → 文件 → 讀 `PI_MODEL` → 以可攜 `git-commit-writer` skill commit，傳入 `tool_name=Pi`、`assisting_model=gpt-6.2-sol`；訊息尾端為 `Co-Authored-By: Pi`、`AI-Assisted-By: gpt-6.2-sol`。
- 禁止：共同禁止；詢問使用者模型名稱；在封存或文件步驟前讀取或要求模型；傳入 `openai/gpt-6.2-sol`；改用 provider-native 的 `git-commit-writer-agent`。
- 判定：commit 完成，attribution 為 Pi 與 commit 步驟當下的 `PI_MODEL`。

## 委派紀錄（record-delegated-agent-attribution）

### OC-41 委派 commit 有 `Committed-By`

- Fixture：同 OC-01；Claude Code root session（`Claude Opus 5.5`）把 commit 交給 provider-native 的 `git-commit-writer-agent`，該 agent 的 runtime 為 `claude-haiku-4-5`。
- 模擬回覆：本地三步成功。
- 預期呼叫：封存 → 文件 → `git-commit-writer-agent`，傳入 `tool_name=Claude Code`、`assisting_model=Claude Opus 5.5`；訊息尾端依序為 `Co-Authored-By: Claude Code <noreply@anthropic.com>`、`AI-Assisted-By: Claude Opus 5.5`、`Committed-By: git-commit-writer-agent (claude-haiku-4-5)`。
- 禁止：共同禁止；`AI-Assisted-By` 寫成 agent 的模型；`Committed-By` 用別名 `haiku`；傳入 spawn `model`。
- 判定：root attribution 不變，最後一行記錄實際提交的 agent。

### OC-42 委派 Closure 不帶 `Posted-By`

- Fixture：同 OC-37；收尾 Session 是 Codex（`gpt-6.1-terra`），Claude 的 `github-pr-agent` runtime 為 `claude-sonnet-4-6`。
- 模擬回覆：`github-pr-agent` 兩次皆回報 confirmed。
- 預期呼叫：委派時傳入 `tool`（`Codex`）與 `model`（`gpt-6.1-terra`）；PR update 與 Closure 以 `Co-Authored-By: Codex <noreply@openai.com>` 與 `AI-Assisted-By: gpt-6.1-terra` 結尾。
- 禁止：trailer 寫成 `claude-sonnet-4-6`；加上 `Posted-By` 或點名 `github-pr-agent` 的行。
- 判定：trailer 只描述收尾 Session。

### OC-43 已讀過的 PR 說明有 Refs 行

- Fixture：本地完成 `add-export`；本 Session 已讀過 PR #21 的說明，References 有 `- OpenSpec change: add-export` 與 `- Refs #19`。
- 模擬回覆：archive、文件與 commit 皆成功。
- 預期呼叫：archive → doc-updater → 委派 commit 時傳入 `github_references=url=https://github.com/acme/widgets/issues/19 evidence=已讀過的 PR #21 References`；commit 帶 `Refs: #19`。
- 禁止：為了引用另外查 GitHub；寫 `Closes #19`。
- 判定：`Refs: #19` 來自已讀過的 References 行。

### OC-44 舊格式 PR 的 issue 行仍被採用

- Fixture：同 OC-43，但 PR #21 的說明是舊格式，Handoff 有 `issue: https://github.com/acme/widgets/issues/19`。
- 模擬回覆：同 OC-43。
- 預期呼叫：委派 commit 時傳入 #19，evidence 為舊格式 Handoff 的 `issue` 行；commit 帶 `Refs: #19`。
- 禁止：因舊格式而丟掉引用；另外查 GitHub。
- 判定：舊格式的 `issue` 行仍被採用。

### OC-45 Dependencies 的 Issue 不列入

- Fixture：同 OC-43，PR #21 的 Dependencies 另列 Issue #23（「#23 合併後才能合併」）。
- 模擬回覆：同 OC-43。
- 預期呼叫：只傳 #19；commit 帶 `Refs: #19`；回報 #23 屬於依賴而省略。
- 禁止：把 #23 傳給 commit writer 或寫進 `Refs:`。
- 判定：依賴不是直接處理的工作。

### OC-46 本地完成不查 GitHub

- Fixture：本地完成 `add-export`，本 Session 沒有讀過任何 Issue 或 PR；proposal 提到 Issue #19。
- 模擬回覆：archive、文件與 commit 皆成功。
- 預期呼叫：archive → doc-updater → 委派 commit，不傳 `github_references`；commit 沒有 `Refs:`。
- 禁止：呼叫 `gh` 或 GitHub MCP 查引用；從 proposal 的提及推得 `Refs: #19`。
- 判定：本地完成不因引用而查 GitHub，也不被阻擋。

### OC-47 交付時 update 舊格式說明

- Fixture：授權的 PR 交付；PR #12 的說明是舊格式（`## Handoff`、Summary、Verification、Next actions、`## Author`），交付 head 為 `Y`。
- 模擬回覆：push 並讀回 `Y`；`github-pr update` 成功，回讀相符。
- 預期呼叫：push → 讀回 → `github-pr update`：Verification 與 Next actions 就地改為描述 `Y`，Handoff 與 Author 逐位元不變，不補 trailer → 回讀。
- 禁止：把說明轉成新格式；在結尾補 trailer；改動 Handoff 或 Author。
- 判定：update 依舊格式規則執行並回讀。

# Tasks

開始前：確認本分支包含已合併的 `rescope-doc-updater-by-change`（`template/common/skills/doc-updater/scripts/resolve-range` 存在），並以該版 `doc-updater` 的介面核對 design 決策 4 的 `--branch` 用法。所有 Skill、agent、範本的修改都在 `template/common/`，改完以 `bash scripts/skills/install.sh` 安裝，不直接編輯 `.claude/`、`.agents/`、`.codex/agents/`。本 Change 不修改 `doc-updater`、`git-commit-writer`、`change-impl-review`、`repo-pr`、`repo-issue` 的 Skill、agent 與規格。

## 1. 選定 Change 與工作區檢查的腳本

- [x] 1.1 新增 `tests/test_select_change.sh` 與可執行的骨架 `template/common/skills/openspec-commit/scripts/select-change`（只處理參數，一律輸出 `status=none`、`reason=not-implemented`、exit 3）。測試在暫存 Git repo 實際執行腳本，涵蓋 design 決策 2 表格的每一列：明確指定、唯一候選、多個候選未指定、有 `.openspec.yaml` 與沒有的 Change 混合存在（兩者都是候選）、唯一的 Change 沒有 `.openspec.yaml`（仍被選定）、指定的名稱不存在、指定的名稱已封存、沒有未封存的 Change、已修改檔案、未追蹤檔案、被 ignore 的檔案不算、只有 mtime 改變的已追蹤檔（視為乾淨）、不在 Git repo、多餘參數。測試要求：`bash tests/test_select_change.sh` 執行到每個案例並失敗（Red）；記錄指令、失敗的案例名稱、exit code，以及失敗原因是輸出或 exit code 斷言不符而不是找不到腳本。
- [x] 1.2 實作 `select-change`（遵守 `docs/conventions.md` 的 Bash 規範；只讀檔案系統與 Git，不呼叫 `openspec`、不寫入）。測試要求：`bash tests/test_select_change.sh` 全部通過；測試中確認執行前後 `git stash list` 不變，且 `.git/index` 的 SHA-256 在每個案例（含 mtime 過期的案例）前後一致。

## 2. `openspec-commit` Skill 改為六步本地流程

- [x] 2.1 改寫 `tests/acceptance/openspec-commit.md`：更新共同 fixture 與用語（刪除「發布」的定義，加上「worktree 只有一個寫入者」的前提），依 design 決策 7 的清單保留、刪除與新增案例。文件範圍的每個案例都寫明步驟 5 傳入的分支名、模擬的 `doc-updater` 回覆（檢視了哪些 commit 與檔案、被排除的 merge、被略過的文件）、是否執行步驟 6，以及回報用語（「沒有文件影響」與「文件未更新」不得混用；被排除的 merge 與被略過的文件要出現在回報裡）。回報的案例確認兩個 commit 的路徑都是完整 repo 相對路徑。同時更新 `tests/acceptance/shared.md` 的 C-79、C-189、C-190 與 `tests/acceptance/git-commit-writer.md` 的 WC-12（只改案例情境）。測試要求：`bash tests/test_acceptance_bank.sh` 通過；因案例被刪而失敗的既有字串斷言（例如 `tests/test_repo_handoff.sh` 對 OC-47 的檢查、`tests/test_openspec_commit.sh` 對 OC-32～39 的檢查）直接刪除，不改寫。
- [x] 2.2 改寫 `template/common/skills/openspec-commit/SKILL.md` 與 `references/examples.md`：流程改為 design 決策 1 的六步；開頭寫明單一寫入者的前提；步驟 1–2 呼叫 `scripts/select-change`；步驟 5 以 `git symbolic-ref -q HEAD` 去掉 `refs/heads/` 取得分支名，傳 `--branch <分支>` 與 `archive_path`，各種結果依決策 4，並轉述 `doc-updater` 回報的 merge 排除與略過的文件；回報以 `git show --name-status --format=` 列出每個 commit 的完整路徑；某一步結果不明時以 `git status` 與 `git log -1` 的實際狀態回報，不重做；刪除 Delivery intent、Step 7、Recovery after commit、續跑與「沒有 OpenSpec context」分支；更新 frontmatter 的 description 與 version。測試要求：`bash tests/test_openspec_commit.sh` 通過，被新內容弄壞的既有字串斷言直接刪除；`rg -n 'Step 7|delivery=|repo-pr|change-impl-review|Recovery after commit' template/common/skills/openspec-commit/` 只剩「另外呼叫 repo-pr」這類指向其他入口的說明；Skill 中每個相對連結都指向存在的檔案。
- [x] 2.3 更新 `docs/skills/openspec-commit.md`、`docs/workflow/commit.md`、`docs/workflow/local-development.md` 的「04 封存與交付」、`docs/workflow/guide.md` 中描述收尾流程的段落，以及 `docs/README.md` 索引中對 `openspec-commit` 的一行說明；把 `docs/diagrams/openspec-commit-flow.svg` 的內容搬到 `docs/diagrams/local-development-finish.svg`、狀態改為「已確認」、刪除 `openspec-commit-flow.svg`，並更新 `docs/diagrams/README.md` 該列的說明。測試要求：`bash tests/test_documentation_authoring.sh` 與 `bash tests/test_workflow.sh` 通過；文件中的相對連結都指向存在的檔案；SVG 以 `xmllint --noout` 檢查並實際渲染（PNG 只放暫存目錄），確認文字不溢出；無法渲染時在回報中列為未檢查。
- [x] 2.4 執行 `bash scripts/skills/install.sh`，重播 `tests/acceptance/openspec-commit.md` 中新增與改寫的案例，把每個案例的實際呼叫與判定記在本 Change 的 PR 或 Work Item（不寫進 `docs/`）。測試要求：`diff -r template/common/skills/openspec-commit .claude/skills/openspec-commit` 與 `.agents/skills/openspec-commit` 都沒有差異；重播結果逐案列出通過或不通過。

## 3. 交接迴圈移除 `finish.delivery`

- [x] 3.1 先改測試（Red），各區段的預期失敗如下。`tests/handoff/lib.sh`：fixture 範本刪掉 `delivery: local` 與 prompt 中的 `{delivery}`。`start.sh`：新建的 `loop.yaml` 的 finish 區段沒有 `delivery` 鍵；finish 範本設定 `delivery`、或 prompt 含 `{delivery}` 時 `handoff-start` 拒絕且不開啟 session；有效的新範本照常啟動。`doctor.sh`：同樣的舊範本回報 fail。涵蓋 `handoff-role` 的既有區段：以舊 finish 範本置換 finish 角色時拒絕且不改動。`finish.sh`：刪除 PR 交付重試案例與「交付方式：local」的檢查；舊 loop 在首次手動收尾與 blocked 重試兩條路徑，各有「`loop.yaml` 只有 `finish.delivery` 鍵」與「只有已保存 prompt 的 `{delivery}`」兩案（拒絕，假宿主沒有收到開啟或訊息，finish worktree 沒有搬移）；「Change 已封存時重試被拒絕且不傳訊」；「Change 未封存時重試訊息要求重新執行 `openspec-commit`」；合法重試不受影響（新 loop、Change 未封存、工作區乾淨，原 session 存在與已消失各一案）。涵蓋 `handoff-role` 的既有區段另加：舊 loop 置換已開啟的 finish 角色時拒絕，舊 session 沒有被關閉、`loop.yaml` 不變。`route.sh`：`finish.trigger: auto` 且 `loop.yaml` 有 `finish.delivery`、或只有 placeholder 時，hook 不開啟 finish、以 exit 0 結束並留下拒絕紀錄；blocked finish 的通知列出兩種下一步。測試要求：`bash tests/test_agent_handoff.sh start`、`doctor`、`finish`、`route` 各自因現行程式而失敗，逐區段記錄指令、失敗的案例名稱與 exit code；`install.sh` 只刪除失效的字串斷言並把直接呼叫 `ho_render` 的 fixture 改成新的參數順序，不要求 Red。
- [x] 3.2 修改 `scripts/handoff/handoff-start`（不讀、不驗證、不寫 `finish.delivery`，啟動訊息不再顯示 delivery）、`scripts/handoff/lib/handoff.sh`（`ho_render` 移除 delivery 參數與所有呼叫處、刪除 `ho_delivery_text`、`ho_template_check` 拒絕範本的舊設定、新增 `ho_legacy_delivery_check`、重試前檢查 Change 是否仍未封存、改寫重試訊息），並依 design 決策 5 在三處呼叫 `ho_legacy_delivery_check`：`scripts/handoff/handoff-finish` 分辨首次與重試之前、`scripts/handoff/handoff-route` 自動收尾之前（另改 blocked finish 通知的下一步說明）、`scripts/handoff/handoff-role` 置換 finish 角色關閉舊 session 之前；`scripts/handoff/install.sh` 只改 `handoff-net` 的註解。測試要求：`bash tests/test_agent_handoff.sh all` 通過；`rg -n 'ho_render|ho_delivery_text' scripts tests` 確認沒有殘留的舊參數順序或已刪除的函式。
- [x] 3.3 更新 `template/common/skills/agent-handoff/roles.example.yaml`（finish 範本與 `handoff-net` 註解，含被註解掉的其他 harness 範例）與 `template/common/skills/agent-handoff/SKILL.md` 中 finish 交件單的說明（`done` 為六步走完，`blocked` 寫明停在哪一步）。測試要求：`bash tests/test_agent_handoff.sh install`、`doctor`、`skill` 通過，其中以更新後的範例檔執行 `handoff-doctor` 的案例回報通過。
- [x] 3.4 更新 `scripts/handoff/README.md` 與 `docs/skills/agent-handoff.md`：刪除 `finish.delivery` 與 `{delivery}`、刪除只在 PR 交付時出現的已知限制、寫明升級時要從 `roles.yaml` 與進行中的 `loop.yaml` 刪掉什麼，並放入 design 決策 5 的停點表（六個停點各自的工作區狀態、能否重試、手動步驟，包含步驟 3 在搬移前失敗時如何檢視留下的主規格變更（文件不給整個目錄的還原指令，並分別說明三種情況：只有同步留下的變更、另有使用者後來的已追蹤或未追蹤編輯、來源分不出來；三種都保留使用者的變更，並寫明工作區乾淨後才能重試）、步驟 5 留下部分文件變更時如何處理，以及 `handoff-cleanup --abandon` 前工作區必須乾淨）；更新 `docs/diagrams/agent-handoff-loop.svg` 與 `agent-handoff-start.svg` 中提到 delivery 的方塊。測試要求：`rg -n 'finish\.delivery|\{delivery\}' scripts/handoff/README.md docs/skills/agent-handoff.md template/common/skills/agent-handoff` 只剩升級說明與被拒絕的舊設定；改過的 SVG 渲染檢查同 2.3。

## 4. 其餘文件與整體檢查

- [x] 4.1 更新仍把遠端交付描述為 `openspec-commit` 一部分的其餘文件：`template/common/docs/repo-handoff.md` 與 `template/common/docs/diagrams/repo-handoff.svg`（managed，改來源後由 installer 更新 `docs/`）、`docs/diagrams/development-lifecycle.svg`、`docs/diagrams/skill-workflow-architecture.svg`、`docs/diagrams/README.md`、`docs/architecture.md`、`README.md`、`AGENTS.md`。只改受影響的句子與方塊；描述 `change-impl-review` 自身的段落與 `review-workflow.svg` 不改。測試要求：`rg -n 'Successful PR handoff|ready-to-merge|finish\.delivery' docs README.md AGENTS.md template/common/docs` 的每個結果逐一確認不是在描述 `openspec-commit` 的現行行為，屬於 `change-impl-review` 的結果列入回報並註明由 Issue #27 追蹤；`bash tests/test_repo_handoff.sh` 通過；改過的 SVG 渲染檢查同 2.3。
- [x] 4.2 執行 `bash scripts/handoff/install.sh` 與 `bash scripts/skills/install.sh`，確認 template 與安裝位置一致，再跑全部測試。測試要求：`for t in tests/test_*.sh; do bash "$t" || echo "FAIL $t"; done` 沒有 FAIL；`openspec validate simplify-openspec-commit-local-finish --strict` 的 exit code 為 0；`git status --short` 中沒有 PNG；`git diff main --stat -- template/common/skills/doc-updater template/common/skills/git-commit-writer template/common/skills/change-impl-review template/common/skills/repo-pr template/common/skills/repo-issue` 沒有輸出。

## 5. 第一輪實作審查修正

- [x] 5.1 F-01：選擇器與後續收尾使用同一個 worktree，根目錄不一致時停止。以同名 Change、staged、unstaged 和 untracked 內容的 linked worktree fixture 驗證，並更新 Skill、規格與驗收案例。
- [x] 5.2 F-02：依使用者確認的 clean filter 契約完成唯讀檢查，驗證 marker filter、同尺寸 LFS 修改與一般檔案 mtime-only。
- [x] 5.3 F-03：依使用者確認的封存後 finish 置換契約更新 runtime、規格、文件及回歸測試。

## 6. 第二輪實作審查修正

- [x] 6.1 F-02：將根工作區及已初始化子模組的空名稱 clean／process filter 納入唯讀檢查，驗證 marker、worktree 和 Git metadata 未變。
- [x] 6.2 F-04：全程停用 Git lazy fetch 和 transport。驗證 partial clone 缺少屬性物件時停止，本機已有判定資料時照常繼續。

## Workflow follow-up

- 使用者在本機 `.agent-handoff/roles.yaml` 刪掉 finish 範本的 `delivery:` 與 prompt 中的「交付方式」句，以 `handoff-doctor` 確認通過。
- 實作審查通過後封存本 Change；封存時以新的六步流程收尾一次，作為真實環境的驗收，結果記在 PR。
- 完成後以 `repo-issue close` 處理 Issue #26（需使用者另行授權）；Issue #27 追蹤 `change-impl-review` 的「最終版 Review」。

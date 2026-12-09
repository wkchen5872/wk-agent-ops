# Tasks

每個 task 依 `docs/agent-protocol.md` §4 進行：先寫會因預期行為尚未成立而失敗的測試，再實作。測試不比對任務文字的措辭（design D12）。每個 task 結束時 `python3 -I -B tests/handoff/test_all.py` 全部通過。

## 1. 訊息的組成

- [x] 1.1 新增 `{record}` 佔位符（design D3）：`prompts.render()` 接受交件單路徑；開啟角色的路徑（`launch.open_role()`、`commands/start.py` 的第一輪、`commands/finish.py`）傳入對應的值。測試要求：`tests/handoff/test_prompts.py` 涵蓋 `{record}` 有值與空字串；以自訂 prompt 的迴圈測試確認啟動時實作者收到空值、第一次開啟審查者時收到 `01-implement.yaml` 的絕對路徑。已開啟的 Session 收到的後續訊息在 1.3 才改，這裡不驗。先確認測試因 `{record}` 未被替換而失敗。
- [x] 1.2 新增產生結尾的函式（design D2），並讓開啟角色時的第一則訊息接上它；範例與內建文字此時仍含寫交件單的說明，暫時重複。測試要求：對 `implement`、`review`、`finish` 三個階段，從假 host 收到的第一則訊息擷取結尾的指令，只補上 status、note 與（審查）報告路徑後實際執行，writer 寫出交件單並可讀回；審查的 `head` 是交過來的 commit，即使執行前把 checkout 的 HEAD 移到別的 commit；自訂 prompt 不含任何 writer 字樣時仍成立。
- [x] 1.3 後續輪次改用階段的訊息（design D1）：`to_reviewer()` 與 `to_implementer()` 傳訊給已開啟的 Session 時，送出 `loop.yaml` 記錄的 prompt 加結尾，並填入 `{record}`；刪除 `_review_text()`、`_repair_text()` 與 `open_role()` 的 `extra` 參數。同一個 task 內更新從訊息擷取指令的測試（`test_design_cases.py` 的 `test_design_52`、`test_design_53`）與任務迴圈、設計迴圈比對後續訊息的測試；只比對舊措辭的斷言刪除。測試要求：`specs/agent-handoff-routing` 的 "Every handoff sends the stage's message" 每個情境各有一個測試，使用測試自己提供的短 prompt；已開啟的實作者被退回時收到審查交件單的絕對路徑；第 1 輪與第 2 輪審查訊息的開頭只差輪次與 commit；第 1 輪審查退回時，以同一張退回單核對兩條路徑：沿用原實作者，以及以 `handoff-set … --replace` 換人。兩者的階段文字、`{round}`（都是 2）、受審 commit、報告與交件單路徑相同；換成同工具同 model 時整段文字相同；換成另一個工具（Claude Code 換 Codex）時，`{author}` 與結尾的啟動資訊顯示新角色的工具與 model，其餘相同。一般迴圈與任務迴圈各驗一次（"Round of a repair"、"Round of a review" 情境）。
- [x] 1.4 收尾重試改用收尾階段的訊息（design D1）：`commands/finish.py` 的 `retry()` 兩條路徑都送階段訊息，`{record}` 是那張 `finish/blocked` 交件單；刪除寫死的 `openspec-commit` 指示。測試要求：`specs/agent-crew-launcher` 的 "A finish retry sends the finish stage's message" 三個情境，使用自訂的 finish prompt 與 instructions；既有 "A blocked finish can be retried" 的測試維持通過。
- [x] 1.5 由 starter 擔任的實作階段（design D7、D11）：`_NOT_WITH_STARTER` 允許實作與審查階段的 `prompt`；設計迴圈的 `loop.yaml` 寫入 `implement_template.prompt`，審查者的 prompt 改用階段的 `prompt`；審查退回時作者收到該 prompt 加結尾，不含啟動資訊句；`loop.yaml` 沒有該 prompt 時以 `user:no-stage-prompt` 停下並通知一次。此時設計 workflow 沒寫 prompt 仍退回內建文字，到 3.2 才改為必填。測試要求：`specs/agent-handoff-design-loop` 的 "Design loop messages come from the workflow's stages" 三個情境，以及 `specs/agent-handoff-routing` 的 "A stage without a recorded prompt is not handed a round" 四個情境：`blocked: starter` 時作者收到一則不含 writer 指令的狀態報告，`blocked: user` 時零則，再次路由都是零則；作者收到的實作階段訊息中 `{round}` 是下一輪的數字。

## 2. 範例檔與任務迴圈

- [x] 2.1 `task_default` 與範例檔（design D8、D9），在同一個 task 完成，因為既有測試會比對 `BUILTIN` 與範例檔的完整內容：`workflows.yaml` 接受頂層鍵 `task_default` 並檢查；`handoff-start --name` 在沒有 `--workflow` 時使用它，檔案沒設時拒絕。`template/common/skills/agent-handoff/workflows.example.yaml` 改成四個 workflow、每個階段都有 `prompt`、新增 `task_default` 與 `task-review-flow`；`roles.example.yaml` 新增 `task_engineer`、`task_reviewer` 並為各角色補上 `instructions`；兩個檔頭的說明註解改寫成新規則。`BUILTIN` 同步成與範例檔相同的內容。測試要求：`specs/agent-handoff-workflows` 的 "task_default names the workflow of task loops" 五個情境，`specs/agent-handoff-task-loop` 的 "A task loop uses the task workflow" 四個情境；範例 workflows 檔可被 `parse()` 接受，與範例 roles 檔一起可通過 `stage_roles()`；形狀符合 "Shapes of the example workflows" 情境；既有的範例一致性測試維持通過。不比對措辭。

## 3. 移除內建內容

- [x] 3.1 `tests/handoff/` 的測試環境改為在測試 repo 放入範例檔的複本（`loopfixture.py`、`handoffcases.py`），然後刪除 `workflows.py` 的 `BUILTIN`、`BUILTIN_SOURCE` 與比對兩者的測試；`load()` 在檔案不存在時拒絕（design D5）。測試要求：`specs/agent-handoff-workflows` 的 "Workflows are read only from the project's workflows.yaml" 四個情境，以及 "Doctor checks the workflows file" 的 "Workflows file is missing"；拒絕的情境斷言結束碼、沒有建立迴圈目錄、沒有開啟 Session。
- [x] 3.2 `prompt` 必填並刪除內建任務文字（design D6）：`_REQUIRED` 加入 `prompt`；刪除 `prompts.STAGE_PROMPTS`；`compose()` 只合併階段文字與 `instructions`；`stage_roles()` 移除 `task_` 前綴與設計迴圈的專用文字來源，並處理非設計迴圈的 `design_review` 區段（design D7）。測試要求：`specs/agent-handoff-workflows` 的 "Every stage sets its prompt" 四個情境與 "A workflow whose implement role is starter is a design workflow" 五個情境；`handoff-doctor` 與 `handoff-start` 對同一個檔案給出相同訊息。
- [x] 3.3 刪除 prompt 的 Skill 呼叫轉換（design D4）：`retool()` 只保留 Session 名稱；刪除 `EMBEDDED_SKILLS`、`skill_prefix()` 與只為轉換存在的程式；`handoff-start` 的 `--impl`／`--review` 與 `handoff-set` 換工具時不再改 prompt。測試要求：`specs/agent-crew-launcher` 的 "An override that changes the tool also changes the session name" 三個情境；`specs/agent-handoff-antigravity` 的 "Antigravity override" 情境（Codex 換成 agy：名稱跟著換，prompt 開頭的 `$change-impl-review` 不變）；`specs/agent-handoff-workflows` 的 "Skill call is not rewritten" 情境。原本驗證轉換結果的測試刪除。
- [x] 3.4 更新 `specs/agent-crew-launcher` 的 "A role template must not set prompt"：`design_review` 設了 `prompt` 時的訊息不再提內建任務。測試要求：該條文三個情境。
- [x] 3.5 確認 runtime 不再含任務文字：`handoff_runtime/` 中給角色的中文訊息只剩結尾（design D2）、`prompts.author()` 與通知／錯誤訊息。更新 `commands/start.py`、`commands/doctor.py` 的 `USAGE` 與模組說明中提到 built-in workflow 的文字。測試要求：`tests/test_python_lint.sh` 通過；`handoff-start --help` 與 `handoff-doctor --help` 的內容與行為一致。

## 4. 專案安裝程式

- [x] 4.1 `scripts/skills/install.sh` 在 `workflows.yaml` 不存在時從範例複製（design D10），條件與建立 `roles.yaml` 相同。測試要求：`tests/installer/` 新增測試，涵蓋 "The installer creates workflows.yaml when it is missing" 的 "New repository" 與 "Existing file is kept"，以及設了 `WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED=1` 時不建立。
- [x] 4.2 兩個警告（design D10）：既有 `workflows.yaml` 的 `role:` 行多於 `prompt:` 行；已安裝的 runtime 的 `workflows.py` 仍有 `BUILTIN = `。測試要求：`tests/installer/` 各有觸發與不觸發的測試，斷言安裝照常完成、檔案未被修改，以及輸出中出現檔名；不比對整句措辭。
- [x] 4.3 執行 `bash scripts/skills/install.sh`，把範例檔與 Skill 安裝到本 repo 的 `.claude/`、`.agents/`。測試要求：`python3 -I -B tests/installer/test_all.py installed_sync` 通過。

## 5. Skill 與文件

- [x] 5.1 更新 `template/common/skills/agent-handoff/SKILL.md` 中提到內建任務、內建 workflow 與 Skill 呼叫轉換的段落，再重跑安裝程式。非行為變更。測試要求：`installed_sync` 通過；文中的指令與 `handoff-write --help` 一致。
- [x] 5.2 更新 `docs/agent-handoff/configure.md`（新增升級步驟：補 `prompt`、補角色的 `instructions`、`task_default`）、`docs/agent-handoff/README.md`、`docs/agent-handoff/hosts.md` 中提到 Skill 呼叫語法轉換的段落、`scripts/handoff/README.md`、`AGENTS.md` 的 agent-handoff 段落；`docs/agent-handoff/diagrams/` 中若有圖畫出內建 workflow 或兩套訊息，一併更新（只用 SVG）。非行為變更。`configure.md` 的升級步驟要包含升級前備份與回復步驟（design Migration Plan）。測試要求：文件中的指令可照著執行；連結有效；把新版範例 workflows 檔照回復步驟處理後，以升級前的 runtime（`git archive 6461da4` 匯出的 `handoff_runtime`）讀取，整份檔案被接受且 `coding-review-flow` 與 `design-review-flow` 都可選取，結果記在審查報告。

## 6. 整合驗證

- [x] 6.1 執行 `tests/run_all.sh`，全部通過。測試要求：結束碼 0；有失敗時列出並修正，不跳過。
- [x] 6.2 `openspec validate move-handoff-task-text-to-config --strict` 通過。

## 7. 最後驗收（合併並升級 runtime 後，用真的 Agent）

- [ ] 7.1 更新本 repo 的本機設定 `.agent-handoff/workflows.yaml` 與 `roles.yaml`（不進版控，需使用者同意後才改），執行 `handoff-doctor` 無 `fail`。
- [ ] 7.2 以範例的 `coding-auto-flow` 跑完一個小的 change，並讓第一輪審查不通過。驗收：實作者使用了 `openspec-apply-change` 並以 `git-commit-writer` 提交；審查者使用了 `change-impl-review`；收尾者使用了 `openspec-commit`；每個角色都寫出交件單；第 2 輪的訊息與第 1 輪是同一段 prompt。
- [ ] 7.3 跑一次 `design-review-flow` 並讓第一輪審查不通過。驗收：審查者使用了 `change-design-review`；作者收到實作階段的 prompt 與寫交件單的指令，並照著寫出交件單。
- [ ] 7.4 跑一次任務迴圈（`handoff-start --name … --prompt …`）。驗收：使用 `task-review-flow`；兩個角色都讀了任務檔，沒有呼叫 OpenSpec Skill。
- [ ] 7.5 在沒有 `workflows.yaml` 的暫存 repo 執行 `handoff-start`，確認拒絕訊息指向範例檔與安裝程式；執行專案安裝程式後可以啟動。

## Workflow follow-up

- 7.1 到 7.5 需要升級 runtime，不在實作迴圈內執行，保持未勾選並列在審查報告的「尚待最後驗收」。
- 使用者完成最後驗收後才以 `openspec-commit` 封存。

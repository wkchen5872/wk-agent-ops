# Tasks

## 1. Antigravity 角色範本

- [x] 1.1 `harness.py` 新增 `agy` harness（design D1、D2）：`tool` 為 `Antigravity`、`skill_prefix` 為 `/`、`argv` 帶入 `agy --model <model> --effort <effort>`；
  兩個宿主皆以單次 `--settings` 信任該角色的 worktree。只在 Herdr app 的 argv 末尾加入 `-i`，用來接收宿主的首則 task。
  `check_template` 在有效 host 為 `xirp` 時拒絕，訊息列出 `herdr`、`herdr-app`；`--impl`／`--review` 接受 `agy:<model>:<effort>`；
  未知 harness 的錯誤訊息列出 `claude`、`codex`、`pi`、`agy`；`start.py`、`role.py` 的 `--help` 與 `check_template` 的錯誤訊息列出新格式。
  - 測試要求：先寫失敗測試（`tests/handoff/unit/test_harness.py`、`test_prompts.py`）：`agy` 在 `HARNESSES`；`argv`；override 解析；
    `harness: gemini` 的錯誤列出四個合法值；未設 host 與 `host: xirp` 被拒且訊息列出兩個 host；`herdr`／`herdr-app` 通過；
    `implement`、`review`、`finish` 三種角色都接受 `agy`；設定 `provider` 被拒；以 `--review agy:…` 從 `codex` 換成 `agy` 時，
    prompt 的 `$change-impl-review` 改為 `/change-impl-review`、名稱 `codex - review - {change}` 改為 `agy - review - {change}`。
- [x] 1.2 新增 `tests/handoff/fakes/agy`（`--version` 印出版本），`happ.sh` 加一個 `harness: agy`、`host: herdr-app` 的迴圈案例。
  - 測試要求：先寫失敗的黑箱測試：`handoff-start` 交給假 `herdr-app` 的 `--argv` 含模型、effort、該 worktree 的單次信任及 `-i`；審查者以假 `hc send` 收到訊息；
    `hc get` 回報 foreground `agy` 時，傳訊前的確認通過。

## 2. Stop hook 的登記與檢查

- [x] 2.1 `install.sh` 的 Antigravity 登記（design D3）：已有一個以上 command 含 `handoff-route` 的 Stop handler 時不寫檔，印出「已登記，未變更」；
  一個都沒有時把 handler 附加到 `agent-handoff` 群組的 `Stop` 陣列（群組或陣列不存在時建立，同名群組原有的 handler 與事件保留），
  印出「已登記 Antigravity Stop hook（群組 agent-handoff）」，檔案不存在時建立；`agent-handoff` 或其 `Stop` 型別不符時在寫檔前以非零結束；
  結尾提示「之前開的 agy session 不會派送，請開新 session」。
  - 測試要求：先寫失敗的黑箱測試（`tests/handoff/install.sh` 或 `hookinstall.sh`）：
    檔案不存在 → 建立並有一個 handler；已有手動排版的 `herdr`、`telegram-notify` 群組，連跑兩次 → 以 `jq -S .` 比對兩個群組的值不變、
    恰有一個含 `handoff-route` 的 handler；已有改名為 `my-handoff` 的有效群組，連跑兩次 → 檔案逐位元組不變、恰有一個 handler、doctor 為 `ok`；
    已有兩個各含有效 handler 的群組，連跑兩次 → 檔案逐位元組不變、兩個 handler 都在；
    已有同名 `agent-handoff` 群組（內含執行 `my-check.sh` 的 Stop handler 與一個 `PreInvocation` handler），安裝 → 重跑 → 執行 design
    Migration Plan 的 rollback 指令 → 兩個原 handler 與 `PreInvocation` 全程保留，rollback 後 JSON 值與安裝前相同；
    寫入的 command 等於 `install.sh` 的 `HOOK_CMD`（`$HOME` 已展開成絕對路徑，不含字面 `$HOME`）；
    `agent-handoff` 不是物件 → 非零結束、檔案逐位元組不變；
    每次執行的輸出符合 design D3 的表格（新增時一種訊息，其他情況「已登記，未變更」）。
  - `codex-add-antigravity-harness-r01/F-02`：`bash tests/test_agent_handoff.sh hookinstall` 在受審版 exit 1，原相對 symlink 被換成一般檔案。
    修正後 exit 0，連結與既有群組保留，目標只新增一筆登記，重跑逐位元組不變，失效連結則回報錯誤且維持原樣。
    另在隔離 HOME 令目標的 `mv` 回傳 7，確認連結和目標完整且暫存檔已清理。依設計執行 rollback 後，目標 JSON 恢復原值且連結保留。
- [x] 2.2 `agy` 的 `check_trigger`：任一群組的 `Stop` handler 含 `handoff-route` 為 `ok`，否則 `fail harness` 並提示執行 `scripts/handoff/install.sh`。
  `Harness` 新增 `herdr_integration`（預設為 `name`，`agy` 為 `antigravity-cli`），`hosts/herdr.py` 的 integration 檢查改用它（design D6）。
  - 測試要求：先寫失敗測試：`doctor.sh` 中未登記為 `fail harness`、已登記為 `ok`、`agy --version` 印在 harness 行；
    `herdr integration status` 列出 `antigravity-cli: current` 時 `agy` 角色為 `ok`；`claude`、`codex`、`pi` 的 integration 檢查結果不變。

## 3. route 讀 Antigravity 的 hook 輸入

- [x] 3.1 `commands/route.py`（design D4）：輸入有 `fullyIdle` 且不是 `true` 時，在讀取交件單前結束、不寫任何標記；
  可歸屬的 Stop（非 `--foreground`、交件單沒有 `.notified`）在 `session_id` 缺少時用 `conversationId` 作為 native，輸入有 `modelName` 時
  log 記錄它且不加 `(template)`；不可歸屬時不使用這兩個欄位。
  - 測試要求：先寫失敗測試（`tests/handoff/unit/test_route_cmd.py`）：
    同一張交件單依序輸入 `fullyIdle` 為 `false → true → true`，第一次不派送、不產生 `.routed`／`.notified`，後兩次合計只派送一次；
    沒有 `fullyIdle` 的 Claude 輸入照常派送（回歸對照）；
    herdr-app 角色可歸屬的 Stop，log 為 `native=<conversationId>`、`model=<modelName>`；
    A 的交件單第一次派送失敗後，由另一個 `conversationId`／`modelName` 的輸入觸發重試 → log 為 `session=unknown`、模型為範本值加 `(template)`，
    通知不含該 session；`--foreground` 帶相同輸入 → 同樣不採用；
    沒有 `modelName` 的 herdr 角色仍記錄範本模型加 `(template)`（回歸對照）。

- [x] 3.2 首次派送只由交件者本人觸發（design D4）：`Harness` 新增屬性 `waits_until_idle`（`agy` 為真，其他為假）；交件角色的 harness
  為真、這是第一次嘗試（沒有 `.notified`）且不是 `--foreground` 時，停下者必須是 `loop.yaml` 中該角色的 session
  （herdr：`HERDR_ENV=1` 時的 `HERDR_PANE_ID`；herdr-app：`HC_TERMINAL_ID`），且 `loop.yaml` 記錄了 `<role>.native_session` 時，輸入的
  `conversationId` 必須相同；否則不做事、不標記、不寫 log。
  - 測試要求：先寫失敗測試（`tests/handoff/unit/test_route_cmd.py`）：herdr-app 上 agy 實作者的交件單依序收到
    A（`HC_TERMINAL_ID=t1`，`fullyIdle: false`）→ B（`t2`，`true`）→ A（`t1`，`true`），B 不派送、不產生 `.routed`／`.notified`、
    routing log 無 B 的紀錄，A 派送一次並記錄 A 的 `conversationId`、`modelName`；herdr 上以 `HERDR_PANE_ID` 做同樣的序列；
    沒有 pane 與 terminal 變數的 `true` Stop 不派送；herdr 角色記錄 native `c-1` 時，同一個 pane 的 `conversationId: c-2` Stop 不派送、
    不標記、不寫 log，缺少 `conversationId` 的 Stop 也不派送而 `--foreground` 仍可派送；herdr-app 角色沒有記錄 native 時，同一個
    terminal 的 Stop 照常派送；第一次派送失敗後，B 的 Stop 照常觸發重試（F-03 情境）；
    `--foreground` 照常派送；Claude 角色的交件單由其他 session 先觸發時照現行派送（回歸對照）。

## 4. 文件

- [x] 4.1 更新 `docs/agent-handoff/configure.md`（`harness: agy`、只能用 herdr／herdr-app）、`docs/agent-handoff/hosts.md`、`docs/agent-handoff/README.md`
  （系統需求與安裝後要開新的 agy session）、`scripts/handoff/README.md`（harness 清單），以及 `template/common/skills/agent-handoff/roles.example.yaml`
  的 Antigravity 範例（註解狀態），再執行 `bash scripts/skills/install.sh` 同步安裝副本。
  - 測試要求：非行為變更；檢查連結與範例和 `roles.yaml` 格式一致，`bash tests/test_agent_handoff.sh unit` 中讀取範例的測試通過。

## 5. 驗收

- [x] 5.1 執行完整測試 `bash tests/run_all.sh`，全部通過。
  - 測試要求：記錄指令與結果摘要。
- [x] 5.2 在 Herdr app 實跑（無法自動化，design「TDD 策略與測試邊界」）。實作前寫下步驟與預期，實作後記錄實際結果、`agy --version` 與
  herdr-core 版本於 Work Item 或 PR。
  - 準備：`bash scripts/handoff/install.sh`，記下它印出的是「已登記 Antigravity Stop hook」還是「已登記，未變更」（rollback 依此處理）；開一個新的 agy session，確認 `cli.log` 載入的 hooks 數量包含 `agent-handoff`。
    建一個測試用 change，其 tasks 只要求在 README 加一行，並要求實作者在寫完交件單後「在背景執行 `sleep 20`，完成後回報」。
    用未曾信任的 worktree 確認首則提示可執行，並比對全域信任清單。
    `roles.yaml`：頂層 `host: herdr-app`；`implement`、`review` 都是 `harness: agy`；`finish.trigger: ask`；`max_rounds` 至少 2；
    review prompt 為測試加註「這是驗收測試：第 1 輪一律以 `changes-required` 結束，要求在 README 再加一行；第 2 輪起照常審查」。
    `handoff-doctor <change>` 全部 `ok`。
  - 逐跳預期：

    | 跳 | 停下的角色與交件單 | 應收到訊息的角色 | 該筆 routing log 的值來源 |
    |---|---|---|---|
    | 1a | agy 實作者寫完 `implement/done` 後啟動背景 `sleep 20` 停下（`fullyIdle: false`） | 無；交件單維持未處理 | 不寫 log |
    | 1b | 同一個實作者在 `sleep` 結束、回報後停下（`fullyIdle: true`） | 審查者以 `agy` 開在同一個 space 的新 tab，收到第 1 輪審查 prompt | 實作者這次 Stop 的 `conversationId`、`modelName`（無 `(template)`） |
    | 2 | agy 審查者寫 `review/done/changes-required`（round 1，未達上限）停下 | 實作者收到報告路徑與 commit | 審查者這次 Stop 的 `conversationId`、`modelName` |
    | 3 | agy 實作者修正後寫 `implement/done`（round 2）停下 | 審查者收到第 2 輪審查訊息 | 實作者這次 Stop 的值 |
    | 4 | agy 審查者寫 `review/done/pass` 停下 | 無 agent 收到訊息；使用者收到「請執行 handoff-finish」通知 | 審查者這次 Stop 的值 |

  - 收尾：`handoff-cleanup <change> --abandon --yes`，Herdr app 的 space 與 tab 關閉、worktree 移除、分支保留。

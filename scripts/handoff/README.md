# Agent Handoff Runtime — 腳本與維護者指南

本目錄存放多 Agent 交接迴圈的本機 Runtime：入口 shim（`handoff-start`、`handoff-set`、`handoff-finish`、`handoff-cleanup`、`handoff-doctor`、`handoff-route`、`handoff-write`、`handoff-pi-trust`）與 Python package `handoff_runtime/`。

- **使用者安裝、設定與指令教學**：請參閱 **[docs/agent-handoff/README.md](../../docs/agent-handoff/README.md)**。
- **交件單規格（`handoff-write` 的欄位與各角色何時寫）**：請參閱 **[docs/skills/agent-handoff.md](../../docs/skills/agent-handoff.md)**。

---

## 維護者擴充指南（For maintainers）

八個入口都以 symlink 指向 Python 程式 `handoff-shim`。安裝器會複製成保留各自名稱的可執行檔：`handoff-route`、`handoff-write`、`handoff-pi-trust` 裝在 `~/.config/wk-workflow/handoff/`（給 Agent 與 hook 用，不在 `PATH` 上），其餘裝在 `~/.local/bin`。
程式以入口名稱選擇子指令，確認 Python 版本後載入 `handoff_runtime.cli`。安裝前，`python3` 必須為 3.9 以上。
安裝後若 Python 被降版，`handoff-route` 以 0 結束、`handoff-pi-trust` 以 1 結束，其餘入口會說明版本需求並以 1 結束。
若 `python3` 已被移除，由作業系統或宿主回報無法啟動。Python 程式慣例見 [docs/conventions.md](../../docs/conventions.md#8-python)。

交接迴圈拆分為三個正交維度：**Session Host** × **Harness（AI 工具 CLI）** × **Model**。`handoff_runtime/` 以兩張註冊表挑選實作，`commands/` 的各指令只透過它們互動：

支援的 harness 為 `claude`、`codex`、`pi` 與 `agy`。`agy` 只在 `herdr` 和 `herdr-app` 啟動。

- **Host 註冊表**（`hosts/__init__.py` 的 `HOSTS`）：每個 host 是一個模組（`xirp.py`、`herdr.py`、`herdr_app.py`），提供 `check`（doctor 的 host 檢查行）、`open`、`message`、`exists`、`close`、`close_role`，`report`（傳一則訊息給迴圈的 starter，只試一次、不保存未確認的內容），以及設計迴圈與 starter 用的 `agent_of`、`cwd_of`：宿主回報的該 Session 本身的 agent 與工作目錄（Herdr app 讀 `hc get` 的 foreground 與 `cwd`、Xirp 讀 `currentAgent` 與 `worktreePath`、herdr 讀 `agent get` 與 `pane get`），無法判斷時回傳 `None`。`open` 與 `message` 回傳 `hosts/delivery.py` 的 `Delivery`（CONFIRMED、UNCONFIRMED 或 FAILED）；未確認送達的保存與防重送（`keep`、`pending_file`、`guard`）在同一個模組，與 host 無關。
- **Harness 註冊表**（`harness.py` 的 `HARNESSES`）：每個 harness 是 `Harness` 的子類別，宣告 `name`、`tool`、`xirp_effort_key`、範本需要的欄位，並實作 `check_trigger` 等方法。`argv`（agent 的指令列）由基底轉呼叫共用套件 `scripts/agent/agent_runtime/agents.py` 的 `AGENTS[name].argv`，與 `agent-start` 共用同一份。Pi 專用的 hook（`ready`、`prepare_worktree`、`record_check`、`owned_file` 等）在基底是空實作，Pi 的實作在 `pi.py`。override 字串在 `parse_override` 解析。`tests/handoff/test_structure.py` 檢查 `harness.py`、`pi.py`（與 Pi trigger 專用的 `commands/pi_trust.py`）之外沒有程式寫出 harness 名稱或使用 `pi` 模組。

- **Workflow**（`workflows.py`）：只讀取主 worktree 的 `.agent-handoff/workflows.yaml`（沒有時 `load` 拒絕並指向 Skill 的 `workflows.example.yaml` 與專案安裝程式；runtime 不定義 workflow），頂層接受 `default` 與選用的 `task_default`（`parse` 以 `task_error` 檢查它適合任務迴圈）。workflow 有兩個以上任意名稱的階段，每個階段接受同一組 key（`_KEYS`、`_REQUIRED`），`_workflow` 與 `_graph_error` 檢查 D1 的規則：階段名稱（`stage_name_ok`、`RESERVED`）、`next`／`failure` 的目標、只沿 `next` 必到 `end`、每個階段可到達、被 `failure` 指向者必設 `max_round`、起始階段不設 `worktree` 與 `failure`。起始階段的保留值 `role: starter`（`Workflow.design`）代表設計迴圈。`handoff-start` 與 `handoff-doctor` 以 `stage_roles` 把迴圈要開啟的階段（`opened_stages`）的角色寫成暫存檔，區段以 `scratch_sec` 命名（階段名稱；設計迴圈用角色名稱）。寫入時每個區段的 `prompt` 由 `prompts.compose` 組成：階段的 `prompt` 接角色的 `instructions`，照原文；之後的覆寫與各輪只讀 `loop.yaml` 記錄的 prompt。每一則交給角色的訊息都由 `launch.stage_text`（以 `prompts.message`）產生：記錄的 prompt 填入佔位符，接 `prompts.record_line` 的結尾（形式只看階段有沒有 `failure`：關卡的 `--head` 是交過來的 commit），由角色擔任的階段再接 `prompts.author` 的啟動資訊。`loop.yaml` 以階段命名區段（`stage_<階段>`、`template_<階段>`、`session_<階段>`，另記 `start`），`model.Loop` 以階段名稱為鍵；沒有 `start` 的舊 `loop.yaml` 讀成沒有階段，路由以 `user:old-loop` 停下。`route.decide` 只依交件單的階段的 `next`／`failure` 與目標階段的 `max_round`（`worktree.stage_counts` 數各階段交件單）決定 `HAND_OVER`／`END`／`STOP`，`route.complete` 判斷迴圈是否完成（`handoff-cleanup` 使用）。階段的 `blocked` 與 workflow 的 `end` 寫成 `stage_<階段>.blocked` 與 `workflow_end`；`handoff-start` 以 `hosts.current` 找出執行它的 Session，宿主回報其中是支援的 Agent 時記為 `starter`／`starter_template`（`model.Starter`）。`commands/route.py` 的 `route_dir` 在通知使用者之後依兩者呼叫該宿主的 `report`，每份交件單一次（`.starter`）。`model.moved_settings_check` 拒絕 `roles.yaml` 中已移到 workflow 的設定；`model.UNUSED_SETTINGS` 列出已不使用、只提醒不拒絕的設定（目前是頂層 `host`，`model.unused_settings` 產生訊息），`handoff-start` 忽略它們，`handoff-doctor` 印成 `warn config`。`handoff-doctor --config`（`commands/doctor.py` 的 `_check_config`）只依檔案內容檢查 `roles.yaml` 與 `workflows.yaml`，每個檔案印第一個問題的 `fail config`，不檢查宿主與工具。

- **交付**（`commands/route.py` 的 `hand_over`）：每個階段同一套交付：`no_stage_prompt` 檢查、`prepare_worktree`（`worktree.stage_worktree` 決定起始 worktree 或 `<起始 worktree>-<階段>`，第一次交付時建立並複製 `loop.yaml`、記錄 `session_<階段>.worktree`；接手 worktree 不是交件單所在的 worktree 時必須乾淨；分支不在接手 worktree 時以 `worktree.branch_holder` 向 git 查出持有者，確認兩邊乾淨、持有者 `checkout --detach`、接手者取出分支，失敗時持有者取回；最後接手 worktree 的 `HEAD` 必須等於交件單的 `head`），再開啟角色或傳訊給已開的 Session。送不出去一律是 retry，無法確認送達是 stop。`routing.log` 的動作以階段名稱開頭（`<階段>:opened:<session>` 等）；上一份報告由 `prev_report` 取設了 `failure` 的階段寫的交件單中最新一張附了報告的。

- **交件單寫入**（`commands/write.py`）：`handoff-write` 檢查參數：`--role` 是合格的階段名稱，且有 `loop.yaml` 時必須是迴圈的階段；`--status` 為 `done`、`failure` 或 `blocked`，`failure` 只給設了 `failure` 的階段且必須有 `--report`；`--note` 必填；`--report` 任何角色都可給，由 `_report_path` 解析符號連結後確認在這個 worktree 內，存成相對於 worktree 根目錄的路徑；收到已移除的 `--verdict` 時由 `verdict_refusal` 拒絕並寫明改用哪個 `--status`。之後依迴圈各 worktree 的紀錄（`worktree.loop_dirs`、`worktree.RECORD`）編號，輪次是這個階段自己的交件單數量（`worktree.stage_counts`，含這一張），再以暫存檔加硬連結寫出，不覆寫既有交件單；拒絕時拋出 `HandoffError`，由 `cli.main` 印成 `handoff-write: <原因>` 並以 1 結束。Pi Session 的 `agent` 區塊經 `harness.agent_block` 由 `pi.agent_block` 產生，不需要 `jq`。`prompts.handoff_write()` 回傳與執行中 `handoff_runtime` 同層的入口路徑（已 shell 引號處理），供 `{handoff_write}`、派送與收尾訊息使用；設計審查迴圈直接呼叫 `write.write`（帶固定的 note）。讀交件單結果的程式一律經 `model.Record`：`record_status` 把升級前帶 `verdict` 的交件單依固定對應讀成 `status`（任一為 `blocked` 讀成 `blocked`，`changes-required` 讀成 `failure`，`pass` 讀成 `done`，其他值讀成空字串＝無法判讀），檔案不改寫。`commands/route.py` 的 `prev_report` 取關卡階段最新一張附了 `report` 的交件單；`commands/cleanup.py` 的 `_archive` 歸檔每一張交件單附的報告：迴圈目錄內的一般檔案報告隨目錄複製，其他報告（迴圈目錄以外的，或經符號連結指到別處的）依交件單記錄的路徑原樣開啟，以內容放在 `ARCHIVED_REPORTS`（`worktree/`）下該檔實際位置的相對路徑，避免覆蓋 `task.md` 等迴圈檔案；複製失敗時停止清理，什麼都不移除。

- **單獨開啟角色**（`commands/start.py` 的 `start_role`）：`handoff-start [<branch>] --role <role>` 讀 `roles.yaml` 的區段，先拒絕 `prompt`、`profile`，再由 harness 的 `alone_model` 給出 `agent-start` 的 `--model`（Pi 先以 `pi.verify` 檢查憑證與 `billing`，回傳 `<provider>/<model>`），之後呼叫 `agent_runtime.start.main`，傳入工具、effort、決定的 host（`--host`、角色的 `host`、`hosts.current()`，都沒有時拒絕）與 `instructions` 加 `--prompt`；有分支時加 `--worktree`。不讀寫任何 handoff 狀態。

- **改進行中迴圈**（`commands/role.py`，入口 `handoff-set`；檔名沿用改名前）：接受迴圈的任何階段，起始階段只拒絕 `--worktree new`，設計與任務迴圈也拒絕它。換人前 `_role_change_files` 依 harness 檢查新角色能否用它將工作的 worktree（起始 worktree 照現況；自己的 worktree 看等待中的交件單會交給它的 commit）。換人後由 `_hand_waiting` 決定是否立即交付：沒有交件單且是起始階段時以第 1 輪開啟；最新的交件單 `route.decide` 判定交給這個階段、且路由已處理過它（已標記或已通知，最後一筆動作不是 `user:` 停止），或它是這個階段自己的 `blocked` 交件單時，以 `commands/route.py` 的 `hand_over` 交付（`check_head=False`：舊角色留下的變更不檢查）。只讀 `routing.log` 動作的 `user:` 前綴，不讀階段名稱。交付失敗或因準備 worktree 停下時，交件單保持未處理並通知一次，之後以 `handoff-route --foreground` 重試。`pending_prompt` 的角色，不加 `--replace` 時對 `handoff-set` 不算已開啟（沿用同一 pane，override 須與範本的 `SNAPSHOT_KEYS` 相同，否則拒絕）。`--max-round` 適用任何階段，由 `_set_max_round` 寫入每份 `loop.yaml`（值的檢查共用 `workflows.max_round_ok`），再看迴圈最新的交件單：`routing.log` 最後一筆是 `user:round-limit` 且 `route.decide` 依新上限不再停下時，移除 `.routed`／`.notified` 中的該筆，在交件單所在的 worktree 執行一次前景派送。

- **設計審查迴圈**（`commands/design.py`）：`handoff-start` 選出 workflow 後，起始階段角色為 `starter` 時交給 `start_design`，辨識作者（`author`）、檢查 `--session` 給的 Session、寫 `phase: design` 的 `loop.yaml`（作者是起始階段的 adopted Session，同時記為 starter；其他階段的範本從各自的角色複製）、以 `commands/write.py` 寫作者的起始階段第 1 張交件單（失敗時印出原因、移除本次寫入的檔案），再以 `commands/route.py` 的 `route_dir` 就地派送。派送決策（`route.decide`）只在走到 `end` 時看 phase（設計通過以 `user:design-pass` 停下）；`handoff-set` 對設計迴圈只放行 `--max-round`；作者收到起始階段記錄的 prompt 接結尾，沒有啟動資訊；`commands/cleanup.py` 依 `adopted` 決定保留哪些 Session。作者可用的工具由 harness 的 `can_author` 決定（Pi 為否）。

- **任務迴圈**（`commands/start.py` 的 `--name`）：沒有 OpenSpec change 的迴圈，執行 workflow 的全部階段。`workflows.task_error` 拒絕有階段設 `worktree: new` 或起始角色為 `starter` 的 workflow，`workflows.select(..., task=True)` 在沒有 `--workflow` 時用 `task_default`（沒設就拒絕）。`_start` 帶任務文字時走 `--worktree here` 的路徑但不查分支與 change：`_task_checkout` 要求目前 checkout 乾淨且沒有同名迴圈，`loop.yaml` 寫 `phase: task` 與 `base`，任務存成 `task.md`。之後沿用一般派送（不搬移分支），`handoff-set` 拒絕 `--worktree new`，`handoff-finish` 拒絕任務迴圈。`commands/cleanup.py` 把任務迴圈歸檔到 `task-NN/`，保留 checkout 與分支。同名 change 的 `handoff-start`（`_start` 與 `design._refuse_existing`）在任務迴圈存在時拒絕。

- **收尾捷徑**（`commands/finish.py`）：`handoff-finish <change>` 以 `worktree.branch_holder` 找出取出 `feature/<change>` 的 worktree，在那裡呼叫 `start_role("", "closer", change)`；不讀交件單、不寫 `loop.yaml`、不通知。

### 新增一個 Harness 的步驟

1. 在 `scripts/agent/agent_runtime/agents.py` 的 `AGENTS` 加入該工具的指令列與內建預設 model（`tests/agent/test_agents.py` 補案例）。
2. 在 `harness.py` 新增 `Harness` 子類別並加入 `HARNESSES`；需要新的 `roles.yaml` 欄位時，在 `fields` 宣告並更新 `model.RoleTemplate`。
3. 若新增 override 格式，在 `harness.py` 更新 `OVERRIDE_FORMAT`、`_OVERRIDE` 與 `parse_override`。
4. 僅在該工具需要開立前檢查、worktree 設定檔或交件單 `agent` 區塊時（如 Pi），覆寫基底的對應 hook。
5. 在 `tests/handoff/test_harness.py` 補齊案例，執行 `python3 -I -B tests/handoff/test_all.py unit` 與完整測試 `python3 -I -B tests/handoff/test_all.py`。

### 新增一個 Host 的步驟

1. 在 `hosts/` 新增模組，實作上述操作（含 `agent_of`、`cwd_of`），加入 `HOSTS`，並把名稱加入 `model.HOST_NAMES`（`unit` 區段檢查兩者一致）。
2. host 不支援某個操作時明確拋出 `HandoffError`，並記錄在 `docs/agent-handoff/hosts.md`。
3. 在 `tests/handoff/fakes/` 新增該 host 的假 CLI，補齊黑箱案例，再執行完整測試。

---

## 升級與回退 Python 入口

在沒有進行中迴圈時，從本 repo 根目錄重跑 `bash scripts/handoff/install.sh`。
它會先執行 `scripts/agent/install.sh`，把共用套件安裝到 `~/.config/wk-workflow/agent/agent_runtime/`（並安裝 `agent-start`）；
handoff 入口從同層的 `agent/` 載入它。只更新 repo 而沒重跑安裝器時，handoff 指令會停止並說明要重跑 `bash scripts/handoff/install.sh`。
安裝器將 Claude Code、Codex、Antigravity 的原有 handoff Stop hook 改為透過 `python3` 執行。
在新 Codex Session 的 `/hooks` 重新信任「Agent 交接派送」，既有 Pi Session 執行 `/reload`，Antigravity 開新 Session。

回退時從舊版 checkout 重跑安裝器前，先將三個宿主的 handoff Stop hook 直譯器改回 Bash，以保留原有欄位。
設定檔位置與操作順序見[升級及回退步驟](../../docs/agent-handoff/README.md#升級到-python-入口)。

## 升級：範例檔與 `handoff-doctor --config`

Runtime 與專案 Skill 一起升級：先 `bash scripts/handoff/install.sh`，再在各專案 `bash scripts/skills/install.sh`。專案安裝程式每次把三個範例檔覆寫到 `.agent-handoff/`，最後執行 Runtime 的 `handoff-doctor --config` 並轉述：有 `fail config` 時以結束碼 2 結束（已安裝，設定要改），只有 `warn config` 時照常結束。Runtime 還沒有 `--config` 時，安裝程式只提醒升級 Runtime，說明設定檔未檢查。細節見[範例檔與設定檔檢查](../../docs/agent-handoff/configure.md#範例檔與設定檔檢查)。

## 升級：交件單只用一個 `status`

`handoff-write` 不再接受 `--verdict`，`--note` 改為必填，審查不通過寫成 `--status failure --report <報告>`。先升級 Runtime（`bash scripts/handoff/install.sh`），再升級各專案 Skill（`bash scripts/skills/install.sh`）；順序相反時，專案安裝程式會警告 Runtime 仍接受 `--verdict`。升級前寫下的交件單照固定對應讀取，進行中的迴圈可以走完，但角色拿到的是舊參數，第一次寫交件單會被拒絕，再依拒絕訊息改用新參數。回退步驟見[交接迴圈指南](../../docs/agent-handoff/README.md#升級交件單只用一個-status)。

## 升級：`handoff-write` 移入 Runtime

先升級 Runtime（`bash scripts/handoff/install.sh`），再升級各專案 Skill（`bash scripts/skills/install.sh`）；後者會移除 Skill 內舊的 `scripts/handoff-write` 與 `scripts/kv.sh`。順序相反時，專案安裝程式會警告 Runtime 沒有 `handoff-write`。進行中的迴圈拿到的是舊路徑，請先完成，或以 `handoff-cleanup <change-id> --abandon` 結束後重開。回退步驟見[交接迴圈指南](../../docs/agent-handoff/README.md#升級交件單寫入改由-runtime-提供)。

## Upgrading from the earlier entry names

Issue 與 PR 入口已從 `github-issue`、`github-pr` 更名為 `repo-issue`、`repo-pr`。請在沒有進行中迴圈時依序一起升級兩層：

1. 先執行 `bash scripts/handoff/install.sh` 升級本機 Runtime，再於各專案執行 `bash scripts/skills/install.sh` 升級專案 Skill。在 Runtime 未升級前，專案安裝程式會警告其仍指向 `github-pr`。
2. 專案內的 `.agent-handoff/roles.yaml` 由你自行維護，安裝程式僅會警告不會自動修改；請手動將其中的 `github-pr`、`github-issue` 改為 `repo-pr`、`repo-issue`。
3. 若須回退至舊版，請 `git revert` 後依相同順序重跑兩支安裝程式，再檢查並手動移除新版安裝的 `repo-*` Skills 與 agents。

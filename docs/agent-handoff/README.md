---
type: Playbook
title: Agent Handoff 交接迴圈指南
description: 使用 handoff-start、handoff-set、handoff-finish、handoff-cleanup 與 handoff-doctor 協調多 Agent 依 workflow 的階段自動接力（範例為實作、審查與收尾，也可自訂階段），以及建立 Change 後的設計審查迴圈。
tags: [handoff, workflow, xirp, herdr, herdr-app, agents, notify]
generated: { by: Codex/GPT-6, at: 2026-12-03T22:53:32+08:00 }
sources:
  - id: handoff-scripts
    resource: /scripts/handoff/README.md
    title: Agent Handoff Loop Scripts
  - id: handoff-skill
    resource: /template/common/skills/agent-handoff/SKILL.md
    title: Agent Handoff Skill
---

# Agent Handoff 交接迴圈指南

workflow 的各個階段由各自的 Agent 透過本機交件單自動接力，不需人工轉貼訊息。範例 workflow 是實作（`implement`）→ 審查（`review`），`coding-auto-flow` 再接收尾（`finish`）；階段的名稱與數量都由 `workflows.yaml` 決定，例如自訂 `deployment → log`。每個 Agent 完成一輪後以 `agent-handoff` 寫入交件單，Stop hook 隨即讀取，依該階段的 `next`／`failure` 透過工作階段宿主（`xirp`、`herdr` 或 `herdr-app`）交給下一個階段，或在需要人工介入時透過 Telegram 提醒你。[^handoff-scripts]

- **單機範圍**：交件單與 hook 只存在於本機，預設不 `push`、不開 PR、不寫 GitHub。跨人協作請透過 GitHub PR（`repo-pr`、`change-impl-review`），詳見 [本機開發四階段流程](../workflow/local-development.md)。
- **系統需求**：`git`、`python3` 版本 3.9 以上、`jq`（只有 `scripts/handoff/install.sh` 需要；寫交件單的 `handoff-write` 不需要）（macOS Command Line Tools 的 Python 3.9.6 即可），以及所用的宿主 CLI。支援 Claude Code、Codex、Pi（`pi`）與 Antigravity CLI（`agy`）。Antigravity 角色只能用 `herdr` 或 `herdr-app` + `hc`。其他角色也可用 `xirp`。
- **流程圖稿**：[啟動流程圖（SVG）](diagrams/agent-handoff-start.svg) · [交接迴圈圖（SVG）](diagrams/agent-handoff-loop.svg) · [收尾清理圖（SVG）](diagrams/agent-handoff-cleanup.svg) · [Runtime 分層圖（SVG）](diagrams/agent-handoff-runtime.svg)
- **流程與規劃圖稿**：[流程總覽（SVG）](diagrams/agent-handoff-workflow.svg) · [規劃的架構（SVG）](diagrams/agent-handoff-planned-architecture.svg) · [blocked 通知對象的四種情境（SVG）](diagrams/agent-handoff-blocked-routing.svg)

---

## 文件導覽

| 文件 | 說明內容 |
|---|---|
| [架構與運作原理](architecture.md) | 三軸架構（Host × Harness × Model）、Stop hook 派送流程與 Telegram 通知整合 |
| [目錄結構與 `roles.yaml` 設定](configure.md) | `.agent-handoff/` 目錄、角色欄位與佔位符、舊版設定升級、Pi 與 Antigravity 角色 |
| [Session Hosts 與疑難排解](hosts.md) | `xirp` / `herdr` / `herdr-app` 詳細行為、階段停下後怎麼繼續與常見問題排除 |
| [`agent-handoff` Skill 參考](../skills/agent-handoff.md) | Agent 端如何透過 `handoff-write` 寫入交件單與 YAML 欄位規格[^handoff-skill] |

---

## 快速開始：安裝

本系統分為**本機 Runtime（全域）**與**專案 Skill（每個 Repo）**兩層，升級或回退時兩層須保持相同版本：

```bash
bash scripts/handoff/install.sh                       # 1. 每台機器執行一次
bash scripts/skills/install.sh --target /path/to/repo # 2. 每個專案執行一次
```

1. **本機 Runtime** (`scripts/handoff/install.sh`)：
   - 安裝 `handoff-start`、`handoff-set`、`handoff-finish`、`handoff-cleanup`、`handoff-doctor` 至 `~/.local/bin`，並將 `handoff-route`、`handoff-write`、`handoff-pi-trust` 和 `handoff_runtime/` 安裝到 `~/.config/wk-workflow/handoff/`。`handoff-write` 是角色寫交件單的指令，prompt 以絕對路徑帶入。
   - 以 `python3` 執行 `handoff-route` 的 Stop hook 註冊至 Claude Code（`~/.claude/settings.json`）與 Codex（`~/.codex/hooks.json`，名稱為 `Agent 交接派送`；請開啟新 Codex Session 至 `/hooks` 信任並啟用）。
   - 註冊 Antigravity Stop hook 至 `~/.gemini/config/hooks.json`。安裝後開啟新的 `agy` Session，讓它載入 hook。
     若 `hooks.json` 是 symlink，installer 會保留連結並更新目標檔。目標無法解析時會回報錯誤。
   - 安裝 Pi trigger（`~/.pi/agent/extensions/wk-handoff.ts`）；已開啟的 Pi 請執行 `/reload`，並於主 worktree 執行一次 `/trust`。
   - 若缺少 `~/.codex/handoff-net.config.toml`，會自動建立（供需要連網的 Codex 收尾角色使用）。
2. **專案 Skill** (`scripts/skills/install.sh`)：
   - 安裝 `agent-handoff` skill（只含規則與範本，不含腳本）、將 `/.agent-handoff/` 加入 `.gitignore`，並在主 worktree 缺少 `.agent-handoff/roles.yaml`、`.agent-handoff/workflows.yaml` 或 `.agent-handoff/afk-orchestrator.md` 時從範例建立（不覆寫既有設定），每次也把三個範例檔（`*.example.*`）覆寫到它們旁邊。沒有 `workflows.yaml` 時不能啟動迴圈。裝完後執行 Runtime 的 `handoff-doctor --config` 並轉述：設定需要修改時以結束碼 2 結束；已安裝的 Runtime 過舊時只警告並說明設定檔未檢查（見[範例檔與設定檔檢查](configure.md#範例檔與設定檔檢查)）。

> [!NOTE]
> 升級前請先完成或以 `handoff-cleanup` 結束進行中的迴圈，再依序重跑 `scripts/handoff/install.sh` 與 `scripts/skills/install.sh`。

### 升級：階段名稱與數量由 workflow 決定

這一版拿掉 `implement`／`review`／`finish` 三個固定階段：workflow 可以有兩個以上任意名稱的階段，`loop.yaml` 的區段改成 `stage_<階段>`、`template_<階段>`、`session_<階段>`。升級步驟：

1. 完成或以 `handoff-cleanup <change-id> --abandon` 清理進行中的迴圈。舊版啟動的迴圈（`loop.yaml` 沒有 `start`）新版不會繼續，交件時只通知你清理後重新啟動。
2. 一起升級 Runtime（`bash scripts/handoff/install.sh`）、通知 hook 與各專案的 Skill（`bash scripts/skills/install.sh`）。
3. 各 repo 的 `.agent-handoff/workflows.yaml`：刪除 `coding-review-flow` 的 `finish` 階段（沒有任何階段走到它，新版會拒絕整份檔案）。其他既有 workflow 不用改。
4. 通知：`NOTIFY_HANDOFF_IMPLEMENT`／`_REVIEW`／`_FINISH` 改成 `NOTIFY_HANDOFF_NEXT`（交給下一階段）／`_FAILURE`（退回）／`_END`（迴圈完成）；自訂範本 `handoff-implement.md`／`handoff-review.md`／`handoff-finish.md` 改名為 `handoff-next.md`／`handoff-failure.md`／`handoff-end.md`。安裝通知 hook 時遇到舊名稱只警告，不會自動改。
5. 習慣用 `--impl`、`--review` 的指令改成 `--set <階段>=<override>`，`--reviewer-session` 改成 `--session <階段>=<session>`。
6. `handoff-finish` 只單獨開啟 `closer` 角色，不再檢查或重試收尾；需要由迴圈派送收尾時用 `coding-auto-flow`。
7. 執行 `handoff-doctor` 確認。

回復：把 Runtime、通知 hook 與專案 Skill 一起裝回前一版，並還原步驟 3、4 的修改。

### 升級：任務文字移到設定檔

runtime 不再內建 workflow 與任務文字。每一輪交給角色的訊息都是三段：階段的 `prompt`（`workflows.yaml`，必填）、角色的 `instructions`（`roles.yaml`，寫明用哪個 Skill）、runtime 加上的結尾（寫交件單的指令與啟動資訊）；第一輪與之後各輪是同一段文字。`workflows.yaml` 不存在時 `handoff-start` 拒絕啟動，專案安裝程式會從範例建立它。prompt 開頭的 Skill 呼叫不再換成角色工具的語法。

Runtime 與專案 Skill 要一起升級，既有的 `workflows.yaml` 與 `roles.yaml` 要手動補上 `prompt` 與 `instructions`；備份、升級與回復步驟見 [階段的 prompt、角色的 instructions 與 task_default](configure.md#階段的-prompt角色的-instructions-與-task_default)。只升級專案 Skill 而 Runtime 仍內建 workflow 時，專案安裝程式會警告。

升級前啟動的迴圈：由角色擔任的階段沿用 `loop.yaml` 記錄的舊文字，後續輪次照常交接，只是寫交件單的說明會出現兩次；設計迴圈的 `loop.yaml` 沒有實作階段的 prompt，審查退回時不交給作者，以 `user:no-stage-prompt` 停下並通知你一次（審查階段設 `blocked: starter` 時，作者另收到一則停下的報告）。

### 升級：交件單只用一個 `status`

交件單改用單一 `status`（`done`、`failure`、`blocked`），`--verdict` 移除，`--note` 改為必填。依序執行：

1. `bash scripts/handoff/install.sh`：升級 Runtime（新的 `handoff-write`）。
2. 在各專案執行 `bash scripts/skills/install.sh`：升級 `agent-handoff`、審查與 `openspec-commit` Skill 的交件說明。
3. 自訂了 `workflows.yaml` 階段 `prompt` 的專案，若文字寫了 `--verdict`，改成對應的 `--status` 並加上 `--note`。

進行中的迴圈可以走完：升級前寫下的交件單照固定對應讀取。但它的角色拿到的是啟動時存進 `loop.yaml` 的舊任務文字，第一次寫交件單會被拒絕；拒絕訊息寫明改用哪個 `--status`，角色依訊息重寫即可。只升級專案 Skill、Runtime 仍接受 `--verdict` 時，專案安裝程式會警告，在重跑 Runtime 安裝程式前不要啟動迴圈。

回退時從前一版重裝兩層。升級期間寫下的新格式交件單（`status: failure`、沒有 `verdict`）舊 Runtime 讀不懂，回退前先以 `handoff-cleanup <change-id> --abandon` 清理進行中的迴圈。

### 升級：交件單寫入改由 Runtime 提供

`handoff-write` 從 `agent-handoff` Skill 移到本機 Runtime。先結束進行中的迴圈（它的角色拿到的是舊路徑），再依序執行：

1. `bash scripts/handoff/install.sh`：安裝 `~/.config/wk-workflow/handoff/handoff-write` 與改用它的 prompt。
2. 在各專案執行 `bash scripts/skills/install.sh`：移除 `.claude/`、`.agents/` 下 `skills/agent-handoff/scripts/` 裡舊的 `handoff-write` 與 `kv.sh`，並回報由 Runtime 的 `handoff-write` 取代；已安裝的 `handoff-author` 保留。

只升級專案 Skill、Runtime 仍沒有 `handoff-write` 時，專案安裝程式會警告，在重跑 Runtime 安裝程式前不要啟動迴圈。
回退時，從前一版重裝兩層後，刪除 `~/.config/wk-workflow/handoff/handoff-write`：舊版 Runtime 安裝程式不認得這個入口，留著會讓下一次先升級專案時的警告失效。

### 升級到 Python 入口

從仍以 Bash 啟動 handoff 的版本升級時，先結束進行中的迴圈，再於新版 `wk-agent-ops` 根目錄執行：

```bash
bash scripts/handoff/install.sh
```

安裝器確認 PATH 上的 `python3` 至少為 3.9 才開始寫入。它會更新各入口與 Pi trigger，把原本由安裝器建立的 Bash Stop hook
改成以 `python3` 執行，保留原有的名稱和其他欄位。若安裝中斷，可再執行一次相同指令。單獨升級 Python 入口時，專案 Skill 無需重裝。

升級後請開一個新的 Codex Session，從 `/hooks` 重新信任並啟用「Agent 交接派送」。既有 Pi Session 請執行 `/reload`，Antigravity 請開新 Session。

### `handoff-role` 改名為 `handoff-set`

`handoff-role` 已改名為 `handoff-set`，參數相同，沒有保留別名。在沒有進行中迴圈時重跑 `scripts/handoff/install.sh` 與 `scripts/skills/install.sh`，安裝器會安裝 `handoff-set` 並刪除 `~/.local/bin/handoff-role`。腳本或習慣中的 `handoff-role` 請改成 `handoff-set`。要回退時，重裝前一版的 runtime。

**回退到 Bash 入口**

1. 結束進行中的迴圈，準備升級前的 `wk-agent-ops` checkout。
2. 在 `~/.claude/settings.json`、`~/.codex/hooks.json`、`~/.gemini/config/hooks.json` 找到指向已安裝 `handoff-route` 的 Stop handler。
   將其 `command` 開頭的 `python3` 改回 `bash`，保留路徑與其他欄位。這可避免舊版安裝器留下仍指向 Python 的 hook，或加入第二筆。
3. 從舊版 checkout 根目錄執行 `bash scripts/handoff/install.sh`，再於新 Codex Session 信任回退後的 hook、在 Pi 執行 `/reload` 並重開 Antigravity Session。

---

## 常用指令一覽

以下指令的 `<branch>` 可寫完整 branch 名稱 `feature/add-export`，或省略前綴寫 `add-export`；去掉 `feature/` 後就是 change 名稱。其他前綴（例如 `fix/`、`session/`）會被拒絕。

### 1. `handoff-doctor [branch] | --host <host> | --config` — 預檢

檢查本機工具、宿主、Stop hook、角色範本（`roles.yaml` 或指定迴圈的 `loop.yaml`）與通知設定是否就緒，不開啟 Session 也不修改檔案：

```bash
handoff-doctor            # 檢查預設 workflow 每個階段的角色（有 design_review 時一併檢查），宿主依 handoff-start 的順序決定
handoff-doctor --host xirp # 以指定宿主檢查，同 handoff-start --host
handoff-doctor add-export # 檢查執行中迴圈每個階段記錄的設定與宿主（設計迴圈不檢查作者；不接受 --host）
handoff-doctor --config   # 只檢查主 worktree 的 roles.yaml 與 workflows.yaml；不接受 branch 或 --host
```

`--config` 不檢查宿主、工具與通知；有 `fail config` 時結束碼為 1，只有 `warn` 或沒有問題時為 0。檢查範圍與修正方式見[範例檔與設定檔檢查](configure.md#範例檔與設定檔檢查)。

若 `handoff-doctor` 回報 `warn notify`，迴圈仍可派送給下一個 Agent。需要 Telegram 提醒時，請依[通知安裝與升級說明](architecture.md#3-telegram-通知整合)確認 Python hook，再重跑 `handoff-doctor`。

### 2. `handoff-start <branch>` — 啟動交接迴圈或單獨開啟角色

確認 `feature/<change-id>` 存在後，準備迴圈的起始 worktree、寫入 `loop.yaml`，並只開啟 workflow 起始階段（`start`）的 Session；其他階段在第一次交給它時由 hook 開啟：

```bash
handoff-start <branch> [選項]
```

| 選項 | 說明 |
|---|---|
| `--worktree new` | **預設**。於 `../<repo>-<change-id>` 建立起始 worktree（起始階段與沒設 `worktree: new` 的階段都在這裡工作） |
| `--worktree here` | 使用當前目錄（必須已切至 `feature/<change-id>`） |
| `--set <階段>=<override>` | 覆寫本次迴圈某個階段的角色設定，可重複（格式：`claude\|codex\|agy:<model>:<effort>` 或 `pi:<provider>/<model>:<effort>:<billing>`）；階段不在 workflow 中時拒絕 |
| `--session <階段>=<id>` | 讓起始階段以外的階段沿用宿主上既有的 Session（Xirp ID、herdr pane ID 或 Herdr App 終端機位址），可重複 |
| `--workflow <名稱>` | 本次迴圈使用的 workflow（省略時用 `default`）：範例的 `coding-review-flow` 審查通過即完成，`coding-auto-flow` 審查通過後交給收尾階段；見 [workflows.yaml](configure.md#3-流程設定agent-handoffworkflowsyaml)。已移除的 `--finish` 會被拒絕 |
| `--host <xirp\|herdr\|herdr-app>` | 本次啟動的所有角色都開在這個宿主，優先於 workflow 與角色的 `host`；任務迴圈、設計審查迴圈與 `--role` 也接受。省略時的決定順序見 [Session hosts](#session-hosts工作階段宿主) |

已移除的 `--impl`、`--review` 會被拒絕並提示 `--set <階段>=<override>`，`--reviewer-session` 提示 `--session <階段>=<session>`。

每一輪交給角色的訊息是該階段在 `workflows.yaml` 的 `prompt`，接著角色的 `instructions`，最後是 runtime 加上的交件單指令與啟動資訊；之後各輪送同一段，只有輪次、commit、報告與交件單路徑不同。設了 `failure` 的階段（關卡，例如 `review`）的指令要求附報告、`--head` 填交過來的 commit；其他階段只能記錄 `done` 或 `blocked`。範例 workflow 以 `engineer`、`reviewer`（`coding-auto-flow` 再加 `closer`）開啟各階段；舊的 `roles.yaml` 仍用 `implement`、`review`、`finish` 或設有 `prompt` 時會被拒絕，升級步驟見 [拆分 prompt 與角色改名](configure.md#拆分-prompt-與角色改名engineerreviewercloser)。

#### 單獨開啟一個角色（`--role`）

```bash
handoff-start [<branch>] --role <role> [--prompt <text>] [--host <host>]
```

不建立迴圈，用 `roles.yaml` 中 `<role>` 的工具、模型與 effort 開啟一個 Agent，第一則訊息是該角色的 `instructions` 接著 `--prompt`。有 `<branch>` 時在該分支的 worktree 工作（任何 `agent-start` 能解析的分支，不限 `feature/`），沒有時在目前目錄。宿主依序取 `--host`、角色的 `host`、目前 Session 的宿主，都沒有時停下。設定 `profile` 的角色會被拒絕；不能與迴圈選項合用。細節見 [單獨開啟一個角色](configure.md#單獨開啟一個角色handoff-start---role)。外出時可用範例角色 `afk_orchestrator` 代為啟動、合併與清理多個 Change，見 [外出時的 orchestrator](configure.md#外出時的-orchestratorafk_orchestrator)。

#### starter 報告

在 Agent Session 內執行 `handoff-start`（宿主回報該 Session 正在跑支援的 Agent）時，`loop.yaml` 記下這個 Session 為 **starter**；在一般終端或 shell 執行則沒有 starter。starter 不是角色，迴圈不會開啟、替換或關閉它。

迴圈停下等你，且該階段設 `blocked: starter`，或迴圈完成且 workflow 設 `end: starter` 時（範例 workflow 皆如此），除了照舊通知你，也傳一則報告給 starter：change、輪次、commit、報告的絕對路徑（有的話）、與你收到的通知相同的說明與下一步、迴圈目錄，並註明這是它啟動的迴圈送來的報告。交接成功送達下一個角色時不傳。

每份交件單只試一次（記在 `.starter`），結果寫進 `routing.log`（`starter:messaged:<session>` 或 `starter:not-messaged:<session>:<原因>`），不重試，也不影響派送結果。Session 已關閉、前景不是原本的 Agent，或停在對話框（blocked）時不傳；starter 正在工作（working）時三種宿主都照常嘗試一次，Claude Code 與 Codex 會排到該輪結束後處理。

### 3. `handoff-set` — 改進行中迴圈的角色或輪數上限

```text
handoff-set <branch> <階段> [<override>] [--worktree new] [--replace]
handoff-set <branch> <階段> --max-round <n>
```

`<階段>` 是迴圈 workflow 中的任何階段；不在其中時拒絕並列出迴圈的階段。

**換角色**：在迴圈進行中更換任一階段角色的工具／模型，或讓起始階段以外的階段改用自己的 worktree（`roles.yaml` 不會被更動）：

```bash
# 範例：將審查者替換為獨立 worktree 的 Pi 模型
handoff-set add-export review pi:openai/gpt-6.2-sol:medium:api --worktree new --replace
```

- `--worktree new`：讓該階段在 `<起始 worktree>-<階段>` 工作。起始階段不接受；設計迴圈與任務迴圈也不接受。
- `--replace`：若該階段已有紀錄中的 Session，先透過宿主關閉舊 Session，再套用新設定。
- **換人之後**：迴圈還沒有交件單且換的是起始階段時，新角色立刻以第 1 輪的任務開啟。最新的交件單已交給這個階段的舊角色（已處理，或送達失敗並已通知），或它就是這個階段自己的 `blocked` 交件單時，新角色立刻收到這個階段的訊息（`{record}` 是那張交件單）。該交件單因這個階段的輪數上限停下時不交，指令提示用 `--max-round` 提高上限。其他情況等輪到這個階段時才開啟。交接沿用路由的單一交付流程，舊角色留下的未提交變更或新 commit 不影響交接；交接失敗時交件單保持未處理並通知一次，之後以 `handoff-route --foreground` 重試。
- 新角色開啟時停在對話框（herdr）：處理對話框後，不加 `--replace` 再執行同一個指令，會在同一個 pane 送出第一則訊息；重跑時的設定必須與該 pane 啟動時相同。
- **已知缺口**：換人不檢查舊 Session 的狀態。正在工作的 Session 會被關閉，未提交的變更留在 worktree 給新角色。最安全的時機是迴圈正在等該階段時。

**改輪數上限**：`--max-round <n>` 把任一階段的輪數上限改成 `<n>`（1 到 40），沒有上限的階段也可以設，寫入迴圈每一份 `loop.yaml`，不開啟也不傳訊給任何 Session。不能與 override、`--worktree` 或 `--replace` 同時使用。設計迴圈也適用（設計迴圈不能換角色）。

```bash
# 範例：迴圈停在實作 3 輪上限，提高到 5 輪並接著退回實作者
handoff-set add-export implement --max-round 5
```

- 迴圈最新的交件單因輪數上限停下、而新上限允許下一輪時，指令會從該交件單所在的目錄重新派送一次，迴圈就接著走，不需請 Agent 再寫交件單。新上限仍不夠時說明並不派送。
- 派送未送達時，交件單保持未處理、收到一則注意通知，之後以 `handoff-route --foreground` 重試；再執行同一個 `handoff-set --max-round` 不會重送。
- 寫到一半失敗（某份 `loop.yaml` 無法寫入）時，修正後再執行同一個指令即可補完。

### 4. `handoff-finish <branch>` — 單獨開啟收尾角色

捷徑：在 git 回報分支 `feature/<change-id>` 目前所在的 worktree，單獨開啟 `roles.yaml` 的 `closer` 角色並帶入 change 名稱，等同在那裡執行 `handoff-start --role closer --prompt <change-id>`。它不建立 worktree、不搬移分支，也不檢查交件單或工作區；開的角色不屬於迴圈，不寫交件單、不觸發交接通知。沒有任何 worktree 取出這個分支、`roles.yaml` 沒有 `closer`、找不到迴圈，或是任務迴圈與設計迴圈時拒絕。要讓收尾由迴圈派送、檢查並通知，改用 `coding-auto-flow`。

任一階段寫 `blocked` 之後沒有重送指令：到那個 Session 請它繼續並寫新的交件單；Session 不在時用 `handoff-set <change-id> <階段> <override> --replace` 換人接手。封存相關的判斷寫在範例 `closer` 的 `instructions`。

### 5. `handoff-cleanup <branch> [--abandon] [--yes]` — 歸檔與清理

迴圈完成且所有 worktree 乾淨後執行（加上 `--abandon` 可清理未走完的迴圈）。完成是指最新交件單是 `done`，且寫它的階段 `next` 是 `end`（`coding-review-flow` 是審查通過，`coding-auto-flow` 是收尾完成）。`handoff-finish` 開的 `closer` 不屬於迴圈，不影響完成與否，清理也不關閉它：

```bash
handoff-cleanup <branch>        # 預覽將歸檔與刪除的項目
handoff-cleanup <branch> --yes  # 實際執行歸檔與清理
```

- `--yes`：將交件單、各交件單附帶的報告（含 worktree 內各階段的 `report`）與被移除 worktree 的 `work-items/WI-*` 歸檔至主 worktree 的 `.agent-handoff/archive/<change-id>/` → 刪除迴圈開啟的 Session／Tab／Space → 移除臨時 worktree（保留 `feature/<change-id>` 分支供後續合併）。

### 6. `handoff-start <branch> --workflow design-review-flow` — 設計審查迴圈

建立 Change 並 commit planning artifacts 之後，在**作者自己的 Session** 內執行（Herdr App 終端機、herdr pane 或 Xirp Session）。執行指令的 Session 就是作者，工具以宿主回報的 agent 判斷，須為 Claude Code、Codex 或 Antigravity CLI。指令不建 worktree，也不開作者 Session：

```bash
handoff-start add-export --workflow design-review-flow [--set review=<override>] [--session review=<id>] [--host <host>]
```

起始階段設 `role: starter` 的 workflow 都會啟動設計迴圈，範例的是 `design-review-flow`（審查角色 `design_review`、輪數上限 3、`end: starter`、審查階段 `blocked: starter`）。這種 workflow 可以有兩個以上的階段，任何階段都不能設 `worktree: new`。舊的 `--design` 已移除，執行時會被拒絕並指向這個指令。`--worktree` 與起始階段的 `--set` 不能搭配設計迴圈。專案的 `.agent-handoff/workflows.yaml` 沒有 `design-review-flow` 時，要先從 `workflows.example.yaml` 複製進去，否則會被當成未知的 workflow 拒絕，並列出已定義的 workflow。

1. **檢查**：目前 checkout 在 `feature/<change-id>`、乾淨、`HEAD` 含 `openspec/changes/<change-id>`；任何 worktree 都沒有該 Change 的迴圈；`roles.yaml` 有其他各階段指定的角色（範例為 `design_review`）且 `worktree: shared`；這些角色（套用 `--set` 後）的環境預檢通過；辨識得出作者。任一不符即停下，不寫任何檔案。
2. **第 1 輪**：寫入 `phase: design` 的 `loop.yaml`（含 workflow 名稱、各階段設定，並把作者記為 starter），以 Runtime 本身的 `handoff-write` 替作者寫起始階段的第 1 張交件單（範例為 `01-implement.yaml`，不需要 checkout 內有 Skill 腳本），再立即派送給起始階段的 `next`：審查者在作者的 checkout 開啟，收到審查階段的 `prompt` 與角色的 `instructions`（範例：以 `change-design-review` 審查該 commit）。
3. **之後的輪次**：審查交 `failure`（`changes-required`）時，作者收到起始階段的 `prompt`（範例寫明報告、審查交件單與要修正 planning artifacts），接著寫 `implement` 交件單的指令；沒有角色的 `instructions` 與啟動資訊。作者交件後審查者收到審查階段下一輪的訊息。
4. **通過**：`next` 為 `end` 的階段交 `done`（`pass`）時不開任何 Session，也不傳訊給審查者。workflow 設 `end: starter` 時（範例如此），作者另收到一則審查通過的訊息。給你的通知附上後續指令：先 `handoff-cleanup <change-id> --yes`，再在作者 checkout 執行 `handoff-start <change-id> --worktree here`（作者 checkout 仍占用 `feature/<change-id>`，預設的 `--worktree new` 會被拒絕）。

- **輪次**：與任何迴圈相同。每個階段的輪號是它自己寫過的交件單數量，`blocked` 也算；交給某個階段前，若它已寫滿自己的 `max_round`（範例的起始階段為 3），迴圈停下通知你。停在上限時通知會列出 `handoff-set <change-id> <階段> --max-round <n>`；執行後那張交件單只交付一次。審查階段設 `blocked: starter` 時（範例如此），停在上限或審查 blocked 也會傳一則訊息給作者。
- **啟動到一半**：交件單寫入前失敗時，已寫的檔案會被移除，可直接重跑。交件單寫入後若開不了審查者，迴圈會保留。排除原因後，在作者 checkout 執行 `python3 ~/.config/wk-workflow/handoff/handoff-route --foreground` 重試。此時重跑啟動指令會拒絕，並列出重試指令與 `handoff-cleanup <change-id> --abandon`。
- **`--session <階段>=<id>`**：只接受起始階段以外的階段，且宿主回報為該階段的工具、工作目錄就是作者 checkout、不是作者本人的 Session。herdr 不回報目錄時拒絕，改由迴圈開新的審查者。
- **換審查者**：設計迴圈的 `handoff-set` 只接受 `--max-round`（任何階段），不能換角色。要換審查者，執行 `handoff-cleanup <change-id> --abandon --yes` 後重新啟動。`handoff-finish` 也會拒絕設計迴圈。
- **清理**：設計迴圈在最新交件單是 `done` 且其階段 `next` 為 `end` 時可清理。作者 checkout 須乾淨。紀錄歸檔到新的 `.agent-handoff/archive/<change-id>/design-NN/`，不覆寫前一次；只關閉迴圈開的 Session，**作者 Session、`--session` 接手的 Session 與作者 checkout 都保留**。設計迴圈未清理前，實作迴圈的 `handoff-start` 會拒絕。
- **之後的實作迴圈照實作規則清理**：以 `--worktree here` 在 linked worktree 啟動的實作迴圈，清理時會移除該 worktree（分支保留）。

### 7. `handoff-start --name <loop-name> --prompt <text>` — 任務迴圈

沒有 OpenSpec Change、也不需要自己分支的工作（例如寫一份文件再請人審查），用任務迴圈跑 workflow 的全部階段：

```bash
handoff-start --name fix-readme --prompt "整理 README" [--workflow <名稱>] [--set <階段>=<override>] [--session <階段>=<id>] [--host <host>]
```

- **在哪裡工作**：執行指令的那個 checkout，停在哪個分支就用哪個分支，不建分支也不建 worktree。checkout 必須乾淨，且 repo 的任何 worktree 都沒有同名迴圈。每一輪的 commit 會落在**目前的分支**上；不想這樣時，改用 `--role` 或 Change 迴圈。
- **名稱與任務**：`--name` 必須是 kebab-case（`archive` 保留給歸檔目錄，會被拒絕），取代 change id：紀錄在 `.agent-handoff/<loop-name>/`，`handoff-set`、`handoff-doctor`、`handoff-cleanup` 都接受這個名稱。`--prompt` 為必填，原樣存成 `.agent-handoff/<loop-name>/task.md`。`--name` 不能與分支參數、`--worktree` 或 `--role` 同用。
- **workflow**：用 `--workflow` 指定的，否則用 `workflows.yaml` 的 `task_default`（範例為 `task-review-flow`）；兩者都沒有時拒絕。任何階段設 `worktree: new`，或起始階段角色為 `starter` 的 workflow 會被拒絕；其他 workflow 都可以用，例如 `coding-auto-flow` 的收尾階段會照常執行，適不適合由寫設定的人決定。`loop.yaml` 記錄 `phase: task`、起點 commit `base`，以及 workflow 的每個階段。
- **每一輪**：與 Change 迴圈相同。交件時 checkout 須乾淨、`HEAD` 等於交件單的 head，所以每輪都要 commit。範例 `task-review-flow` 的 prompt 請兩個角色讀 `task.md`；`task_engineer` 的 `instructions` 要它 commit、不 push、不切分支，`task_reviewer` 的要它審查 `base` 之後的 commit、報告存到 `.agent-handoff/<loop-name>/reviews/`。都不使用 OpenSpec Skill。
- **不要切換分支**：迴圈不記錄分支，只比對 commit。迴圈進行中把 checkout 切到別的分支不會被發現，之後的 commit 會落在那個分支上。
- **實作者停在對話框**：處理對話框後再執行同一個 `handoff-start --name <loop-name> --prompt ...`，任務會送給保留的 pane（`task.md` 不變）；迴圈已開始後再執行則拒絕。
- **結束**：`next` 為 `end` 的階段交 `done` 即完成（範例 `task-review-flow` 是審查通過）。`handoff-finish <loop-name>` 會拒絕（任務迴圈沒有 OpenSpec change 可收尾）；`handoff-set <loop-name> <階段> --worktree new` 也會拒絕，每個階段都在迴圈的 checkout 工作。
- **清理**：`handoff-cleanup <loop-name> --yes` 在迴圈完成（或加 `--abandon`）且 checkout 乾淨時，把交件單、報告與 `task.md` 歸檔到主 worktree 的 `.agent-handoff/archive/<loop-name>/task-NN/`（同名迴圈再用一次會是下一個編號），關閉迴圈開的 Session（`--session` 接手的 Session 保留），**保留 checkout 與分支**，即使它不是主 worktree。Xirp 刪不掉且仍列出某個 Session，或找不到 `xirp` 指令時，清理停下並保留迴圈，處理後重跑同一指令（已歸檔的紀錄會再歸檔到下一個編號）。
- **名稱衝突**：任務迴圈存在時，同名 Change 的 `handoff-start`（實作迴圈或設計迴圈）會拒絕，請先清理任務迴圈。

---

## Session hosts（工作階段宿主）

宿主決定角色在哪裡執行與顯示。不用設定任何 `host`：在哪個宿主的 Session 裡執行 `handoff-start`，迴圈的角色就開在哪裡。`handoff-start` 依下列順序決定每個角色的宿主，先有值的就用，並記在 `loop.yaml`：

1. `handoff-start --host <xirp|herdr|herdr-app>`：這次啟動的所有角色。
2. workflow 的 `host`（`.agent-handoff/workflows.yaml`，與 `start`、`end` 同層；階段不接受 `host`）。
3. 角色自己的 `host`（`.agent-handoff/roles.yaml` 的角色區段）。
4. 執行 `handoff-start` 的 Session 所在的宿主。

都沒有時（一般終端機）`handoff-start` 停下、不開任何 Session，並提示加上 `--host`。`roles.yaml` 的頂層 `host` 已不使用：有的話會被忽略，`handoff-doctor` 印出 `warn config` 提醒刪掉那一行，要指定宿主請改用上面三種設定之一。執行 `handoff-start` 的 Session 仍是 starter，不受 `--host` 或 workflow 的 `host` 影響。順序圖見[宿主決定順序圖（SVG）](diagrams/agent-handoff-host-decision.svg)。

| 宿主 | 設定值 | 說明 |
|---|---|---|
| **Xirp** | `xirp` | 透過 Xirp 開啟 Session |
| **herdr（終端機 TUI）** | `herdr` | 依 `HERDR_SESSION`、`herdr_session`（`roles.yaml` 設定）或預設 session 開啟 Workspace 與 Tab |
| **herdr-app（桌面 App）** | `herdr-app` | 透過 `herdr-core`（`hc`）於 Herdr 桌面 App 開啟 Space（`herdr-app do space.new`）與 Tab |

> 備註：未來可能支援 `ghostty + tmux`（透過 `send-keys` 傳訊），目前尚未支援。各宿主的啟動、對話框處理與清理細節見 [Session Hosts 與疑難排解](hosts.md)。

### herdr-app（Herdr 桌面 App）

使用 `host: herdr-app` 時，Herdr 桌面 App 視窗必須保持開啟（`handoff-doctor` 會檢查 `hc server status` 與 `herdr-app status`）。每個 worktree 的首位角色會以 `herdr-app do space.new` 建立專屬 Space，後續角色以 `tab.new --space` 加入；清理時僅關閉完全屬於本迴圈的 Space 或迴圈自建的 Tab，詳見 [herdr-app 行為細節](hosts.md#herdr-appherdr-桌面-app)。

---

[^handoff-scripts]: [Agent Handoff Loop Scripts](/scripts/handoff/README.md)
[^handoff-skill]: [Agent Handoff Skill](/template/common/skills/agent-handoff/SKILL.md)

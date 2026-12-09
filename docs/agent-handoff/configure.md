---
type: Playbook
title: .agent-handoff 目錄結構、roles.yaml 與 workflows.yaml 設定指南
description: 交接迴圈的專案目錄、roles.yaml 與 workflows.yaml 設定、佔位符、舊版升級及 Pi 與 Antigravity 角色。
tags: [handoff, configure, roles, workflows, pi, antigravity]
generated: { by: Codex/GPT-6, at: 2026-12-03T22:53:32+08:00 }
---

# `.agent-handoff` 目錄結構、`roles.yaml` 與 `workflows.yaml` 設定指南

本文件說明交接迴圈的目錄結構、角色範本 `.agent-handoff/roles.yaml` 與流程設定 `.agent-handoff/workflows.yaml` 的寫法，以及 Pi 與 Antigravity 角色的規則。角色決定誰來做，workflow 決定做完交給誰。

---

## 1. `.agent-handoff/` 目錄結構

所有交接狀態都存放在專案（主 worktree 及各迴圈 worktree）的 `.agent-handoff/` 目錄下，該目錄已由安裝程式加入 `.gitignore`，**不會進入 Git 版控**：

```text
<main-worktree>/.agent-handoff/
├── roles.yaml                  ← 專案的角色範本（安裝時缺少才建立，不覆寫）
├── afk-orchestrator.md         ← `afk_orchestrator` 角色的規則（安裝時缺少才建立，不覆寫）
├── workflows.yaml              ← 選用：專案的 workflow（安裝程式不建立；沒有時用內建 workflow）
└── archive/<change-id>/        ← handoff-cleanup 歸檔的歷史交件單、報告與 Work Items（迴圈目錄以外的報告在各 worktree 歸檔的 worktree/ 下）
    └── design-NN/              ← 每次設計迴圈各自的歸檔（01 起取第一個未用的編號）

<loop-worktree>/.agent-handoff/<change-id>/
├── loop.yaml                   ← 本次迴圈執行中的設定快照（workflow 名稱與各階段設定、各角色 host、session ID、starter；設計迴圈另記 phase 與 adopted）
├── 01-implement.yaml           ← 各輪交件單（由 agent-handoff 寫入）
├── 02-review.yaml
├── reviews/                    ← 審查報告存放目錄（change-impl-review 產出）
├── routing.log                 ← Stop hook 派送與重試紀錄
├── .routed                     ← 已派送的交件單標記
├── .notified                   ← 已處理注意通知的 Retry 交件單，供後續重試去重
├── .starter                    ← 已嘗試傳訊給 starter 的交件單，每份只試一次
└── <role>-unconfirmed.txt      ← 訊息未獲宿主確認送達時暫存的提示內容
```

---

## 2. 角色範本：`.agent-handoff/roles.yaml`

每個專案只需在**主 worktree** 維護一份 `roles.yaml`（最多兩層的 `key: value` 格式）。
workflow 的每個階段以 `role` 指定 `roles.yaml` 的一個區段；區段名稱不限，內建 workflow 使用 `engineer`（實作）、`reviewer`（審查）、`closer`（收尾）。每個角色皆須設定 `harness`（`claude`、`codex`、`pi` 或 `agy`）、`model`、`effort` 與 `name`，可選擇設定 `instructions`。
輪數上限、審查與收尾的 worktree、審查通過後是否自動收尾，以及每一輪交給角色的任務，都在 workflow 設定（見第 3 節）。

角色的文字分成兩部分：

| 文字 | 位置 | 何時送出 |
|---|---|---|
| 角色的固定職責 | `roles.yaml` 的 `<role>.instructions`（選填） | 每次開啟該角色 |
| 一輪的任務 | `workflows.yaml` 階段的 `prompt`（選填，未設時用內建任務） | 該階段在迴圈中開啟角色時 |
| 單次任務 | `handoff-start --role` 的 `--prompt` | 只在 `--role` 時 |
| 任務迴圈的任務 | `handoff-start --name` 的 `--prompt`，存成 `task.md` | 任務迴圈的內建任務請角色去讀 |

在迴圈中，角色收到的第一則訊息是階段的任務接著 `instructions`（以一個空格相接），所以仍以 skill 呼叫開頭。以 `--role` 單獨開啟時，是 `instructions` 接著 `--prompt`。角色不能設定 `prompt`：`handoff-start` 與 `handoff-doctor` 會拒絕，並指出文字應移到哪裡。範例的 `engineer` 與 `reviewer` 帶一行 `instructions`，說明設計以常見路徑為準、罕見的競態與雙重失敗記為 Risks。

### 單獨開啟一個角色：`handoff-start --role`

```bash
handoff-start [<branch>] --role <role> [--prompt <text>] [--host <host>]
```

不建立迴圈，只用 `<role>` 的工具、模型與 effort 開啟一個 Agent，啟動方式與 `agent-start` 相同。宿主依序取 `--host`、角色的 `host`、執行指令的 Session 所在的宿主；都沒有時（一般終端機）停下並提示 `--host`。

- 有 `<branch>` 時在該分支的 worktree 工作。分支名稱照 `agent-start` 解析，可以是任何分支（例如 `fix/typo` 或可唯一對應到 `fix/typo` 的 `typo`），不存在且名稱含 `/` 時會建立。沒有 `<branch>` 時在目前目錄工作。
- 不需要 OpenSpec change，不寫 `loop.yaml` 或交件單，不登記 starter，Agent 停下時也不派送，因此沒有要清理的東西。
- `instructions` 與 `--prompt` 都沒有時拒絕；`--prompt` 把下一個參數原樣當成任務文字；缺值、去掉空白後為空，或整個值恰好是 `handoff-start` 自己的選項（如 `--review`、`-h`）時視為缺值並拒絕。以選項開頭的句子（如「--worktree 的行為請檢查」）照常當成任務送出；`instructions` 中的佔位符不會被填入，照原樣送出。
- 設定 `profile` 的角色會被拒絕（單獨開啟不支援 profile）。Pi 角色會先檢查 provider、model 與 `billing` 是否符合實際憑證，不符或無法檢查時拒絕。所有拒絕都發生在建立 worktree 或 Session 之前。
- 不能與 `--workflow`、`--impl`、`--review`、`--worktree`、`--reviewer-session`、`--name` 合用；`--prompt` 只能搭配 `--role` 或 `--name`（任務迴圈，見 [README 第 7 節](README.md#7-handoff-start---name-loop-name---prompt-text--任務迴圈)）。
- `--role closer` 不做審查通過、`HEAD` 或乾淨工作區的檢查；要依檢查收尾迴圈，仍用 `handoff-finish`。

### 外出時的 orchestrator：`afk_orchestrator`

範例角色 `afk_orchestrator` 不屬於任何 workflow 的階段。你外出時，在主 worktree 單獨開啟它。要實作的 Change 可以寫在 `--prompt`，也可以不帶 `--prompt`，開啟後在 Session 裡輸入；一個或多個、Change 名稱或 `feature/<change-id>` 分支名稱都可以：

```bash
handoff-start --role afk_orchestrator --prompt "add-export、fix-login"
```

它依 `.agent-handoff/afk-orchestrator.md` 工作：依相依性排定順序（無關的 Change 可同時進行），每個 Change 啟動一個 `coding-auto-flow` 迴圈，收尾完成後合併進 main、執行 `handoff-cleanup` 並刪除分支。運作中的判斷（信任對話框、提高輪數上限、實作或審查角色用量上限時換 model、實作範圍、合併衝突與合併後的檢查失敗）由它決定並記進 Work Item；資安、技術框架選擇、路線分歧與設計大方向、收尾角色的用量上限，以及丟棄還沒合併的工作，則停下該 Change 等你回來。不 push。

`afk-orchestrator.md` 由專案安裝程式從 Skill 的 `afk-orchestrator.example.md` 複製到主 worktree，缺少時才建立，不覆寫，可依專案調整規則。**既有的 `roles.yaml` 不會被覆寫**，請從 `roles.example.yaml` 手動複製 `afk_orchestrator` 區段。

> [!TIP]
> 務必明確填寫 `model` 與 `effort`，否則工具啟動時會退回本機最後一次 `/model` 儲存的預設值。

### 常用設定欄位一覽

| 欄位 | 說明 |
|---|---|
| `<role>.host` | 這個角色的 Session 宿主：`xirp`、`herdr` 或 `herdr-app`。不設時開在執行 `handoff-start` 的 Session 所在的宿主；`handoff-start --host` 與 workflow 的 `host` 優先於它。頂層 `host` 已移除，有的話會被拒絕。順序見 [Session hosts](README.md#session-hosts工作階段宿主)。 |
| `herdr_session` | 在 herdr 外部啟動迴圈時，指定要使用的 herdr session 名稱（預設使用 herdr 預設 session）。 |
| `<role>.profile` | **僅 Codex**：指定 Codex 設定檔 profile（例如需要連網的收尾角色可設 `handoff-net`）。 |
| `<role>.provider` | **僅 Pi（必填）**：擁有該模型的 Pi provider，例如 `openai-codex`。 |
| `<role>.billing` | **僅 Pi（必填）**：計費方式，`subscription`（OAuth 登入）或 `api`（API key）。 |
| `<role>.instructions` | 角色的固定職責，一行文字。迴圈中接在階段任務之後，`--role` 時接在 `--prompt` 之前。 |
| `design_review` | 設計審查迴圈（`handoff-start <id> --workflow design-review-flow`）的審查者範本，欄位與其他角色相同；`worktree` 只能是 `shared`（審查者在作者的 checkout 工作）。任務是內建的 `change-design-review` 呼叫（依工具換成對應語法），不能替換；有 `instructions` 時接在任務之後。範例使用 Codex。**既有的 `roles.yaml` 不會被覆寫**，請從 `roles.example.yaml` 手動複製這一段。 |

設計迴圈的 `loop.yaml` 另有兩種紀錄：頂層 `phase: design`（沒有這個鍵的舊 `loop.yaml` 視為實作迴圈），以及角色區段的 `adopted: true`，代表該 Session 不是迴圈開的（作者，或以 `--reviewer-session` 接手的審查者），清理時不會關閉。設計迴圈的 `implement_template` 只記錄作者的 `host` 與 `harness`，作者也記為 `starter`；`review_template` 從審查階段指定的角色複製；另記 `workflow`、`stage_implement`、`stage_review` 與 `workflow_end`，沒有 `max_rounds` 與 `finish` 區段。

### Prompt 佔位符與工具呼叫語法

階段的 `prompt` 與迴圈中的 `instructions` 支援以下佔位符：
`{change}`、`{head}`、`{round}`、`{report}`、`{handoff_write}`、`{author}`

- **`{author}`**：告知角色啟動時的工具與範本模型，並提醒其報告與回覆須依對應 skill 的規範附上署名 trailer（Agents 無法在沙盒內反查 Xirp，因此由範本提供啟動資訊；若角色中途切換過模型，以當下已知模型為準）。
- **各工具呼叫 skill 的語法**：Claude Code 與 Antigravity 為 `/<skill>`、Codex 為 `$<skill>`、Pi 為 `/skill:<name>`。內建任務與階段自訂的 `prompt` 都會把開頭的 skill 呼叫（與其中的 `git-commit-writer` 呼叫）換成角色工具的語法，其餘文字與佔位符照原樣保留。只有開頭第一個詞去掉前綴後是純 skill 名稱（只含小寫字母、數字、連字號）才算 skill 呼叫，例如 `/tmp/r.md` 開頭的文字不會被改寫。
- **預設 Session 名稱**：`<tool> - <impl|review|finish> - <change-id>`。
- **實作任務與 `git-commit-writer`**：內建的實作任務會透過 `git-commit-writer` 提交每輪成果並傳入 `subject`（首輪 `feat({change}): <摘要>`，修正輪 `fix({change}): address <review-id>`）。當 `handoff-start --impl` 切換實作工具時，開頭的 skill 呼叫與後續的 `git-commit-writer` 呼叫都會自動轉換語法（如 `/git-commit-writer` 轉為 `$git-commit-writer`），其餘路徑如 `/tmp` 或 `$branch` 保持不變。

---

## 3. 流程設定：`.agent-handoff/workflows.yaml`

沒有這個檔案時使用兩個內建 workflow：

| Workflow | 流程 |
|---|---|
| `coding-review-flow`（預設） | 實作 → 審查；審查交 `failure`（`changes-required`）退回實作；交 `done`（`pass`）時迴圈完成，通知你，附上 `handoff-finish` 與 `handoff-cleanup` 指令。 |
| `coding-auto-flow` | 同上，但 `pass` 時由 hook 自動開啟收尾 Session，收尾 `finish/done` 時迴圈完成。 |

`handoff-start <branch> --workflow <名稱>` 選擇 workflow，省略時用檔案的 `default`。`default` 不能指向設計審查 workflow（`implement.role: starter`），否則讀檔時拒絕；設計審查一律以 `--workflow` 指定。要修改時，把 `.agents/skills/agent-handoff/workflows.example.yaml`（內容就是內建 workflow）複製成主 worktree 的 `.agent-handoff/workflows.yaml` 再修改；它不進 Git，**有檔案時整份取代內建 workflow**，不合併。

```yaml
default: coding-review-flow

coding-review-flow:
  start: implement
  end: starter
  implement:
    role: engineer
    next: review
    max_round: 3
    blocked: starter
  review:
    role: reviewer
    failure: implement
    blocked: starter
    next: end
  finish:
    role: closer
    blocked: starter
    next: end
```

每個 workflow 的 `start` 必須是 `implement`，可另設 `end` 與 `host`；階段必須有 `implement`、`review`，`finish` 可省略。沒有 `finish` 時 `review.next` 必須是 `end`，`handoff-finish` 與 `handoff-set <branch> finish` 會拒絕該迴圈。各階段只接受下列 key：

| 階段 | 接受的 key |
|---|---|
| `implement` | `role`、`name`、`next: review`、`max_round`（必填）、`blocked`、`prompt` |
| `review` | `role`、`name`、`worktree`、`failure: implement`、`next: finish` 或 `end`、`max_round`（選填）、`blocked`、`prompt` |
| `finish` | `role`、`name`、`worktree`、`next: end`、`blocked`、`prompt` |

- **`role`**：開啟這個階段的 `roles.yaml` 區段。實作階段可寫保留值 `starter`：由執行 `handoff-start` 的 Session 擔任作者，迴圈成為設計審查迴圈（見 [README 第 6 節](README.md#6-handoff-start-branch---workflow-design-review-flow--設計審查迴圈)），不需要 `roles.yaml` 有 `starter` 區段。這種 workflow 不能有 `finish` 階段，審查階段不能設 `worktree: new`、`prompt`、`max_round`（任務固定為內建的 `change-design-review`），實作階段不能設 `name`、`prompt`、`blocked`；`starter` 寫在其他階段會被拒絕。
- **`name`**：覆寫該角色的 Session 名稱。
- **`prompt`**：這個階段每一輪交給角色的任務，後面接角色的 `instructions`。未設時用內建任務：實作呼叫 `openspec-apply-change`、審查呼叫 `change-impl-review`、收尾呼叫 `openspec-commit`，並告知輪次、要讀的報告與結束時用 `{handoff_write}` 寫交件單。任務迴圈另有內建任務：實作與審查都改讀 `.agent-handoff/<loop-name>/task.md`，不呼叫 OpenSpec Skill。設了 `prompt` 的階段在任務迴圈中照原樣使用（`{change}` 為迴圈名稱），要讓角色讀任務就得自己寫出 `task.md` 的路徑。
- **`worktree`**：`shared`（預設，與實作者共用）或 `new`（另開 `<worktree>-review` 或 `<worktree>-finish`）。
- **`max_round`**：1 到 40 的整數（一個迴圈最多 99 份交件單）。審查交 `failure` 時，下一輪超過 `implement.max_round` 就停下通知你；實作交件的輪次超過 `review.max_round` 時不交給審查者並通知你。收尾沒有輪數上限。進行中的迴圈以 `handoff-set <branch> <implement|review> --max-round <n>` 修改，停在上限的迴圈會接著走（見 [handoff-set](README.md#3-handoff-set--改進行中迴圈的角色或輪數上限)）。
- **`blocked`**（階段）與 **`end`**（workflow）：`starter` 或 `user`，未設時為 `user`。這個階段的交件單讓迴圈停下等你（blocked、輪數上限、交接未送達、HEAD 或工作區不符、Pi 不符）時看 `blocked`；迴圈完成（審查通過到 `end`、收尾 `finish/done`）時看 `end`。值為 `starter` 時，除了照舊通知你，也傳一則報告給執行 `handoff-start` 的 Session（starter），見 [starter 報告](README.md#starter-報告)。內建 workflow 全部設為 `starter`；不想收到時，在專案 `workflows.yaml` 改成 `user`。
- **`host`**（workflow）：`xirp`、`herdr` 或 `herdr-app`。這個 workflow 的每個階段都開在這個宿主，優先於角色自己的 `host`；`handoff-start --host` 再優先於它。寫在階段上或用其他值會被拒絕。內建 workflow 與範例都不設；此時先取角色的 `host`，角色也未設定時才取執行 `handoff-start` 的 Session 所在的宿主。決定的宿主記在 `loop.yaml` 各階段的範本；`handoff-set` 換角色時沿用該階段已記錄的宿主。順序見 [Session hosts](README.md#session-hosts工作階段宿主)。
- 不支援的寫法（未知階段或 key、不允許的值、缺少冒號、同一個 key 寫兩次、縮排不在該層、`role` 不在 `roles.yaml`）會在開啟任何 Session 前被拒絕，訊息寫明 workflow、階段與 key；`handoff-doctor` 給出相同訊息。
- 迴圈啟動時把 workflow 名稱與各階段設定寫進 `loop.yaml`，之後修改 `workflows.yaml` 只影響新啟動的迴圈。
- 任務迴圈（`handoff-start --name`）只接受審查階段 `next: end`、沒有 `worktree: new`，且實作角色不是 `starter` 的 workflow；內建只有 `coding-review-flow`。workflow 有 `finish` 階段時不使用，`loop.yaml` 只記錄實作與審查，`roles.yaml` 也不需要收尾角色。
- 設計審查迴圈用 `--workflow design-review-flow`（或任何實作角色為 `starter` 的 workflow）啟動，輪數上限是實作階段的 `max_round`。專案 `workflows.yaml` 會取代內建 workflow，需要設計迴圈時從 `workflows.example.yaml` 複製 `design-review-flow`。

---

## 4. 舊版 `roles.yaml` 升級說明

### 移到 workflow 的設定（`max_rounds`、`trigger`、`worktree`）

`roles.yaml` 不再接受頂層 `max_rounds`、角色的 `trigger` 與 `worktree`（`design_review` 的 `worktree: shared` 除外）；`handoff-start` 與 `handoff-doctor` 遇到時會停下，並指出新的位置。

1. 重新執行 `bash scripts/handoff/install.sh` 與專案內的 `bash <wk-agent-ops>/scripts/skills/install.sh`。升級前啟動的迴圈照原設定走完，不需處理。
2. 在主 worktree 的 `.agent-handoff/roles.yaml` 刪除頂層 `max_rounds`、`finish` 的 `trigger`、`review` 與 `finish` 的 `worktree`。
3. 原本用 `trigger: auto` 或 `handoff-start --finish auto` 的，改用 `--workflow coding-auto-flow`，或複製 `workflows.example.yaml` 後把 `default` 改成 `coding-auto-flow`。
4. 原本用 `worktree: new`，或 `max_rounds` 不是 3 的，複製 `workflows.example.yaml` 到 `.agent-handoff/workflows.yaml` 後修改對應階段。
5. 執行 `handoff-doctor` 確認檢查全數通過。

要退回時，重新安裝前一版 runtime，並還原 `roles.yaml` 的這三個設定。

`scripts/skills/install.sh` 只會在缺少 `roles.yaml` 時建立範本，絕不覆寫你的既有設定，因此舊專案升級時須手動對照更新：

### 拆分 prompt 與角色改名（`engineer`、`reviewer`、`closer`）

角色不再設定 `prompt`，內建 workflow 也改用 `engineer`、`reviewer`、`closer`。既有的 `roles.yaml` 在修改前會被 `handoff-start` 與 `handoff-doctor` 拒絕：還有 `prompt` 時訊息會指出該角色，只有舊區段名稱時會指出缺少 `engineer` 與指名它的階段。請在沒有進行中迴圈時，先重跑 `bash scripts/handoff/install.sh` 與專案內的 `bash <wk-agent-ops>/scripts/skills/install.sh`，再在主 worktree 的 `.agent-handoff/roles.yaml` 做下列三件事：

1. 把 `implement`、`review`、`finish` 區段改名為 `engineer`、`reviewer`、`closer`。若想保留原名，改為複製 `workflows.example.yaml` 到 `.agent-handoff/workflows.yaml`，把各階段的 `role` 改成原本的名稱。
2. 刪除每個角色（含 `design_review`）的 `prompt`。要長期遵守的規則可寫成該角色的 `instructions`。
3. 若曾自訂 prompt 的任務內容，把文字移到 `.agent-handoff/workflows.yaml` 對應階段的 `prompt`，並保留開頭的 skill 呼叫、`{report}` 與 `{handoff_write}`。`design_review` 沒有階段，任務固定為內建任務：自訂內容中說明範圍或審查重點的部分改寫成 `design_review.instructions`，改變任務本身（報告位置、要寫的交件單）的部分無法保留，這些本來就必須與 runtime 一致。

完成後執行 `handoff-doctor` 確認檢查全數通過。已在進行的迴圈沿用啟動時記錄在 `loop.yaml` 的 prompt，不受影響。要退回時，重新安裝前一版 runtime，並還原舊的 `roles.yaml`。

### 升級 `finish` 設定（移除 `finish.delivery`）

1. 先結束進行中的迴圈，並依序重跑 `bash scripts/handoff/install.sh` 與專案內的 `bash <wk-agent-ops>/scripts/skills/install.sh`。
2. 在主 worktree 的 `.agent-handoff/roles.yaml` 中，移除收尾角色的 `delivery`，以及其 `name`、`prompt` 中的 `{delivery}` 與設定交付模式的句子（可對照 `roles.example.yaml`）。
3. 執行 `handoff-doctor` 確認範本檢查全數通過。

---

## 5. Pi 角色設定與檢查（Pi roles）

當角色設定 `harness: pi` 時，必須同時指定 `provider` 與 `billing`。`model` 須填寫該 provider 下的**完整模型 ID**（不可加 `provider/` 前綴，也不可用 `opus` 等別名），`effort` 則對應 Pi 的 thinking 等級：`off`、`minimal`、`low`、`medium`、`high`、`xhigh`、`max`。

```yaml
reviewer:
  harness: pi
  provider: openai-codex
  model: gpt-6.2-sol
  effort: high
  billing: subscription
  name: "pi - review - {change}"
```

內建的審查任務會以 Pi 的語法 `/skill:change-impl-review` 開頭。

### 三道安全檢查（防止用錯 provider、模型或計費）

1. **啟動前（`handoff-start`）**：對所有啟用的 Pi 角色檢查——每個 worktree 最多只能有一個 Pi 角色、Pi trigger 已安裝、Pi 已信任主 worktree（`/trust`）、`pi --list-models <model>` 確認該 provider 下有此模型（除非 `effort: off`，否則須支援 thinking），且 `pi auth check --provider <provider> --json` 回報 `ready`（`subscription` 對應 `oauth`，`api` 對應 `api_key`）。
2. **派送時（`handoff-route`）**：Pi Session 的 `handoff-write` 會在交件單寫入實際的 `agent` 區塊。若與 `loop.yaml` 不符、缺失或為 `unknown`（例如中途執行過 `/model`），將停止派送並通知你。
3. **Hook 開啟角色時**：開啟 Pi 審查或收尾角色前會再次執行第 1 點的檢查。失敗時列為 Retry，修正後可等待下次 hook，或[手動重試](architecture.md#三種派送結果)。

### Worktree 設定、信任與計費提醒

- **`.pi/settings.json`**：開啟前會將 `defaultProvider`、`defaultModel`、`defaultThinkingLevel` 寫入該 worktree 的 `.pi/settings.json`（透過 `.git/info/exclude` 忽略，不進 Git）。因此**同一個 worktree 最多只能承載一個 Pi 角色**（可與 Claude Code／Codex 共用，但若需第二個 Pi 角色，須在 `workflows.yaml` 該角色的階段設 `worktree: new`）。若 worktree 內已存在追蹤中或內容不同的 `.pi/settings.json`，將會拒絕啟動。
- **資料夾信任（Trust）**：只要主 worktree 已在 Pi 執行過 `/trust`，且該 linked worktree 含有記錄該角色 worktree 的未追蹤 `loop.yaml`，Pi trigger 會在啟動該 Session 時自動通過資料夾信任提示（不寫入 `~/.pi/agent/trust.json`）。
- **Anthropic 訂閱與 Context**：`provider: anthropic` 搭配 `billing: subscription` 時若使用 OAuth，`handoff-start` 會提醒可能消耗付費額外用量。審查者全程共用同一個 Session，Context 滿時 Pi 會自動壓縮；不同 provider 的 context window 大小可能不同（可用 `pi --list-models <model>` 確認），長迴圈建議優先選用 `subscription` 與較大 window 的 provider。

## 6. 設定 Antigravity 角色

在 `.agent-handoff/roles.yaml` 選一個角色，設定 `harness: agy`，並在角色設定 `host: herdr` 或 `host: herdr-app`（或在 herdr、Herdr App 裡執行 `handoff-start`，或加 `--host`）。宿主決定為 `xirp` 時（例如在 Xirp Session 裡啟動且沒有設定），角色檢查會拒絕啟動。從安裝的 `roles.example.yaml` 複製 Antigravity 範例時，移除行首的 `# ` 並保留縮排。

`model` 與 `effort` 會原樣傳給 `agy`。若只換本輪角色，可在 `handoff-start` 用 `--impl agy:<model>:<effort>` 或 `--review agy:<model>:<effort>`。該角色的有效宿主仍須是 `herdr` 或 `herdr-app`。

在 repo 根目錄執行 `handoff-doctor`，確認角色有效、`agy` 可執行且 Stop hook 已登記。宿主辨識與派送條件見 [Session Hosts](hosts.md)。

啟動時只在該 Antigravity Session 內信任角色的 worktree。全域信任清單與工具權限設定維持原樣。

驗證 Antigravity 角色時，請用 `handoff-start --impl agy:<model>:<effort>`（或 `--review`）開一個真實的互動式角色。不要用 `agy -p` 測試：非互動模式的沙箱會擋下 linked worktree 內的 `git` 與 `~/.config/wk-workflow/` 下的 `handoff-write`，角色實際執行時沒有這個限制，測試結果不能代表角色的行為。
- **注意內部 Subagent**：角色內若呼叫了預設以外的 subagent（如 `pstack-models.md` 指定了其他 provider），其用量可能會切換至該 provider；但交件單仍由外層角色寫入，不影響派送。

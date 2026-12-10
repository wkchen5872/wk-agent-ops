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
├── workflows.yaml              ← 專案的 workflow 與各階段的 prompt（安裝時缺少才建立，不覆寫；沒有時不能啟動迴圈）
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
workflow 的每個階段以 `role` 指定 `roles.yaml` 的一個區段；區段名稱不限，範例 workflow 使用 `engineer`（實作）、`reviewer`（審查）、`closer`（收尾）、`design_review`（設計審查）、`task_engineer` 與 `task_reviewer`（任務迴圈）。每個角色皆須設定 `harness`（`claude`、`codex`、`pi` 或 `agy`）、`model`、`effort` 與 `name`，可選擇設定 `instructions`。
輪數上限、審查與收尾的 worktree、審查通過後是否自動收尾，以及每一輪交給角色的任務，都在 workflow 設定（見第 3 節）。

交給角色的文字有這幾種來源：

| 文字 | 位置 | 何時送出 |
|---|---|---|
| 這個階段做什麼 | `workflows.yaml` 階段的 `prompt`（必填） | 迴圈中的每一輪 |
| 怎麼做、用哪個 Skill | `roles.yaml` 的 `<role>.instructions`（選填） | 迴圈中的每一輪；`--role` 時 |
| 寫交件單的指令與啟動資訊 | runtime 加上的結尾 | 迴圈中的每一輪 |
| 單次任務 | `handoff-start --role` 的 `--prompt` | 只在 `--role` 時 |
| 任務迴圈的任務 | `handoff-start --name` 的 `--prompt`，存成 `task.md` | 範例 `task-review-flow` 的 prompt 請角色去讀 |

在迴圈中，每一則交給角色的訊息都是階段的 `prompt`、角色的 `instructions`、runtime 的結尾，以一個空格相接；第一輪與之後各輪是同一段文字，只有佔位符的值不同。以 `--role` 單獨開啟時，是 `instructions` 接著 `--prompt`。角色不能設定 `prompt`：`handoff-start` 與 `handoff-doctor` 會拒絕，並指出文字應移到哪裡。

prompt 與 instructions 照原文送出，runtime 不改寫其中的 Skill 呼叫，所以用文字寫出 Skill 名稱（例如「使用 change-impl-review Skill」），各種工具都看得懂。範例角色的 `instructions` 寫明各自使用的 Skill：`engineer` 用 `openspec-apply-change` 實作，行為變更的任務把 Red 紀錄存到 `.agent-handoff/{change}/evidence/`（不進 Git，清理迴圈時一併歸檔；既有的 `roles.yaml` 要自己補上這一句，否則實作審查可能因缺紀錄而 `blocked`），並以 `git-commit-writer` 提交（首輪 subject `feat({change}): <摘要>`，修正輪 `fix({change}): address <review-id>`，不 push），`reviewer` 用 `change-impl-review`，`closer` 用 `openspec-commit`，`design_review` 用 `change-design-review`；`task_engineer`、`task_reviewer` 依任務檔工作，不使用 OpenSpec Skill。

### 單獨開啟一個角色：`handoff-start --role`

```bash
handoff-start [<branch>] --role <role> [--prompt <text>] [--host <host>]
```

不建立迴圈，只用 `<role>` 的工具、模型與 effort 開啟一個 Agent，啟動方式與 `agent-start` 相同。宿主依序取 `--host`、角色的 `host`、執行指令的 Session 所在的宿主；都沒有時（一般終端機）停下並提示 `--host`。

- 有 `<branch>` 時在該分支的 worktree 工作。分支名稱照 `agent-start` 解析，可以是任何分支（例如 `fix/typo` 或可唯一對應到 `fix/typo` 的 `typo`），不存在且名稱含 `/` 時會建立。沒有 `<branch>` 時在目前目錄工作。
- 不需要 OpenSpec change，不寫 `loop.yaml` 或交件單，不登記 starter，Agent 停下時也不派送，因此沒有要清理的東西。
- `instructions` 與 `--prompt` 都沒有時拒絕；`--prompt` 把下一個參數原樣當成任務文字；缺值、去掉空白後為空，或整個值恰好是 `handoff-start` 自己的選項（如 `--set`、`-h`）時視為缺值並拒絕。以選項開頭的句子（如「--worktree 的行為請檢查」）照常當成任務送出；`instructions` 中的佔位符不會被填入，照原樣送出。
- 設定 `profile` 的角色會被拒絕（單獨開啟不支援 profile）。Pi 角色會先檢查 provider、model 與 `billing` 是否符合實際憑證，不符或無法檢查時拒絕。所有拒絕都發生在建立 worktree 或 Session 之前。
- 不能與 `--workflow`、`--set`、`--session`、`--worktree`、`--name` 合用；`--prompt` 只能搭配 `--role` 或 `--name`（任務迴圈，見 [README 第 7 節](README.md#7-handoff-start---name-loop-name---prompt-text--任務迴圈)）。
- `--role closer` 不做審查通過、`HEAD` 或乾淨工作區的檢查；`handoff-finish <change-id>` 是它的捷徑（在分支所在的 worktree 執行）。要由迴圈派送、檢查並通知收尾，用 `coding-auto-flow`。

### 外出時的 orchestrator：`afk_orchestrator`

範例角色 `afk_orchestrator` 不屬於任何 workflow 的階段。你外出時，在主 worktree 單獨開啟它。要實作的 Change 可以寫在 `--prompt`，也可以不帶 `--prompt`，開啟後在 Session 裡輸入；一個或多個、Change 名稱或 `feature/<change-id>` 分支名稱都可以：

```bash
handoff-start --role afk_orchestrator --prompt "add-export、fix-login"
```

它依 `.agent-handoff/afk-orchestrator.md` 工作：依相依性排定順序（無關的 Change 可同時進行），每個 Change 啟動一個 `coding-auto-flow` 迴圈，收尾完成後合併進 main、執行 `handoff-cleanup` 並刪除分支。運作中的判斷（信任對話框、提高輪數上限、實作或審查角色用量上限時換 model、實作範圍、合併衝突與合併後的檢查失敗）由它決定並記進 Work Item；資安、技術框架選擇、路線分歧與設計大方向、收尾角色的用量上限，以及丟棄還沒合併的工作，則停下該 Change 等你回來。不 push。

`afk-orchestrator.md` 由專案安裝程式從 Skill 的 `afk-orchestrator.example.md` 複製到主 worktree，缺少時才建立，不覆寫，可依專案調整規則。**既有的 `roles.yaml` 不會被覆寫**，請從旁邊的 `.agent-handoff/roles.example.yaml` 手動複製 `afk_orchestrator` 區段。

> [!TIP]
> 務必明確填寫 `model` 與 `effort`，否則工具啟動時會退回本機最後一次 `/model` 儲存的預設值。

### 常用設定欄位一覽

| 欄位 | 說明 |
|---|---|
| `<role>.host` | 這個角色的 Session 宿主：`xirp`、`herdr` 或 `herdr-app`。不設時開在執行 `handoff-start` 的 Session 所在的宿主；`handoff-start --host` 與 workflow 的 `host` 優先於它。頂層 `host` 已不使用：有的話會被忽略，`handoff-doctor` 印出 `warn config` 提醒刪除。順序見 [Session hosts](README.md#session-hosts工作階段宿主)。 |
| `herdr_session` | 在 herdr 外部啟動迴圈時，指定要使用的 herdr session 名稱（預設使用 herdr 預設 session）。 |
| `<role>.profile` | **僅 Codex**：指定 Codex 設定檔 profile（例如需要連網的收尾角色可設 `handoff-net`）。 |
| `<role>.provider` | **僅 Pi（必填）**：擁有該模型的 Pi provider，例如 `openai-codex`。 |
| `<role>.billing` | **僅 Pi（必填）**：計費方式，`subscription`（OAuth 登入）或 `api`（API key）。 |
| `<role>.instructions` | 角色怎麼做、用哪個 Skill，一行文字。迴圈中每一輪接在階段的 `prompt` 之後，`--role` 時接在 `--prompt` 之前。 |
| `design_review` | 範例 `design-review-flow` 的審查者範本，欄位與其他角色相同；`worktree` 只能是 `shared`（審查者在作者的 checkout 工作）。它收到審查階段的 `prompt`，接著自己的 `instructions`（範例：使用 `change-design-review` Skill，報告存到 `.agent-handoff/{change}/reviews/`）。範例使用 Codex。**既有的 `roles.yaml` 不會被覆寫**，請從 `roles.example.yaml` 手動複製這一段。 |

`loop.yaml` 記錄 `workflow`、`start` 與每個階段的三個區段：`stage_<階段>`（`next`、`failure`、`max_round`、`blocked`）、`template_<階段>`（角色範本、該階段的 prompt 與 worktree 設定）、`session_<階段>`（Session、worktree 與宿主相關紀錄），另有 `workflow_end` 與 starter。分支目前在哪個 worktree 不記錄，需要時問 git。設計迴圈另有頂層 `phase: design`，以及 `session_<階段>` 的 `adopted: true`，代表該 Session 不是迴圈開的（作者，或以 `--session` 接手的 Session），清理時不會關閉。設計迴圈起始階段的 `template_<階段>` 只記錄作者的 `host`、`harness` 與該階段的 `prompt`（審查退回時交給作者），作者也記為 `starter`；其他階段的範本從各自的角色複製。升級前啟動、沒有 `start` 的 `loop.yaml` 新版不會繼續，用 `handoff-cleanup <change-id> --abandon` 清理後重新啟動。

### Prompt 佔位符與每輪訊息的結尾

階段的 `prompt` 與迴圈中的 `instructions` 支援以下佔位符，每一輪送出時才填入：
`{change}`、`{round}`、`{head}`、`{report}`、`{record}`、`{handoff_write}`、`{author}`

- **`{change}`**：change ID；任務迴圈中是迴圈名稱，任務檔在 `.agent-handoff/{change}/task.md`。
- **`{round}`**：收到訊息的階段接下來要寫的交件單的輪次，即它已寫過的交件單數量加一（實作與審查交替時，與之前的算法相同）。
- **`{head}`**：這次交過來的 commit，即 `{record}` 那張交件單的 `head`。迴圈啟動時是起始 worktree 的 `HEAD`。
- **`{record}`**：這次交過來的交件單的絕對路徑；迴圈啟動時交給起始階段的第一輪沒有交件單，為空字串。角色自己讀它的 `note`。
- **`{report}`**：設了 `failure` 的階段（關卡）寫的交件單中，最新一張附了報告的那份報告；還沒有時為空，檔案已不存在時說明無法取得。範例中實作階段收到的是退回它的審查報告，審查階段收到的是上一輪的報告。
- **`{author}`**：告知角色啟動時的工具與範本模型，並提醒其報告與回覆須依對應 skill 的規範附上署名 trailer。結尾已包含這句，範例不再使用；保留給既有的自訂 prompt。
- **`{handoff_write}`**：runtime 的 `handoff-write` 絕對路徑。結尾已包含完整指令，範例不再使用；保留給既有的自訂 prompt。
- **預設 Session 名稱**：範例為 `<tool> - <impl|review|finish> - <change-id>`。`handoff-start --set` 或 `handoff-set` 換成另一個工具時，以舊工具名稱開頭的 Session 名稱跟著換；prompt 與 instructions 不變。

runtime 在每一則訊息後面加上結尾，說明如何寫這個階段的交件單，形式由階段的 key 決定、與名稱無關：沒設 `failure` 的階段是 `<handoff-write> --change <id> --role <階段> --status done --head HEAD --note "…"`（無法完成時改 `blocked`）；設了 `failure` 的關卡是 `--role <階段> --status <done|failure|blocked> --head <交過來的 commit 的完整 SHA> --report <報告路徑> --note "…"`。角色只需補上 status、note 與關卡的報告路徑。由角色擔任的階段再接啟動資訊句（工具與範本 model）；設計迴圈的作者沒有角色範本，不含這句。

---

## 3. 流程設定：`.agent-handoff/workflows.yaml`

runtime 不內建任何 workflow，只讀主 worktree 的 `.agent-handoff/workflows.yaml`（不進 Git）。這個檔案不存在時，`handoff-start` 拒絕啟動迴圈並指出範例檔，`handoff-doctor` 印出 `fail`；`handoff-start --role` 不讀 workflow，不受影響。專案安裝程式在檔案不存在時從 Skill 的 `workflows.example.yaml` 複製一份（設了 `WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED=1` 時不建立），已存在的檔案不修改。範例有四個 workflow：

| Workflow | 流程 |
|---|---|
| `coding-review-flow`（`default`） | 實作 → 審查；審查交 `failure`（`changes-required`）退回實作；交 `done`（`pass`）時迴圈完成，通知你並附上 `handoff-cleanup` 指令。要手動收尾時執行 `handoff-finish`（單獨開啟 `closer`）。 |
| `coding-auto-flow` | 同上，但 `pass` 時交給第三個階段 `finish`（`closer`），收尾 `done` 時迴圈完成。 |
| `design-review-flow` | 設計審查迴圈：作者是執行 `handoff-start` 的 Session，審查角色 `design_review`。 |
| `task-review-flow`（`task_default`） | 任務迴圈：`task_engineer` 實作、`task_reviewer` 審查，審查通過即完成。 |

`handoff-start <branch> --workflow <名稱>` 選擇 workflow，省略時用檔案的 `default`；任務迴圈（`handoff-start --name`）省略時用 `task_default`，檔案沒設時拒絕並提示 `--workflow`。`default` 不能指向設計審查 workflow（起始階段 `role: starter`），否則讀檔時拒絕；設計審查一律以 `--workflow` 指定。`task_default` 必須是任務迴圈能用的 workflow（見下方），否則讀檔時拒絕。頂層只接受 `default`、`task_default` 與各 workflow。

```yaml
default: coding-review-flow
task_default: task-review-flow

coding-review-flow:
  start: implement
  end: starter
  implement:
    role: engineer
    next: review
    max_round: 3
    blocked: starter
    prompt: "實作 OpenSpec change {change}，這是第 {round} 輪。若有上一張交件單，在 {record}，先讀它的 note；若有審查報告，在 {report}。"
  review:
    role: reviewer
    failure: implement
    blocked: starter
    next: end
    prompt: "審查 {change} 第 {round} 輪的實作，受審版本為 commit {head}。上一張交件單在 {record}；若有上一輪報告，在 {report}。"
```

自訂階段的例子（範例檔末尾有註解掉的同一段）：部署後檢查 log，log 有問題就退回部署。

```yaml
auto-deployment:
  start: deployment
  end: starter
  deployment:
    role: deployer
    prompt: "部署 {change}，這是第 {round} 輪。"
    next: log
    max_round: 3
  log:
    role: logger
    prompt: "檢查 {change} 第 {round} 輪部署的 log，部署版本為 commit {head}。"
    worktree: new
    failure: deployment
    next: end
```

每個 workflow 設 `start`（第一個階段），可另設 `end` 與 `host`，並有兩個以上的階段。階段名稱是小寫英數與連字號，不得是 `end`、`starter`、`user`、`start`、`host`；`implement`、`review`、`finish` 沒有特殊意義。每個階段接受同一組 key：`role`、`prompt`、`next`（必填），`failure`、`max_round`、`worktree`、`name`、`blocked`（選填）。讀檔時另外檢查：

1. `next` 是已定義的階段或 `end`；`failure` 是已定義的階段（不能是 `end`）。
2. 從任何一個階段只沿 `next` 走，一定走到 `end` 且不重複經過同一個階段，包含只有經由 `failure` 才到得了的階段；工作只能經由 `failure` 退回。
3. 每個階段都能從 `start` 沿 `next` 或 `failure` 到達（舊版 `coding-review-flow` 沒人走到的 `finish` 階段因此會被拒絕，要刪除）。
4. 被任何 `failure` 指向的階段必須設 `max_round`。
5. 起始階段不得設 `worktree` 與 `failure`。

階段做什麼只由它設的 key 決定：設了 `failure` 就是**關卡**，可以記錄 `failure`、必須附報告，記錄的 `head` 是交過來的 commit，而且**不 commit**（commit 了會因 HEAD 與交件單不符而停下；需要「先判斷再修改」時拆成一個關卡加一個一般階段）。沒設 `failure` 的階段只能記錄 `done` 或 `blocked`，記錄自己做完的 `HEAD`。

- **`role`**：開啟這個階段的 `roles.yaml` 區段。起始階段可寫保留值 `starter`：由執行 `handoff-start` 的 Session 擔任作者，迴圈成為設計審查迴圈（見 [README 第 6 節](README.md#6-handoff-start-branch---workflow-design-review-flow--設計審查迴圈)），不需要 `roles.yaml` 有 `starter` 區段。這種 workflow 的任何階段都不能設 `worktree: new`，起始階段不能設 `name`、`blocked`；每個階段都必須寫 `prompt`（審查退回時，作者收到起始階段的 `prompt`）。`starter` 寫在其他階段會被拒絕。
- **`name`**：覆寫該角色的 Session 名稱。
- **`prompt`**（必填，不可為空）：這個階段每一輪做什麼，每一輪都送同一段，後面接角色的 `instructions` 與 runtime 的結尾。runtime 不補任何任務文字；沒寫 `{head}`、`{report}` 或 `{record}` 時，角色就拿不到該輪的這些事實。任何一個 workflow 的任何階段沒寫 `prompt`，整份檔案都不被接受，訊息指出 workflow 與階段。任務迴圈中 `{change}` 為迴圈名稱，要讓角色讀任務就寫出 `.agent-handoff/{change}/task.md`（範例 `task-review-flow` 如此）。
- **`worktree`**：`shared`（預設，起始 worktree）或 `new`（另開 `<起始 worktree>-<階段>`，第一次交給它時建立）；起始階段不能設。分支跟著工作走：交給某個階段前，分支不在它的 worktree 時，先確認兩邊乾淨，讓原 worktree 停在同一個 commit、改由它取出分支；做不到時停下通知你，分支留在原處。
- **`max_round`**：1 到 40 的整數（一個迴圈最多 99 份交件單），這個階段最多寫幾張交件單。交給它之前，它已寫滿那麼多張就停下通知你；沒設的階段沒有上限。範例 `implement` 為 3：第三次審查退回時停下。進行中的迴圈以 `handoff-set <branch> <階段> --max-round <n>` 修改，停在上限的迴圈會接著走（見 [handoff-set](README.md#3-handoff-set--改進行中迴圈的角色或輪數上限)）。
- **`blocked`**（階段）與 **`end`**（workflow）：`starter` 或 `user`，未設時為 `user`。這個階段的交件單讓迴圈停下等你（blocked、輪數上限、交接未送達、HEAD 或工作區不符、Pi 不符）時看 `blocked`；迴圈完成（`done` 且 `next` 為 `end`）時看 `end`。值為 `starter` 時，除了照舊通知你，也傳一則報告給執行 `handoff-start` 的 Session（starter），見 [starter 報告](README.md#starter-報告)。範例 workflow 全部設為 `starter`；不想收到時，在專案 `workflows.yaml` 改成 `user`。
- **`host`**（workflow）：`xirp`、`herdr` 或 `herdr-app`。這個 workflow 的每個階段都開在這個宿主，優先於角色自己的 `host`；`handoff-start --host` 再優先於它。寫在階段上或用其他值會被拒絕。範例都不設；此時先取角色的 `host`，角色也未設定時才取執行 `handoff-start` 的 Session 所在的宿主。決定的宿主記在 `loop.yaml` 各階段的範本；`handoff-set` 換角色時沿用該階段已記錄的宿主。順序見 [Session hosts](README.md#session-hosts工作階段宿主)。
- 不支援的寫法（不合格的階段名稱、未知 key、不允許的值、違反上面的檢查、缺少冒號、同一個 key 寫兩次、縮排不在該層、`role` 不在 `roles.yaml`）會在開啟任何 Session 前被拒絕，訊息寫明 workflow、階段與 key；`handoff-doctor` 給出相同訊息。
- 迴圈啟動時把 workflow 名稱與各階段設定寫進 `loop.yaml`，之後修改 `workflows.yaml` 只影響新啟動的迴圈。
- 任務迴圈（`handoff-start --name`）使用 `--workflow` 指定的或 `task_default` 的 workflow，只接受沒有階段設 `worktree: new`、起始角色不是 `starter` 的 workflow，並執行它的全部階段（`coding-auto-flow` 的收尾也會執行）。
- 設計審查迴圈用 `--workflow design-review-flow`（或任何起始角色為 `starter` 的 workflow）啟動，輪數上限與任何迴圈相同，看各階段的 `max_round`。既有的專案 `workflows.yaml` 沒有 `design-review-flow` 時，從 `workflows.example.yaml` 複製。

---

## 4. 舊版 `roles.yaml` 升級說明

### 範例檔與設定檔檢查

專案安裝程式每次執行都把這一版的 `roles.example.yaml`、`workflows.example.yaml`、`afk-orchestrator.example.md` 覆寫到主 worktree 的 `.agent-handoff/`，放在你自己的 `roles.yaml`、`workflows.yaml`、`afk-orchestrator.md` 旁邊；你自己的三個檔案只在不存在時建立，之後不動。範例檔不進 Git，runtime 也不讀它們，升級後可直接對照。範例檔的路徑若是符號連結，安裝程式會換成一般檔案，不會寫進連結指向的檔案；若是目錄等其他東西，安裝程式指出該路徑並以結束碼 1 結束。

裝完所有東西後，安裝程式執行 runtime 的 `handoff-doctor --config` 並轉述結果：

| 結果 | 意思 | 安裝程式的結束碼 |
|---|---|---|
| `fail config <訊息>` | 不改就不能啟動迴圈；每個檔案只列第一個問題，改好後重跑看下一個 | 2（Skill、規則與範例檔已更新） |
| `warn config <訊息>` | 已不使用的設定，可以刪除；不影響迴圈 | 不變 |
| 檢查本身無法執行 | 原樣印出它的輸出，請自行執行 `handoff-doctor --config` | 2 |
| runtime 不支援 `--config` | 提醒升級 runtime，並說明設定檔未檢查 | 不變 |

結束碼 1 仍代表安裝本身失敗。串接安裝程式的腳本可以把 2 視為「已安裝，但 handoff 設定需要注意」。驗收用的 drill worktree（`WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED=1`）不寫範例檔、不檢查。

`handoff-doctor --config` 只看 `roles.yaml` 與 `workflows.yaml` 的內容，不檢查宿主、工具指令與通知：`workflows.yaml` 要能被讀取；`roles.yaml` 不能有已移走的設定（`max_rounds`、角色的 `trigger`、`prompt`，`design_review` 以外的 `worktree`）；每個 workflow 的階段指到的角色要已定義、欄位齊全且值合法，`design_review.worktree` 只能是 `shared`，同一個 worktree 不能有兩個 Pi 角色（設計 workflow 的階段都在作者的 checkout，所以最多一個 Pi 階段；`handoff-start` 也在開啟任何 Session 前拒絕）。沒被任何 workflow 指到的角色缺欄位不報（`handoff-start --role` 開啟它時才檢查）。一般的 `handoff-doctor` 也會印出同樣的 `warn config`。

目前已不使用的設定：`roles.yaml` 最上層的 `host`。它被忽略，角色依 `--host`、workflow 的 `host`、角色的 `host`、執行 `handoff-start` 的 Session 所在的宿主決定宿主，可能與原本寫的不同。

### 階段的 `prompt`、角色的 `instructions` 與 `task_default`

runtime 不再內建 workflow 與任務文字：`workflows.yaml` 不存在時不能啟動迴圈，每個階段都要寫 `prompt`，用哪個 Skill 寫在角色的 `instructions`。runtime 與專案 Skill 要一起升級；升級前啟動的迴圈先走完或以 `handoff-cleanup` 清理。

1. 備份主 worktree 的 `.agent-handoff/workflows.yaml`（有的話）與 `.agent-handoff/roles.yaml`，它們不進 Git：

   ```bash
   cd <主 worktree>
   mkdir -p ~/handoff-backup
   cp .agent-handoff/roles.yaml ~/handoff-backup/roles.yaml
   [ -f .agent-handoff/workflows.yaml ] && cp .agent-handoff/workflows.yaml ~/handoff-backup/workflows.yaml
   ```

2. 升級 runtime：`bash <wk-agent-ops>/scripts/handoff/install.sh`。
3. 在每個使用迴圈的 repo 重跑專案安裝程式 `bash <wk-agent-ops>/scripts/skills/install.sh`。沒有 `workflows.yaml` 的 repo 會得到範例的複本，不需再改。已有的檔案不會被修改；有階段沒寫 `prompt` 時安裝程式轉述 `handoff-doctor --config` 的 `fail config` 並以結束碼 2 結束。
4. 已有 `workflows.yaml` 的 repo：為每個階段加上 `prompt`，內容可從 `.agents/skills/agent-handoff/workflows.example.yaml` 對應的階段複製；設計審查 workflow 的實作與審查階段都要加。需要任務迴圈時加上頂層的 `task_default: task-review-flow`，並複製 `task-review-flow`。
5. 已有 `roles.yaml` 的 repo：把 `roles.example.yaml` 中各角色的 `instructions`（`engineer`、`reviewer`、`closer`、`design_review`）併入對應角色，並複製 `task_engineer`、`task_reviewer` 兩個區段。安裝程式無法判斷你的 `instructions` 是否寫了要用的 Skill，這一步要自己對照。
6. 執行 `handoff-doctor --config`（只檢查這兩個檔案）與 `handoff-doctor` 確認沒有 `fail`。

回復：把 runtime 與專案 Skill 一起裝回前一版（在前一版的 wk-agent-ops checkout 執行兩個安裝程式），再把步驟 1 的備份放回：

```bash
cd <主 worktree>
cp ~/handoff-backup/roles.yaml .agent-handoff/roles.yaml
if [ -f ~/handoff-backup/workflows.yaml ]; then cp ~/handoff-backup/workflows.yaml .agent-handoff/workflows.yaml; fi
```

升級前沒有 `workflows.yaml`、由新的安裝程式建立且沒有改過的檔案，直接刪除即可（`rm .agent-handoff/workflows.yaml`），舊 runtime 會用內建的 workflow。沒有備份又想保留新檔案中的自訂內容時，舊 runtime 會因下列三處拒絕整份檔案，刪掉這些行即可，其餘內容可以留著：

- 頂層的 `task_default` 那一行。
- 每個 `implement.role: starter` 的 workflow 中，實作階段的 `prompt`。
- 同一個 workflow 中，審查階段的 `prompt`。

其他階段的 `prompt` 與 `task-review-flow` 舊 runtime 都接受；`roles.yaml` 新增的 `instructions` 與角色也接受，不必回復。

### 移到 workflow 的設定（`max_rounds`、`trigger`、`worktree`）

`roles.yaml` 不再接受頂層 `max_rounds`、角色的 `trigger` 與 `worktree`（`design_review` 的 `worktree: shared` 除外）；`handoff-start` 與 `handoff-doctor` 遇到時會停下，並指出新的位置。

1. 重新執行 `bash scripts/handoff/install.sh` 與專案內的 `bash <wk-agent-ops>/scripts/skills/install.sh`。升級前啟動的迴圈照原設定走完，不需處理。
2. 在主 worktree 的 `.agent-handoff/roles.yaml` 刪除頂層 `max_rounds`、`finish` 的 `trigger`、`review` 與 `finish` 的 `worktree`。
3. 原本用 `trigger: auto` 或 `handoff-start --finish auto` 的，改用 `--workflow coding-auto-flow`，或複製 `workflows.example.yaml` 後把 `default` 改成 `coding-auto-flow`。
4. 原本用 `worktree: new`，或 `max_rounds` 不是 3 的，複製 `workflows.example.yaml` 到 `.agent-handoff/workflows.yaml` 後修改對應階段。
5. 執行 `handoff-doctor` 確認檢查全數通過。

要退回時，重新安裝前一版 runtime，並還原 `roles.yaml` 的這三個設定。

### 拆分 prompt 與角色改名（`engineer`、`reviewer`、`closer`）

角色不再設定 `prompt`，workflow 也改用 `engineer`、`reviewer`、`closer`。既有的 `roles.yaml` 在修改前會被 `handoff-start` 與 `handoff-doctor` 拒絕：還有 `prompt` 時訊息會指出該角色，只有舊區段名稱時會指出缺少 `engineer` 與指名它的階段。請在沒有進行中迴圈時，先重跑 `bash scripts/handoff/install.sh` 與專案內的 `bash <wk-agent-ops>/scripts/skills/install.sh`，再在主 worktree 的 `.agent-handoff/roles.yaml` 做下列三件事：

1. 把 `implement`、`review`、`finish` 區段改名為 `engineer`、`reviewer`、`closer`。若想保留原名，改為複製 `workflows.example.yaml` 到 `.agent-handoff/workflows.yaml`，把各階段的 `role` 改成原本的名稱。
2. 刪除每個角色（含 `design_review`）的 `prompt`。要長期遵守的規則可寫成該角色的 `instructions`。
3. 若曾自訂 prompt 的任務內容，把「這一輪做什麼」移到 `.agent-handoff/workflows.yaml` 對應階段的 `prompt`，把「怎麼做、用哪個 Skill」寫成該角色的 `instructions`（`design_review` 的部分寫成 `design_review.instructions`，任務寫在設計 workflow 審查階段的 `prompt`）。寫交件單的指令由 runtime 的結尾提供，不必再寫。

完成後執行 `handoff-doctor` 確認檢查全數通過。已在進行的迴圈沿用啟動時記錄在 `loop.yaml` 的 prompt，不受影響。要退回時，重新安裝前一版 runtime，並還原舊的 `roles.yaml`。

### 已移除的 `finish.delivery`

`delivery` 鍵與 `{delivery}` 佔位符已不再檢查：留在 `roles.yaml` 裡會被當成一般未定義的鍵忽略。可以刪掉，不刪也不影響。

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

Pi 角色收到的訊息與其他工具相同：階段的 `prompt`、`instructions` 與結尾照原文送出，不換成 Pi 的 `/skill:<name>` 語法。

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

`model` 與 `effort` 會原樣傳給 `agy`。若只換本輪角色，可在 `handoff-start` 用 `--set <階段>=agy:<model>:<effort>`（例如 `--set review=agy:<model>:<effort>`）。該角色的有效宿主仍須是 `herdr` 或 `herdr-app`。

在 repo 根目錄執行 `handoff-doctor`，確認角色有效、`agy` 可執行且 Stop hook 已登記。宿主辨識與派送條件見 [Session Hosts](hosts.md)。

啟動時只在該 Antigravity Session 內信任角色的 worktree。全域信任清單與工具權限設定維持原樣。

驗證 Antigravity 角色時，請用 `handoff-start --set implement=agy:<model>:<effort>`（或其他階段）開一個真實的互動式角色。不要用 `agy -p` 測試：非互動模式的沙箱會擋下 linked worktree 內的 `git` 與 `~/.config/wk-workflow/` 下的 `handoff-write`，角色實際執行時沒有這個限制，測試結果不能代表角色的行為。
- **注意內部 Subagent**：角色內若呼叫了預設以外的 subagent（如 `pstack-models.md` 指定了其他 provider），其用量可能會切換至該 provider；但交件單仍由外層角色寫入，不影響派送。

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
├── workflows.yaml              ← 選用：專案的 workflow（安裝程式不建立；沒有時用內建 workflow）
└── archive/<change-id>/        ← handoff-cleanup 歸檔的歷史交件單、報告與 Work Items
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
workflow 的每個階段以 `role` 指定 `roles.yaml` 的一個區段；區段名稱不限，內建 workflow 使用 `implement`、`review`、`finish`。每個角色皆須設定 `harness`（`claude`、`codex`、`pi` 或 `agy`）、`model`、`effort`、`name` 與 `prompt`。
輪數上限、審查與收尾的 worktree、審查通過後是否自動收尾，都在 workflow 設定（見第 3 節）。

> [!TIP]
> 務必明確填寫 `model` 與 `effort`，否則工具啟動時會退回本機最後一次 `/model` 儲存的預設值。

### 常用設定欄位一覽

| 欄位 | 說明 |
|---|---|
| `host` / `<role>.host` | 指定 Session 宿主：`xirp`（預設）、`herdr` 或 `herdr-app`。角色層級的設定會覆蓋頂層設定。 |
| `herdr_session` | 在 herdr 外部啟動迴圈時，指定要使用的 herdr session 名稱（預設使用 herdr 預設 session）。 |
| `<role>.profile` | **僅 Codex**：指定 Codex 設定檔 profile（例如需要連網的收尾角色可設 `handoff-net`）。 |
| `<role>.provider` | **僅 Pi（必填）**：擁有該模型的 Pi provider，例如 `openai-codex`。 |
| `<role>.billing` | **僅 Pi（必填）**：計費方式，`subscription`（OAuth 登入）或 `api`（API key）。 |
| `design_review` | 設計審查迴圈（`handoff-start <id> --design`）的審查者範本，欄位與 `review` 相同；`worktree` 只能是 `shared`（審查者在作者的 checkout 工作）。範例使用 Codex 與 `$change-design-review`。**既有的 `roles.yaml` 不會被覆寫**，請從 `roles.example.yaml` 手動複製這一段。 |

設計迴圈的 `loop.yaml` 另有兩種紀錄：頂層 `phase: design`（沒有這個鍵的舊 `loop.yaml` 視為實作迴圈），以及角色區段的 `adopted: true`，代表該 Session 不是迴圈開的（作者，或以 `--reviewer-session` 接手的審查者），清理時不會關閉。設計迴圈的 `implement_template` 只記錄作者的 `host` 與 `harness`，`review_template` 從 `design_review` 複製，沒有 `finish` 區段。

### Prompt 佔位符與工具呼叫語法

Prompt 支援以下佔位符：
`{change}`、`{head}`、`{round}`、`{report}`、`{handoff_write}`、`{author}`

- **`{author}`**：告知角色啟動時的工具與範本模型，並提醒其報告與回覆須依對應 skill 的規範附上署名 trailer（Agents 無法在沙盒內反查 Xirp，因此由範本提供啟動資訊；若角色中途切換過模型，以當下已知模型為準）。
- **各工具呼叫 skill 的語法**：Claude Code 與 Antigravity 為 `/<skill>`、Codex 為 `$<skill>`、Pi 為 `/skill:<name>`。
- **預設 Session 名稱**：`<tool> - <impl|review|finish> - <change-id>`。
- **實作 prompt 與 `git-commit-writer`**：範例實作 prompt 會透過 `git-commit-writer` 提交每輪成果並傳入 `subject`（首輪 `feat({change}): <摘要>`，修正輪 `fix({change}): address <review-id>`）。當 `handoff-start --impl` 切換實作工具時，開頭的 skill 呼叫與後續的 `git-commit-writer` 呼叫都會自動轉換語法（如 `/git-commit-writer` 轉為 `$git-commit-writer`），其餘路徑如 `/tmp` 或 `$branch` 保持不變。

---

## 3. 流程設定：`.agent-handoff/workflows.yaml`

沒有這個檔案時使用兩個內建 workflow：

| Workflow | 流程 |
|---|---|
| `coding-review-flow`（預設） | 實作 → 審查；`changes-required` 退回實作；`pass` 時迴圈完成，通知你，附上 `handoff-finish` 與 `handoff-cleanup` 指令。 |
| `coding-auto-flow` | 同上，但 `pass` 時由 hook 自動開啟收尾 Session，收尾 `finish/done` 時迴圈完成。 |

`handoff-start <branch> --workflow <名稱>` 選擇 workflow，省略時用檔案的 `default`。要修改時，把 `.agents/skills/agent-handoff/workflows.example.yaml`（內容就是內建 workflow）複製成主 worktree 的 `.agent-handoff/workflows.yaml` 再修改；它不進 Git，**有檔案時整份取代內建 workflow**，不合併。

```yaml
default: coding-review-flow

coding-review-flow:
  start: implement
  end: starter
  implement:
    role: implement
    next: review
    max_round: 3
    blocked: starter
  review:
    role: review
    failure: implement
    blocked: starter
    next: end
  finish:
    role: finish
    blocked: starter
    next: end
```

每個 workflow 的 `start` 必須是 `implement`，可另設 `end`；階段必須剛好是 `implement`、`review`、`finish`，各階段只接受下列 key：

| 階段 | 接受的 key |
|---|---|
| `implement` | `role`、`name`、`next: review`、`max_round`（必填）、`blocked` |
| `review` | `role`、`name`、`worktree`、`failure: implement`、`next: finish` 或 `end`、`max_round`（選填）、`blocked` |
| `finish` | `role`、`name`、`worktree`、`next: end`、`blocked` |

- **`role`**：開啟這個階段的 `roles.yaml` 區段。
- **`name`**：覆寫該角色的 Session 名稱。
- **`worktree`**：`shared`（預設，與實作者共用）或 `new`（另開 `<worktree>-review` 或 `<worktree>-finish`）。
- **`max_round`**：1 到 40 的整數（一個迴圈最多 99 份交件單）。審查回 `changes-required` 時，下一輪超過 `implement.max_round` 就停下通知你；實作交件的輪次超過 `review.max_round` 時不交給審查者並通知你。收尾沒有輪數上限。
- **`blocked`**（階段）與 **`end`**（workflow）：`starter` 或 `user`，未設時為 `user`。這個階段的交件單讓迴圈停下等你（blocked、輪數上限、交接未送達、HEAD 或工作區不符、Pi 不符）時看 `blocked`；迴圈完成（審查通過到 `end`、收尾 `finish/done`）時看 `end`。值為 `starter` 時，除了照舊通知你，也傳一則報告給執行 `handoff-start` 的 Session（starter），見 [starter 報告](README.md#starter-報告)。內建 workflow 全部設為 `starter`；不想收到時，在專案 `workflows.yaml` 改成 `user`。
- 不支援的寫法（未知階段或 key、不允許的值、缺少冒號、同一個 key 寫兩次、縮排不在該層、`role` 不在 `roles.yaml`）會在開啟任何 Session 前被拒絕，訊息寫明 workflow、階段與 key；`handoff-doctor` 給出相同訊息。
- 迴圈啟動時把 workflow 名稱與各階段設定寫進 `loop.yaml`，之後修改 `workflows.yaml` 只影響新啟動的迴圈。
- 設計審查迴圈（`--design`）不使用 workflow，輪數上限固定為 3。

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

### 升級 `review` prompt 至 `change-impl-review`

僅把 `change-review` 改名是不夠的，迴圈輪次還需要報告目錄 `.agent-handoff/{change}/reviews/`、前一輪報告 `{report}` 與帶 `--report` 的 `{handoff_write}`：

1. 先結束或清理進行中的迴圈（`loop.yaml` 會保留啟動時的舊 prompt）。
2. 從 `.agents/skills/agent-handoff/roles.example.yaml`（或 `.claude/skills/agent-handoff/roles.example.yaml`）複製 `review:` 的 `prompt:` 整行覆蓋到你的 `roles.yaml`：
   - **Codex**：原樣複製（`$change-impl-review ...`）。
   - **Claude Code 與 Antigravity**：將開頭的 `$` 改為 `/`。
   - **Pi**：使用註解中的 `/skill:` 那一行，去掉 `# ` 並保留兩格縮排。
3. 保留你原本的 `harness`、`model`、`effort`、`host` 等設定。

### 升級 `finish` 設定（移除 `finish.delivery`）

1. 先結束進行中的迴圈，並依序重跑 `bash scripts/handoff/install.sh` 與專案內的 `bash <wk-agent-ops>/scripts/skills/install.sh`。
2. 在主 worktree 的 `.agent-handoff/roles.yaml` 中，移除 `finish.delivery`，以及 finish `name`、`prompt` 中的 `{delivery}` 與設定交付模式的句子（可對照 `roles.example.yaml`）。
3. 執行 `handoff-doctor` 確認範本檢查全數通過。

---

## 5. Pi 角色設定與檢查（Pi roles）

當角色設定 `harness: pi` 時，必須同時指定 `provider` 與 `billing`。`model` 須填寫該 provider 下的**完整模型 ID**（不可加 `provider/` 前綴，也不可用 `opus` 等別名），`effort` 則對應 Pi 的 thinking 等級：`off`、`minimal`、`low`、`medium`、`high`、`xhigh`、`max`。

```yaml
review:
  harness: pi
  provider: openai-codex
  model: gpt-6.2-sol
  effort: high
  billing: subscription
  name: "pi - review - {change}"
  prompt: "/skill:change-impl-review {change} commit {head} round {round} reports .agent-handoff/{change}/reviews/ previous {report} {author}"
```

### 三道安全檢查（防止用錯 provider、模型或計費）

1. **啟動前（`handoff-start`）**：對所有啟用的 Pi 角色檢查——每個 worktree 最多只能有一個 Pi 角色、Pi trigger 已安裝、Pi 已信任主 worktree（`/trust`）、`pi --list-models <model>` 確認該 provider 下有此模型（除非 `effort: off`，否則須支援 thinking），且 `pi auth check --provider <provider> --json` 回報 `ready`（`subscription` 對應 `oauth`，`api` 對應 `api_key`）。
2. **派送時（`handoff-route`）**：Pi Session 的 `handoff-write` 會在交件單寫入實際的 `agent` 區塊。若與 `loop.yaml` 不符、缺失或為 `unknown`（例如中途執行過 `/model`），將停止派送並通知你。
3. **Hook 開啟角色時**：開啟 Pi 審查或收尾角色前會再次執行第 1 點的檢查。失敗時列為 Retry，修正後可等待下次 hook，或[手動重試](architecture.md#三種派送結果)。

### Worktree 設定、信任與計費提醒

- **`.pi/settings.json`**：開啟前會將 `defaultProvider`、`defaultModel`、`defaultThinkingLevel` 寫入該 worktree 的 `.pi/settings.json`（透過 `.git/info/exclude` 忽略，不進 Git）。因此**同一個 worktree 最多只能承載一個 Pi 角色**（可與 Claude Code／Codex 共用，但若需第二個 Pi 角色，須在 `workflows.yaml` 該角色的階段設 `worktree: new`）。若 worktree 內已存在追蹤中或內容不同的 `.pi/settings.json`，將會拒絕啟動。
- **資料夾信任（Trust）**：只要主 worktree 已在 Pi 執行過 `/trust`，且該 linked worktree 含有記錄該角色 worktree 的未追蹤 `loop.yaml`，Pi trigger 會在啟動該 Session 時自動通過資料夾信任提示（不寫入 `~/.pi/agent/trust.json`）。
- **Anthropic 訂閱與 Context**：`provider: anthropic` 搭配 `billing: subscription` 時若使用 OAuth，`handoff-start` 會提醒可能消耗付費額外用量。審查者全程共用同一個 Session，Context 滿時 Pi 會自動壓縮；不同 provider 的 context window 大小可能不同（可用 `pi --list-models <model>` 確認），長迴圈建議優先選用 `subscription` 與較大 window 的 provider。

## 6. 設定 Antigravity 角色

在 `.agent-handoff/roles.yaml` 選一個角色，設定 `harness: agy`，並在角色或頂層設定 `host: herdr` 或 `host: herdr-app`。未指定宿主時會用 `xirp`，角色檢查會拒絕啟動。從安裝的 `roles.example.yaml` 複製 Antigravity 範例時，移除行首的 `# ` 並保留縮排。

`model` 與 `effort` 會原樣傳給 `agy`。若只換本輪角色，可在 `handoff-start` 用 `--impl agy:<model>:<effort>` 或 `--review agy:<model>:<effort>`。該角色的有效宿主仍須是 `herdr` 或 `herdr-app`。

在 repo 根目錄執行 `handoff-doctor`，確認角色有效、`agy` 可執行且 Stop hook 已登記。宿主辨識與派送條件見 [Session Hosts](hosts.md)。

啟動時只在該 Antigravity Session 內信任角色的 worktree。全域信任清單與工具權限設定維持原樣。
- **注意內部 Subagent**：角色內若呼叫了預設以外的 subagent（如 `pstack-models.md` 指定了其他 provider），其用量可能會切換至該 provider；但交件單仍由外層角色寫入，不影響派送。

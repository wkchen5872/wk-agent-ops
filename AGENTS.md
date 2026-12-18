# Agents Configuration Guide

> **專案核心使命**：`wk-agent-ops` 是一個專門為個人或團隊開發、管理與維護 AI Agent 擴充元件（包括 Skills、Rules、Workflows 與 Git Hooks）的中央倉儲。本專案的產出旨在透過安裝腳本，將這些標準化的 Agent 配置無縫部署到其他各個開發專案中，確保跨專案的 Agent 行為一致、高效且具備高度自動化能力。

本文件說明如何在本專案中定義與管理 Claude Code、Codex sub-agents、skills、rules 與 workflows 等配置。

---

## 工作流程

調整任何 **skill、agent、rule 或其他配置**時，請遵循以下流程：

```
1. 修改 template/ 中的範本
   ↓
2. 本地確認無誤
   ↓
3. 執行 scripts/skills/install.sh 安裝到 .claude/、.agents/ 和 .codex/agents/
   ↓
4. 提交 git commit
```

**禁止直接建立、編輯或刪除已安裝的 agent 配置** — 包括 `.claude/`、
`.agents/` 與 `.codex/agents/` 下受本 repo installer 管理的 skills、workflows、
rules 和 agents。使用者要求調整這些配置時，必須先修改 `template/` 中的來源，
再透過 `scripts/skills/install.sh` 安裝；允許 installer 在其管理範圍內更新安裝目標。
`.codex/skills/` 與 `.codex/config.toml` 不屬於此 installer 的管理範圍，
不得藉此流程覆寫。第三方配置須透過其來源與指定安裝工具更新。

以上來源路徑與安裝流程是 **wk-agent-ops 本 repo 專用規則**；
不應寫入會散布至其他 repo 的 `template/common/docs/agent-protocol.md`。

---

## 多工具相容性規範 (Multi-Tool Compatibility)

在進行任何功能規劃、Agent 設計或腳本撰寫時，**必須同時考慮並支援**以下 AI 開發工具：

- **Claude Code**: 主要研發與執行工具。
- **Codex**: 透過 `AGENTS.md` 與 managed `docs/agent-protocol.md` 取得共用規範。
- **Antigravity**: Google 的 agentic IDE（次要支援目標）。

**具體要求：**

1. **設定隔離**：確保 `.claude/`（Claude Code）與 `.agents/`（Antigravity）等工具特定設定目錄互不干擾；跨工具規範由 `AGENTS.md` 指向 managed `docs/agent-protocol.md`。
2. **環境變數偵測**：腳本必須能根據環境變數（優先 `CLAUDE_PROJECT_DIR`，否則 fallback `PWD`）自動偵測專案根。
3. **輸入輸出規範**：優先支援 Standard Input (stdin) 與 Command-line Arguments，確保兩工具都能透過管道 (pipe) 呼叫。
4. **文件一致性**：`README.md` 與 `docs/` 必須包含各工具的安裝與使用說明。

---

## 目錄結構

```
template/common/
├── .claude/
│   ├── agents/           ← Sub-agent 定義（.md）
│   ├── commands/         ← 自訂斜線命令
│   └── rules/            ← 編碼規範、git 規則等
├── .agents/
│   └── workflows/        ← Antigravity workflows
├── .codex/
│   └── agents/           ← Codex custom agents（.toml）
├── AGENTS.md             ← 跨工具 managed protocol 入口（seed，只在不存在時複製）
├── docs/
│   └── agent-protocol.md ← 跨工具共用規範（managed）
├── work-items/
│   └── AGENTS.md         ← Work Item 協作紀錄規範（managed）
├── shared-scripts/
│   └── resolve-repo      ← 單一維護來源，由 installer 配送到 repo-issue 與 repo-pr 的 scripts/resolve-repo
├── skills/
│   └── <skill-name>/
│       └── SKILL.md      ← Skill 定義
└── hooks/                ← Git hooks （只限於語言特定 profile）
```

---

## 修改流程詳細步驟

### 1. 編輯 Template 文件

所有修改都在 `template/common/` 下進行：

**新增 agent：**

```bash
touch template/common/.claude/agents/<agent-name>.md
# 編輯 frontmatter + system prompt
```

Codex custom agent 則新增於 `template/common/.codex/agents/<agent-name>.toml`。

**修改 skill：**

```bash
vim template/common/skills/<skill-name>/SKILL.md
```

**新增 rule：**

```bash
touch template/common/.claude/rules/<rule-topic>.md
```

### 2. 本地驗證

- 讀完新 agent/skill/rule，確認邏輯清晰
- 檢查 frontmatter（如果有 YAML）格式無誤
- 確認跨檔案參考正確（例如 skill 中提到的 agent 路徑是否存在）

### 3. 執行安裝腳本

```bash
bash scripts/skills/install.sh
# 或指定目標
bash scripts/skills/install.sh --target <project-path>
```

此腳本會：

- 複製 `template/common/skills/` → `.claude/skills/` 和 `.agents/skills/`
- 複製 `template/common/.claude/` → `.claude/`（除 skills/）
- 複製 `template/common/.agents/` → `.agents/`
- 複製 `template/common/.codex/agents/` → `.codex/agents/`
- Mirror `.claude/rules/` → `.agents/rules/`
- 更新 managed `docs/agent-protocol.md`
- 清理舊版 agent、rule、mutation／entropy 項目與下列退役項目時，若路徑任一層為 symlink，或目標仍為保留 symlink 所需，保留該項及其指向內容並回報
- 移除改名前的 `github-issue`／`github-pr` skill 目錄與 `github-*-agent`、拆分前的 `change-review` skill 目錄、兩代 GitHub 協作 Rule、整合指南與流程圖、
  `scripts/github/check-identity.sh`，以及 `openspec-commit`、`git-commit-writer` 的舊 `references/acceptance-cases.md` 與 `commit-scoped`。
  已安裝的副本由 installer 管理，不論內容是否改過都移除，並逐項回報替代項目。`roles.yaml` 或 runtime 仍寫舊名稱時只警告；
  生效的根指示若仍引用退役指南，會列出引用路徑供專案維護者更新

### 4. 本地測試（可選）

在 Claude Code 中測試新 agent：

```
/agents           # 檢查 agent 列表
@"<agent-name>"   # 測試 agent 功能
/reload-plugins   # 重新載入所有 plugin
```

### 5. 提交 Git

同時提交 template 和安裝目標（`.claude/`, `.agents/`, `.codex/agents/`）：

```bash
git add template/common/ .claude/ .agents/ .codex/agents/
git commit -m "chore(agents): add/update <agent-name>"
```

---

## 檔案同步規則

某些檔案需要在三個位置保持同步：

| 檔案類型 | Template | 安裝位置 | 備註 |
|---------|----------|----------|------|
| Claude Agents | `template/common/.claude/agents/` | `.claude/agents/` | Markdown agent 定義 |
| Codex Agents | `template/common/.codex/agents/` | `.codex/agents/` | TOML custom agent；不接管其他 `.codex/` 內容 |
| Skills | `template/common/skills/` | `.claude/skills/`、`.agents/skills/` | 兩個位置需要相同 |
| Rules | `template/common/.claude/rules/` | `.claude/rules/`、`.agents/rules/` | 單一 template source |
| Commands | `template/common/.claude/commands/` | `.claude/commands/` | CC 專用 |
| Work Item 規範 | `template/common/work-items/AGENTS.md` | `work-items/AGENTS.md` | managed；重跑 installer 會覆寫 |

**重要：** 修改後務必確認三個位置內容一致。使用 `diff` 或 `git diff` 檢查：

```bash
diff template/common/.claude/agents/my-agent.md \
     .claude/agents/my-agent.md
```

---

## 署名原則（後續開發必須維持）

Commit、Issue 與 PR 的署名只記錄**實際執行寫入的 agent**。委派時記錄受委派 agent 自己的工具與 model。

- `git-commit-writer`、`repo-issue`、`repo-pr` 各附相同的 `scripts/trailer`。執行時用 `--tool` 傳入自己的工具，用 `--model` 傳入寫入當下已知的 model，再把輸出原樣接在結尾。
- 使用寫入時已知的模型名稱或 ID。沒有較新的模型資訊時，可用啟動器告知的自身模型。Agent 定義中的別名不能作為模型 ID。
- 未傳 `--model` 且 `PI_CODING_AGENT=true` 時，腳本原樣讀取該 session 的 `PI_MODEL`。模型仍未知時只留下工具署名，並回報省略 `AI-Assisted-By`。
- 不使用 `Committed-By`。

---

## Common Agents

本專案預定義的 agent：

### git-commit-writer-agent

**位置：** `.claude/agents/git-commit-writer-agent.md`

Codex 版本：`.codex/agents/git-commit-writer-agent.toml`（`gpt-6-luna`、medium）

**用途：** 生成並執行 Conventional Commits 格式的 git commit

Claude Code 與 Codex 的 agent 定義載入並執行已安裝的 `git-commit-writer` Skill。接到委派後立即執行。若需要釐清輸入，停止並回報呼叫端。

呼叫端可傳 `paths` 限定提交範圍，或省略它以提交全部變更。其他選用輸入為 `change_id`、`archive_path`、`refs` 和 `subject`。`archive_path` 需搭配 `change_id`，且目錄須在 staging 前存在。Scope 優先用 `change_id`，其次取自 `feature/<名稱>`。呼叫端提供已確認的 `refs`，writer 排版後寫在實際執行者的署名之前。完成時回報 hash、標題與提交檔案。[Git Commit Writer 操作指南](docs/skills/git-commit-writer.md)

**觸發方式：**

```
@"git-commit-writer-agent"

# 或在 openspec-commit workflow 中自動呼叫
```

### doc-updater-agent

**位置：** `.claude/agents/doc-updater-agent.md`

Codex 版本：`.codex/agents/doc-updater-agent.toml`（`gpt-6.1-terra`、medium）

依已安裝的 `doc-updater` skill 更新文件。呼叫時給定 change、branch 或 commit range
其中一種。branch 的 base 預設為 `main`，可用 `--base` 指定。範圍只包含已提交的
變更，文件描述 `HEAD` 的狀態。

Skill 按 repo 的文件規範更新指定文件目錄（預設 `docs/`）及根目錄的 `README.md`、
`AGENTS.md`。若合格的目標文件有未提交修改，會在編輯前停止。文件更新留在工作區供
審閱。完整操作見 [Doc Updater](docs/skills/doc-updater.md)。

**觸發方式：**

```
@"doc-updater-agent" --change add-export

# 或透過 skill 呼叫
/doc-updater --change add-export
```

### doc-writer-agent

**位置：** `.claude/agents/doc-writer-agent.md`（Sonnet、medium，tools 僅 Read、Glob、Grep、Edit、Write）

Codex 版本：`.codex/agents/doc-writer-agent.toml`（`gpt-6.1-terra`、medium）

一般撰稿與改稿由主 Agent 依受管 `docs/agent-protocol.md` §7 交給 Writer，並在同一對話
沿用同一位 Writer；Antigravity 以原生子代理加上 Writer 指示執行。Writer 依已安裝
`doc-writer` Skill 的 Part B 只改授權目標、簡短回報，不 commit、push、對外發布或再派工。
使用者指定直寫、局部修改與 `doc-updater`、OpenSpec 等專用流程不轉派。Skill 以
`disable-model-invocation` 避免主對話自動降檔，明示 `/doc-writer` 時才套用暫時 medium。
完整操作見 [Doc Writer](docs/skills/doc-writer.md)。

**觸發方式：**

```
幫我在 docs/guides/deploy.md 寫一份給新進工程師的部署指南

# 或明示呼叫
/doc-writer
```

---

## Skills

本專案預定義的 skills：

### repo-issue／repo-pr

**位置：** `template/common/skills/repo-issue/`、`template/common/skills/repo-pr/`

**用途：** 以 GitHub Issue／PR 交接工作的兩個薄入口。`repo-issue` 提供 create／update／close：
來源可為指定的 Work Item、OpenSpec Change、兩者、目前分支的關聯，或沒有本機紀錄時的
目前 Session；create 寫 Goal／Acceptance criteria／Next actions 正文，update（含「回覆 Issue」）只新增
一則進度留言（暫停或轉交時寫成完整摘要）、不改寫正文，close 先發布並回讀 Closure，再以 completed 或
not planned 只關閉該 Issue。`repo-issue` 也把 Issue 當成工作佇列：分流 label（五個固定名稱，至多一個）、
assignee（認領）、原生 blocked-by 相依各管一件事；next（唯讀）列出可接的票，claim 先查再單項加入自己並回讀、撞票就撤回，
release 先發並回讀留言再移除自己，triage 依使用者指示先加後減分流 label，block 單項新增或移除相依；create 預設加 `needs-triage`，
有原生相依時先建立不帶分流 label、關係都確認後才加。`repo-pr` 提供 create／update／reply／close：create 會做必要的檢查、只含
本次工作的 commit 與正常 push，再開 Draft PR；update 先分辨舊格式、新格式與一般說明，只替換既有的結尾
trailer、從不新增；reply 新增 Review、Changes、進度或 Closure 回覆（也用來代記人類的設計批准），close
先發布 Closure，再不 merge 地只關閉該 PR，關聯 Issue 保持原狀。只有 create 會寫 Git。
貼文沒有 Handoff 與 Author 區塊：已確認的 Change 寫成 References 的 `- OpenSpec change: <id>`，直接處理的
Issue 寫 `- Refs #N`——PR 說明在資格成立時（完成全部範圍的證據、合併後不需再驗收、base 是預設分支等七項）改寫
`- Closes #N`，合併時由平台關票，create 與 update 用同一套判斷、依據記在 Verification；commit、Issue 貼文與回覆仍只用 `Refs`。
依賴寫在 Dependencies。Agent 的新貼文以該 Skill 的 `scripts/trailer` 輸出結尾，記錄寫入者自己的工具與已知 model，
不含 Session ID。人類直接發文沒有 trailer。舊貼文的 Handoff 與 Author 照原樣讀取。Work Item 只是本機素材，不寫進貼文。

- 每個入口 Skill 自足：`repo-issue`、`repo-pr` 各自持有範本、共同外框（兩份逐位元相同，
  測試會比對）、`scripts/trailer`（與 `git-commit-writer` 的副本逐位元相同）、關聯寫法、Closure 與寫入前核對；`repo-pr` 依操作按需導向
  `references/create.md`、`update.md`、`reply.md`、`close.md`，條件式規則放在 `references/closing-eligibility.md` 與
  `references/approval-records.md`；審查識別規則在 `repo-pr/references/reply.md`、`change-design-review` 與
  `change-impl-review` 各一份相同的區塊。實作審查在主檔依版本及去向選讀程序，依 `references/checklist.md`
  判定結果。設計審查用 checklist 取證及判定，只在對應的步驟讀取快照、PR、複審與交付程序。各 Skill 的 `references/examples.md` 提供報告範例。
- 收到 GitHub 操作或審查請求時，直接使用對應的 Skill。實作授權依 `docs/openspec-workflow.md` 判斷。
- 目標 repo 不必指明：`template/common/shared-scripts/resolve-repo` 為單一維護來源，由 `scripts/skills/install.sh` 配送為
  `.claude/skills/` 與 `.agents/skills/` 下 `repo-issue`、`repo-pr` 各自的 `scripts/resolve-repo`（四份逐位元相同且可獨立執行），每次從 `git remote` 推斷
  host／owner／repo 與平台（不寫檔、不連網、只執行 git；SSH 別名只從設定檔靜態判斷）。指明的 repo 與專案規則優先；
  多個 remote 時採用 `gh repo set-default`（`remote.<name>.gh-resolved`）的預設；`ambiguous`、`none` 或 host 未確認時先問。
  `repo-pr` 的推斷結果是 base，`create` 在 stage／commit／push 前核對 push 目的地恰好一個、已確認、是 base 或指明的 head，
  讀取端也是同一個 repo；push 經由 remote 名稱，檢查與回讀對目的地 URL。
- 工具順序固定：指名的工具（不可用就停）→ `gh` → 已設定的 GitHub MCP，只有寫入前不可用或缺少操作才往下；被拒絕與結果不明都不換工具。
  `SKILL.md` 只寫動作名稱，指令在 `references/tool-gh.md`、`tool-github-mcp.md`；GitLab 只有說明尚未支援的 `tool-gitlab.md`，
  遇到時在任何遠端呼叫前停止。
- 每次寫入前核對完整 host／owner／repo、操作與授權；寫入後依種類確認：Issue 進度留言、PR 的 Changes 與進度回覆只確認回傳的 URL，
  其餘（建立、更新說明、關閉、Review、Closure、批准紀錄、分類不明或同時符合兩級者）完整回讀。委派 agent 回報等級
  `read-back`／`returned-url`，作為後續依據的貼文必須是 `read-back`。commit／push 用本機 Git，認證交給本機工具。預設不限制帳號，
  明示限制才核對。舊的 `check-identity.sh` 已移除，installer 會移除舊副本（不論內容，symlink 例外）。
- Skill 行為驗收在 drill worktree 用 Agent 實際執行並檢查產出。
  [案例與執行方法](tests/acceptance/README.md) 留在本 repo，驗收結果只記錄於 Work Item 或 GitHub PR。

### agent-handoff

**位置：** `template/common/skills/agent-handoff/`

**用途：** 交接迴圈中每個 Agent 結束一輪時，以 handoff Runtime 的 `~/.config/wk-workflow/handoff/handoff-write` 寫入 `.agent-handoff/<change-id>/NN-<階段>.yaml` 交件單；Skill 本身不附腳本，舊版安裝的 `scripts/handoff-write`、`kv.sh` 由專案安裝程式移除，Runtime 沒有 `handoff-write` 時專案安裝程式會警告。Runtime 不內建 workflow 與任務文字：workflow 只來自主 worktree 的 `.agent-handoff/workflows.yaml`（不存在時 `handoff-start` 拒絕，專案安裝程式從 Skill 的 `workflows.example.yaml` 建立它，不改既有檔案）。迴圈中每一輪交給角色的訊息都是 workflow 階段的 `prompt`（必填，第一輪與之後各輪相同）接角色在 `roles.yaml` 的 `instructions`（寫明用哪個 Skill），最後是 Runtime 加上的結尾：該階段的 `handoff-write` 指令與角色啟動時的工具與範本 model。佔位符 `{record}` 是交過來的交件單的絕對路徑；prompt 與 instructions 照原文送出，不改寫 Skill 呼叫。角色只有在沒有較新模型資訊時才使用該啟動模型，並依所用 Skill 的規則署名。
workflow 有兩個以上任意名稱的階段，`start` 指定第一個，每個階段以 `next` 指定完成後交給誰（另一個階段或 `end`）；設了 `failure` 的階段是關卡，可記錄 `failure` 把工作退回該階段，不 commit。每個階段接受同一組 key，行為只由 key 決定、不看名稱；輪數以階段計算（自己的交件單數量），交給某個階段前它已寫滿 `max_round` 就停下通知。非起始階段可設 `worktree: new`，交接時分支跟著工作搬到接手階段的 worktree，搬不過去就停下。`loop.yaml` 的區段以階段命名（`stage_<階段>`、`template_<階段>`、`session_<階段>`），升級前啟動的迴圈要先完成或清理。範例 workflow 的角色為 `engineer`、`reviewer`、`closer`、`design_review`、`task_engineer`、`task_reviewer`；`coding-review-flow` 只有實作與審查，`coding-auto-flow` 再接收尾階段；起始階段寫 `role: starter` 時由執行 `handoff-start` 的 Session 擔任作者，成為設計審查迴圈（範例 `design-review-flow`，以 `handoff-start <branch> --workflow design-review-flow` 啟動，舊的 `--design` 已移除；每個階段都寫 `prompt`，審查退回時作者收到起始階段的 `prompt`）。`handoff-start` 以 `--set <階段>=<override>`、`--session <階段>=<session>` 覆寫單一迴圈，舊的 `--impl`、`--review`、`--reviewer-session` 拒絕並提示新寫法。角色不能設定 `prompt`；既有的 `workflows.yaml` 與 `roles.yaml` 依 `docs/agent-handoff/configure.md` 的升級步驟補上 `prompt`、`instructions` 與 `task_default`。`handoff-start [<branch>] --role <role> [--prompt <text>]` 不建迴圈，經 `agent-start` 的啟動器單獨開啟一個角色（任何分支，不支援 `profile`）。`handoff-start --name <loop-name> --prompt <text>` 啟動任務迴圈：沒有 OpenSpec Change 的迴圈，在目前 checkout 與分支上每輪 commit，不建分支或 worktree；任務存成 `.agent-handoff/<loop-name>/task.md`，沒有 `--workflow` 時用 `workflows.yaml` 的 `task_default`（範例 `task-review-flow`），執行 workflow 的全部階段（不接受有 `worktree: new` 或起始角色為 `starter` 的 workflow），`handoff-cleanup <loop-name>` 歸檔到 `task-NN/` 並保留 checkout 與分支。
專案 installer 每次更新主 worktree `.agent-handoff/` 的三個範例檔，不覆寫既有設定；安裝後轉述 `handoff-doctor --config` 的檢查結果。設定須修改或檢查無法執行時結束碼為 2（安裝已完成），安裝失敗為 1；舊 runtime 不支援檢查時會提醒設定檔未檢查。詳見[範例檔與設定檔檢查](docs/agent-handoff/configure.md#範例檔與設定檔檢查)。
在 Agent Session 內執行 `handoff-start` 時，該 Session 是迴圈的 starter：階段設 `blocked: starter` 而迴圈停下，或 workflow 設 `end: starter` 而迴圈完成時（範例 workflow 皆如此），除了照舊通知使用者，也傳一則報告給它；每張交件單只試一次。宿主回報 Agent 正在工作時訊息照常送出，停在對話框或前景不是該 Agent 時不送。
`handoff-author` 已不再提供（已安裝的舊副本保留但不再被呼叫）。runtime（`scripts/handoff/install.sh`）與專案
skill（`scripts/skills/install.sh`）要一起升級，專案 installer 偵測到 runtime 過舊或有進行中的迴圈時會警告。迴圈本身（`handoff-start`／`handoff-set`／`handoff-finish`／`handoff-cleanup`／`handoff-doctor`）在 `scripts/handoff/`，為選用，支援 `xirp`、`herdr`（Terminal UI agent session manager）與 `herdr-app`（Herdr 桌面 app）三種宿主，見 `scripts/handoff/README.md`。`handoff-set`（原 `handoff-role`，無別名）換任一階段的角色，或以 `--max-round` 改任一階段的輪數上限，讓停在上限的迴圈接著走。`handoff-finish <change>` 是捷徑：在分支所在的 worktree 單獨開啟 `closer` 角色（不屬於迴圈、不寫交件單、不通知）；任何階段 `blocked` 後沒有重送指令，請該 Session 繼續或以 `handoff-set --replace` 換人。交接通知依結果分為交給下一階段、退回、迴圈完成（開關 `NOTIFY_HANDOFF_NEXT`／`_FAILURE`／`_END`）與需要你處理。
收尾角色執行本機的 `openspec-commit`，先提交封存，再依文件變更另行提交；Change 已封存時不再封存，回報剩下的步驟。PR 與 Issue 操作另依授權使用對應 Skill。

`repo-pr-agent`、`repo-issue-agent`（Claude `.md` 與 Codex `.toml`）可代為撰寫及發出 PR／Issue 貼文。
兩者遵循對應 Skill，以自己的工具與寫入當下已知的 model 產生署名。收到已帶 trailer 的內容時，換成自己的署名，只留一組。

### testland/qa mutation runner + survivor triage

**來源：** [testland/qa](https://github.com/testland/qa)。第三方 SKILL.md 不放入
`template/common/skills/`；`scripts/skills/install.sh` 依語言 profile 以 project
scope 安裝，並為 Claude Code、Codex、Antigravity 建立連結。

| Profile | Runner | Triage |
|---|---|---|
| `node` | `stryker-mutation` | `mutant-survival-triage` |
| `python` | `mutmut-mutation` | `mutant-survival-triage` |

`wk-agent-ops` 只維護 OpenSpec/TDD 整合、profile mapping、執行頻率、mutation
score policy 與安全邊界；runner-specific 設定、執行與 survivor 分診交給
testland/qa。流程為 Red → Green → Refactor → Mutate → Triage，只有確認為
`missing-case` 或 `weak-assertion` 才回到 TDD。

第一次有效 run 建立 baseline；只有量測口徑可比較時才能執行 CI
no-regression 或關鍵模組 threshold。完整流程與 migration 見
`docs/mutation-testing.md`。

---

## Skill 開發指南

新增或修改本 repo 維護的 Skill 時，請依[Skill 設計與驗收規範](docs/conventions.md#7-skill-design-and-tests)確認觸發條件、常見執行路徑，以及本次變更如何驗收。

### Skill 檔案結構

```markdown
---
name: <skill-name>
description: >
  說明使用者在什麼情境需要這個 Skill，以及它會完成什麼任務。
license: MIT
compatibility: Required tools/CLI (e.g., git, openspec)
metadata:
  author: <name>
  version: "<version>"
---

# <Skill Title>

<Introduction: 1-2 paragraphs>

---

## Step 1 — <Action>
...

## Step N — <Action>
...
```

### Skill 與 Agent 邏輯一致性

Skill 定義共用流程，Agent 定義指定工具與模型，並載入對應的已安裝 Skill。`git-commit-writer-agent` 依 `git-commit-writer` 執行範圍檢查、staging、提交與回報。提交步驟統一維護在 Skill。

---

## 最佳實踐

1. **優先修改 template**：所有變更先在 `template/common/` 完成，然後透過 install.sh 傳播到 `.claude/`、`.agents/` 與受管理的 `.codex/agents/`
2. **測試後再提交**：新 agent/skill 務必在本地測試無誤
3. **保持同步**：定期檢查 template 和安裝位置是否一致
4. **清晰的 commit 訊息**：使用 `chore(agents):`, `feat(agents):` 等 scope 區分
5. **文件詳細**：Skill 文件應該清楚到不懂該領域的人也能跟著步驟做

---

## 常見問題

**Q: 我直接編輯 `.claude/agents/my-agent.md`，為什麼 install.sh 覆蓋了？**

A: `.claude/` 是安裝目標，會被 `template/common/` 覆蓋。請改在 `template/common/` 編輯。

**Q: 新增 agent 後沒看到它出現在 `/agents`？**

A: 執行 `/reload-plugins` 重新載入。

**Q: Skill 和 Agent 應該分開放，還是用同一個檔案？**

A: 分開。Skill 是通用指令集（跨工具），Agent 是 CC 特定設定（含 model）。

**Q: 可以只在 `.claude/` 編輯，不用 template 嗎？**

A: 不建議。`template/` 是「來源」，`.claude/`、`.agents/` 和 `.codex/agents/` 是「安裝」。分離設計是為了支援多個專案共用同套配置；`.codex/skills/` 與 `.codex/config.toml` 不在此 installer 的管理範圍。

---

## Agent Operating Protocol

This project follows the shared agent operating protocol. **Before any task, read
`docs/agent-protocol.md`** — it defines what to read first, the hard prohibitions,
the task-scale protocol, and the done criteria.

See @docs/agent-protocol.md

That file is managed by wk-agent-ops and refreshed by re-running the installer; do
not edit it here. Keep project-specific rules in this file or under `docs/`.

---

## 相關文件

- `scripts/skills/install.sh` — 安裝腳本
- `template/common/work-items/AGENTS.md` — Work Item 協作紀錄規範（managed；唯一來源）
- `tests/run_all.sh` — 平行執行 `tests/test_*.sh` 與 `tests/*/test_all.py`，最後列出各檔的耗時與結果。`TEST_JOBS` 預設為 CPU 數、最多 8，`HANDOFF_TEST_JOBS` 在此預設為 4
- `tests/installer/` — `scripts/skills/install.sh` 的行為測試，`python3 -I -B tests/installer/test_all.py [name...]` 循序執行全部，或只跑
  `test_<name>.py`。`python3 -I -B tests/installer/test_all.py work_items`：Work Item 投遞、忽略規則與啟用鏈
- `tests/repo/` — repo-issue／repo-pr 相關測試：GitHub 入口、安裝與舊版指引退役，target resolver、PR 發布流程、Issue 佇列、trailer，
  以及 template 內刻意多處保存的區塊與腳本（shared frame、review-identity、trailer 等）保持一致。`python3 -I -B tests/repo/test_all.py [name...]`
  循序執行全部，或只跑 `test_<name>.py`（例如 `trailer`、`repo_resolver`）
- `tests/openspec-commit/` — `openspec-commit` 與 `doc-updater` 的腳本測試：skill 安裝、`archive-change`（使用真的 OpenSpec CLI）、
  `select-change`、`resolve-range`。`python3 -I -B tests/openspec-commit/test_all.py [name...]` 循序執行全部，或只跑 `test_<name>.py`
  （例如 `select_change`）
- `tests/workflow/` — `scripts/workflow/`（`opsx-branch`、branch hook、installer 與 zsh completion）的測試，每個區段一個檔：
  `python3 -I -B tests/workflow/test_all.py [section...]` 循序執行全部，或只跑某個區段（`branch`、`installer`、`retire`、`completion`）
- `tests/acceptance/` — Skill 行為驗收案例與執行方法（不隨安裝散布）
- `python3 -I -B tests/installer/test_all.py retired_cleanup` — installer 移除退役項目（不論內容）與 symlink 保留的集中測試
- `python3 -I -B tests/installer/test_all.py installed_sync` — 本 repo 的 `.claude/`、`.agents/`、`.codex/agents/` 與 managed 文件是否等於 installer 從 template 產出的內容（抓「改了 template 但沒跑 installer」）
- `tests/test_python_lint.sh` — 以 `pyproject.toml` 的規則對 `scripts/`、`tests/` 的 Python 跑 `ruff check`；未安裝 ruff 時失敗（只用於本 repo，不隨 installer 散布）
- `python3 -I -B tests/agent/test_all.py [name...]` — `agent-start` 與共用套件 `scripts/agent/agent_runtime/` 的測試，循序執行全部，
  或只跑 `test_<name>.py`（`agents`、`branch`、`settings`、`hosts`、`start`、`install`）。`start` 在暫存 repo 以 `tests/agent/fakes/`
  的假 agent 與假 host 黑箱執行。用法見 [agent-start 使用指南](docs/agent/README.md)
- `python3 -I -B tests/handoff/test_all.py [section...]` — handoff 迴圈離線測試。省略區段時平行執行全部測試，並發數用
  `HANDOFF_TEST_JOBS` 調整。`test_<section>_cases.py` 是區段測試，`unit` 執行 runtime 單元測試。
  共用測試工具在 `tests/handoff/handoffcases.py`，假 CLI 在 `tests/handoff/fakes/`。
- `docs/architecture.md` — 專案架構與模組邊界
- `docs/conventions.md` — Bash 腳本與 handoff runtime 的 Python 規範
- `docs/workflow/guide.md` — PM/RD 協作完整指南
- `docs/workflow/local-development.md` — 本 repo 的本機開發四階段流程（不由 installer 部署）
- `docs/mutation-testing.md` — 變異測試 playbook（setup/check skills、工具與參考連結）
- `CLAUDE.md` — Claude Code 相關規範
- `openspec/config.yaml` — OpenSpec 配置

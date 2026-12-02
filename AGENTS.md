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
│   ├── agent-protocol.md ← 跨工具共用規範（managed）
│   ├── repo-handoff/
│   │   ├── README.md     ← GitHub 協作整合：各階段接上 Issue／PR 的時點（managed）
│   │   └── diagrams/repo-handoff.svg ← 協作整合示例圖（managed）
├── work-items/
│   └── AGENTS.md         ← Work Item 協作紀錄規範（managed）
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
- 更新 managed `docs/repo-handoff/README.md` 與其流程圖；移除未修改的舊版 `scripts/github/check-identity.sh`
- 移除兩個 Skill（`openspec-commit`、`git-commit-writer`）未修改的舊 `references/acceptance-cases.md` 副本；改過的副本與 symlink 保留並回報
- 移除改名前的 `github-issue`／`github-pr` skill 目錄、`github-*-agent`、`github-handoff` 規則與文件，以及拆分前的 `change-review`
  skill 目錄（含舊 `references/acceptance-cases.md`）中，與同一路徑出貨版本（內容與執行權限）相符的副本
  （出貨紀錄 `scripts/skills/retired-rename-manifest.txt`）；其餘保留並回報新名稱（`change-review` 回報
  `change-design-review` 與 `change-impl-review`）。`roles.yaml` 或 runtime 仍寫舊名稱時只警告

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
| GitHub 協作整合 | `template/common/docs/repo-handoff/README.md`、`repo-handoff/diagrams/repo-handoff.svg` | `docs/` 同路徑 | managed；兩個檔案一起更新 |

**重要：** 修改後務必確認三個位置內容一致。使用 `diff` 或 `git diff` 檢查：

```bash
diff template/common/.claude/agents/my-agent.md \
     .claude/agents/my-agent.md
```

---

## 署名原則（後續開發必須維持）

Commit 的署名只記錄**實際執行這次 commit 的 agent**：

- `Co-Authored-By` 寫執行當下的 agent 工具，`AI-Assisted-By` 寫執行當下的 model。
- 由 subagent 執行時，記錄的是該 subagent 自己的工具與 model，不是呼叫端（root session）的。
- 不使用 `Committed-By`；不另外加任何一行來區分「委派者」與「執行者」。
- 署名規則（`attribution-trailers` 區塊）由 `git-commit-writer`、`repo-issue`、`repo-pr` 共用，不各自分岔。

> 現況尚未符合：下方 `git-commit-writer-agent` 與「Skill 與 Agent 邏輯一致性」仍描述舊行為
> （`AI-Assisted-By` 取 root session 的 model、委派時加 `Committed-By`）。新的設計與變更以本節為準，
> 舊敘述在對應的 OpenSpec change 實作時一併更新。

---

## Common Agents

本專案預定義的 agent：

### git-commit-writer-agent

**位置：** `.claude/agents/git-commit-writer-agent.md`

Codex 版本：`.codex/agents/git-commit-writer-agent.toml`（`gpt-5.6-luna`、medium）

**用途：** 生成並執行 Conventional Commits 格式的 git commit

**特性：**

- 自動判斷 commit type（feat/fix/chore/docs 等）
- 支援 openspec 上下文（有 change 時加 scope）
- 以輕量模型（如 Claude Haiku）執行，兼顧效能與費用
- 不需要確認，直接執行
- 自動以當下可確認的協作模型作為 `AI-Assisted-By`；接受 `GPT-5`、`GPT-5.6`、`GPT-6`
  等名稱，不補猜變體。完全未知時省略該 trailer 並回報，不阻擋 commit
- Pi：在 Pi root session（`PI_CODING_AGENT=true` 且沒有 `PI_SUBAGENT_PARENT_SESSION`）中，可攜 Skill
  讀 commit 當下的 `PI_MODEL` 原樣記錄模型 ID，trailer 為 `Co-Authored-By: Pi`（無 email）；
  Pi subagent 與其他工具不使用 `PI_MODEL` 作為 root 模型，provider-native agent 定義不變
- 署名：commit、Issue、PR 共用同一份 trailer 規則（三個 skill 的 `attribution-trailers` 區塊逐位元相同）。預設兩行
  `Co-Authored-By: <工具> <email>`、`AI-Assisted-By: <model>`；repo 可用自己維護的 `docs/agent-trailers.md`
  覆寫（只能調整行序、決定帶不帶 email、加固定文字行；不合格時退回預設並回報，不阻擋 commit）。順序為
  `Refs:` → 署名各行 → `Committed-By`（僅委派）
- 委派紀錄：本 agent（Claude、Codex）一律在署名最後一行之後加 `Committed-By: git-commit-writer-agent (<model>)`，
  model 取自自己的 runtime（Claude 用完整 model ID，不用別名 `haiku`；Codex 可退回定義檔的 `model`），不取自
  caller 的 `assisting_model`；不知道時只寫名稱並回報。可攜 Skill 只在 Pi subagent 加
  `Committed-By: git-commit-writer (<PI_MODEL>)`，root 自己提交時不加
- 選填 `subject`：caller 傳入時原樣作為標題（交接迴圈實作者用來保留 `feat(<change>): …`／`fix(<change>): address <review-id>`）；
  空字串或超過 72 字元時回報並改用自動產生的標題
- Archive guard：若傳入 `archive_path`，在 commit 前驗證目錄存在；archive 未完成則停止
- GitHub 引用：caller（openspec-commit、repo-pr create）傳入已確認的直接 Issue／PR，寫成 attribution 前的
  `Refs: #N`（PR 說明 References 的 `- Closes #N` 也算直接處理，同樣寫成 `Refs:`）；背景與 `depends-on` 只在另被確認為直接處理時列入；跨 repo 用完整 URL，不猜編號、不用 `Closes`，也不為補引用 amend 或另外 commit

**觸發方式：**

```
@"git-commit-writer-agent"

# 或在 openspec-commit workflow 中自動呼叫
```

### doc-updater-agent

**位置：** `.claude/agents/doc-updater-agent.md`

Codex 版本：`.codex/agents/doc-updater-agent.toml`（`gpt-5.6-terra`、medium）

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
`- Closes #N`，合併時由平台關票，create 與 update 用同一套判斷、依據記在 Verification；commit、Issue 貼文與回覆仍只用 `Refs`——依賴寫在 Dependencies；Agent 貼文結尾是兩行 trailer（與 commit 共用規則，可被 repo 的
`docs/agent-trailers.md` 覆寫），不記錄 Session ID；人類直接發文沒有 trailer。舊貼文的 Handoff 與 Author 照原樣
讀取，不改寫。Work Item 只是本機素材，不寫進貼文。

- 每個入口 Skill 自足：`repo-issue`、`repo-pr` 各自持有範本、共同外框（兩份逐位元相同，
  測試會比對）、署名 trailer（與 `git-commit-writer` 三份相同）、關聯寫法、Closure 與寫入前核對；`repo-pr` 另有
  `references/approval-records.md` 管批准紀錄；審查識別規則在 `repo-pr`、`change-design-review` 與
  `change-impl-review` 各一份相同的區塊，兩個審查 skill 另有一段逐位元相同的共用區塊（`review-common`）。各 Skill 的 `references/examples.md` 示範同一件工作的完整生命週期。
- managed `docs/repo-handoff/README.md` 只是整合說明：開發流程的各階段在哪些時點接上 GitHub、呼叫
  哪個 Skill；執行 Skill 不需要先讀它。是否可以開始實作由 `docs/openspec-workflow.md` 決定。
- 目標 repo 不必指明：兩個 skill 各附一份逐位元相同的 `scripts/resolve-repo`，每次從 `git remote` 推斷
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
  明示限制才核對。舊的 `check-identity.sh` 已移除，installer 只刪未修改的舊副本。
- Skill 行為驗收在 drill worktree 用 Agent 實際執行並檢查產出。
  [案例與執行方法](tests/acceptance/README.md) 留在本 repo，驗收結果只記錄於 Work Item 或 GitHub PR。

### agent-handoff

**位置：** `template/common/skills/agent-handoff/`

**用途：** 交接迴圈中每個 Agent 結束一輪時，以 `handoff-write` 寫入 `.agent-handoff/<change-id>/NN-<role>.yaml` 交件單。角色 prompt 的 `{author}` 只告知啟動時的工具與範本 model，貼文署名依所用 skill 的 trailer 規則；
`handoff-author` 已不再提供（已安裝的舊副本保留但不再被呼叫）。runtime（`scripts/handoff/install.sh`）與專案
skill（`scripts/skills/install.sh`）要一起升級，專案 installer 偵測到 runtime 過舊或有進行中的迴圈時會警告。迴圈本身（`handoff-start`／`handoff-role`／`handoff-finish`／`handoff-cleanup`／`handoff-doctor`）在 `scripts/handoff/`，為選用，支援 `xirp`、`herdr`（Terminal UI agent session manager）與 `herdr-app`（Herdr 桌面 app）三種宿主，見 `scripts/handoff/README.md`。
收尾角色執行本機的 `openspec-commit`，先提交封存，再依文件變更另行提交。走完寫 `finish/done`，停下寫 `finish/blocked` 並交代停點。PR 與 Issue 操作另依授權使用對應 Skill。

`repo-pr-agent`、`repo-issue-agent`（Claude `.md` 與 Codex `.toml`）讓呼叫端 Session 把 PR／Issue 文案與寫入委派給較輕量的模型；仍遵循對應 Skill，以呼叫端提供的 `tool` 與 `model` 寫 trailer，
不加自己的任何紀錄；缺 `tool` 不寫入，缺 `model` 省略 model 行並回報。

### testland/qa mutation runner + survivor triage

**來源：** [testland/qa](https://github.com/testland/qa)。第三方 SKILL.md 不放入
`template/common/skills/`；`scripts/skills/install.sh` 依語言 profile 以 project
scope 安裝，並為 Claude Code、Codex、Antigravity 建立連結。

| Profile | Runner | Triage |
|---|---|---|
| `node` | `stryker-mutation` | `mutant-survival-triage` |
| `python` | `mutmut-mutation` | `mutant-survival-triage` |
| `jvm` | `pitest-mutation` | `mutant-survival-triage` |
| `dotnet` | `stryker-net-mutation` | `mutant-survival-triage` |

`wk-agent-ops` 只維護 OpenSpec/TDD 整合、profile mapping、執行頻率、mutation
score policy 與安全邊界；runner-specific 設定、執行與 survivor 分診交給
testland/qa。流程為 Red → Green → Refactor → Mutate → Triage，只有確認為
`missing-case` 或 `weak-assertion` 才回到 TDD。

第一次有效 run 建立 baseline；只有量測口徑可比較時才能執行 CI
no-regression 或關鍵模組 threshold。完整流程與 migration 見
`docs/mutation-testing.md`。

---

## Skill 開發指南

### Skill 檔案結構

```markdown
---
name: <skill-name>
description: >
  一句話說明此 skill 的用途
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

Skill 和 Agent 應該遵循相同的邏輯和步驟，差異只在：

- **Agent** 的 frontmatter 包含 `model: <model-name>`
- **Agent** 的 system prompt 可以更精煉（假設由 agent 執行）
- **Skill** 是通用指令集，需要更詳細的解釋

例：`git-commit-writer`

- Skill 中：「Step 6 — Execute」以執行工具寫入 `Co-Authored-By`，已驗證的
  Codex／Claude Code mapping 才附 provider email；未知 mapping 保留 name-only trailer。
- Skill 與 Agent 都在下一行寫入 `AI-Assisted-By: <current root-session model>`；
  優先沿用使用者提供的名稱，否則使用 root session 可確認的模型名稱；
  不要求完整 variant；完全未知時省略模型 trailer 並回報；
  接手既有變更或只負責提交的 root session 也記錄當下已知模型，不追查原始實作者；
  commit-only subagent 必須沿用 caller 傳來的 root-session 模型，不可改填自己的模型；
  另外加一行 `Committed-By: <agent 名稱> (<自己的 model>)` 記錄自己（GitHub 委派貼文不記錄委派 agent），
  root 自己執行時不加；
  此 attribution metadata 不得覆寫 agent 自身的 runtime model 或 reasoning effort。
- 兩者在 Step 5 均加入 archive guard：archive 目錄不存在則停止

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
- `tests/test_work_items.sh` — Work Item 投遞、忽略規則與啟用鏈的行為測試
- `docs/repo-handoff/README.md` — GitHub 協作整合（managed；來源在 `template/common/docs/`）
- `tests/test_repo_handoff.sh` — 自足的 GitHub 入口、整合說明與 managed 安裝的測試
- `tests/acceptance/` — Skill 行為驗收案例與執行方法（不隨安裝散布）
- `tests/test_acceptance_bank.sh` — 案例格式、出貨 Skill 與舊案例副本退役的測試
- `tests/test_agent_handoff.sh` — handoff 迴圈離線測試的執行器（`[section|all]`；`all` 平行執行，
  並發數用 `HANDOFF_TEST_JOBS` 調整）；各區段在 `tests/handoff/<section>.sh`，共用 helper 在
  `tests/handoff/lib.sh`，假 CLI 在 `tests/handoff/fakes/`（檔頭註明模擬的版本與可切換的狀態檔）
- `docs/architecture.md` — 專案架構與模組邊界
- `docs/conventions.md` — Bash 腳本規範
- `docs/workflow/guide.md` — PM/RD 協作完整指南
- `docs/workflow/local-development.md` — 本 repo 的本機開發四階段流程（不由 installer 部署）
- `docs/mutation-testing.md` — 變異測試 playbook（setup/check skills、工具與參考連結）
- `CLAUDE.md` — Claude Code 相關規範
- `openspec/config.yaml` — OpenSpec 配置

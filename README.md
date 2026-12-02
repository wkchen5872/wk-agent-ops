# wk-agent-ops

> **專案定位**：`wk-agent-ops` 是 AI Agent 增強套件（Skills, Rules, Workflows, Hooks）的開發與分發中心。我們在這裡開發高品質的 Agent 配置，並將其「外掛」到任何一個專案中，使 Agent 成為真正理解團隊規範並自動化處理重複任務的得力助手。

主要提供兩大核心價值：

1. **Agent 擴充套件（Harness System）** — 統一開發可安裝到任何專案的 skills、rules、git hooks，確保跨專案的 Agent 行為具備一致的高標準。
2. **Worktree 工作流（Concurrent Workflow）** — 透過 Git Worktree 讓多個 Agent 同時開發多個 Feature，徹底實現並行開發。

以 [OpenSpec](https://github.com/Fission-AI/OpenSpec)（Spec-Driven Development）為核心流程。

[Agent Operating Protocol](docs/agent-protocol.md) 依任務效果與風險分級；
需要正式規劃時，依 [OpenSpec Workflow](docs/openspec-workflow.md) 管理規格、
設計與任務，不以 Claude Code、Codex 或 Antigravity 的原生計畫取代。
兩份文件都會安裝至目標 repo，並在重新安裝時更新。

[文件與圖稿規範](docs/okf-conventions.md) 採 OKF v0.2，提供 API、操作及設計文件要求；
靜態圖稿優先 SVG，UX 互動使用 HTML。Claude Code、Codex、Antigravity 共用此規範，
本 repo 的 `doc-updater` 依 agent 入口指向的規範更新文件。舊文件在實質更新時漸進遷移。

---

## 快速開始

### 安裝 Workflow 腳本（全域）

```bash
bash scripts/workflow/install.sh
source ~/.zshrc
```

安裝後可在任何 repo 使用 `opsx-branch`。正式規劃先執行 `opsx-branch <change-id>`，
再建立 OpenSpec artifacts；PostToolUse branch hook 僅作相容性 fallback。Session 與
Worktree 管理交由使用者選用的工具（例如 Xirp、Herdr 或原生 Git／Provider 指令）；
舊的 `wt-work`、`wt-resume`、`wt-done`、`pm-start` 已退役，重跑安裝程式會安全移除
未修改的舊副本（詳見 [scripts/workflow/README.md](scripts/workflow/README.md)）。

### 安裝 Agent 擴充套件（到目標專案）

```bash
# 進入目標專案目錄
cd /path/to/your-project

# 只裝通用套件（skills、rules、commands、Codex agents）
bash /path/to/wk-agent-ops/scripts/skills/install.sh

# Python 專案（多裝 Python rules + git hooks）
bash /path/to/wk-agent-ops/scripts/skills/install.sh python

# Node.js 專案
bash /path/to/wk-agent-ops/scripts/skills/install.sh node

# Java / Kotlin 專案
bash /path/to/wk-agent-ops/scripts/skills/install.sh jvm

# .NET 專案
bash /path/to/wk-agent-ops/scripts/skills/install.sh dotnet

# 同時安裝多個 profile
bash /path/to/wk-agent-ops/scripts/skills/install.sh python node
```

安裝目標必須是 Git repository root，可使用 primary checkout 或 linked
worktree。語言 profile 的 hooks 會安裝到 Git 回報的共用 hooks path；repository
內部的子目錄不會被當成有效 target。

語言 profile 也會透過 `npx skills add testland/qa`，以 project scope 為 Claude
Code、Codex、Antigravity 安裝一個對應 mutation runner 與
`mutant-survival-triage`。若自動安裝失敗，installer 會以非零結束並顯示可重播
命令；不會改用 global 或 copy fallback。詳見
[Mutation Testing Playbook](docs/mutation-testing.md)。

---

## 多 Agent 開發流程

```
PM Agent（planning branch）          RD Agent（可選 Worktree）
────────────────────────────────    ──────────────────────────
opsx-branch <change-id>              以自選工具開啟 Session／Worktree
/opsx:ff  → 建立規格                  （Xirp、Herdr 或原生 Git／Provider）
   proposal → specs                /opsx:apply <feature>
   design → tasks                    └─ 依規格實作
                                   /opsx:commit
                                     └─ archive + docs + commit
                                   merge 與 cleanup 由 owner 以自選工具處理
```

詳細說明：[docs/workflow/guide.md](docs/workflow/guide.md)

- [正式圖稿索引](docs/diagrams/README.md) 列出開發與交付全貌、本機四階段、Review 與 GitHub 交接；發布前人工檢核與 Review 停止點以該索引連結的現行流程為準。

---

## Workflow 指令

| 指令 | 說明 |
|---|---|
| `opsx-branch <change-id>` | 在建立 artifacts 前建立或切換 planning branch；分支已被其他 Worktree checkout 時停止 |
| `handoff-start <change-id>` | 開啟實作 → Review → 收尾的交接迴圈：準備實作者 worktree、開實作者 Session、寫 `loop.yaml`（選用；`bash scripts/handoff/install.sh` 安裝） |
| `handoff-role <change-id> <review|finish> [<override>] [--worktree new] [--replace]` | 迴圈中動態置換尚未開啟或執行中的審查/收尾角色，支援獨立 worktree 與原單改送 |
| `handoff-doctor [change-id]` | 檢查交接迴圈的 host、工具與角色範本，不開啟 Session 或修改檔案 |
| `handoff-finish <change-id>` | 最新交件單是目前乾淨 head 的 pass 時開收尾 Session（選用） |
| `handoff-cleanup <change-id> [--abandon] [--yes]` | 收尾完成（或以 `--abandon` 放棄）後封存交件單與報告，刪除迴圈的 Session 與 worktree，保留分支（選用） |

---

## Agent 擴充套件

安裝後目標專案會得到：

### Common（所有專案）

| 安裝位置 | 用途 |
|---|---|
| `.claude/skills/openspec-commit/` | `/opsx:commit` skill |
| `.agents/skills/openspec-commit/` | 跨 Provider 的 `openspec-commit` skill |
| `.claude/commands/opsx/commit.md` | `/opsx:commit` slash command |
| `.agents/workflows/opsx-commit.md` | Agent workflow |
| `.claude/agents/git-commit-writer-agent.md` | `@"git-commit-writer-agent"` — 自動產生 Conventional Commits；委派提交會加上 `Committed-By` |
| `.claude/skills/git-commit-writer/` | `/git-commit-writer` skill |
| `.claude/agents/doc-updater-agent.md` | `@"doc-updater-agent"` — 依指定的 change、branch 或 commit range 更新說明文件 |
| `.claude/skills/doc-updater/` | `/doc-updater` skill |
| `.agents/skills/doc-updater/` | 跨 Provider 的 `doc-updater` skill |
| `.agents/skills/git-commit-writer/` | 跨 Provider 的 `git-commit-writer` skill |
| `.codex/agents/git-commit-writer-agent.toml` | Codex custom agent（`gpt-5.6-luna`、medium） |
| `.codex/agents/doc-updater-agent.toml` | Codex custom agent（`gpt-5.6-terra`、medium） |
| `work-items/AGENTS.md` | Work Item 協作紀錄規範（managed，重跑 installer 會更新） |
| `.claude/rules/work-items.md` | Work Item 規範的 Provider 原生載入入口 |
| `.agents/rules/work-items.md` | 同一入口的跨 Provider 鏡像 |
| `.gitignore` 的 `/work-items/WI-*/` | 讓臨時紀錄不被 `git add -A` 暫存 |
| `docs/repo-handoff.md`、`docs/diagrams/repo-handoff.svg` | GitHub 協作整合與示例圖：各階段接上 Issue／PR 的時點（managed，重跑 installer 會更新） |
| `.claude/skills/repo-issue/`、`.claude/skills/repo-pr/` | Issue／PR 交接入口 skill |
| `.claude/skills/change-design-review/`、`.agents/skills/change-design-review/` | 實作前的設計審查 skill（含報告範例、檢查清單與流程圖） |
| `.claude/skills/change-impl-review/`、`.agents/skills/change-impl-review/` | 實作審查 skill：OpenSpec 驗收與程式碼品質（含報告範例、檢查清單與流程圖） |
| `.agents/skills/repo-issue/`、`.agents/skills/repo-pr/` | 同兩個入口的跨 Provider 副本 |
| `.claude/skills/agent-handoff/`、`.agents/skills/agent-handoff/` | 交接單 Skill 與 `handoff-write` 腳本（交接迴圈用，支援 Xirp、Herdr TUI 與 Herdr 桌面 app） |
| `.claude/agents/repo-pr-agent.md`、`.claude/agents/repo-issue-agent.md` | 代呼叫端執行一次 PR／Issue 操作的專用 Agent（Claude Sonnet）；以呼叫端提供的 `tool` 與 `model` 寫 trailer，不加自己的紀錄 |
| `.codex/agents/repo-pr-agent.toml`、`.codex/agents/repo-issue-agent.toml` | 同兩個 Agent 的 Codex 版本（`gpt-5.6-terra`、medium） |
| `.gitignore` 的 `/.agent-handoff/`、主 worktree 的 `.agent-handoff/roles.yaml` | 交件單不進 Git；角色範本只在缺少時建立，不覆寫 |
| `.claude/rules/repo-handoff.md`、`.agents/rules/repo-handoff.md` | 指向 GitHub 入口 Skill 的 Provider 原生載入入口與鏡像 |

`scripts/skills/install.sh` 管理 `.claude/`、複數 `.agents/`，以及兩個
project-owned `.codex/agents/` custom agents。它不接管 `.codex/config.toml`、
`.codex/skills/` 或單數 `.agent/`；OpenSpec provider setup 產生的原生檔案
仍屬於另一個分發邊界。完整路徑與呼叫規則見
[OpenSpec Commit 工作流](docs/workflow/commit.md)。`openspec-commit` 在乾淨的工作區同步規格並提交封存，
接著更新文件，有變更時另建文件 commit。需要 PR 或 Issue 操作時，依當次授權使用對應入口。
本 repo 採用的四階段開發流程見
[本機開發四階段流程](docs/workflow/local-development.md)。

### Work Item 協作紀錄

跨 Session 的臨時協作紀錄放在目標專案根目錄的 `work-items/WI-*/`，不納入
Git；完整規範是 managed 的 `work-items/AGENTS.md`，也是這套規則的唯一來源。
Installer 會把忽略規則合併進專案版控的 `.gitignore`，並以 Git 實際效果雙向
驗證：臨時紀錄確實被忽略，規範檔仍可追蹤。效果只來自 `.git/info/exclude`
或個人 `core.excludesFile` 時不算達成，因為專案本身沒有帶規則。既有已被
追蹤的紀錄只會被回報，installer 不修改 Git index。

只讀 `AGENTS.md` 的工具透過「實際載入的根指示檔 → `docs/agent-protocol.md`
→ `work-items/AGENTS.md`」這條鏈取得規範。Installer 會檢查這條鏈並在斷鏈時
回報該補的段落，但不會覆寫專案自己的 `AGENTS.md`。

### GitHub 交接（選用）

要讓另一個 Session 或另一台機器只靠 GitHub Issue／PR 接手某個 OpenSpec Change 時，
使用 `repo-issue`（create／update／close，以及工作佇列的 next／claim／release／triage／block）與 `repo-pr`（create／update／reply／close；符合資格的 PR 說明以 `- Closes #N` 讓合併一併關票）。
`repo-issue` 可從指定的 Work Item、Change、兩者、目前分支的關聯或目前 Session 整理出
精簡的 Issue；之後的進度、回覆與交接摘要以新增留言保存，不改寫正文；close 先發布
Closure 摘要再以 completed 或 not planned 關閉該 Issue。`repo-pr` 用同樣的素材說明這份工作：
create 會做開 PR 需要的檢查、只含本次工作的 commit 與正常 push，再開 Draft PR；update 改說明、
reply 新增審查、修正、進度或 Closure 回覆、close 先發布 Closure 再不 merge 地只關閉該 PR，
它處理的 Issue 由 `repo-issue close` 另行結案。每則內容是依用途撰寫的正文與 Next actions；已確認的
Change 寫成 References 的 `- OpenSpec change: <id>`，PR 直接處理的 Issue 寫 `- Refs #N`，依賴寫在
Dependencies。Agent 參與時最後一段是兩行署名 trailer（`Co-Authored-By: <工具> <email>`、`AI-Assisted-By: <model>`，
與 commit 共用同一份規則），不記錄 Session ID；人類直接發文沒有 trailer；Work Item 不寫進貼文。repo 可用自己維護的
`docs/agent-trailers.md` 調整署名（只能改行序、決定帶不帶 email、加固定文字行）。舊貼文的 Handoff 與 Author
區塊照原樣保留與讀取，不轉換格式。兩個入口各自持有範本、關聯寫法、署名規則與寫入前核對，執行時不需要另讀
其他文件；managed 的 [`docs/repo-handoff.md`](docs/repo-handoff.md) 只說明開發流程在哪些時點接上
GitHub，是否可以開始實作見 [`docs/openspec-workflow.md`](docs/openspec-workflow.md)。GitHub 操作使用當下
可用且已配置的 `gh` 或 GitHub MCP。只有 `repo-pr create` 會 commit 與 push，且不 force、
不略過 hooks、保留無關的工作區內容；`repo-issue` 與 repo-pr 的其他操作都不寫 Git，SSH／HTTPS
認證交給 Git 與本機設定。舊的 `repo-pr publish` 已移除：對既有 PR 推送新 commit 是另外的
Git 請求，之後以 `repo-pr update` 說明新版本；update 只會替換既有的結尾 trailer，從不新增。

每次寫入前，入口會核對完整的 host／owner／repo、操作與使用者授權（PR 另核對 base／head
repository 與分支），寫入後回讀結果。預設不限制帳號；只有使用者或可信專案規範明示
限制時才核對，不符就停止，不代為切換帳號或修改設定，也不輸出任何 credential。這是規範
與入口的行為，不是 hook，不會攔截手動執行的指令。Claude Code、Codex 與 Antigravity 使用同樣的 Skill：前者
另有 rule 入口，只讀 `AGENTS.md` 的工具經由 `docs/agent-protocol.md` 與整合說明找到 Skill 檔案。

審查分成兩個 Skill：實作前用 `change-design-review` 審規劃文件，實作後用 `change-impl-review` 做 OpenSpec
驗收與程式碼品質審查。審查 skill 只負責審查與寫報告：受審的 Change、要讀的 PR、報告的去向都寫在請求裡，
skill 不查找 PR、Work Item 或 session。沒寫 Change 時，只在只有一個進行中的 change（實作審查另可依同名分支）
時自動採用，否則詢問。指定 PR 就是審該 PR 的版本，任何結論（含 pass）以 `repo-pr reply` 寫回並回讀；指定
Work Item 或路徑才寫檔；只有呼叫時指定的 session 會收到訊息，審查不從貼文找實作者；都沒指定時只在回覆中交付。指定的去向失敗時如實回報，不改走
其他去向。

設計審查先確認輸入（`openspec status`、`openspec validate --strict`），再套用六種手法；設計 pass 不是人類
批准。實作審查依序做完成度檢查（實際調用 `openspec-verify-change`）、完整測試與五種手法；排在最後驗收的
人工或真實環境 task 不影響結論，pass 時列出由使用者驗收。兩者的 Finding 都列出同類問題的所有位置，完成
條件寫成可逐項核對的清單。每次呼叫只做一輪，不改產品程式、不 commit／push，也不走 PR 的 create／update／close。

| 工具 | 呼叫方式 |
| --- | --- |
| Claude Code | `/change-design-review`、`/change-impl-review`，或以自然語言要求設計審查／實作審查 |
| Codex | `$change-design-review`、`$change-impl-review`，或以自然語言要求 |
| Antigravity | 從 `.agents/skills/change-design-review/`、`.agents/skills/change-impl-review/` 載入，或以自然語言要求 |

`ponytail-review` 等品質審查是選用的，不是固定步驟。舊的 `change-review` 由安裝程式退役（只移除未修改的副本）。

### 交接迴圈（選用）

實作、Review、收尾的 Agent 透過交件單互相交接，不需要你轉貼訊息。每個 Agent 結束一輪時以
`agent-handoff` Skill 的 `handoff-write` 寫入 `.agent-handoff/<change-id>/NN-<role>.yaml`；Agent 停下時，
交接 hook 讀最新的交件單，透過接收角色的 host 通知下一個 Agent，或經既有 Telegram 通知你。
hook 不用模型、不輪詢、不寫 GitHub。Xirp 是預設 host；也可在 `roles.yaml` 設定
`host: herdr`（Herdr TUI）或 `host: herdr-app`（Herdr 桌面 app，需開啟 app 與 herdr-core），並可按角色選用不同 host。

- `handoff-start <change-id>` 只開實作者；實作者第一次交件時，hook 依範本開審查者。
- 審查與收尾的 worktree 可設 `shared`（預設，與實作者共用）或 `new`（另開），兩種並行可用。
- 審查 pass 後預設通知你執行 `handoff-finish`；`finish.trigger: auto` 時由 hook 直接開收尾。
- 收尾完成後以 `handoff-cleanup` 一次刪除迴圈的 Session 與 worktree；交件單與報告先搬到主 worktree 的 `.agent-handoff/archive/`，分支保留到合併。
- 收尾受阻時，Change 未封存且工作區乾淨才可用 `handoff-finish` 重試。Change 已封存時手動補完，各 worktree 乾淨後以 `handoff-cleanup <change-id> --abandon` 結束。
- 範本的 `{author}` 告知角色啟動時的工具與範本 model，貼文署名依所用 skill 的 trailer 規則；`handoff-author` 已不再提供，
  全新安裝不會有它，既有 repo 的舊副本保留但不再被呼叫。runtime（`scripts/handoff/install.sh`）與專案 skill
  （`scripts/skills/install.sh`）要一起升級，先完成或結束進行中的迴圈。收尾設定的升級步驟見 [Upgrade finish settings](scripts/handoff/README.md#upgrade-finish-settings)。
- Codex 角色可設定 `profile`。選用 `profile: handoff-net` 時，該角色使用具網路存取權的 `workspace-write` 沙盒。若設定檔不存在，`scripts/handoff/install.sh` 會建立 `~/.codex/handoff-net.config.toml`。
- 每輪退回由 hook 把報告路徑轉給實作者；達 `max_rounds`（預設 3）時停下找你。
- `change-impl-review` 在迴圈中把報告存到 `.agent-handoff/<change-id>/reviews/` 並寫交件單，不讀取也不發布到 PR，不自行通知實作者。從 `change-review` 升級時，把 `roles.example.yaml` 的審查 prompt 整行覆蓋到 `roles.yaml`：Codex 原樣；Claude Code 把開頭的 `$` 改成 `/`；Pi 用註解中的 `/skill:` 行，去掉 `# ` 並保留兩格縮排。只改名稱會缺報告目錄與 `{report}`，安裝程式會警告；步驟見 [scripts/handoff/README.md](scripts/handoff/README.md)。

安裝、角色範本、指令選項與排錯見 [scripts/handoff/README.md](scripts/handoff/README.md)；
流程圖見 [交接流程](docs/diagrams/agent-handoff-loop.svg) 與 [啟動流程](docs/diagrams/agent-handoff-start.svg)。

### Python Profile

| 安裝位置 | 用途 |
|---|---|
| `.claude/rules/pytest_testing_style_guide.md` | Pytest 測試風格規範 |
| Git hooks path 的 `pre-commit` | 執行 `tests/` unit tests，阻止失敗的 commit |
| Git hooks path 的 `post-merge` | 偵測 `pyproject.toml` 變動，自動 `pip install -e .` |

`pre-commit` hook 特性：
- 自動從 `pyproject.toml` 讀取 source 目錄（支援 setuptools / poetry / pdm / hatch）
- 優先使用專案 `.venv`，fallback 系統 Python
- 測試結果寫入 `logs/unit_test_<timestamp>.log`

### Mutation Testing Skills

| Profile | testland/qa runner | 共用 triage |
|---|---|---|
| `node` | `stryker-mutation` | `mutant-survival-triage` |
| `python` | `mutmut-mutation` | `mutant-survival-triage` |
| `jvm` | `pitest-mutation` | `mutant-survival-triage` |
| `dotnet` | `stryker-net-mutation` | `mutant-survival-triage` |

`wk-agent-ops` 維護 TDD 閉環、執行頻率、score baseline/no-regression policy
與安全邊界；runner 執行及 survivor 分診由 testland/qa skills 負責。

---

## 使用者層級的 Read-heavy Discovery Skill

`bulk-read-routing` 只在程式碼位置未知、需要廣泛唯讀探索時，委派一次
`bulk-reader-agent`；驗證、工程判斷與編輯仍由 parent agent 保留。它不屬於
project-level common installer，請另行安裝：

```bash
bash scripts/user/install-bulk-read-routing.sh
```

可指定 `claude` 或 `codex` 單一 Provider。完整安裝、靜態驗證與 A/B 評估方式見
[Bulk Read Routing Playbook](docs/skills/bulk-read-routing.md)。

---

## 目錄結構

```
wk-agent-ops/
├── template/                   ← 擴充套件來源（單一維護點）
├── scripts/
│   ├── handoff/                ← Agent 交接迴圈（start, role, finish, cleanup, doctor, route）
│   ├── notify/                 ← 通知系統共用庫與 Telegram 實作
│   ├── skills/
│   │   └── install.sh          ← 安裝擴充套件到目標專案
│   └── workflow/               ← opsx-branch 與 branch hook
├── tests/                      ← installer、規範測試、tests/handoff/ 16 個平行區段與 Skill 行為驗收案例
├── docs/
│   ├── workflow/               ← 多 Agent 協作與 Commit 流程說明
│   ├── notify/                 ← 通知系統架構與 Telegram 安裝說明
│   ├── skills/                 ← git-commit-writer, doc-updater 等工具說明
│   └── hooks/                  ← Provider hook integration 與 ownership 說明
└── openspec/                   ← 本專案的 OpenSpec 變更記錄
```

---

## Telegram 通知

支援 Claude Code、Codex、Antigravity CLI、Pi 與 Copilot CLI，在 AI 任務完成、
等待授權或回應、或異常停止時透過 Telegram 通知。Pi 由 installer 管理的 global
extension 轉送事件；已開啟的 Pi session 要執行 `/reload`（詳見下方連結）。

### 快速安裝

```bash
# 互動式安裝精靈
bash scripts/notify/telegram/install.sh

# 或在 Claude Code 內
/notify-setup
```

### 管理設定

```bash
bash scripts/notify/telegram/update.sh       # 分組設定選單
bash scripts/notify/telegram/update.sh types # 共用通知＋Codex 專用通知開關
bash scripts/notify/telegram/update.sh status # 註冊、依賴與 daemon 連線狀態
bash scripts/notify/telegram/uninstall.sh    # 移除 hook 與 config
```

既有 Codex `PermissionRequest` 跟隨共用操作提醒開關；新增「等待你授權／回答」
預設關閉，啟用後由 hook 按需查看既有 daemon，不安裝 LaunchAgent。授權與同步
問題需該 daemon 的 session；非同步題目成功送出即提醒，一般文字問句不偵測。

Codex 顯示 `registered` 只代表設定已寫入；還需要在 `/hooks` 將 `Stop`、
`PermissionRequest`、同步問題的 `PreToolUse` 與非同步問題的 `PostToolUse` owned hooks 設為 `Trusted`
並勾選 `[x]` 啟用。daemon 可連線不代表人工等待端到端流程已實測。

詳細說明：[Provider hooks](docs/hooks/index.md) · [Pi extension](docs/hooks/pi-hooks.md) · [Telegram setup](docs/notify/telegram.md) · [Notification architecture](docs/notify/architecture.md)

---

## 新增 Profile

```bash
mkdir -p template/<profile>/.claude/rules
mkdir -p template/<profile>/hooks
```

`install.sh` 自動偵測 `template/` 下的子目錄為可用 profile，不需要修改腳本。

詳細說明：[docs/skills/template-profiles.md](docs/skills/template-profiles.md)

---

## 相依

- [OpenSpec CLI](https://github.com/Fission-AI/OpenSpec)：`npm install -g @fission-ai/openspec`
- Node.js / npm（語言 profile 透過 `npx` 安裝 testland/qa skills）
- Claude Code CLI（主要 Provider；亦支援 Codex、Antigravity、Copilot）
- bash 4+、rsync、git 2.5+（worktree 支援）
- [GitHub CLI](https://cli.github.com/) `gh` 或已配置的 GitHub MCP（僅 GitHub 交接入口需要，擇一即可）

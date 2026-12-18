# wk-agent-ops

AI Agent 擴充套件（Skills、Rules、Workflows、Hooks）的中央開發與分發倉儲，支援 Claude Code、Codex 與 Antigravity。

完整導覽與新人指南請見 [文件導覽首頁](docs/README.md)。

---

## 全域安裝

以下工具安裝於本機使用者環境，可跨所有專案使用：

### 1. Workflow 分支工具（`opsx-branch`）

```bash
bash scripts/workflow/install.sh
source ~/.zshrc
```

- 安裝後可在任何 repo 執行 `opsx-branch <change-id>` 準備開發分支。
- 詳細說明：[Workflow 腳本手冊](scripts/workflow/README.md)

### 2. 多 Agent 交接迴圈（選用）

```bash
bash scripts/handoff/install.sh
```

- 安裝 `handoff-start`、`handoff-set`、`handoff-doctor`、`handoff-finish`、`handoff-cleanup`。
- 詳細說明：[Agent Handoff 交接迴圈指南](docs/agent-handoff/README.md)

### 3. Telegram 通知系統（選用）

```bash
python3 scripts/notify/telegram/setup.py install
```

- 從此 repo 根目錄執行。安裝需要 Python 3.9 以上與 curl。
- 在任務完成、等待授權或異常停止時發送通知（支援 Claude Code、Codex、Antigravity、Pi、Copilot CLI）。
- 詳細說明：[Telegram 快速設定](docs/notify/telegram.md) · [Hooks 總覽](docs/hooks/index.md)

### 4. 廣泛唯讀探索代理（選用）

```bash
bash scripts/user/install-bulk-read-routing.sh
```

- 安裝 `bulk-read-routing` 與 `bulk-reader-agent` 至使用者層級設定（支援 `claude`／`codex`）。
- 詳細說明：[Bulk Read Routing 手冊](docs/skills/bulk-read-routing.md)

---

## 專案安裝

進入目標 Git repository 根目錄，執行 `install.sh` 部署通用套件與語言專屬規則／hooks：

```bash
cd /path/to/your-project

# 僅安裝通用套件（skills、rules、commands、Codex agents 與共用規範）
bash /path/to/wk-agent-ops/scripts/skills/install.sh

# 搭配語言 Profile（支援 python、node，可複選）
bash /path/to/wk-agent-ops/scripts/skills/install.sh python
bash /path/to/wk-agent-ops/scripts/skills/install.sh python node
```

- 會將套件安裝至 `.claude/`、`.agents/`、`.codex/agents/`、`docs/` 與 `work-items/AGENTS.md`；搭配語言 Profile 時會一併設定 Git hooks 與變異測試（Mutation Testing）工具。
- 交接迴圈的設定檔：每次安裝都把這一版的 `roles.example.yaml`、`workflows.example.yaml`、`afk-orchestrator.example.md` 覆寫到主 worktree 的 `.agent-handoff/`，你自己的 `roles.yaml`、`workflows.yaml`、`afk-orchestrator.md` 只在不存在時建立。裝完後轉述 `handoff-doctor --config` 的結果：設定需要修改時以結束碼 2 結束（已安裝；1 代表安裝失敗），見[範例檔與設定檔檢查](docs/agent-handoff/configure.md#範例檔與設定檔檢查)。
- 詳細說明：[Template Profiles 說明](docs/skills/template-profiles.md) · [變異測試指引](docs/mutation-testing.md)

---

## Skills 與 Tools 清單

### 開發、審查與收尾 Skills

| Skill / Agent | 簡易描述 | 說明文件 |
|---|---|---|
| `openspec-commit` | 本機六步收尾：選定 Change、檢查工作區乾淨、同步規格封存、提交封存、更新文件並分開提交（僅做本地 commit） | [操作指南](docs/skills/openspec-commit.md) |
| `git-commit-writer` | 依 staged diff 自動產生 Conventional Commit 與署名 trailer | [使用手冊](docs/skills/git-commit-writer.md) |
| `doc-updater` | 依指定的 Change、分支或 commit 範圍，自動同步 `docs/`、`README.md` 與 `AGENTS.md` | [使用手冊](docs/skills/doc-updater.md) |
| `doc-writer` | 一般撰稿與改稿自動交給同一位專案 Writer（Sonnet／`gpt-6.1-terra`、medium），主 Agent 保留判斷與驗收 | [使用手冊](docs/skills/doc-writer.md) |
| `change-design-review` | 實作前審查 OpenSpec 規劃與設計文件（`pass` / `changes-required` / `blocked`） | [使用手冊](docs/skills/change-design-review.md) |
| `change-impl-review` | 實作後執行 OpenSpec 驗收、測試與程式碼品質審查 | [使用手冊](docs/skills/change-impl-review.md) |

### GitHub 協作 Skills（選用）

| Skill / Agent | 簡易描述 | 說明文件 |
|---|---|---|
| `repo-issue` | 建立、更新與關閉 GitHub Issue，並管理工作佇列（`next`、`claim`、`release`、`triage`、`block`） | [操作指南](docs/skills/repo-issue.md) |
| `repo-pr` | 建立 Draft PR、更新說明、回覆審查、關閉 PR，以及符合資格時的 `Closes #N` 合併關票 | [操作指南](docs/skills/repo-pr.md) |

### 多 Agent 交接與探索 Skills

| Skill / Agent | 簡易描述 | 說明文件 |
|---|---|---|
| `agent-handoff` | 透過交件單（handoff Runtime 的 `handoff-write`）串接實作、審查與收尾迴圈（支援 Xirp、Herdr TUI 與 Herdr App） | [操作手冊](docs/skills/agent-handoff.md) |
| `bulk-read-routing` | 程式碼位置未知時，委派一次唯讀代理進行廣泛檔案探索（使用者層級選裝） | [使用手冊](docs/skills/bulk-read-routing.md) |

### CLI Tools 與系統工具

| Tool | 簡易描述 | 說明文件 |
|---|---|---|
| `opsx-branch` | 建立或切換 `feature/<change-id>` 分支，並在分支已被其他 Worktree 占用時安全停止 | [Workflow 腳本手冊](scripts/workflow/README.md) |
| `handoff-*` | `handoff-start`、`handoff-set`、`handoff-doctor`、`handoff-finish`、`handoff-cleanup` 交接迴圈指令集；`handoff-start --workflow <名稱>` 選擇流程（預設審查通過即完成，`coding-auto-flow` 自動收尾）；在 Agent Session 內啟動時，迴圈停下或完成會另外回報給該 Session（starter）；`handoff-start [<branch>] --role <role> [--prompt <text>]` 不建迴圈，單獨開啟一個角色。workflow 只來自專案的 `.agent-handoff/workflows.yaml`（安裝程式缺檔時從範例建立），每個階段必填 `prompt`，範例角色為 `engineer`、`reviewer`、`closer` 等，角色的 `instructions` 寫怎麼做與用哪個 Skill；既有 `roles.yaml` 須依[升級步驟](docs/agent-handoff/configure.md#拆分-prompt-與角色改名engineerreviewercloser)修改一次；`handoff-set`（原 `handoff-role`，無別名）換進行中迴圈任一階段的角色，或以 `--max-round` 改輪數上限 | [交接迴圈指南](docs/agent-handoff/README.md) |
| Telegram 通知精靈 | 透過 `setup.py` 的 `install`、`update`、`uninstall` 管理各 AI 工具的完成與等待授權提醒 | [Telegram 設定](docs/notify/telegram.md) · [通知架構](docs/notify/architecture.md) · [Hooks 總覽](docs/hooks/index.md) |

### 專案規範與流程文件

- [Agent Operating Protocol](docs/agent-protocol.md) — 跨工具共用的任務分級、TDD 與完成閘門規範
- [OpenSpec Workflow](docs/openspec-workflow.md) — 規劃、設計審查、垂直切片任務與交付邊界
- [本機開發四階段流程](docs/workflow/local-development.md) — 開立規格 → 實作 → Review 與修正交接 → 封存與交付
- [PM/RD 多 Agent 協作工作流](docs/workflow/guide.md) — OpenSpec、Git 與 Session 邊界及平行開發指南
- [OKF 文件與圖稿規範](docs/okf-conventions.md) — 文件分類、metadata 與 SVG／HTML 圖稿要求

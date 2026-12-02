---
type: Reference
title: Template Profiles 與安裝架構
description: 說明 template/ 的 Profile 分類（common 與語言專屬）、install.sh 用法與實際安裝產物。
tags: [skills, templates, profiles, install, mutation-testing]
generated: { by: Codex/gpt-6.2-sol, at: 2026-12-02T19:01:20+08:00 }
---

# Template Profiles 與安裝架構

`template/` 採用 **Profile 分層目錄設計**。安裝至目標專案時，`common` 為必裝基礎；語言專屬 Profile（`python`、`node`、`jvm`、`dotnet`）則依需求選裝。

---

## 1. 目錄結構

```text
template/
├── common/                       ← 永遠安裝（語言無關）
│   ├── skills/                   → .claude/skills/ 與 .agents/skills/
│   ├── .claude/
│   │   ├── agents/               → Claude Code subagents
│   │   ├── commands/             → slash commands (/opsx:commit, /notify-setup)
│   │   └── rules/                → 常駐規則（同步鏡像至 .agents/rules/）
│   ├── .agents/workflows/        → Agent workflow 定義
│   ├── .codex/agents/            → Codex custom-agent TOML
│   ├── AGENTS.md                 → 根目錄操作契約入口（僅缺少時複製，不覆寫）
│   ├── docs/                     → 受管理規範（managed）與初始範本（seed）
│   └── work-items/               → Work Item 協作紀錄規範（AGENTS.md）
├── python/                       ← 選裝：Python 專案
│   ├── .claude/rules/            → Python 專屬規則
│   └── hooks/pre-commit          → .git/hooks/pre-commit (chmod +x)
├── node/                         ← 選裝：Node.js 專案
│   ├── .claude/rules/            → Node.js 專屬規則
│   └── hooks/pre-commit          → .git/hooks/pre-commit (chmod +x)
├── jvm/                          ← 選裝：Java / Kotlin 專案
└── dotnet/                       ← 選裝：.NET 專案
```

---

## 2. 安裝用法

在**目標 Git 專案根目錄**執行，或透過 `--target` 指定路徑：

```bash
# 僅安裝通用套件（common）
bash /path/to/wk-agent-ops/scripts/skills/install.sh

# 安裝 common + 單一語言 Profile
bash /path/to/wk-agent-ops/scripts/skills/install.sh python
bash /path/to/wk-agent-ops/scripts/skills/install.sh node
bash /path/to/wk-agent-ops/scripts/skills/install.sh jvm
bash /path/to/wk-agent-ops/scripts/skills/install.sh dotnet

# 同時安裝多個 Profile，或明確指定目標目錄
bash /path/to/wk-agent-ops/scripts/skills/install.sh python node
bash /path/to/wk-agent-ops/scripts/skills/install.sh --target /path/to/project python
```

- **目標限制**：必須是 Git repository 根目錄（支援 primary checkout 與 linked worktree；子目錄會被拒絕）。Linked worktree 的 `.git` 為檔案，安裝程式會透過 Git 解析實際共用 hooks 路徑。
- **變異測試整合**：選用語言 Profile 時，安裝程式會以 project scope 執行 `npx skills add testland/qa`，為 Claude Code、Codex 與 Antigravity 安裝對應的 mutation runner 與 `mutant-survival-triage`（只選 `common` 不會呼叫 `npx`）。若 `npx` 不可用或失敗，會直接中止並印出可重播命令，不會靜默降級為全域安裝。

| Profile | Mutation Runner |
|---|---|
| `node` | `stryker-mutation` |
| `python` | `mutmut-mutation` |
| `jvm` | `pitest-mutation` |
| `dotnet` | `stryker-net-mutation` |

---

## 3. 安裝對照表

| 來源 (`template/`) | 目標專案路徑 | 說明 |
|---|---|---|
| `common/skills/` | `.claude/skills/`、`.agents/skills/` | 跨工具 Agent skills |
| `common/.claude/` | `.claude/` | subagents、rules、commands |
| `common/.claude/rules/` | `.agents/rules/` | 鏡像規則檔 |
| `common/.agents/` | `.agents/` | workflows |
| `common/.codex/agents/` | `.codex/agents/` | 專案擁有的 Codex custom agents |
| `common/AGENTS.md` | `AGENTS.md` | Seed 入口（僅缺少時建立） |
| `common/docs/`（managed） | `docs/` | 受管理規範（`agent-protocol.md`、`okf-conventions.md`、`openspec-workflow.md` 等） |
| `common/docs/`（seed） | `docs/` | 初始範本（僅缺少時建立） |
| `common/work-items/AGENTS.md` | `work-items/AGENTS.md` | 受管理的 Work Item 規範 |
| `<profile>/.claude/rules/` | `.claude/rules/` | 語言專屬規則 |
| `<profile>/hooks/` | Git 解析的 hooks 目錄 | 共用 Git hooks（自動 `chmod +x`） |
| `testland/qa` 選定 skills | 專案層級 skill 路徑 | 語言專屬 runner 與去重後的 triage |

---

## 4. 新增一個 Profile

1. 建立 `template/<profile>/` 目錄（依需要加入 `.claude/rules/` 與 `hooks/`；只有具備可靠測試指令時才加入 hook，勿建空殼腳本）。
2. `install.sh` 會自動掃描 `template/` 下的子目錄（`common/` 除外），不需修改安裝腳本。
3. 在本文件補充新 Profile 的說明。

---

## 升級時檢查退役檔案

從目標專案根目錄執行 `bash <wk-agent-ops>/scripts/skills/install.sh` 更新安裝。
舊版 GitHub 協作 Rule、整合指南與 SVG 已退役。Installer 逐檔核對原路徑、內容與執行位，移除相符的出貨副本。
自訂的退役檔與經過 symlink 的退役檔會保留，兩處 provider Rule 各自核對。
若退役候選檔被另一個退役候選路徑經由 symlink 指向，installer 會保留兩個路徑並回報。目錄連結與逐檔連結皆適用。
這項保護也適用於舊版 agent、`openspec-commits.md`、`mutation-setup`、`mutation-check`、`entropy-check`、`openspec/.entropy-state` 與 `scripts/github/check-identity.sh` 的清理；從目標根目錄到清理目標任一層為 symlink 時，installer 會保留連結及其指向內容。
現行 Rule 仍會更新到各 provider 的規則目錄，包含 symlink 指向的目錄。同步與鏡像會保留既有目的目錄和子目錄的模式、擁有者及群組。遇到無法更新的位置時，installer 會回報該路徑並停止。
若目的路徑經解析後落在原始來源規則樹內，installer 會回報重疊位置並停止。同一層的來源與目的已是同一實體目錄時，該層無需同步。

若安裝輸出列出保留檔案，請檢查該路徑是否仍屬於你的專案流程。若生效的 `AGENTS.md` 或
`AGENTS.override.md` 仍指向退役指南，installer 會列出指示檔與引用路徑，由專案維護者更新。
需要執行 GitHub 操作時，依需求使用 [repo-issue](repo-issue.md)、[repo-pr](repo-pr.md) 或對應的審查 Skill。

## 注意事項

- 安裝不會刪除無關的專案檔案，但會安全移除已明確退役的舊版 `wk-agent-ops` 產物（如舊版 `mutation-setup`、`mutation-check`）。
- 對 Codex 的管理僅限於 `.codex/agents/`；`.codex/config.toml` 與 `.codex/skills/` 會完整保留。
- `common` 永遠必裝，無法略過。

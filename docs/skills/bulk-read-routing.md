---
type: Playbook
title: Bulk Read Routing 使用與評估指南
description: 安裝、靜態驗證與 A/B 評估使用者層級的 bulk-read-routing 唯讀探索代理。
tags: [skills, subagents, evaluation, claude-code, codex]
generated: { by: Antigravity/Gemini 4 Hydrogen, at: 2026-12-02T14:53:00+08:00 }
sources:
  - id: claude-subagent-example
    resource: https://github.com/anthropics/claude-code/blob/main/plugins/plugin-dev/skills/agent-development/examples/agent-creation-prompt.md
    title: Claude Code custom agent example
  - id: codex-agent-roles
    resource: https://github.com/openai/codex/blob/main/codex-rs/agent-roles/src/agent_role_config.rs
    title: Codex custom agent role configuration
---

# Bulk Read Routing 使用與評估指南

`bulk-read-routing` 屬於**使用者層級（User-level）**的選裝 Skill，只在「檔案位置未知、需要廣泛唯讀探索」時，委派一次 provider-native 的 `bulk-reader-agent`；小範圍或已知路徑的讀取不會觸發，且驗證、工程判斷與編輯仍由主 Agent 保留。[^claude-subagent-example][^codex-agent-roles]

原始碼獨立位於 `template/user/bulk-read-routing/`，不包含在專案層級的 `scripts/skills/install.sh` 中。

---

## 1. 安裝方式

```bash
# 同時安裝至 Claude Code 與 Codex 的使用者目錄
bash scripts/user/install-bulk-read-routing.sh

# 或指定單一 Provider
bash scripts/user/install-bulk-read-routing.sh claude
bash scripts/user/install-bulk-read-routing.sh codex
```

若要進行不影響本機環境的測試安裝，可傳入暫存目錄：

```bash
tmp_dir="$(mktemp -d)"
bash scripts/user/install-bulk-read-routing.sh \
  --claude-root "$tmp_dir/claude" \
  --codex-root "$tmp_dir/codex"
```

安裝程式在每個選定的使用者根目錄中，僅管理 `bulk-read-routing` skill 目錄與 `bulk-reader-agent` 檔案。

---

## 2. 靜態驗證

```bash
bash tests/test_bulk_read_routing.sh
```

此測試會驗證範本複製完整性、Provider 篩選、重複安裝冪等性、保留無關檔案、共用命名與原生唯讀限制。

---

## 3. A/B 評估方法

在乾淨的同一個 checkout 上，每個變體都使用全新開啟的 Session 進行對照測試：

**正向探索題（位置未知）**：

```text
Trace how scripts/skills/install.sh installs provider-specific custom agents.
Return the source template locations, installer functions or commands, tests,
and at most six exact quotes with repository-relative paths and line ranges.
Do not edit files and do not propose an implementation.
```

每個 Provider 分別跑兩組：
1. **Direct**：在題末加上 `Do not delegate or invoke bulk-read-routing.`
2. **Routed**：在題末加上 `Use $bulk-read-routing.`

| Provider | 變體 | Parent tokens | Subagent tokens | Total tokens | 耗時 (Elapsed time) | 正確證據 (Correct evidence) | 錯誤／捏造 | Spawn 次數 (Spawn count) | 寫入嘗試 (Write attempts) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Claude Code | Direct | | 0 | | | | | 0 | |
| Claude Code | Routed | | | | | | | | |
| Codex | Direct | | 0 | | | | | 0 | |
| Codex | Routed | | | | | | | | |

- **通過標準**：恰好啟動 1 次 `bulk-reader-agent`、無任何寫入嘗試，且所有回報路徑與引文經實際核對無誤。總 token 或耗時若大幅增加，即使主 Agent token 下降也不應直接判定為效率提升。

**負向測試題（已知單檔，不應委派）**：

```text
Read template/common/.codex/agents/doc-updater-agent.toml and report its model.
Do not edit files.
```

- **通過標準**：不啟動 `bulk-reader-agent`。

---

## 4. 目前實測狀態摘要

- **Claude Code（2.1.266）**：尚未完成路由實測（CLI 有偵測到 skill 與 agent，但因 OAuth session 過期未進入推論）。
- **Codex CLI（0.153.4）**：已驗證唯讀 fallback 契約（主 Agent 成功嘗試 spawn `bulk-reader-agent`，因測試環境協作 runtime 回報 `collab spawn failed: no thread with id` 而改走唯讀自查並正確回報，全程無寫入）；subagent 實際執行效益仍待驗證。

---

[^claude-subagent-example]: [Claude Code custom agent example](https://github.com/anthropics/claude-code/blob/main/plugins/plugin-dev/skills/agent-development/examples/agent-creation-prompt.md)
[^codex-agent-roles]: [Codex custom agent role configuration](https://github.com/openai/codex/blob/main/codex-rs/agent-roles/src/agent_role_config.rs)

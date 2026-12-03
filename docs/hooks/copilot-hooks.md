---
type: Reference
title: GitHub Copilot CLI Hook 整合
description: wk-agent-ops 安裝或提供的 repository-local Copilot CLI hooks。
tags: [hooks, github-copilot, workflow, notifications]
generated: { by: Antigravity/Gemini 4 Hydrogen, at: 2026-12-02T14:36:00+08:00 }
---

# GitHub Copilot CLI Hook 整合

Copilot CLI hooks 屬於 **repository-local** 設定；與 Claude Code、Codex 的 user-level 設定不同，這些檔案位於專案目錄內，可能會被提交並由團隊共用。

## 本專案使用的設定

| 功能 | 設定檔 | 事件 | 安裝方式 |
|---|---|---|---|
| OpenSpec 分支相容 | `.github/hooks/openspec-branch-creator.json` | `postToolUse` | `scripts/workflow/install.sh` |
| Telegram 通知 | `.github/hooks/hooks.json` | `sessionEnd`、`userPromptSubmitted` | Telegram 安裝精靈 opt-in |

- Workflow 安裝程式會直接維護 OpenSpec 分支相容設定檔（僅觀察成功的 `openspec new change <change-id>` 並委派給 `opsx-branch`，不取代 Agent-mediated branch guard）。
- Telegram hooks 採 **opt-in**，寫入執行當下所在的 Git repo。在目標 repo 的目錄內，以 wk-agent-ops 中安裝器的完整路徑補裝：

```bash
cd <目標 repo>
python3 <wk-agent-ops>/scripts/notify/telegram/setup.py update copilot-hooks
```

## 相關文件

- [Provider Hook 整合總覽](/docs/hooks/index.md)
- [Telegram 通知設定與操作手冊](/docs/notify/telegram.md)
- [Workflow 腳本手冊](/scripts/workflow/README.md)

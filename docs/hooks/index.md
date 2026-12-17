---
type: Reference
title: Provider Hook 整合總覽
description: wk-agent-ops 在各 AI Provider 安裝的 Hook、Extension、設定 Ownership 與啟用邊界總覽。
tags: [hooks, index, claude-code, codex, antigravity, pi, copilot]
generated: { by: Antigravity/Gemini 4 Hydrogen, at: 2026-12-02T14:36:00+08:00 }
---

# Provider Hook 整合總覽

本目錄記錄 `wk-agent-ops` 實際安裝的 AI Provider hooks、設定 Ownership 與必要的 runtime 啟用步驟，不複製各 CLI 的完整 hook API。

## 支援矩陣

| Provider | OpenSpec 分支相容 | Telegram 完成通知 | Telegram 注意通知 | Handoff 迴圈派送 | 設定範圍 |
|---|---|---|---|---|---|
| [Claude Code](/docs/hooks/claude-hooks.md) | `PostToolUse` | `Stop` | `Notification`；API 錯誤 `StopFailure` | `Stop` | user-level |
| [Codex](/docs/hooks/codex-hooks.md) | `PostToolUse` | `Stop` | `PermissionRequest`；同步問題 `PreToolUse`；非同步問題 `PostToolUse` | `Stop` | user-level（另需 trust + enable） |
| [Antigravity](/docs/hooks/antigravity-hooks.md) | 無；使用 Agent guard | named `Stop` | `statusLine` observer | 無 | user-level |
| [Pi](/docs/hooks/pi-hooks.md) | 無 | 全域 Extension `agent_settled` | `ui_prompt_start`（等待回應；無授權） | 全域 Extension `agent_settled`（另以 `project_trust` 信任交接 worktree） | user-level（已開啟 Session 需 `/reload`） |
| [GitHub Copilot CLI](/docs/hooks/copilot-hooks.md) | `postToolUse` | `sessionEnd`（opt-in） | `userPromptSubmitted`（opt-in） | 無 | repository-local |

## 三大 Hook 家族

### 1. Workflow 分支相容層

`scripts/workflow/install.sh` 部署 OpenSpec branch fallback，僅處理直接 CLI／舊版 `openspec new change` 路徑；正式流程由 Agent-mediated `opsx-branch` guard 保證 branch-first（詳見 [Workflow 腳本手冊](/scripts/workflow/README.md)）。

### 2. Handoff 交接迴圈派送

`scripts/handoff/install.sh` 部署多 Agent 交接迴圈的 `Stop` hook（`handoff-route`）。當支援的 Provider session 結束時，由 `handoff-route` 讀取 `.agent-handoff/` 紀錄並遞交至下一個角色。完整流程見 [Agent Handoff 交接迴圈指南](/docs/agent-handoff/README.md)。

Pi 沒有 Stop hook 設定檔；同一個安裝程式會安裝全域 Extension `~/.pi/agent/extensions/wk-handoff.ts`，在 `agent_settled` 時呼叫 `handoff-route`（subagent 不觸發），並只對已信任 repo 的交接 worktree 回答 `project_trust`（不保存決定）。

### 3. Telegram 通知系統

`python3 scripts/notify/telegram/setup.py install` 部署單一通知 hook，再針對各宿主註冊對應事件（Pi 改由全域 Extension `~/.pi/agent/extensions/ai-notify.ts` 轉送）。所有通知 handler 皆為 fail-soft，絕不批准、拒絕或阻擋 Provider 運作。完整設定見 [Telegram 通知設定與操作手冊](/docs/notify/telegram.md)，事件資料流見 [通知系統架構與整合原理](/docs/notify/architecture.md)。

## Ownership 原則

- User-level 安裝程式只增刪自己擁有的 command entries，保留使用者其他設定。
- Copilot CLI 設定位於 repository 內，安裝前須考量是否提交給團隊共用。
- Codex 的 **configured**、**trusted**、**enabled** 是三個獨立狀態。
- Antigravity 授權觀察器不會覆蓋既有的 `statusLine.command`。
- Pi extension 只覆寫或刪除第一行帶有擁有標記的 `ai-notify.ts`。
- Hooks 屬於相容／觀察層，不取代跨工具的 Agent 操作契約（`docs/agent-protocol.md`）。

---
type: Playbook
title: herdr-attach-repo 使用指南
description: 在 Herdr TUI 分頁接續同一 Git repo 的 Herdr App agent。
tags: [herdr, agents, worktree]
generated: { by: Codex/GPT-6, at: "2026-12-08T11:49:53+08:00" }
sources:
  - id: attach-script
    resource: ../../scripts/agent/herdr-attach-repo
    title: herdr-attach-repo 實作
  - id: installer
    resource: ../../scripts/agent/install.sh
    title: Agent 工具安裝程式
  - id: herdr-tabs
    resource: https://herdr.dev/tui/docs/cli-reference/#tabs
    title: Herdr TUI 分頁指令
  - id: hc-attach
    resource: https://github.com/herdrdev/herdr-core/blob/master/docs/commands.md#hc-attach
    title: Herdr Core 連接指令
  - id: hc-detach
    resource: https://github.com/herdrdev/herdr-core/blob/master/docs/machines.md#what-runs-where
    title: Herdr Core 離開連接時的行為
---

# herdr-attach-repo 使用指南

用 `herdr-attach-repo` 在 Herdr TUI 接續已在 Herdr App 執行的 agent。指令依目前的 Git repo 篩選，在 TUI 的目前工作區為每個符合的 agent 開一個分頁，再以 `hc attach` 連到原終端機。焦點留在原分頁。[^attach-script][^herdr-tabs]

## 前置條件

- 開啟 Herdr App，並在目標 repo 或其 Git worktree 啟動至少一個 agent。Worktree 是同一份 Git repo 的另一個 checkout。
- 開啟 Herdr TUI。TUI 的終端窗格需能從 `PATH` 找到 `python3`、`git`、`hc`（Herdr Core CLI）和 `herdr`（Herdr TUI CLI）。`hc` 須能列出 App 中的 agent，且回報的工作目錄須能在 TUI 所在的機器上用 Git 查詢。[^attach-script]

## 安裝與連接

1. 在 `wk-agent-ops` 的 repo 根目錄執行安裝程式。安裝後可在 `~/.local/bin/herdr-attach-repo` 找到指令。將 `~/.local/bin` 加入 TUI 的 `PATH`，或用完整路徑執行。[^installer]

   ```bash
   bash scripts/agent/install.sh
   ```

2. 在 Herdr TUI 中切到要放分頁的工作區。開啟一個終端窗格，將 `/path/to/your-repo` 換成目標 repo 或其 worktree 的實際路徑，先預覽。指令透過 `git rev-parse --git-common-dir` 比對共用 Git 目錄，所以同一 repo 的 worktree 會一起列出，獨立 clone 各自計算。[^attach-script]

   ```bash
   cd "/path/to/your-repo"
   herdr-attach-repo --dry-run
   ```

   `open` 表示預計開分頁，`skip … (tab exists)` 表示目前工作區已有同標籤的分頁。`--dry-run` 只列出結果。[^attach-script]

3. 確認清單後，在同一窗格執行以下指令。分頁標籤包含終端機位址和 Herdr Core 回報的位置名稱。逐一切到新分頁，看到原 agent 的畫面就表示連接成功。[^attach-script]

   ```bash
   herdr-attach-repo
   ```

4. 要離開連接，在該分頁按 `Ctrl+\`（預設按鍵）。原 agent 會繼續執行。要在同一窗格接回，執行 `hc attach <位址>`，把 `<位址>` 換成分頁標籤開頭的終端機位址，例如 `t7`。[^hc-attach][^hc-detach]

## 排查問題

| 症狀 | 處理方式 |
| --- | --- |
| `not inside a git repo` | 在 TUI 窗格執行 `git rev-parse --git-common-dir` 確認目前目錄。切到目標 repo 或其 worktree，再執行預覽。 |
| `no Herdr App agent in this repo` | 在同一窗格執行 `hc ls --json`，確認目標 agent 已出現且 `cwd` 指向同一 repo 或其 worktree。一般 shell 不列入。 |
| 指令回報 `hc` 或 `herdr` 執行失敗 | 在同一窗格分別執行 `hc ls --json` 和 `herdr tab list`，查看是哪一端回報錯誤。修正後重新預覽。 |
| 出現 `skip … (tab exists)`，但分頁只有 shell 或顯示連接失敗 | `skip` 依分頁標籤判斷。切到該分頁，用 `hc attach <位址>` 手動接回。 |

驗證範圍包含安裝測試，以及用替身 CLI 驗證預覽、分頁篩選和送出連接指令。實際開啟分頁及以快捷鍵離開連接尚未做端到端測試。

[^attach-script]: [herdr-attach-repo 實作](../../scripts/agent/herdr-attach-repo)
[^installer]: [Agent 工具安裝程式](../../scripts/agent/install.sh)
[^herdr-tabs]: [Herdr TUI 分頁指令](https://herdr.dev/tui/docs/cli-reference/#tabs)
[^hc-attach]: [Herdr Core 連接指令](https://github.com/herdrdev/herdr-core/blob/master/docs/commands.md#hc-attach)
[^hc-detach]: [Herdr Core 離開連接時的行為](https://github.com/herdrdev/herdr-core/blob/master/docs/machines.md#what-runs-where)

---
type: Playbook
title: agent-start 使用指南
description: 以指定的 agent、model、effort，在指定的 branch 與 worktree 手動開啟一個 coding agent。
tags: [agent-start, worktree, branch, agents, handoff]
status: draft
generated: { by: Claude Code/claude-fable-5-2, at: "2026-12-04T21:28:21+08:00" }
sources:
  - id: agent-start-spec
    resource: /openspec/changes/add-agent-start/specs/agent-start/spec.md
    title: agent-start 規格（OpenSpec change add-agent-start）
  - id: agent-start-design
    resource: /openspec/changes/add-agent-start/design.md
    title: agent-start 設計
---

# agent-start 使用指南

`agent-start` 用一個指令完成三件事：決定 branch、準備 worktree、以明確的 model 與 effort 啟動 agent。
它不需要 handoff 迴圈、OpenSpec change 或 `roles.yaml`。[^agent-start-spec]

> **實作狀態：目標設計，尚未實作。** 本文描述 OpenSpec change `add-agent-start` 核定後的行為，
> 文中的指令與輸出都還沒有實際執行過。

- **圖稿**：[執行流程圖（SVG）](diagrams/agent-start-flow.svg) · [架構圖（SVG）](diagrams/agent-start-architecture.svg)
- **實作語言**：Python 3.9 以上，只用標準函式庫，與 handoff runtime 相同。

## 為什麼需要它

常用的組合是「worktree + 指定 agent + 指定 branch」與「worktree + 指定 agent」，現有工具各缺一塊：

| 工具 | 能做的 | 缺的 |
|---|---|---|
| herdr | 開 worktree、啟動指定 agent | 兩件事要分開操作 |
| Xirp | 在 worktree 開 session | agent 是固定的預設值，換 agent 要另外切換 |
| 一般 terminal | 無 | 全部要手動打 `git worktree add` 與各家 CLI 的參數 |
| `handoff-start` | 開 worktree 並啟動指定 agent | 需要 OpenSpec change、`roles.yaml` 與 session host |

## 前置條件

- `git`，以及要啟動的 agent CLI：`claude`、`codex`、`pi` 或 `agy`。
- `python3` 版本 3.9 以上（macOS Command Line Tools 附的 3.9.6 即可）。
- 只有要從 agent 內用 `!` 執行時，才需要你所在的 session host 的指令：Herdr 桌面 app 的 `herdr-app`、`herdr`，或 `xirp`。

## 安裝

在本 repo 根目錄執行：

```bash
bash scripts/agent/install.sh
```

預期結果：`~/.local/bin/agent-start` 存在，`agent-start --help` 印出用法。已安裝 handoff 的機器改跑
`bash scripts/handoff/install.sh`，它會一併安裝共用套件。

## 指令格式

```text
agent-start [<branch>] --agent <claude|codex|pi|agy>
            [--model <model>] [--effort <effort>]
            [--worktree[=<dir>]] [--prompt <text>] [--host <host>]
```

| 參數 | 說明 | 省略時 |
|---|---|---|
| `<branch>` | branch 名稱，可省略 `feature/`、`fix/`、`session/` 前綴 | 不動 branch |
| `--agent` | 要啟動的 agent | 必填 |
| `--model` | model；`pi` 寫成 `<provider>/<model>` | 設定檔，再來是內建預設 |
| `--effort` | effort | 設定檔，再來是 `medium` |
| `--worktree` | 用 worktree。不帶值時路徑是 `<repo>-<短名>` | 在目前目錄工作 |
| `--worktree=<dir>` | 指定 worktree。不含 `/` 是與 repo 同層的目錄名稱，含 `/` 當成路徑 | — |
| `--prompt` | agent 的第一則訊息 | agent 啟動後等你輸入；經 Xirp 開啟時必填 |
| `--host` | 強制由 `herdr-app`、`herdr` 或 `xirp` 另開分頁或 session | 有終端機時原地啟動，沒有時自動判斷 |

要指定目錄時請寫 `--worktree=<dir>`。寫成 `--worktree <dir> <branch>` 會把後面的字當成目錄。
把 `<branch>` 放最前面、`--worktree` 放最後面則沒有這個問題。

## 預設值與設定檔

每個值依序取自：命令列、設定檔、內建預設。[^agent-start-design]

| agent | 內建預設 model |
|---|---|
| `claude` | `opus` |
| `codex` | `gpt-6.2-sol` |
| `agy` | `gemini-4-hydrogen-<effort>`，例如 effort 是 `high` 時為 `gemini-4-hydrogen-high` |
| `pi` | 無，必須由命令列或設定檔提供 provider 與 model |

effort 的內建預設是 `medium`。

設定檔是選用的，位置為 `~/.config/wk-workflow/agent-start.json`：

```json
{
  "effort": "medium",
  "agents": {
    "claude": {"model": "opus"},
    "codex":  {"model": "gpt-6.2-sol"},
    "pi":     {"provider": "openai-codex", "model": "gpt-6.2-sol"}
  }
}
```

設定檔不存在時只用內建預設。內容不是合法 JSON 時，指令會停止並指出檔案。

## 行為規則

### branch 名稱怎麼解析

只看本機 branch，不看 remote。

| 情況 | 結果 |
|---|---|
| 有同名的 branch | 用它 |
| `feature/<名稱>`、`fix/<名稱>`、`session/<名稱>` 恰好一個存在 | 用那一個 |
| 上面三個有兩個以上存在 | 停止並列出符合的名稱 |
| 都不存在，名稱含 `/`（例如 `fix/new1`） | 從目前 `HEAD` 建立 |
| 都不存在，名稱不含 `/`（例如 `new1`） | 停止，不建立 |

### 工作目錄怎麼決定

| 你給了什麼 | 工作目錄 | Git 動作 |
|---|---|---|
| branch，沒有 `--worktree` | 目前目錄 | `git switch`；已在該 branch 就不動 |
| branch 加 `--worktree` | `<repo>-<短名>`，或指定的目錄 | 不存在就 `git worktree add`；已是該 branch 的 worktree 就沿用 |
| `--worktree=<dir>`，沒有 branch | 指定的目錄 | 既有 worktree 直接用；不存在就建立 detached worktree |
| 兩者都沒有，或不在 repo 內 | 目前目錄 | 不執行任何 Git 寫入 |

「短名」是 branch 名稱去掉第一個 `feature/`、`fix/` 或 `session/`，再把剩下的 `/` 換成 `-`。
例如在 `wk-agent-ops` 內，`fix/fix123` 的 worktree 是同層的 `wk-agent-ops-fix123`。

路徑已被占用、branch 已在別的 worktree，或 Git 拒絕切換時，指令會停止，不啟動 agent。

### agent 開在哪裡

由上往下，第一個符合的就是結果：

| 順序 | 情況 | 結果 |
|---|---|---|
| 1 | 有給 `--host` | 由指定的 host 另開 |
| 2 | 有互動式終端機（在 shell 輸入，包含 host 自己的終端機分頁） | 終端機原地換成 agent，工作目錄是目標目錄 |
| 3 | 沒有終端機，環境變數有 `HC_TERMINAL_ID` | Herdr app 開新分頁 |
| 4 | 沒有終端機，`HERDR_ENV=1` 且有 `HERDR_PANE_ID` | herdr 開新分頁 |
| 5 | 沒有終端機，有 `CHIRP_SESSION_ID` | Xirp 開新 session |
| 6 | 沒有終端機，三個變數都沒有 | 準備好 worktree，印出 `cd` 與指令列，以失敗結束 |

「沒有終端機」指的是在 agent 內用 `!` 執行：指令的輸出會被擷取，agent 的全螢幕介面無法在那裡執行，所以要請 host 另開。
這些環境變數由各 host 自己設定，你不需要設定。第 3 到 5 項的順序是固定的，因為 herdr 的 pane 會帶著 Xirp 的變數。

在 Herdr app 或 Xirp 的終端機分頁裡直接輸入指令，屬於第 2 項：agent 在原地啟動，不會另開分頁。要另開時加 `--host`。

### Xirp 的限制

Xirp 開 session 一定要有第一則訊息，所以經 Xirp 開啟時必須給 `--prompt`，而且不能是空白。另外 Xirp 不能執行 `agy`，
repo 也必須已登記為 Xirp project。這三項不符合時，指令會在動 branch 與 worktree 之前停止。

## 情境演練

以下假設 repo 位於 `~/src/wk-agent-ops`，沒有設定檔，目前在 `main`。

### 情境 1：開一個新的 fix，用 Claude Code，獨立的 worktree

```bash
cd ~/src/wk-agent-ops
agent-start fix/fix123 --agent claude --worktree
```

1. `fix/fix123` 不存在，但名稱帶前綴，所以從目前 `HEAD` 建立。
2. worktree 路徑是 `~/src/wk-agent-ops-fix123`，不存在，執行 `git worktree add`。
3. model 取內建的 `opus`，effort 取 `medium`。
4. 終端機換成 Claude Code，工作目錄是 `~/src/wk-agent-ops-fix123`。

預期結果：`git worktree list` 多一列 `wk-agent-ops-fix123 [fix/fix123]`，原本的目錄仍在 `main`。

### 情境 2：接續既有的 feature，名稱省略前綴，改用 Codex

```bash
cd ~/src/wk-agent-ops
agent-start feature12345 --agent codex --worktree
```

1. 沒有叫 `feature12345` 的 branch，但 `feature/feature12345` 存在，而且只有這一個符合，所以用它。
2. worktree 路徑是 `~/src/wk-agent-ops-feature12345`。
3. Codex 以 `gpt-6.2-sol`、`medium` 啟動。

### 情境 3：同一個 worktree 再開第二個 agent

情境 1 的 worktree 還在，想另開一個 Codex 看同一份程式碼。開一個新的終端機分頁：

```bash
cd ~/src/wk-agent-ops
agent-start fix123 --agent codex --worktree
```

1. `fix123` 解析為 `fix/fix123`。
2. `~/src/wk-agent-ops-fix123` 已是該 branch 的 worktree，直接沿用，不執行任何 Git 寫入。
3. Codex 在同一個目錄啟動。

### 情境 4：只指定 worktree 與 agent，不指定 branch

```bash
cd ~/src/wk-agent-ops
agent-start --agent claude --worktree=wk-agent-ops-fix123
```

1. 沒有 branch，所以不解析、不切換。
2. `~/src/wk-agent-ops-fix123` 是本 repo 的 worktree，維持它目前的 checkout。
3. Claude Code 在那裡啟動。

指定的目錄不存在時，例如 `--worktree=scratch`，會在 `~/src/scratch` 建立一個停在目前 commit 的 detached worktree。

### 情境 5：不用 worktree，直接在目前目錄切 branch

```bash
cd ~/src/wk-agent-ops
agent-start fix/fix123 --agent claude
```

1. 在目前目錄執行 `git switch fix/fix123`。
2. Claude Code 在目前目錄啟動。

`fix/fix123` 已在別的 worktree（例如情境 1 建立的那個）時，Git 會拒絕切換。指令原樣印出 Git 的訊息並停止。
這時改用情境 3 的寫法。

### 情境 6：不在 Git repo 內，只開 agent

```bash
cd ~/notes
agent-start --agent codex --effort medium --model gpt-6.2-sol
```

Codex 在 `~/notes` 啟動，model 與 effort 就是命令列給的值。沒有任何 Git 動作。

### 情境 7：在 Herdr app 的 agent 內用 `!` 執行

你正在 Herdr app 的分頁裡使用 Claude Code，在它的輸入框輸入：

```text
!agent-start fix123 --agent codex --worktree
```

1. branch 與 worktree 的處理和情境 3 相同。
2. 這裡沒有互動式終端機。環境變數有 `HC_TERMINAL_ID`，所以判斷目前在 Herdr app。
3. Herdr app 開一個新分頁，在 worktree 執行 Codex。
4. 指令印出 worktree 路徑並結束，原本的 Claude Code 繼續運作。

在 herdr 裡做同一件事，結果是 herdr 開新分頁。

### 情境 8：在 Xirp 的 agent 內用 `!` 執行

```text
!agent-start fix123 --agent codex --worktree --prompt "檢查這個 branch 的測試是否通過"
```

1. 沒有互動式終端機，環境變數只有 `CHIRP_SESSION_ID`，所以判斷目前在 Xirp。
2. branch 與 worktree 的處理和情境 3 相同。
3. Xirp 開一個新 session，在 worktree 執行 Codex，第一則訊息是 `--prompt` 的內容。

少了 `--prompt` 時，指令直接停止並說明 Xirp 需要它，不會建立 branch 或 worktree。

### 情境 9：在 Herdr app 的終端機分頁直接輸入

你在 Herdr app 開了一個一般的 shell 分頁，輸入：

```bash
agent-start fix123 --agent claude --worktree
```

這裡有互動式終端機，所以 Claude Code 在這個分頁原地啟動，不會另開分頁。想留著 shell、另開一個分頁時：

```bash
agent-start fix123 --agent claude --worktree --host herdr-app
```

### 情境 10：不在任何 host 裡，也沒有終端機

例如在一般 terminal 的 Claude Code 內用 `!` 執行。worktree 一樣會準備好，指令印出像下面這樣的內容並以失敗結束，
你可以把它貼到終端機執行：

```text
cd ~/src/wk-agent-ops-fix123 && codex -m gpt-6.2-sol -c model_reasoning_effort=medium
```

### 情境 11：指令停止而不啟動 agent

| 輸入 | 狀況 | 結果 |
|---|---|---|
| `agent-start x1 --agent claude` | `feature/x1` 與 `fix/x1` 都存在 | 列出兩個名稱並停止 |
| `agent-start new1 --agent claude` | 沒有符合的 branch，名稱不帶前綴 | 停止，不建立 branch |
| `agent-start --agent gemini` | 不支援的 agent | 列出 `claude`、`codex`、`pi`、`agy` 並停止 |
| `agent-start --agent pi` | 沒有 provider 與 model | 說明缺少的值並停止 |
| `agent-start --agent claude --worktree` | 沒有 branch，也沒有目錄名稱 | 停止，因為無法推導路徑 |
| `agent-start fix123 --agent codex --host xirp` | 經 Xirp 開啟但沒有 `--prompt` | 說明 Xirp 需要 `--prompt` 並停止 |
| `agent-start --agent claude --host tmux` | 不支援的 host | 列出 `herdr-app`、`herdr`、`xirp` 並停止 |

## 架構

![agent-start 架構圖](diagrams/agent-start-architecture.svg)

- **共用套件** `scripts/agent/agent_runtime/`：`proc`（執行外部 CLI）、`git`（Git 查詢與 worktree）、`agents`（四種 agent 的指令列）、
  `hosts`（判斷目前的 session host，並請它開一個 agent），加上 `agent-start` 自己的流程。
- **handoff runtime** `scripts/handoff/handoff_runtime/`：單向依賴共用套件，自己只留迴圈相關的部分（交件單、派送、角色範本、session host）。
- **分兩步抽出 session host**：這次在共用套件建立 `hosts`，先由 `agent-start` 使用。handoff 自己的 `hosts/`
  （還負責傳訊息、送達確認與迴圈紀錄）暫時不動，下一個 change 再改用共用的那一層。在那之前，「開一個 agent」的程式有兩份。

## 常見問題

**`--worktree` 後面的 branch 不見了。**
`--worktree` 的值是選填，`--worktree fix123` 會把 `fix123` 當成目錄。改寫成 `agent-start fix123 --agent claude --worktree`，
或用 `--worktree=<dir>`。

**在 agent 內用 `!` 執行後沒有開出 agent。**
指令印出 `cd … && …` 時，表示它判斷不出目前的 host（情境 10）。把那一行貼到終端機執行，或加 `--host` 指定。
host 回報錯誤時，先確認該 host 的 app 或服務是否開著。

**在 Xirp 裡執行被要求給 `--prompt`。**
Xirp 開 session 必須有第一則訊息。加上 `--prompt "<要它做的事>"`。

**agent 用的 model 和我在 CLI 裡存的預設不一樣。**
這是設計行為：`agent-start` 一律明確傳入 model 與 effort。要改預設，請寫進設定檔。

**用完的 worktree 怎麼清？**
`agent-start` 不清理它開的 worktree。執行 `git worktree remove <路徑>`。

[^agent-start-spec]: [agent-start 規格](/openspec/changes/add-agent-start/specs/agent-start/spec.md)
[^agent-start-design]: [agent-start 設計](/openspec/changes/add-agent-start/design.md)，D5 預設值與設定檔。

# Proposal

## Why

兩個原因：

1. **現有工具湊不出需要的組合。** 常用的是「worktree + 指定 agent + checkout 指定 branch」與「worktree + 指定 agent」。
   herdr 能開 worktree、能啟動指定 agent，但要分開操作；Xirp 能在 worktree 開 session，但 agent 是固定的預設值，換 agent 要另外切換；
   一般 terminal 完全沒有支援。走 handoff 迴圈則需要 OpenSpec change、`roles.yaml` 與 session host。
2. **handoff 與 agent、Git 工具綁在一起。** 產生啟動指令與準備 worktree 的程式在 `scripts/handoff/handoff_runtime/` 內，無法單獨使用，
   也讓兩邊的維護與擴充互相牽動。拆開後 handoff 只負責多個 agent 之間的任務派送。

## What Changes

- 新增指令 `agent-start [<branch>] --agent <claude|codex|pi|agy> [--model M] [--effort E] [--worktree[=DIR]] [--prompt P] [--host H]`：
  - 解析 branch 名稱：可省略 `feature/`、`fix/`、`session/` 前綴；找不到時，帶前綴的名稱會從目前 HEAD 建立，不帶前綴的停止。
  - `--worktree` 準備 worktree（預設路徑與 `handoff-start` 相同：`<repo>-<名稱>`，也可指定目錄名稱或路徑）；不給就在目前目錄切換 branch。
  - 以明確的 model 與 effort 啟動 agent；未指定時用內建預設值，可由使用者設定檔覆寫。
  - 不給 branch 但給 `--worktree=DIR`：在該 worktree 啟動 agent，不存在就從目前 HEAD 建立（detached）。
  - 不給 branch 也不給 `--worktree`，或不在 Git repo 內：只在目前目錄啟動 agent。
  - 有互動式終端機時原地啟動；沒有（例如在 agent 內用 `!` 執行）時，依環境變數判斷目前所在的 session host
    （`herdr-app`、`herdr`、`xirp`）並由它另開分頁或 session。`--host` 可強制指定。
  - `--prompt` 選填，作為 agent 的第一則訊息；`xirp` 開 session 必須有 prompt，沒給就停止。
- 新增 Python 套件 `scripts/agent/agent_runtime/`，從 handoff runtime 搬出與迴圈無關的部分：`proc`、Git 查詢、
  各 agent 的啟動指令。handoff runtime 改為依賴它，行為不變。
- 共用套件新增一層與迴圈無關的 session host（偵測目前的 host、在指定目錄開一個 agent），三個 host 都支援，先由 `agent-start` 使用。
- `scripts/agent/install.sh` 安裝套件與 `agent-start`；`scripts/handoff/install.sh` 會一併安裝這個套件。

不在本次範圍：

- handoff 的三個 host 模組（`hosts/`）維持原狀。讓它們改用共用的 host 層是下一個 change，在那之前「開 session」暫時有兩份。
- `agent-start` 不對已開的 session 傳後續訊息，不管理 session，也不清理它開的 worktree。
- handoff 的 `finish`、`route` 內的 `git worktree add`／`checkout` 不改走共用函式。

## Capabilities

### New Capabilities

- `agent-start`：手動以指定的 agent、model、effort，在指定的 branch 與 worktree 開啟一個 agent。

### Modified Capabilities

無。handoff 的搬移是不改變行為的重構，既有 `agent-handoff-*` 與 `agent-crew-launcher` 的需求不變。

## Impact

- 新增：`scripts/agent/`（`agent_runtime/`、`agent-start`、`install.sh`）、`tests/agent/`、`docs/agent/`。
- 修改：`scripts/handoff/handoff_runtime/` 內匯入 `proc`、`git` 與 harness 啟動指令的模組（約 20 個檔，機械式）、
  `handoff-shim`、`scripts/handoff/install.sh`、`tests/handoff/` 的路徑設定。
- 文件：`docs/architecture.md`、`docs/conventions.md` §8、`scripts/handoff/README.md`、`AGENTS.md`「相關文件」。
- 已安裝 handoff 的機器要重跑 `bash scripts/handoff/install.sh`，否則新版 handoff 入口找不到共用套件。
- 驗收條件：`specs/agent-start/spec.md` 的情境通過；`python3 -I -B tests/handoff/test_all.py` 在搬移後不改斷言仍全數通過。

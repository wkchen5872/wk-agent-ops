# Tasks

每個 task 依 `docs/agent-protocol.md` §4 執行。第 1 節是不改變行為的搬移：不寫新測試，既有 handoff 測試不改斷言仍通過即為證據，
失敗就停下檢查。第 2 節起是新行為：先寫會失敗的測試（Red），再實作。

測試指令縮寫：

- `T-HO`：`python3 -I -B tests/handoff/test_all.py`
- `T-AG [name]`：`python3 -I -B tests/agent/test_all.py [name]`

## 1. 共用套件與 handoff 搬移

- [ ] 1.1 建立 `scripts/agent/agent_runtime/`（`__init__.py` 含 `AgentError`），搬入 `proc.py`；handoff 改為匯入共用的 `proc` 並刪除自己的；
  `handoff-shim` 與 `tests/handoff/` 的路徑設定加入共用套件；新增 `scripts/agent/install.sh`，`scripts/handoff/install.sh` 呼叫它。
  測試要求：`T-HO` 全數通過且沒有改任何斷言；在暫存 `HOME` 執行 `bash scripts/handoff/install.sh` 後，`handoff-doctor` 能啟動。
- [ ] 1.2 搬入 `git.py` 的唯讀查詢；`find_loop_dir`、`find_any_loop` 移到 handoff 的 `worktree.py`；刪除 `handoff_runtime/git.py`。
  測試要求：`T-HO` 全數通過且沒有改任何斷言。
- [ ] 1.3 依 design D2 新增 `agents.py`（`Launch`、`AGENTS`、四個 `argv`）；handoff 的 `Harness.argv` 改為轉呼叫。建立 `tests/agent/test_all.py`
  與 `test_agents.py`。測試要求：`T-AG agents` 檢查四個 agent 的指令列（含 codex `profile`、pi `provider`、agy 的 `task_follows`）；
  `T-HO` 全數通過且沒有改任何斷言。

## 2. agent-start

- [ ] 2.1 `branch.py`：`resolve` 與 worktree 路徑計算（design D3、D4 的路徑規則）。測試要求：Red 為 `T-AG branch` 因模組不存在以外的
  行為斷言失敗（先放回傳固定值的空殼）；涵蓋同名、補前綴、多個符合、帶前綴建立、不帶前綴停止，以及三種 `--worktree` 路徑。
- [ ] 2.2 `settings.py`：讀設定檔並合併命令列、設定檔、內建預設（design D5）。測試要求：`T-AG settings` 涵蓋三層優先序、
  檔案不存在、JSON 壞掉、`pi` 缺 provider、`agy` 預設 model 跟著 effort、未知 agent。
- [ ] 2.3 `start.py` 與入口 `agent-start`：不帶 branch，在目前目錄啟動（spec「Without a branch…」與「explicit model and effort」）。
  測試要求：`T-AG start` 以假 agent 檢查收到的指令列與工作目錄；repo 外帶 branch 時 exit 非 0 且假 agent 沒被執行。
- [ ] 2.4 在目前目錄切換 branch（spec「Without --worktree…」與「A missing branch…」）；`git.py` 新增 `local_branches`、`switch`。
  測試要求：`T-AG start` 在暫存 repo 檢查切換、已在該 branch、建立新 branch、不帶前綴找不到、branch 在別的 worktree 時不啟動 agent。
- [ ] 2.5 `--worktree`（spec「--worktree places…」）；`git.py` 新增 `branch_worktrees`、`worktree_add`，handoff `start.py` 的
  `_branch_in_use` 與 `worktree add` 改用它們。測試要求：`T-AG start` 涵蓋預設路徑、指定名稱、指定路徑、再次執行沿用、路徑被占用、
  沒有 branch 時的既有 worktree、新建 detached worktree、路徑不是 worktree、`--worktree` 無值；`T-HO start` 通過且沒有改任何斷言。
- [ ] 2.6 原地啟動與 `--prompt`（spec「opens in the terminal when there is one」與「A first prompt…」的終端機情境）；`Launch.prompt` 進四個 `argv`。
  測試要求：`T-AG agents` 檢查四個 agent 帶 prompt 的指令列；`T-AG start` 以 `pty` 驗證原地啟動、設了 `HC_TERMINAL_ID` 仍原地啟動、prompt 成為最後的參數。
- [ ] 2.7 `hosts.detect` 與 `herdr-app`（design D6）。測試要求：`T-AG hosts` 涵蓋三個變數的每種組合與順序、未知 `--host`；`T-AG start` 無終端機時
  假 `herdr-app` 收到 `space.new`、`--folder`、`--argv`，有 prompt 時多 `--task`；無 host 時印出目錄與指令列並 exit 1；假 `herdr-app` 失敗時 exit 非 0 且 worktree 還在。
- [ ] 2.8 `herdr`。測試要求：`T-AG start` 無終端機且 `HERDR_ENV=1`、`HERDR_PANE_ID`、`CHIRP_SESSION_ID` 都有時，假 `herdr` 依序收到 `tab create`、`agent start`
  （有 prompt 時再 `agent prompt`），假 `xirp` 沒被呼叫。
- [ ] 2.9 `xirp`。測試要求：`T-AG start` 有 `--prompt` 時假 `xirp` 收到含 `goal`、`worktreePath`、`agentName` 的 `session:create`；沒有 prompt、prompt 只有空白、
  agent 是 `agy`、repo 未登記為 project 時 exit 非 0，且沒有建立 branch 或 worktree。
- [ ] 2.10 `scripts/agent/install.sh` 安裝 `agent-start`。測試要求：`T-AG install` 在暫存 `HOME` 安裝兩次結果相同，
  安裝後的 `agent-start --agent claude` 以假 agent 啟動。

## 3. 文件

- [ ] 3.1 `docs/agent/README.md` 與 `docs/agent/diagrams/` 的兩張 SVG 已在設計階段寫成草稿（標示為目標設計）：依實作結果核對每個情境，
  移除「尚未實作」的標示、`status: draft` 與圖上的「目標設計」，把來源連結從 change 目錄改為封存後的規格路徑；更新 `docs/architecture.md`
  的目錄與相依規則、`docs/conventions.md` §8 的適用範圍與相依方向、`scripts/handoff/README.md` 的註冊表說明與升級步驟、
  `AGENTS.md`「相關文件」的 `tests/agent/`。測試要求：文件內的連結都存在；`bash tests/run_all.sh` 的文件檢查通過。

## 4. 整體驗證

- [ ] 4.1 手動驗收（真的 CLI，結果記在 Work Item 或 PR）。步驟與預期：
  1. 在 terminal 於本 repo 執行 `agent-start fix/drill-agent-start --agent claude --worktree`：出現 `../wk-agent-ops-drill-agent-start`，
     Claude Code 在該目錄啟動，model 為 opus。
  2. 在 Herdr app 內的 Claude Code 輸入 `!agent-start drill-agent-start --agent codex --worktree`：Herdr app 開出新分頁，Codex 在同一個 worktree 啟動。
     在 herdr 與 Xirp 內各做一次（Xirp 加 `--prompt "回報目前的 branch"`），並確認 Xirp 不加 `--prompt` 時停止且沒有動 Git。
  3. 在非 repo 目錄執行 `agent-start --agent codex --effort medium --model gpt-6.2-sol`：Codex 在該目錄啟動。
  4. 開一輪 handoff 迴圈到實作者啟動，確認搬移後 `handoff-start` 正常。
  結束後 `git worktree remove` 並刪除 drill branch。
- [ ] 4.2 完整必要檢查。測試要求：`T-HO`、`T-AG`、`bash tests/run_all.sh` exit 0；`openspec validate add-agent-start --strict` 通過。

## Workflow follow-up

- 設計需經使用者審閱後才開始實作。
- 下一個 change：handoff 的 `hosts/` 改用共用的 host 層，刪除重複的開啟程式。

# Design

## Context

動機見 proposal.md。現況（2026-12-04 讀取 `scripts/handoff/handoff_runtime/`）：

- `proc.py`（20 行）：唯一執行外部 CLI 的地方，測試以 `PATH` 上的假 CLI 替換。
- `git.py`（68 行）：唯讀查詢。其中 `find_loop_dir`、`find_any_loop` 讀 `loop.yaml`，屬於迴圈；其餘與迴圈無關。
- `harness.py`（393 行）：`Harness.argv(t, name, worktree)` 產生四種 agent 的指令列，其餘方法是迴圈用的檢查
  （範本、交件單、doctor、Pi 設定檔）。`Agy.argv` 直接判斷 `t.host == "herdr-app"` 才加 `-i`。
- `commands/start.py`：`_branch_in_use` 與 `_create_worktree` 已實作 `<main 的上層>/<main 名稱>-<change>` 的 worktree 命名。
- `hosts/`：`open` 全程讀寫 `loop.yaml`（session、pending_prompt、分頁與 space 的紀錄），與迴圈綁在一起。
- 匯入 `proc`、`git` 或 `kvfile` 的檔案約 20 個。
- 安裝位置：`~/.config/wk-workflow/handoff/handoff_runtime/`，入口在 `~/.local/bin`；`handoff-shim` 把 runtime 目錄放進 `sys.path`。
- host 能力（實測 CLI 說明）：`herdr-app do space.new`／`tab.new` 的 `task` 為選填；`xirp session new` 的 `--goal` 必填。

使用者已決定：有終端機一律原地啟動（包含 host 自己的終端機分頁），沒有時依環境變數判斷 host；找不到 branch 時只有帶前綴的名稱才建立；
git 與 harness 搬成獨立套件；session host 分兩個 change 抽出（本次建立共用層，下次讓 handoff 改用）；Xirp 沒有 `--prompt` 就停止。

- 判斷目前 host 的環境變數已用在 `commands/design.py`（`HC_TERMINAL_ID`、`HERDR_ENV` + `HERDR_PANE_ID`、`CHIRP_SESSION_ID`）。
  順序有意義：herdr 的 pane 會繼承 Xirp 的 `CHIRP_SESSION_ID`（`commands/route.py` 的註解）。
- 實測：`xirp session new` 不帶 `--goal` 或帶空字串都會被拒絕。`claude`、`codex`、`pi` 接受位置參數作為第一則訊息，`agy` 用 `-i <prompt>`。

## Goals / Non-Goals

**Goals**

- 一個指令完成「解析 branch → 準備 worktree → 以明確 model／effort 啟動 agent」。
- 與迴圈無關的 `proc`、Git 查詢、agent 指令列只有一份，`agent-start` 與 handoff 共用。
- handoff 行為不變，既有測試不改斷言。

**Non-Goals**

- 讓 handoff 的 `hosts/` 改用共用的 host 層（下一個 change）。
- `agent-start` 對已開的 session 傳後續訊息、管理 session、清理 worktree。
- 改寫 handoff `finish`／`route` 的 Git 寫入。

## Decisions

### D1 套件位置與相依方向

新增 `scripts/agent/agent_runtime/`，handoff runtime 依賴它，反向不可。

```
scripts/agent/
├── agent_runtime/
│   ├── __init__.py      AgentError
│   ├── proc.py          自 handoff 搬入，內容不變
│   ├── git.py           toplevel、main_worktree、tracked、clean、head、is_ancestor（搬入）
│   │                    + local_branches、branch_worktrees、worktree_add、switch（新增）
│   ├── agents.py        AGENTS 註冊表：每個 agent 的 argv(Launch) 與內建預設 model
│   ├── settings.py      讀使用者設定檔，合併命令列、設定檔、內建預設
│   ├── branch.py        resolve(name, local_branches) 與 worktree 路徑計算（純函式）
│   ├── hosts/           與迴圈無關的 session host
│   │   ├── __init__.py  HOSTS、detect(environ) -> 名稱或 None
│   │   ├── herdr_app.py open(agent, launch, cwd, name, prompt)
│   │   ├── herdr.py     同上
│   │   └── xirp.py      同上
│   └── start.py         agent-start 的 main
├── agent-start          入口（Python，檢查版本後載入 agent_runtime.start）
└── install.sh
```

- `find_loop_dir`、`find_any_loop` 移到 handoff 的 `worktree.py`（它本來就負責「loop 的目錄在哪」），
  `handoff_runtime/git.py` 與 `proc.py` 刪除，呼叫端直接 `from agent_runtime import git, proc`。不留轉接模組。
- `kvfile` 留在 handoff。設定檔用 JSON（見 D5），共用套件不需要它。

替代方案：只在 handoff runtime 加一個指令（改動最小，但使用者要的是獨立套件）；本次就讓 handoff 的 `hosts/` 改用共用層
（`open` 與 `loop.yaml` 的讀寫交錯，要逐一拆開並保住送達確認與防重送，份量另成一個 change）；先重構 handoff 再做工具
（不會有兩份開啟程式，但工具要更晚才能用）。

### D2 agent 指令列的切分

`agents.py` 定義：

```python
@dataclass(frozen=True)
class Launch:
    model: str
    effort: str
    name: str = ""
    worktree: str = ""
    provider: str = ""      # pi
    profile: str = ""       # codex
    task_follows: bool = False   # 宿主會把 prompt 接在指令列最後（herdr-app 帶 task 時）
    prompt: str = ""            # 由指令列自己帶第一則訊息（原地啟動時）

AGENTS = {"claude": ..., "codex": ..., "pi": ..., "agy": ...}   # 各有 argv(Launch) -> List[str]、default_model
```

- 四個 `argv` 的內容從 `harness.py` 原樣搬入。`Agy` 的 `t.host == "herdr-app"` 改為讀 `task_follows`。
- `prompt` 有值時接在指令列最後：`claude`、`codex`、`pi` 當位置參數，`agy` 為 `-i <prompt>`。handoff 不設這個欄位，指令列不變。
- handoff 的 `Harness` 子類別保留全部迴圈用方法，`argv` 改為轉呼叫：
  `AGENTS[self.name].argv(Launch(t.model, t.effort, name, worktree, t.provider, t.profile, t.host == "herdr-app"))`。
- `xirp_effort_key`、`herdr_integration`、`skill_prefix`、`tool` 留在 handoff：`agent-start` 用不到。
- `tests/handoff/test_structure.py` 的規則（handoff 內只有 `harness.py`、`pi.py` 寫出 harness 名稱）照舊成立。

### D3 branch 解析（`branch.resolve`，純函式）

輸入名稱與本機 branch 清單，輸出 `(branch, create)` 或錯誤：

1. 清單內有同名 → 用它。
2. 否則找 `feature/<name>`、`fix/<name>`、`session/<name>`：恰好一個 → 用它；多個 → 錯誤並列出。
3. 都沒有：名稱含 `/` → `(name, create=True)`；否則錯誤。

只看本機 branch，不看 remote。建立時從目前 `HEAD` 開。

### D4 worktree

- 不給 `--worktree`：在目前 checkout 執行 `git switch <branch>`（新 branch 用 `switch -c`）；已在該 branch 就不動。Git 拒絕時原樣回報。
- `--worktree`（無值）：`<dirname(main)>/<basename(main)>-<短名>`，短名＝去掉第一個 `feature/`｜`fix/`｜`session/` 後把 `/` 換成 `-`。
- `--worktree=<值>`：不含路徑分隔符就是 `<dirname(main)>/<值>`，否則當成路徑。
- 路徑不存在：`git worktree add <path> <branch>`（新 branch 用 `-b`）。
- 路徑已是該 branch 的 worktree：沿用。其他已存在的路徑，或 branch 已在別的 worktree：停止並指出路徑。
- 給 `--worktree=<值>` 但沒有 branch：路徑是本 repo 的 worktree 就直接在那裡啟動，不動它的 checkout；不存在就
  `git worktree add --detach <path>`（目前 `HEAD`）。沒有值也沒有 branch：無從命名，停止。
- `--worktree` 以 `argparse` 的 `nargs="?"` 實作，所以要指定目錄時寫成 `--worktree=DIR`，或把 branch 放在它前面。

handoff 的 `start.py` 改用共用的 `branch_worktrees` 與 `worktree_add`，錯誤訊息文字不變。

### D5 預設值與設定檔

優先序：命令列 → `~/.config/wk-workflow/agent-start.json` → 內建。檔案不存在等於空設定；JSON 壞掉就停止並指出檔案。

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

- 內建：effort `medium`；claude `opus`；codex `gpt-6.2-sol`；agy `gemini-4-hydrogen-<effort>`。`pi` 沒有內建 model，未提供時停止並說明要設定哪個值。
- `agy` 的 model ID 內含 effort（`agy models` 列出 `gemini-4-hydrogen-low|medium|high|xhigh`），所以內建預設跟著 effort 組出 ID，
  `--agent agy --effort high` 得到 `gemini-4-hydrogen-high`。使用者自己給 `--model` 或在設定檔寫 model 時原樣使用，不改寫。
- `pi` 的命令列寫法是 `--model <provider>/<model>`，與 handoff 的 override 格式一致。
- 用 JSON 而不是 `roles.yaml` 的格式：標準函式庫可直接讀取並驗證，也不必把 `kvfile` 搬進共用套件。

### D6 啟動方式

- session 名稱：`<agent> - <短名>`；沒有 branch 時用目標目錄的名稱。
- 決定 host（`hosts.detect` 是純函式，輸入環境變數）：
  1. 有 `--host`：用它（不是三個之一就停止）。
  2. 否則 `sys.stdin.isatty() and sys.stdout.isatty()`：不用 host，原地啟動。
  3. 否則依序看 `HC_TERMINAL_ID` → `herdr-app`；`HERDR_ENV=1` 且有 `HERDR_PANE_ID` → `herdr`；`CHIRP_SESSION_ID` → `xirp`；都沒有 → 無 host。
- 原地啟動：`os.chdir(dir)` 後 `os.execvp(argv[0], argv)`，`--prompt` 經 `Launch.prompt` 進指令列。
- 經 host 開啟（都取得焦點，因為是使用者手動開的；成功後印出目錄並以 0 結束）：

| host | 動作 | prompt |
|---|---|---|
| `herdr-app` | `herdr-app do space.new --name <名稱> --folder <dir> --tab <名稱> --argv <JSON argv>` | 有就加 `--task <prompt>`，並設 `task_follows` |
| `herdr` | `herdr tab create --cwd <dir> --label <名稱>` 取得 pane，再 `herdr agent start <名稱> --kind <agent> --pane <pane> -- <argv[1:]>`；`HERDR_SESSION` 有值時帶 `--session` | 有就再 `herdr agent prompt <pane> <prompt>` |
| `xirp` | 與 handoff 相同的 `xirp api send session:create`（`projectId`、`placement: {kind: directory, path}`、`customName`、`goal`、`agent`），前景開啟 | 必填，作為 `goal` |

- 無 host：印出 `cd <dir> && <指令列>`，以 1 結束。worktree 與 branch 保留。
- `xirp` 的限制在動 Git 之前檢查：沒有非空白的 `--prompt`、agent 是 `agy`（Xirp 不支援，與 handoff 相同）、repo 沒有登記為 Xirp project，都停止。
- 在 `exec` 或呼叫 host 之前完成所有檢查（agent 名稱、model、effort、host、prompt、branch、worktree），任何一項失敗都不啟動 agent。
- 這一層只做「開一個 agent」。送達確認、防重送、`loop.yaml` 紀錄、傳後續訊息、關閉 session 仍是 handoff `hosts/` 的事，下一個 change 再合併。

### D7 安裝

- `scripts/agent/install.sh`：`agent_runtime/` 整個換新到 `~/.config/wk-workflow/agent/agent_runtime/`，`agent-start` 到 `~/.local/bin`。可重複執行。
- `scripts/handoff/install.sh` 先呼叫它。`handoff-shim` 把共用套件的位置放進 `sys.path`：從 repo 執行時是 `../agent`，
  安裝後是 `~/.config/wk-workflow/agent`。
- 升級：重跑 `bash scripts/handoff/install.sh` 即可，兩個套件一起更新。

### D8 TDD 策略與測試邊界

- 新測試放 `tests/agent/`，入口 `python3 -I -B tests/agent/test_all.py [name...]`，寫法比照 `tests/handoff/`。
- 單元：`branch.resolve` 與 worktree 路徑計算、`agents` 的四個 `argv`、`settings` 的優先序。
- 黑箱（暫存 Git repo，假 CLI 放在 `PATH`）：`agent-start` 的每個 spec 情境。假 `claude`／`codex`／`pi`／`agy` 把收到的
  參數與工作目錄寫到檔案；假 `herdr-app`、`herdr`、`xirp` 記錄收到的參數（可沿用 `tests/handoff/fakes/` 的寫法）。
  「有終端機」的情境用標準函式庫 `pty` 執行；`hosts.detect` 以單元測試涵蓋每種環境變數組合。
- 搬移類 task 不寫新測試：`python3 -I -B tests/handoff/test_all.py` 在搬移後不改斷言仍通過即為證據；
  需要調整的只有測試的路徑設定（`handoffcases.py` 的 `sys.path`、複製 runtime 目錄的案例）。
- 真的 agent 與 Herdr app 不進自動測試，以 tasks 的手動驗收步驟確認一次。

## Risks / Trade-offs

- **搬移影響約 20 個 handoff 檔** → 分三步搬（`proc`、`git`、`agents`），每步後跑完整 handoff 測試。
- **已安裝的 handoff 沒重裝就升級 repo** → 入口找不到 `agent_runtime` 而失敗；`handoff-shim` 在找不到時說明要重跑安裝程式。
- **`handoff-route` 是 Stop hook，匯入失敗不能擋住 agent** → 維持現有行為：route 入口吞掉例外並以 0 結束。
- **三個 host 各有兩份開啟程式**（handoff 的 `hosts/` 與共用的 `hosts/`）→ 使用者已接受的過渡狀態；共用那份只含開啟動作，
  下一個 change 讓 handoff 改用它並刪除重複。期間 host CLI 的介面若改變，兩邊都要改。
- **在 host 的終端機分頁裡想另開分頁** → 預設是原地啟動，要另開時加 `--host`。
- **herdr 的 tab 開在哪個 workspace** → 共用層只用 `tab create --cwd`，不重現 handoff「掛在 repo workspace 下」的分組；需要時下一個 change 一併處理。
- **在目前目錄 `git switch`** 會改變使用者的 checkout → 這是使用者指定的行為；有衝突時 Git 自己會拒絕。
- **`--worktree` 的選填值** 可能吃掉後面的 branch → 文件與 `--help` 寫明用 `--worktree=DIR`。

## Migration Plan

1. 合併後在本機執行 `bash scripts/handoff/install.sh`（沒有進行中的迴圈時）。
2. 回退：`git revert` 後重跑同一支安裝程式；`~/.config/wk-workflow/agent/` 與 `~/.local/bin/agent-start` 可手動刪除。

## Open Questions


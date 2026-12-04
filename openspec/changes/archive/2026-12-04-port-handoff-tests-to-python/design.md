# Design

## Context

動機見 proposal.md。影響做法的現況：

- **區段與案例數**（2026-12-04 逐區段單獨執行，全數通過）：kv 13、write 18、skill 1、install 34、route 76、notify 42、
  mixed 8、start 36、finish 47、doctor 64、herdr 61、happ 45、hookinstall 27、cleanup 43、pi 120、design 56，共 691；
  `unit` 219（已是 Python）。逐區段單獨執行合計約 570 秒；`tests/test_agent_handoff.sh` 平行執行約 125–250 秒。
- **案例的識別**：每個案例輸出一行 `  ok   <描述>` 或 `  FAIL <描述>`，由 `check`／`ok`／`bad` 印出。描述不唯一，
  至少 3 個描述在不同位置重複出現（例如 `pass with trigger ask only notifies the user`）。
- **`lib.sh`**（250 行）在 source 時：建立 `$tmp`、以 wrapper 固定 `python3`（避開 pyenv shim 的啟動成本）、
  建好測試用 HOME（`hook_home`）、產生兩個 Bash 假程式（`$GITSHIM/git` 注入分支競態、`$PYSHIM/python3` 模擬不可用的 Python），
  並定義約 50 個 helper：建 repo／loop／project（`new_repo`、`new_loop`、`new_project`、`herdr_project`、`happ_project`、
  `design_project`）、執行入口（`route_in`、`start_in`、`finish_in`、`role_in`、`doctor_in`、`hclean`、`dstart`、`hw`）、
  讀假 CLI 的狀態（`msgs`、`notes`、`herdr_calls`、`happ_do` 等）、Python 可用性（`nopy_path`、`py_unusable`）。
- **入口的呼叫**：各 helper 以 `cd <dir> && <env> "$ROOT/scripts/handoff/handoff-<cmd>" ... </dev/null` 直接執行入口
  （bash 的 `handoff-shim` 經 symlink），`hw` 執行 `template/common/skills/agent-handoff/scripts/handoff-write`。
  `lset`、`pf`、`mode_of` 以 `python3 -I -B -c` 呼叫 runtime 函式。
- **斷言寫法**：`grep -q`（BRE）320 處、`grep -qF` 98、`grep -c` 37、`jq -r`／`-e`／`-c`／`-n` 共 71、`diff` 13、`cmp` 13、
  `grep -qE` 10、`grep -qx` 9，其餘為 `[[ ... ]]` 字串與數值比較、exit code。
- **`unit/`**：19 個檔，由 `unit/run.py` 把 `scripts/handoff` 放進 `sys.path` 後執行。`loopfixture.Fixture.bash()` 以
  `bash -c 'source lib.sh; ...'` 呼叫 lib.sh helper 建 loop，用在 6 個檔共 21 處。
- **假 CLI**：`fakes/` 的 `xirp`、`herdr`、`herdr-app`、`hc` 用 jq；`notify.py` 是 Python。
- **既有不穩定**：`HANDOFF_TEST_JOBS=8` 平行執行時，`start` 區段的
  `a reused reviewer's round 1 message names the loop round, the report directory and the handoff writer` 曾失敗一次；
  單獨執行該區段通過。
- **前例**：`port-notify-test-sh-to-python` 以「一個原案例一個方法、docstring 為原描述、`coverage.md` 對照、逐檔因果檢查」
  搬移 224 個案例，`tests/notify/shellcases.py` 有 BRE 翻譯的 `grep()`。

## Goals / Non-Goals

**Goals:**

- 逐一對照 691 個案例，移植的方法驗證原有行為，D7 的審查例外保留對照列。`unit` 的 219 個案例照常通過，完成後刪除 Bash 區段與入口。
- 入口與 `handoff-write` 的呼叫集中在一處，讓 `handoff-python-entrypoints` 只改那一處。

**Non-Goals:**

- 不合併、拆分或新增案例；不修正既有的不穩定案例（記錄於 Risks）。
- 不與 `tests/notify/` 共用 helper 或執行器（見 D5、D2）。

## Decisions

### D1. 移植的方法逐一對應原案例，docstring 第一行是原描述

- 檔案：區段 `<s>` 改寫到 `tests/handoff/test_<s>_cases.py`（`_cases` 後綴避免與搬上來的 `test_route.py` 等撞名）。
- 方法名稱：`test_<s>_<nn>`，`nn` 是該案例在該區段輸出中的順序（01 起）；docstring 第一行是原 `ok` 行的完整描述。
  描述重複的案例因順序不同而各有方法。
- 同形狀的連續案例可以用表格產生方法（`setattr` 逐列建立），每列仍是獨立方法並帶自己的 docstring；不用 `subTest`，
  因為通過的 `subTest` 不出現在 `-v` 輸出。
- 原本在同一段 Bash 裡依序累積狀態的案例（後一個 `check` 依賴前一步建立的 repo 或 loop），放在同一個類別，
  共用狀態在 `setUpClass` 建立，方法照原順序執行（方法名稱的順序編號保證字母序等於原順序）。原區段失敗時印出的診斷
  （`|| { printf ... }`）改成斷言的 `msg`。

### D2. `lib.sh` → `tests/handoff/handoffcases.py`

- 匯入時把 `scripts/handoff` 放進 `sys.path`，定義 `ROOT`、`SKILL`、`WRITE`、`FAKES`。每個測試檔第一個 import 是它，
  因此 `python3 -I -B -m unittest discover -s tests/handoff` 也能直接執行。
- `Sandbox` 類別取代 source 時的副作用：建立暫存目錄（`close()` 刪除）、python3 wrapper、測試 HOME、`git` 與 `python3`
  兩個假程式（內容照搬原本的 Bash，它們是假 CLI）。每個測試類別各自建立一個 Sandbox，相當於原本每個區段一個 `$tmp`。
- helper 同名搬成 Sandbox 的方法，參數與環境變數照舊：`new_repo`、`new_loop`、`new_project`、`fresh_state`、`use_project`、
  `route_in`、`start_in`、`finish_in`、`role_in`、`doctor_in`、`hclean`、`dstart`、`hw`、`pf`、`nopy_path`、`py_unusable` 等。
  `cat file 2>/dev/null` 類的讀取回傳空字串；`jq` 讀取改為 `json` 後取同一個值（D3）。
- **入口集中**：所有入口呼叫經 `entry(cmd)`（回傳 `scripts/handoff/handoff-<cmd>` 的路徑）與 `run_entry(cmd, cwd, args, env)`；
  `handoff-write` 經 `run_write()`。`handoff-python-entrypoints` 只改這兩個函式。
- 子行程照原本的 `</dev/null`、`2>&1` 或丟棄 stderr，輸出以 UTF-8 文字讀取並和 `$(...)` 一樣去掉結尾換行。
- `loopfixture.Fixture.bash()` 改為直接呼叫 Sandbox 的方法；21 處呼叫端改成對應的 Python 呼叫，回傳值照舊。
- BRE 翻譯的 `grep()` 從 `tests/notify/shellcases.py` 複製需要的部分。兩個 feature 的測試互不 import，
  讓各自能單獨搬動；等第三個 feature 也需要時再抽共用模組。

### D3. 斷言的對應

| Bash | Python |
|---|---|
| `<cond>; check "<desc>"` | 方法內 `self.assertTrue(<cond>, msg)` 或更精確的 `assertEqual`／`assertIn` |
| `grep -q '<BRE>'` | `self.assertTrue(grep(text, pattern))`；逐行、BRE，翻譯同 notify 的 `bre()` |
| `grep -qF`、`-qx`、`-qxF`、`-qE`、`-qi`、`-v`、`-o` | `grep()` 的 `fixed`／`line`／`extended`／`ignore_case`／`invert`／`only` 參數 |
| `grep -c` | `len(grep(...))` |
| `jq -r/-e/-c '<filter>'` | `json.load` 後以 Python 取同一個值；逐一翻譯，保留缺欄位、`null`、空字串的差別與 `//` 的語意 |
| `jq -n ...`（產生 fixture） | `json.dumps` 產生同一份 JSON |
| `diff`／`cmp` | 文字／位元組內容 `assertEqual` |
| `[[ "$rc" == 0 ]]`、`(( n == 3 ))` | `assertEqual(rc, 0)`、`assertEqual(n, 3)` |

非字面的 BRE 與每個 jq filter，在 `coverage.md` 備註欄並列原寫法與 Python 寫法，供審查核對。

### D4. `unit/` 搬到 `tests/handoff/`

`git mv tests/handoff/unit/*.py tests/handoff/`（`run.py` 除外，刪除）。各檔把匯入 `handoff_runtime` 前加上
`import handoffcases`。原 `run.py` 的「以 docstring 或 subTest 訊息逐案例印出」由 `test_all.py` 的逐單元輸出取代；
`-v` 仍顯示每個方法。

### D5. 入口 `tests/handoff/test_all.py`

- 以 `tests/notify/test_all.py` 為藍本複製：discover `tests/handoff`，有自己 `setUpClass` 的類別為一個執行單元、其餘
  每個方法一個單元，平行執行，每單元一行 `ok`／`skip`／`FAIL`，失敗時印出該單元完整輸出，任何失敗 exit 1。
  執行邏輯包在 `main()`，只在 `__main__` 執行，被 discover 載入時不做事。
- 平行數用 `HANDOFF_TEST_JOBS`（預設 CPU 數、最多 8），沿用原名，`tests/run_all.sh` 既有的 `HANDOFF_TEST_JOBS=4` 照樣生效。
- 參數 `[section...]`：`<s>` 只跑 `test_<s>_cases.py`；`unit` 跑不以 `_cases` 結尾的 `test_*.py`；不認得的名稱列出可用名稱並 exit 2。
  沒有參數時全部執行。
- 慢的模組排前面（實作時依量測填 `SLOW`，起點是 pi、herdr、design、finish、happ）。
- 與 notify 的執行器共用程式碼：不做（同 D2 的理由）；兩份約 60 行。

### D6. 移除與周邊

- 刪除 `tests/test_agent_handoff.sh`、`tests/handoff/*.sh`、`tests/handoff/unit/`。
- `tests/run_all.sh`：`SLOW` 的 `test_agent_handoff.sh` 換成 `handoff/test_all.py`，更新說明 `HANDOFF_TEST_JOBS` 的註解。
- `tests/run_handoff_linux.sh`：容器內執行 `python3 -I -B tests/handoff/test_all.py`，計數改數新的 `ok`／`FAIL` 行。
- 文件：proposal 所列五份；`docs/test-suite-performance.md` 是歷史量測紀錄，只改指向 `lib.sh` 的連結與現行指令，量測數字不動。

### D7. TDD 與驗證

這是把已通過的斷言從 Bash 搬到 Python，沒有一般意義的 Red（同 notify 前例）：

- **基準**：改寫前逐區段單獨執行（`HANDOFF_TEST_RUNNER=1 bash tests/handoff/<s>.sh`），把完整輸出存成
  `openspec/changes/port-handoff-tests-to-python/baseline.txt`，691 個 `ok` 行為對照來源。
- 每個移植方法在現有程式上應直接通過。失敗時先查明原因，維持安全性與功能性斷言。
- 審查若發現移植差異只出現在極端、少見的情況，且不涉及安全性或功能性行為，先刪除該方法。
  在 `coverage.md` 標為「暫時刪除」並寫明原因及原 Bash 位置，在 `tasks.md` 驗證紀錄列出清單，待需求調整時補回。已修好且通過的案例保留。
- **因果檢查**：每個 `*_cases.py` 至少一次，暫時改壞它所測的條件（例如 runtime 訊息的一個字、loop.yaml 的一個欄位、
  假 CLI 的一個回應），確認相應方法失敗後還原；結果記在 `coverage.md`。
- **完整性檢查**（task 內的一段 Python）：基準的 691 行描述（依區段、順序、可重複）、`coverage.md` 的對應列、
  `python3 -I -B -m unittest discover -s tests/handoff -v` 的輸出逐筆對應。691 列等於有唯一方法 ID、docstring 相符且通過的列，
  加上標記「暫時刪除」且填有原因及原 Bash 位置的列。另確認原 `unit` 的方法數不少於搬移前。
- 不新增測試。`test_all.py` 的區段參數、`run_all.sh` 與 `run_handoff_linux.sh` 的修改以實際執行驗收。

**測試邊界**：全部使用暫存目錄、暫存 HOME 與 `fakes/`，不呼叫真的 xirp、herdr、Pi、Claude Code、Codex 或 Telegram，
不讀寫開發者的設定。

## Risks / Trade-offs

- [BRE／jq 翻譯讓斷言變鬆或變嚴] → `coverage.md` 逐一並列，審查核對；逐檔因果檢查抓出變鬆的斷言。
- [原本依序累積狀態的案例，拆成方法後順序或共用狀態出錯] → D1 的同類別、`setUpClass`、順序編號；完整性檢查確認各列的執行結果或暫時刪除紀錄。
- [既有不穩定案例在高平行度下失敗] → 不在本 change 修正；若搬移後仍出現，記錄重現條件交給使用者決定。
- [執行時間變長] → 逐單元平行執行；明顯變慢時改用 `setUpClass` 共用 fixture，不刪減案例。
- [兩份平行執行器與 BRE helper 重複] → 接受；第三個 feature 需要時再抽共用模組。

## Migration Plan

純測試搬移，無資料遷移。開發者改用新指令；回滾以 `git revert`。

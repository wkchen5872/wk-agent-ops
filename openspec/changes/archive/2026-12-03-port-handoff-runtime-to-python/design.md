# Design

## Context

動機見 proposal.md 的 Why。以下是決定做法的現況與限制。

- Runtime 由 `scripts/handoff/lib/handoff.sh`（1633 行）與七個入口組成：`handoff-start`、`handoff-role`、`handoff-finish`、`handoff-cleanup`、`handoff-doctor`、`handoff-route`、`handoff-pi-trust`。入口先找同目錄的 `lib/handoff.sh`，找不到再用 `~/.config/wk-workflow/handoff/lib/handoff.sh`。
- 入口的呼叫方式是固定的。`scripts/handoff/install.sh` 把 Stop hook 註冊為 `bash "$HOME/.config/wk-workflow/handoff/handoff-route"`；Pi trigger `wk-handoff.ts` 以 `bash` 執行 `handoff-route`（payload 走 stdin）與 `handoff-pi-trust`（只有 exit 0 代表信任，其餘交回 Pi 自己的信任流程）。
- `handoff-route` 先讀 stdin 的 hook payload，以 `cwd`、`CLAUDE_PROJECT_DIR`、`PWD` 的順序決定目錄，再以 `( route ) & disown` 轉到背景，最後一律 `exit 0`。`--foreground` 與 `HANDOFF_ROUTE_WAIT=1` 改為同步執行，也一律 `exit 0`。
- 設定檔是兩層 `key: value` 格式。讀取器 `kv.sh` 只有一份，放在 `agent-handoff` Skill，會複製到每個目標專案；寫入器 `kv_set` 在 runtime，用 `awk -v` 傳值，而 `awk -v` 會解讀反斜線跳脫字元（已驗證 `x\ty` 被寫成真的 tab）。
- 測試入口是 `bash tests/test_agent_handoff.sh`，共 16 個區段、611 個案例，macOS 與 Debian trixie 都全數通過。大部分是黑箱測試：執行真實入口，把 `tests/handoff/fakes/` 的假 CLI 放在 `PATH` 前面。依賴舊 lib 內部的讀取端有：`harness.sh` 整段、`pi.sh` 5 處、`start.sh:127`、`install.sh` 4 處（`new_rt` fixture、`ho_render`、`ho_apply_override`、`ho_retool`），以及共用 helper `lset`（`kv_set`）與 `pf`（`ho_preflight`）。另有故障注入案例靠 `PATH` 上的假 `mv`（`lib.sh` 的 `MVSHIM`）與假 `mkdir` 製造寫入失敗，分布在 `finish.sh`、`herdr.sh`、`pi.sh`。
- `hookinstall`、`mixed`、`pi` 會實際執行安裝到暫存 HOME 的入口，所以任何入口改為 shim 時，installer 必須同時安裝 package。
- 這台 Mac 的 `/usr/bin/python3` 是 Xcode Command Line Tools 附的 3.9.6，是 macOS 上不另外安裝就有的版本。

## Goals / Non-Goals

**Goals:**

- 設定在讀取時解析成有型別的物件，下游不再重讀檔案或重複驗證。
- host 與 harness 各由一張註冊表挑選實作，新增一個 host 或 harness 只需新增一個實作並登記。
- route 的決策是純函式，不靠假 CLI 就能測。
- 不可用 Python 的情況在 shim 就被攔下，Stop hook 仍然永遠不阻擋 agent。
- branch 上每個 task 結束時，開發版與安裝版的入口都能執行，完整測試全部通過。

**Non-Goals:**

- 不改任何使用者可觀察的行為，例外只有 specs 定義的 Python 檢查、D5 記錄的寫入差異，以及 D9 之後記錄的兩項差異（複本保留來源權限、輪數只接受整數常數）。
- 不修正 proposal 列為範圍外的兩個重送缺口。
- 不支援迴圈進行中升級，也不以自動測試驗證回退。
- 不改 `handoff-write`、`kv.sh`、`wk-handoff.ts` 與假 CLI。
- 不新增 lint 規則；只移植既有的「harness 名稱只出現在 harness 層」檢查。
- 不支援 Windows。

## Decisions

### D1. Python 3.9、只用標準函式庫

最低版本跟著 macOS Command Line Tools 的 3.9.6。程式只用 3.9 有的功能：`from __future__ import annotations`、`dataclasses`、`enum`、`typing.Protocol`、`json`、`subprocess`。不用 `match`（3.10）與 `tomllib`（3.11）。

替代方案：要求 3.11 可以用 `tomllib` 與 `match`，但 macOS 使用者得另外安裝 Python，因此不採用。使用 PyYAML 需要 `pip install`，失去目前免安裝的特性，也不採用。

### D2. 單一 bash shim，依名稱分派

`scripts/handoff/handoff-shim` 是唯一的 bash 入口程式。已移植的入口是指向它的 symlink；`install.sh` 照舊以 `install -m 0755` 安裝到原位置，`install` 會複製 symlink 的目標內容（macOS 已驗證；GNU coreutils 9.12 由設計審查 `codex-handoff-python-r01` 驗證）。shim 依 `basename "$0"` 決定子指令。

**Python 是否可用。** shim 執行 `python3 -I -B -c` 印出版本。exit 0、印出可解析的版本且至少 3.9，才算可用；`python3` 不存在、exit 非零、沒有輸出或版本過舊，都算不可用。shim 不為卡住的 `python3` 設計逾時（見 Risks）。

**各入口在 Python 不可用時的結果。**

| 入口 | 結果 |
|---|---|
| `handoff-route`（hook 模式） | 前景只讀 payload，然後把同步模式的同一段程式（檢查 Python、啟動 runtime）整段放到背景執行，前景一律 `exit 0`。背景工作照現在的寫法把 stdin、stdout、stderr 都導向 `/dev/null`，所以擷取輸出的呼叫端不會等它結束，agent 也不等待檢查或啟動。 |
| `handoff-route --foreground`、`HANDOFF_ROUTE_WAIT=1` | 同步檢查；不可用或 Python 啟動失敗都以 `exit 0` 結束。 |
| `handoff-pi-trust` | `exit 1`，交回 Pi 自己的信任流程，與現在 lib 載入失敗時相同。 |
| `handoff-doctor`、`handoff-start`、`handoff-role`、`handoff-finish` | 印出一行 `fail base`，說明需要 Python 3.9 以上與實際找到的情況，`exit 1`。 |
| `handoff-cleanup` | 印出相同說明到 stderr，`exit 1`。 |

三種 route 模式在 Python 不可用時都不讀也不寫 `.routed`、`.notified`、`routing.log` 或任何交件單，等同 hook 沒有執行。之後 Python 可用時，下一次 hook 依既有規則選取與派送。

替代方案：入口直接寫成 `#!/usr/bin/env python3` 的 Python 檔。Stop hook 與 Pi trigger 都以 `bash <檔案>` 呼叫，而且 Python 不可用時必須由不依賴 Python 的程式回應，所以不採用。七個獨立 shim 會有七份相同的版本檢查，也不採用。

### D3. 以 `python3 -I -B` 執行，只把 runtime 目錄放進 `sys.path`

shim 執行 `python3 -I -B -c '<插入 runtime 目錄到 sys.path，呼叫 handoff_runtime.cli.main>' "$rt" "$cmd" "$@"`。

- `-I`：指令都在 agent 可寫入的 worktree 裡執行。`-I` 讓工作目錄、使用者 site-packages 與 `PYTHON*` 環境變數都不影響匯入。已在 3.9.6 驗證：加 `-I` 時，工作目錄中預先放好的 `json.py` 不會被匯入；不加時會被匯入。
- `-B`：不寫 `__pycache__`。已驗證只加 `-I` 時，3.11.5 會在 package 目錄寫出 `__pycache__`（3.9.6 不會）；加上 `-B` 後兩者都不寫。doctor 因此維持唯讀，從 repo 執行測試也不會留下檔案。`unit` 區段同樣以 `-I -B` 執行。

### D4. 設定只解析一次

`model.py` 定義資料形狀：

- `Role`：implement、review、finish 三個值，各自對應 loop.yaml 的鍵（implementer、reviewer、finish）與範本 section（`*_template`）。取代 `ho_role_tsec`、`ho_role_key` 這類字串轉換。
- `RoleTemplate`：harness、model、effort、name、prompt、host、worktree 模式、trigger，以及只有部分 harness 用到的 profile、provider、billing。
- `Loop`：change、max_rounds、finish trigger，以及每個角色的狀態（session、worktree、native_session、pending_prompt、pi_settings 與各 host 自己的鍵）。
- `Record`：role、status、verdict、head、round、report、note 與 agent 區塊。

讀 `roles.yaml`、`loop.yaml` 與交件單時就轉成這些物件。現在的 `ho_template_check` 與 `ho_harness_template_check` 變成 parser，驗證失敗時拋出的錯誤訊息與現在逐字相同。`Loop` 的寫入經過 `kvfile`，保留檔案原本的行序與註解。

替代方案：先逐字翻譯 bash，再另外重構。這會讓 122 處 `kv_get` 的寫法在 Python 裡再活一輪，之後還要再改一次，因此不採用。

### D5. `kvfile` 的讀取規則與 `kv.sh` 逐條相同

讀取規則照 `kv.sh` 的實作：

- 只看兩層。整行 `#` 註解與空行略過。
- 鍵是第一個 `:` 之前的文字。值是第一個 `:` 之後的全部內容，去掉開頭至多一個空格，所以 `key:value` 也能讀。
- 去掉一對外層雙引號。
- 鍵存在但值為空，與鍵不存在是兩種結果。`kv_get` 前者 exit 0 印出空字串，後者 exit 1；Python 以空字串與 `None` 區分。
- 同一層出現重複的鍵時取第一筆。
- 頂層的鍵若值為空，其後縮排的行屬於這個 section。

寫入規則照 `kv_set`：更新既有鍵時保留其他行的位置，沒有該鍵就新增，沒有該 section 就在檔尾新增。有一處刻意的差異：Python 照字面寫入值，不像 `awk -v` 會把 `\t`、`\n` 等反斜線序列轉成控制字元。目前寫進 loop.yaml 的值是 session ID、路徑與旗標，正常情況下不含反斜線。

既有檔案照檔案內容讀取，結果與 `kv_get` 相同；舊 writer 已經轉換過的值不嘗試復原。對齊用的 fixture 在刪除舊 lib 前由 `kv_set` 實際產生並提交，包含一個由字面 `\n` 寫出的檔案。

### D6. Host 註冊表與明確的送達結果

`hosts` 定義 `Host` Protocol，有五個操作：open、message、exists、close、close_role。`xirp`、`herdr`、`herdr-app` 各是一個實作，由 `HOSTS` 註冊表依 `loop.yaml` 的 host 欄位挑選。

open 與 message 都回傳送達結果 `Delivery`，值為 CONFIRMED、UNCONFIRMED 或 FAILED，FAILED 帶原因。這取代現在 exit code 0/2/1 加上全域 `HO_HOST_CODE` 的作法；open 另外回傳新 session 的識別。以下現行機制照原樣移植，行為由既有測試守住：

- 新開 session 後首則 prompt 尚未確認時的 `pending_prompt`（`herdr.sh`、`happ.sh`）。
- 未確認送達的保存與防重送（`ho_unconfirmed_keep`、`_file`、`_guard`，`herdr.sh`、`happ.sh`），放在與 host 無關的共用模組。
- finish 對同一張 blocked 交件單的重試保護（`finish.sh`、`herdr.sh`、`happ.sh`）。

`herdr-app` 的 close_role 明確拋出「不支援」錯誤，訊息與現在相同，保留 `docs/agent-handoff/hosts.md` 記載的已知限制。

### D7. Harness 註冊表，Pi 專用的 hook 有預設實作

`harness` 定義 `Harness` 基底：argv、prompt 中呼叫 skill 的寫法、工具名稱、Xirp 的 effort 鍵、範本規則、doctor 檢查。Pi 專用的 hook（prepare_worktree、ready、worktree_error、record_check、owned_files、cleanup_files）在基底中是空實作，claude 與 codex 不用寫。Pi 的實作放在 `pi.py`。override 字串（`claude:<model>:<effort>`、`pi:<provider>/<model>:<effort>:<billing>`）在這一層解析成欄位。

### D8. Worktree 位置規則獨立出來

`ho_harness_role_change_files` 中計算角色在哪個 worktree、哪個 commit 開啟的部分（目前第 308 到 320 行），以及 `ho_finish_worktree`，搬到 `worktree.py` 成為 `placement(loop, role, mode, record_state)`，回傳路徑與 commit。Pi 只回答「這個 worktree 能不能用」。

### D9. route 先決策，後執行

Python 從 stdin 讀 payload，以 `json` 取出 `cwd` 與 `session_id`，規則與現在的 `jq -r '.cwd // empty'` 加上 bash 的 `${cwd:-…}` 相同：payload 是空的、無法解析，或欄位缺少、為 `null`、`false`、空字串時視為沒有值；`cwd` 沒有值就依序改用 `CLAUDE_PROJECT_DIR` 與 `PWD`。有效的 `cwd` 字串優先。

`route.decide(record, loop, facts)` 是純函式。facts 是事先收集的 repo 事實：HEAD 是否吻合交件單、工作區是否乾淨、Pi 交件單是否與範本相符。回傳下一步：停下等使用者（附原因）、交給審查者、交給實作者、開啟收尾，或收尾完成。指令層再透過 host 執行該步，並依結果決定 delivered、stop 或 retry，寫入通知、`.routed`、`.notified` 與 `routing.log`。這三種結果的語意、寫入順序，以及 routing log 與通知中的 session 身分規則（含 `CHIRP_SESSION_ID` 的使用條件）都與現在相同。

兩處刻意與 bash 不同：

- 輪數上限：`round` 與 `max_rounds` 只接受 bash 的整數常數，即前後空白、正負號、十進位、前導 0 的八進位與 `0x` 十六進位。其他值（例如 `1+1`、`2#10`、`abc`）回報為無效，並停止自動交接，等使用者修正。bash 的算術會求值運算式，遇到名稱則中止，這裡刻意收窄。
- loop.yaml 的權限：複製到審查或收尾 worktree 的 loop.yaml，以及 handoff-role 寫回的 loop.yaml，都沿用來源的權限（例如 0600）。bash 的 role 寫回產生 0644，這裡刻意更嚴格。目的地與來源是同一個檔案（同路徑、hard link 或 symlink）時，跟 `cp` 一樣拒絕複製，兩邊都不改動。

### D10. 錯誤處理、子程序與環境變數

- 內部以 `HandoffError` 回報錯誤。`cli.main` 統一攔截，以 `handoff-<cmd>: <訊息>` 印到 stderr 並以 1 結束。訊息文字是契約的一部分，測試會比對，所以逐字移植。
- 所有外部 CLI 都經由 `proc.run` 執行。測試替身仍是 `PATH` 上的假 CLI，因此不需要注入機制。
- Python 版讀取的環境變數與 bash 版相同：`HANDOFF_CREATE_WAIT`、`HANDOFF_NATIVE_WAIT`、`HANDOFF_NOTIFY`、`HANDOFF_ROUTE_WAIT`、`HANDOFF_SUBMIT_TIMEOUT_MS`、`HOME`、`CLAUDE_PROJECT_DIR`、`CHIRP_SESSION_ID`、`HERDR_ENV`、`HERDR_PANE_ID`、`HERDR_SESSION`、`HC_TERMINAL_ID`。刪除舊 lib 前，以 grep 從 bash 原始碼算出實際讀取的環境變數清單，逐一確認 Python 都有讀取，不靠人工列舉。

### D11. 測試讀取端的遷移

- `lset` 改用 Python 的 `kvfile` 寫入。`pf` 改為以 `python3 -I -B` 呼叫 `checks.preflight`。
- `install.sh` 的 fixture 拆成兩個用途。`new_rt` 改為安裝新版的 shim 與 package，代表「目前版本」；`rt_oldname` 不再借用 `new_rt`，自行建立含 `github-pr update` 的舊版 `lib/handoff.sh`，代表「舊版」。只測單一函式的 `ho_apply_override`、`ho_retool` 案例改寫為 `prompts` 與 harness 的單元測試。第 151 行依文件順序升級兩層 installer 的案例保留，它的 render 斷言在 installer 停止安裝舊 lib 的同一個 task 改為執行安裝位置的 Python runtime。`new_rt` 與 `rt_oldname` 複製或依賴 repo 內的舊 lib，所以在刪除 repo 內舊 lib 的 task 一起改。`start.sh:127` 與 `pi.sh` 的 `ho_template_check` 案例改寫為 `model` 的單元測試。
- 故障注入改寫為 Python 元件測試：在 process 內以 `unittest.mock` 讓 `os.replace` 或 `os.mkdir` 在原本相同的條件下失敗，包括目標路徑、來源、第幾次呼叫，以及來源內容包含特定文字。每個案例保留原本的復原斷言，並斷言注入確實在預期的那一次寫入觸發。

### D12. Installer 的安裝順序

- 在第一個入口改為 shim 之前，installer 就開始安裝 `handoff_runtime/`，同時照舊安裝 `lib/handoff.sh` 與 `lib/kv.sh`，讓尚未移植的 bash 入口與已移植的 shim 都能從安裝位置執行。已移植的入口是指向 shim 的 symlink，`install` 會安裝 shim 的內容，不需另外安裝 shim。
- 全部入口移植後，installer 依序執行三步：安裝 `handoff_runtime/`、安裝七個入口、移除 `lib/handoff.sh`、`lib/kv.sh` 與清空後的 `lib/`。
- 安裝中斷時，runtime 可能暫時無法執行。例如 GNU `install` 寫入失敗時會留下截斷的入口（設計審查 `codex-handoff-python-r02` 以 coreutils 9.12 實測）。保證的是重跑 installer 會收斂到與全新安裝相同的狀態，不保證中途可用；這也是升級須在沒有進行中迴圈時進行的原因。

### 模組與資料流

```
handoff-<cmd>（bash shim：找 runtime、檢查 Python、route 背景化）
  └─ handoff_runtime/cli.py：分派子指令、攔截 HandoffError
       └─ commands/：start、role、finish、cleanup、doctor、route、pi_trust（流程編排）
            ├─ route.py      decide()，純函式
            ├─ worktree.py   placement() 與 git worktree 建立、移動、移除
            ├─ checks.py     doctor 與 preflight 的檢查行
            ├─ prompts.py    範本渲染，輸入結構化狀態，輸出字串
            ├─ hosts/        Host Protocol、HOSTS、xirp、herdr、herdr_app、未確認送達
            └─ harness.py、pi.py   Harness 基底、HARNESSES、claude、codex、pi
                 ├─ model.py   Role、RoleTemplate、Loop、Record（解析與驗證）
                 │    └─ kvfile.py
                 └─ proc.py、git.py、notify.py（routing log 與通知）
```

依賴只往下。`model`、`kvfile`、`route`、`prompts` 不匯入 `proc`、`git` 或任何 host。host 與 harness 不匯入 `commands`。

## TDD 策略與測試邊界

**Spec 定義的行為變更先寫 Red。** `agent-handoff-doctor` 的情境先寫成黑箱案例，對尚未移植的 bash 入口執行並記錄預期的失敗。輔助設定有兩個：一個只連結必要指令、不含 `python3` 的 `PATH` 目錄；一個可設定的假 `python3`，由狀態檔決定版本探測的 exit code 與輸出、runtime 呼叫的 exit code、每次呼叫前的延遲秒數，並把每次呼叫的參數記到 log。doctor 的案例涵蓋缺少、exit 非零、exit 0 但沒有版本輸出、3.8 與可用版本。

- doctor：bash 版不會印出 Python 的 `fail base` 或 `ok base` 行，因此失敗。
- start：bash 版在 Python 不可用時仍會開啟 session，與規格不符，因此失敗。

**其他入口的 Python 檢查以同一張表測試。** `tests/handoff/doctor.sh` 維護一張「Python 不可用時各入口的結果」表，每移植一個入口就加入它的一列，預期值照 D2 的表格。這些列不是 spec 變更，而是 D2 的實作；新增時不要求 Red，改做條件式因果檢查：暫時拿掉 shim 的 Python 檢查，確認該列失敗後還原。每一列都斷言假 `python3` 的 log 只有版本探測、沒有 runtime 呼叫，所以拿掉檢查後 runtime 被啟動的差異一定看得到。

route 的行為斷言都在兩個同步模式進行，因為同步模式返回時背景沒有殘留工作，log 與檔案都已完整：Python 不可用時以 0 結束、沒有寫入 `.routed`、`.notified`、`routing.log`，且假 `python3` 的 log 只有版本探測；版本探測成功但 runtime 啟動失敗時，仍以 0 結束且不寫入。hook 模式執行的是同一段程式（D2），所以只另外驗證它立即返回。

**hook 立即返回以兩個計時案例守住。** 兩者都以擷取輸出的方式呼叫 hook 模式的 `handoff-route`，斷言在 2 秒內以 0 返回。
- 慢 `git`：讓背景工作中的 `git` 延遲 5 秒。移植 route 前先新增，對現行 bash 入口通過，移植後也必須通過。
- 慢 `python3`：讓假 `python3` 的每次呼叫（含版本探測）都延遲 5 秒。移植 route 時新增。因果檢查：暫時把版本探測移到背景之外，確認這個案例失敗後還原。

**移植是保留行為的重構。** 既有 611 個黑箱案例就是 characterization test。每次 Red/Green 迭代跑相關區段，task 邊界跑 `bash tests/test_agent_handoff.sh` 全部。不得放寬或刪除任何斷言。測試因 bash 的特殊行為失敗時（word splitting、`$(...)` 去尾換行、空值與未設定的差別），使用者看得到的就照樣重現；看不到的才調整實作，並記錄在本文件。只有 D12 規定的 installer 行為改變時，才更新 `hookinstall.sh` 第 12 行要求安裝舊 lib 的斷言。

**改寫的測試，案例數不減少。**

- 純單元測試放在 `tests/handoff/unit/test_*.py`，用標準函式庫的 `unittest`，涵蓋 `kvfile`、`model`、`route.decide`、harness 的純方法、`worktree.placement` 與 `prompts`。不啟動子程序，不設定 `PATH`。`route.decide` 的表格案例取自 `agent-handoff-routing` 的情境。
- 需要假 CLI 的白箱案例與故障注入案例改寫為 Python 元件測試（D11），在測試內把 `PATH` 指向假 CLI 後直接呼叫 Python 函式或指令的 `main`。
- `tests/test_agent_handoff.sh` 新增 `unit` 區段，以 `python3 -I -B` 執行上述測試，runner 明確把 `scripts/handoff` 加進 `sys.path`。`harness` 區段的案例全部搬完後刪除該區段。
- 「harness 名稱只出現在 harness 層」的結構檢查改為掃描 `handoff_runtime/`，排除 `harness.py` 與 `pi.py`。
- 改寫的測試一開始就是綠的，沒有 Red 可證明因果。依 agent-protocol §4.6 做條件式因果檢查：每個改寫的測試檔，暫時改掉一個預期值確認會失敗，再改回來。

**兩份 `key: value` 實作對齊。** `kv` 區段新增 fixture 測試：同一組檔案分別用 `kv.sh` 的 `kv_get` 與 Python 讀取，結果必須相同，涵蓋 D5 的每一條規則與舊 writer 產生的檔案；Python 寫出的檔案再用 `kv_get` 讀回，也必須得到原值，包含帶反斜線的值。

**平台與版本。** 新增 `tests/run_handoff_linux.sh`。它在 `debian:trixie-slim` 容器中以 root 安裝 git、jq、rsync、python3，建立一般使用者 `dev`，把 repo 複製到 `dev` 的家目錄並改為 `dev` 擁有，再以 `dev` 身分執行 `bash tests/test_agent_handoff.sh all`。腳本印出 `ok` 與 `FAIL` 行的數量，exit code 等於測試的 exit code。通過的判定是 exit 0、`FAIL` 為 0，而且 `ok` 數量不少於同一 commit 在 macOS 的數量。封存前在三個環境各跑一次：macOS、這個 Linux 容器，以及 macOS 上把 `/usr/bin/python3`（3.9.6）放在 `PATH` 最前面，用來證明 3.9 下限。

## Risks / Trade-offs

- [bash 的隱性行為在移植中遺失] → 611 個黑箱案例守住使用者可觀察的部分，每個入口移植完都要跑全部測試；刻意的差異只有 D5 的寫入，以及 D9 之後記錄的複本權限與輪數格式兩項。
- [兩份 `key: value` 實作逐漸不一致] → `kv` 區段的 fixture 測試在兩邊任一方改動時都會失敗。
- [故障注入改寫後沒有命中原本的失敗點] → D11 要求每個案例斷言注入在預期的那一次寫入觸發。
- [Stop hook 的 `PATH` 解析到另一個 `python3`] → 與現在依賴 `PATH` 上的 jq、git、xirp 是同一種風險；目前路由正常，表示 hook 環境的 `PATH` 是完整的。真的出問題時，再改由 installer 記錄 Python 的絕對路徑。
- [沒有 Command Line Tools 的 Mac，`/usr/bin/python3` 只是一個會跳出安裝提示並以非零結束的 stub] → shim 視為不可用；互動入口印出 `fail base`，安裝後即可使用。
- [`python3` 卡住不結束] → 不設計逾時。hook 模式的檢查在背景執行，agent 不會等待；互動入口會等待，由使用者中斷。這列為已知限制。
- [Python 3.9 已停止上游支援] → 下限跟著 macOS 內建版本；程式只用 3.9 的功能，在新版 Python 上也能執行。Apple 更新內建版本後再提高下限。
- [Stop hook 多了 Python 啟動時間] → shim 先轉到背景再檢查與啟動 Python，agent 不會等待。
- [兩個重送缺口照舊存在] → proposal 已列為範圍外，另案處理。
- [單一 Change 的 diff 很大] → 每個入口一組 task、一個 commit，每個 commit 都通過全部測試。

## Migration Plan

1. 全部工作在 `feature/port-handoff-runtime-to-python` 上完成。七個入口都改為 Python、`lib/handoff.sh` 刪除之後才合併，main 上不會出現一半 bash、一半 Python 的狀態。
2. branch 中途，已移植與未移植的入口並存，讀寫同一份 `loop.yaml`、交件單與 `routing.log`，不需要轉接層；installer 依 D12 同時安裝兩者需要的檔案。順序依依賴與風險排列：doctor 與 pi-trust（只讀）、cleanup、finish、start、role，最後是 route。
3. 使用者升級：在沒有進行中迴圈時重跑 `bash scripts/handoff/install.sh`。專案 installer 不需改動，也不需重跑。升級中斷時 runtime 可能暫時無法執行，直接重跑同一個指令即可恢復（D12）。
4. 回退（手動，不做自動測試）：`git revert` 合併 commit 後，在沒有進行中迴圈時重跑舊版 installer，它會重新安裝 `lib/handoff.sh` 與 bash 入口。舊版 installer 不知道 `~/.config/wk-workflow/handoff/handoff_runtime/`，這個目錄留著無害，可以手動刪除。

## Open Questions

- `commands/`、`hosts/` 內的檔案切分可以在實作時微調，前提是遵守上方的依賴方向。這不影響規格、做法或 task 的切分。

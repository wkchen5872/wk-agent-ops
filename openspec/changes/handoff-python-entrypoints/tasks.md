# Tasks

前置：`port-handoff-tests-to-python` 已封存並合併；開始前在本分支 rebase 到含該 change 的 `main`。

每個 task 依 `docs/agent-protocol.md` §4 執行：先寫測試並取得預期的 Red（記錄指令、測試名稱、exit code、失敗原因與輸出摘要），
再實作到 Green。測試指令縮寫：

- `T-SEC <s>`：`python3 -I -B tests/handoff/test_all.py <s>`
- `T-ALL`：`python3 -I -B tests/handoff/test_all.py`

## 1. Python 入口

- [x] 1.1 依 design D6 新增入口測試：以 `runpy` 執行 `scripts/handoff/handoff-shim`，patch `sys.version_info` 為 3.8，對 route、pi-trust、cleanup、start、doctor 各斷言現行的 exit code 與訊息；版本足夠時以實際入口執行 `handoff-doctor` 得到 `ok base python3 <版本>`。測試要求：在 bash 版入口上 Red（runpy 無法解析 bash），記錄 Red 證據。
- [x] 1.2 依 design D1 將 `handoff-shim` 改寫為 Python，symlink 不變；同步更新 `test_cli.py`（不再讀 `BOOT=`）與 `handoffcases.py`，移除 Python「不存在／探測失敗／沒有版本」的入口測試並在驗證紀錄列出被移除的方法。測試要求：1.1 Green；`T-ALL` 通過。
- [x] 1.3 依 design D2 實作 route 的 hook 模式背景執行，並新增保護測試：hook 模式前景在路由完成前 exit 0，之後 `.routed` 在等待上限內出現；payload 經背景子行程正確送達。測試要求：新測試先在 1.2 之前的提交上確認為綠（既有行為），實作後仍綠；`T-SEC route`、`T-SEC pi` 通過。

## 2. 安裝器

- [x] 2.1 依 design D6 新增測試：`python3` 不存在、版本 3.8 時執行 `install.sh` → exit 1、訊息含所需版本與實際情況、暫存 HOME 沒有新檔與 hook 變更。測試要求：Red（現行安裝器會照常安裝）。
- [x] 2.2 依 design D3 在 `install.sh` 開頭加入 Python 檢查。測試要求：2.1 Green；`T-SEC hookinstall`、`T-SEC install` 通過。
- [x] 2.3 依 design D6 修改／新增 hookinstall 測試：全新安裝三個宿主的 command 為 `python3 "<dir>/handoff-route"`；舊 `bash "<dir>/handoff-route"`（Codex 帶自訂 `statusMessage`、旁邊有無關 Stop hook）升級後各剩一筆 python3、其他欄位與無關 hook 不變；重跑冪等。測試要求：Red（現行註冊 bash，且會新增第二筆）。
- [x] 2.4 依 design D3 改 `HOOK_CMD` 並加入就地換掉舊 command 的 jq 函式。測試要求：2.3 Green；`T-SEC hookinstall`、`T-SEC doctor` 通過。

## 3. Pi trigger 與訊息

- [x] 3.1 修改 pi 測試的預期：trigger 以 `python3` 執行 `handoff-pi-trust` 與 `handoff-route`。測試要求：Red。
- [x] 3.2 依 design D4 修改 `pi/wk-handoff.ts`。測試要求：3.1 Green；`T-SEC pi` 通過。
- [x] 3.3 修改 route／design 測試中修復指令的預期為 `python3 ~/.config/wk-workflow/handoff/handoff-route --foreground`，再依 design D5 改 `route.py`、`design.py`。測試要求：先 Red 後 Green；`T-SEC route`、`T-SEC design` 通過。

## 4. 文件

- [x] 4.1 依 design D5 更新 `scripts/handoff/README.md`（入口、升級時重跑安裝器並在 Codex 重新信任、回滾步驟）與 `docs/agent-handoff/` 中提到 bash 入口、`handoff-shim` 或沒有 Python 時行為的段落。測試要求：`git grep -n "bash ~/.config/wk-workflow/handoff\|bash \\\"\$HOME_DIR" -- ':!openspec/changes'` 無結果；文件中的指令照寫可執行。

## 5. 整體驗證

- [x] 5.1 執行完整必要檢查。測試要求：`bash tests/run_all.sh` exit 0；`openspec validate handoff-python-entrypoints --strict` 通過；有 docker 時 `bash tests/run_handoff_linux.sh` exit 0，沒有時記錄未執行。
- [x] 5.2 以暫存 HOME 實際執行一次升級：先用 `main` 上的舊版 `install.sh` 安裝，再用本分支的 `install.sh` 安裝，檢查三個宿主的設定檔各只剩一筆 python3 handoff hook，並以 `HANDOFF_ROUTE_WAIT=1` 執行已安裝的 `handoff-route` 確認 exit 0。測試要求：結果記在本檔驗證紀錄。

## Workflow follow-up

- 依專案流程審查後，以 `openspec-commit` 封存並提交。
- 合併後在本機重跑 `bash scripts/handoff/install.sh`，於 Codex `/hooks` 重新信任「Agent 交接派送」，Pi 執行 `/reload`。

## 驗證紀錄

### 1.1 入口版本測試

- Red：`PYTHONPATH=tests/handoff python3 -B -m unittest test_cli.CliTest.test_entry_rejects_python_38_before_loading_runtime` exit 1。七個入口的 Bash 內容均無法被 `runpy` 解析，輸出 `SyntaxError: invalid syntax`，指向 `cmd="$(basename "$0")"`。
- 既有正常版本基線：`PYTHONPATH=tests/handoff python3 -B -m unittest test_doctor_cases.DoctorCases.test_doctor_24` exit 0，驗證實際 doctor 輸出 Python 版本。Red 測試的 Green 見 1.2。

### 1.2 Python 入口

- Green：重跑 1.1 的入口測試與 `test_doctor_24` 皆成功。首次 `python3 -I -B tests/handoff/test_all.py` exit 1，`test_herdr_26`、`test_herdr_40`、`test_route_25` 未派送；其受限 PATH 漏了測試指定的 Python。以同一組 fixture 補回該直譯器後重跑 exit 0，109 units、0 failed、0 skips。
- 為讓 1.2 的完整測試仍能通過，Python 入口同時維持了背景派送。1.3 另用可控的阻擋驗證前景與子行程順序及 payload。
- 移除 `test_doctor_cases.DoctorCases` 的 `test_doctor_{25,26,27,30,31,32,34,35,36,38,39,40,42,43,44,46,47,48,50,51,52,54,55,56}`，舊入口的缺少 Python、探測失敗及無版本回覆已由系統或安裝器接管。保留各入口過舊版本的 side-effect assertions，以及同步派送的 runtime 退出非零案例。
- 移除 `test_route_cases.RouteCases.test_route_51`，它刻意延遲 Bash 對外部 Python 的版本探測，該探測已不存在。保留 `test_route_50` 的慢 git 測試，1.3 另確認背景派送完成。前一 change 已封存的 coverage.md 保留當時的案例映射。

### 2.1 安裝器版本測試

- Red：`PYTHONPATH=tests/handoff python3 -B -m unittest test_hookinstall_cases.HookinstallCases.test_installer_requires_usable_python_before_writing_home` exit 1。兩個子案例（無 python3、3.8.18）都出現 `AssertionError: 0 != 1` 並輸出 `Installed handoff-start`。測試使用暫存 HOME 與限制過的 PATH，另檢查拒絕時 HOME 快照完全一致。Green 見 2.2。

### 2.2 安裝器拒絕不支援的 Python

- Green：`python3 -I -B tests/handoff/test_all.py hookinstall install` exit 0，2 units、0 failed，涵蓋 2.1 的兩個拒絕案例及暫存 HOME 無變更。 `bash -n scripts/handoff/install.sh` exit 0。

### 1.3 背景派送與工作目錄

- 既有行為基線：把新增的 `test_background_route_delivers_payload_after_hook_exits` 套到 `git archive 0215ec5` 的暫存 checkout，`python3 -B -m unittest test_route_cases.RouteCases.test_background_route_delivers_payload_after_hook_exits` exit 0。前景先回傳 0，解除 git 阻擋後才出現 `.routed`。128 KiB payload 的 cwd 決定實際派送目標。
- 回歸 Red：`PYTHONPATH=tests/handoff python3 -B -m unittest test_route_cases.RouteCases.test_foreground_without_payload_routes_actual_working_directory` exit 1，輸出 `AssertionError: False is not true`。直接以 Python 呼叫時，過期的 PWD 讓前景模式沒處理實際工作目錄的記錄。改以程序實際 cwd 作為最後 fallback。
- Green：同一指令加上背景案例兩項皆通過。`python3 -I -B tests/handoff/test_all.py route pi` exit 0，2 units、0 failed、0 skips。保留 `test_route_30` 缺少 Xirp 的條件，同時以測試指定的 Python 執行。

### 2.3 三個宿主的註冊測試

- Red：`PYTHONPATH=tests/handoff python3 -B -m unittest test_hookinstall_cases.HookinstallCases.test_installer_registers_python3_stop_hooks test_hookinstall_cases.HookinstallCases.test_installer_migrates_bash_stop_hooks_in_place` exit 1。2 tests、9 個子案例失敗。全新安裝與兩輪升級都留下 `bash`，預期是 `python3`。Codex fixture 另預置同路徑的 Python 註冊，驗證只留一筆並保留原自訂名稱。

### 3.1 Pi trigger 測試

- Red：`PYTHONPATH=tests/handoff python3 -B -m unittest test_pi_cases.PiTriggerCases.test_executes_trust_and_route_entries_with_python3` exit 1。假 Pi 的兩筆記錄分別為 `bash [handoff-pi-trust, cwd]` 與 `printf "%s" "$1" | bash "$2"`，兩者都應以 Python 執行入口。測試也比對 Stop JSON payload。

### 2.4 就地遷移 Stop hook

- Green：2.3 的兩項測試重跑通過。`python3 -I -B tests/handoff/test_all.py hookinstall doctor mixed` exit 0，3 units、0 failed。已確認普通升級、相同 Python 命令同時存在、保留設定欄位、Antigravity symlink 及通知混合安裝。重複的精確註冊以舊 handler 為準，其自訂資料一併保留。

### 3.2 Pi 透過 Python 執行入口

- Green：3.1 指令 exit 0；`python3 -I -B tests/handoff/test_all.py pi` exit 0，2 units、0 skips。已安裝 Pi 的 `dist/core/exec.d.ts` 中 `ExecOptions` 沒有 stdin 選項，因此保留 bash 管線承接 JSON，由 `python3` 執行路由。

### 3.3 修復訊息

- Red：`PYTHONPATH=tests/handoff python3 -B -m unittest test_route_cases.RouteCases.test_route_61 test_design_cases.DesignCases.test_design_15 test_design_cases.DesignCases.test_design_16` exit 1。失敗案為 `test_route_61` 及 `test_design_16`，通知與 stderr 皆寫 `bash ~/.config/wk-workflow/handoff/handoff-route --foreground`。
- Green：同一指令 exit 0，3 tests。`python3 -I -B tests/handoff/test_all.py route design` exit 0，2 units、0 failed。

### 4.1 文件與流程圖

- 文件檢查 Red：`git grep -n -F -e 'bash ~/.config/wk-workflow/handoff' -e 'bash \"$HOME_DIR' -- ':!openspec/changes'` exit 0，在 3 份文件找到 5 個舊命令。Green：同一指令 exit 1，無命中。
- 在暫存 HOME 實跑文件中的 `bash scripts/handoff/install.sh` 與 `python3 ~/.config/wk-workflow/handoff/handoff-route --foreground`，皆 exit 0，假宿主測試產生 `.routed`。用 `rsvg-convert` 轉譯並檢視 runtime 分層圖，更新文字在框內。

### 5.2 暫存 HOME 實際升級

- 以 `git archive main`（`a020e01951a5d9c3d2aded05149cb51b430d5ecb`）展開舊 checkout，從該根目錄執行 `bash scripts/handoff/install.sh`，exit 0。舊版基線的 `.claude/settings.json`、`.codex/hooks.json`、`.gemini/config/hooks.json` 各有一筆 Bash handoff Stop handler。
- 從 feature checkout（`6d4e9dfcc3fc1ad0ff6712358df417de52220801`）用同一個含空格的暫存 HOME 重跑，exit 0。逐一讀取三個 JSON 的 Stop handlers，各出現且僅出現一筆 `python3 "<HOME>/.config/wk-workflow/handoff/handoff-route"`。
- 以 `HANDOFF_ROUTE_WAIT=1 python3 "$HOME/.config/wk-workflow/handoff/handoff-route"` 對暫存迴圈送入 cwd payload，exit 0，產生 `.routed`，假宿主只建立一個 Session。依文件切回 Bash command 後重跑舊安裝器，三個檔案各恢復一筆 Bash hook，驗證 exit 0。這些操作都寫入暫存 HOME。

### 5.1 完整驗證

- 在產品版本 `6d4e9dfcc3fc1ad0ff6712358df417de52220801` 執行 `bash tests/run_all.sh`，exit 0，24 個測試檔通過（handoff 110 units、notify 225 units，皆 0 failed、0 skips）。
- `openspec validate handoff-python-entrypoints --strict` exit 0，輸出 `Change 'handoff-python-entrypoints' is valid`。
- `bash tests/run_handoff_linux.sh` 使用 Docker 29.8.2 的 Debian trixie 容器，exit 0，109 units 通過、0 failed。容器無支援 TypeScript 的 Node.js，因此略過 1 項假 Pi trigger；該案例在本機整庫測試通過。安裝器測試皆用暫存 HOME。

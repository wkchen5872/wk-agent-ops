# Tasks

開始前：本 Change 只改 `scripts/handoff/`、`tests/`、`docs/`、`AGENTS.md`，不涉及 `template/common/` 與已安裝的 agent 配置，不需要執行 `scripts/skills/install.sh`。`handoff-write`、`kv.sh`、`wk-handoff.ts` 與 `tests/handoff/fakes/` 不改。移植的程式依 design D1 到 D12；錯誤訊息、輸出文字與 exit code 逐字保留。每個 task 結束時，`bash tests/test_agent_handoff.sh all` 必須全部通過（Red task 只允許它新增的案例失敗），開發版與安裝版的入口都要能執行。不得放寬、跳過或刪除斷言；改寫為 Python 的案例，在同一個 task 內記錄改寫前後的案例數。移植屬於保留行為的重構，沒有 Red；改寫的測試依 design「TDD 策略」做條件式因果檢查：暫時改掉一個預期值（或拿掉被測的檢查），確認測試失敗後還原。

## 1. Python runtime 的基礎

- [x] 1.1 在 `docs/conventions.md` 新增 Python 規範一節：3.9 下限與可用功能、只用標準函式庫、以 `python3 -I -B` 執行、錯誤以 `HandoffError` 回報、外部 CLI 只經 `proc.run`、design「模組與資料流」的依賴方向。建立 `scripts/handoff/handoff_runtime/` 骨架（`cli.py` 分派子指令並攔截 `HandoffError`、`proc.py`）、`tests/handoff/unit/`，以及 `tests/test_agent_handoff.sh` 的 `unit` 區段（加入 `SECTIONS` 與 `LAUNCH`，以 `python3 -I -B` 執行，runner 明確把 `scripts/handoff` 加進 `sys.path`）。新增 `tests/run_handoff_linux.sh`（design「平台與版本」）。更新 `AGENTS.md` 相關文件段落中 `tests/test_agent_handoff.sh` 的說明，加入 `unit` 區段與 `tests/handoff/unit/`。測試要求：`bash tests/test_agent_handoff.sh unit` 通過，至少包含兩個案例：`cli` 遇到未知子指令時印出錯誤並以 1 結束；在暫存目錄放一個會拋錯的 `json.py`，以 shim 相同的參數執行 runtime 時不會匯入它。執行完整測試後 `git status --porcelain` 沒有新增檔案。`bash tests/test_agent_handoff.sh all` 通過；`bash tests/run_handoff_linux.sh` 的 exit code 為 0、`FAIL` 為 0。
- [x] 1.2 以現行 `kv_set` 實際產生 D5 的 fixture 並提交到 `tests/handoff/kv-fixtures/`，涵蓋：整行註解與空行、`key:value`（冒號後無空格）、一對外層雙引號、空值與缺少的鍵、重複的鍵、值為空的頂層鍵開啟 section、由字面 `\n` 寫出的檔案。實作 `handoff_runtime/kvfile.py`，並在 `tests/handoff/kv.sh` 新增對齊測試：每個 fixture 的每個鍵分別以 `kv_get` 與 Python 讀取，值與「存在或缺少」的判定都相同；Python 寫出的檔案（更新既有鍵、新增鍵、新增 section、帶反斜線的值）以 `kv_get` 讀回原值，且更新後其他行的位置不變。測試要求：`bash tests/test_agent_handoff.sh kv` 與 `unit` 通過；條件式因果檢查一次。
- [x] 1.3 實作 `handoff_runtime/model.py`（`Role`、`RoleTemplate`、`Loop`、`Record`，design D4），以及 `harness.py`、`pi.py` 中不碰檔案系統與子程序的部分（harness 註冊表、argv、prompt 呼叫 skill 的寫法、工具名稱、Xirp 標籤與 effort 鍵、範本規則、override 解析，design D7）。範本驗證移植 `ho_template_check`、`ho_harness_template_check`、`ho_legacy_delivery_check`，錯誤訊息逐字相同。把 `tests/handoff/harness.sh` 中只呼叫上述純函式的案例，以及 `start.sh:127` 與 `pi.sh` 中以 `ho_template_check` 驗證範例檔的案例，改寫到 `tests/handoff/unit/`，預期值不變，並從原檔刪除已改寫的案例。測試要求：`bash tests/test_agent_handoff.sh unit`、`harness`、`start`、`pi` 與 `all` 通過；記錄改寫前後的案例數相同；條件式因果檢查一次。
- [x] 1.4 先寫案例（Red）：在 `tests/handoff/hookinstall.sh` 新增「安裝後的 runtime 目錄有 `handoff_runtime/`」的斷言，既有斷言（含第 12 行的 `lib/handoff.sh`、`lib/kv.sh`）不變。再修改 `scripts/handoff/install.sh`，依 design D12 第一階段額外安裝 `handoff_runtime/`，舊檔照舊安裝；已移植的入口是指向 shim 的 symlink，`install` 會安裝 shim 的內容，不需另外安裝 shim。測試要求：新斷言先對現行 installer 失敗，記錄指令、案例名稱、exit code 與失敗原因；修改後 `bash tests/test_agent_handoff.sh hookinstall` 與 `all` 通過。

## 2. 只讀入口：handoff-doctor 與 handoff-pi-trust

- [x] 2.1 先寫案例（Red）。在 `tests/handoff/lib.sh` 新增兩個輔助：只連結必要指令、不含 `python3` 的 `PATH` 目錄；可設定的假 `python3`（design TDD 策略：版本探測的 exit code 與輸出、runtime 呼叫的 exit code、每次呼叫前的延遲、呼叫參數 log）。在 `tests/handoff/doctor.sh` 依 `agent-handoff-doctor` 的情境新增案例：Python 可用時有一行 `ok base` 顯示版本；沒有 `python3`、exit 非零、exit 0 但沒有版本輸出、版本為 3.8 四種情況各有一行 `fail base` 並以非零結束，3.8 的那一行顯示找到的版本。同時建立「Python 不可用時各入口的結果」表（design TDD 策略），先放入 doctor 一列。測試要求：`bash tests/test_agent_handoff.sh doctor` 對現行 bash 入口在這些新案例上失敗；記錄指令、失敗的案例名稱、exit code，以及失敗原因是缺少 Python 檢查行或 exit code 不符，而不是輔助設定錯誤。
- [x] 2.2 新增 `scripts/handoff/handoff-shim`（design D2、D3），把 `handoff-doctor` 改為指向它的 symlink。移植 doctor 與 preflight 的檢查到 `checks.py`，移植各 host 的環境檢查（Xirp project、herdr server 與 integration、Herdr app 與 herdr-core）到 `hosts/`，移植 Pi 的 verify、認證、billing、repo trust 到 `pi.py`。`tests/handoff/lib.sh` 的 `pf` 改為以 `python3 -I -B` 呼叫 `checks.preflight`。把 `pi.sh` 中直接呼叫 `ho_pi_verify` 的案例改寫為 Python 元件測試。更新 `docs/agent-handoff/README.md` 的系統需求，加入 Python 3.9 以上。測試要求：2.1 的案例轉綠；`bash tests/test_agent_handoff.sh doctor`、`pi`、`unit`、`hookinstall`、`mixed` 與 `all` 通過（`hookinstall`、`mixed`、`pi` 會執行安裝版的入口）；完整測試後 `git status --porcelain` 沒有新增檔案；記錄 `ho_pi_verify` 案例改寫前後的數量；條件式因果檢查一次。
- [x] 2.3 移植 `handoff-pi-trust`（`ho_pi_trusts_worktree`）並改為指向 shim 的 symlink，在 Python 檢查表加入 pi-trust 一列（對原本會被信任的 handoff worktree，Python 不可用時以 1 結束）。測試要求：`bash tests/test_agent_handoff.sh pi`、`doctor` 與 `all` 通過；pi-trust 列做條件式因果檢查（拿掉 shim 的 Python 檢查時該列失敗）。

## 3. handoff-cleanup

- [x] 3.1 移植 `handoff-cleanup`：各 host 的 close（Xirp 刪除 session；herdr 關閉 pane 與 workspace；Herdr app 關閉 space、tab 與 terminal，包含只關閉迴圈自己開的資源的判斷）、harness 的 owned_files 與 cleanup_files，以及 `worktree.py` 的 worktree 移除。改為指向 shim 的 symlink，在 Python 檢查表加入 cleanup 一列。測試要求：`bash tests/test_agent_handoff.sh cleanup`、`happ`、`herdr`、`pi`、`doctor` 與 `all` 通過；cleanup 列做條件式因果檢查。

## 4. handoff-finish

- [x] 4.1 實作 `prompts.py`（移植 `ho_render`、`ho_author`、`ho_retool`、`ho_skill_prefix`、`ho_apply_override`）與 `worktree.placement`（design D8，移植 `ho_harness_role_change_files` 第 308 到 320 行與 `ho_finish_worktree` 的位置規則）。以 `tests/handoff/unit/` 的表格案例固定輸出：prompts 的預期字串取自現行 bash 對同一組範本的輸出；placement 涵蓋 shared 與 new 兩種模式，以及 review、finish、finish blocked 三種情況。把 `tests/handoff/install.sh` 中只測單一函式的 `ho_apply_override`、`ho_retool` 案例改寫為這些單元測試並從原檔刪除；第 151 行依文件順序升級兩層 installer 的案例保留不動（此時安裝位置仍有舊 lib）。測試要求：`bash tests/test_agent_handoff.sh unit`、`install` 與 `all` 通過；記錄改寫前後的案例數；條件式因果檢查一次。
- [x] 4.2 移植 `handoff-finish`：finish 的檢查、重試、交件單、worktree 準備與開啟；三個 host 的 open、message、exists（design D6，open 與 message 回傳 `Delivery`）；與 host 無關的未確認送達模組；harness 的 prepare_worktree、ready、worktree_error。改為指向 shim 的 symlink，在 Python 檢查表加入 finish 一列。把 `pi.sh` 中直接呼叫 `ho_pi_settings`、`ho_open_role` 的案例，以及 `herdr.sh` 以假 `mkdir` 讓 finish 重試失敗的案例，改寫為 Python 元件測試（design D11），故障案例斷言注入在預期的那一次寫入觸發並保留原本的復原斷言。測試要求：`bash tests/test_agent_handoff.sh finish`、`herdr`、`happ`、`pi`、`unit`、`doctor` 與 `all` 通過；`pi.sh` 不再 source 舊 lib；記錄改寫前後的案例數；finish 列與每個改寫的測試檔各做一次條件式因果檢查。

## 5. handoff-start

- [x] 5.1 先寫案例（Red）：在 Python 檢查表加入 start 一列，依 `agent-handoff-doctor` 的情境 Start without a usable Python 斷言：印出 `fail base`、以非零結束，不開啟 session、不建立 worktree、不寫 `loop.yaml`。測試要求：`bash tests/test_agent_handoff.sh doctor` 對現行 bash 入口在這一列失敗；記錄指令、案例名稱、exit code 與失敗原因。
- [x] 5.2 移植 `handoff-start`：Change 與 feature branch 的檢查、worktree 建立、`loop.yaml` 寫入、harness 的 shared_worktree_error 與 branch_error、開啟實作者、啟動通知。改為指向 shim 的 symlink。測試要求：5.1 的列轉綠；`bash tests/test_agent_handoff.sh start`、`mixed`、`herdr`、`happ`、`pi`、`notify`、`doctor` 與 `all` 通過。

## 6. handoff-role

- [x] 6.1 移植 `handoff-role`：角色置換的前置檢查、harness 的 role_change_files（位置規則改用 `worktree.placement`）、各 host 的 close_role（`herdr-app` 明確回報不支援，訊息與現在相同）、置換後的交接。改為指向 shim 的 symlink，在 Python 檢查表加入 role 一列。把 `finish.sh` 與 `pi.sh` 中以 `MVSHIM` 讓 `loop.yaml` 或 `.routed` 寫入失敗的 `handoff-role` 案例，改寫為 Python 元件測試（design D11），保留目標、來源、`FAKE_MV_AFTER` 次數與 `FAKE_MV_IF` 內容條件，斷言注入在預期的那一次寫入觸發並保留原本的復原斷言。測試要求：`bash tests/test_agent_handoff.sh finish`、`pi`、`herdr`、`route`、`unit`、`doctor` 與 `all` 通過；記錄改寫前後的案例數；role 列與每個改寫的測試檔各做一次條件式因果檢查。

## 7. handoff-route

- [x] 7.1 實作 `route.decide`（design D9）與表格單元測試。案例取自 `agent-handoff-routing` 的情境：HEAD 不符、工作區不乾淨（finish blocked 除外）、Pi 交件單不符、finish done 與 blocked、blocked 與 verdict blocked、implement 交給審查者、changes-required 未達與達到輪數上限、pass 搭配 ask 與 auto、無法判讀的交件單。測試要求：`bash tests/test_agent_handoff.sh unit` 通過；`route.py` 不匯入 `proc`、`git` 或任何 host（測試以檢查 `sys.modules` 驗證）；條件式因果檢查一次。
- [x] 7.2 先補 characterization 案例，先對現行 bash 入口通過：在 `tests/handoff/route.sh` 確認或新增 payload 為空、無法解析、沒有 `cwd`，以及 `cwd` 為空字串、`null`、`false` 時依序改用 `CLAUDE_PROJECT_DIR` 與 `PWD` 的案例，另有一個有效 `cwd` 優先的案例；新增 design TDD 策略所述的慢 `git` 計時案例。再移植 `handoff-route`：shim 依 design D2 在 hook 模式只讀 payload，把同步模式的同一段程式整段放到背景，背景工作的 stdin、stdout、stderr 導向 `/dev/null`，兩個同步模式一律 `exit 0`；Python 執行 payload 解析（design D9）、facts 收集、`decide`、經 host 交接，以及 delivered、stop、retry 三種結果的通知與 `.routed`、`.notified`、`routing.log` 寫入。改為指向 shim 的 symlink，在 Python 檢查表加入 route 一列：`--foreground` 與 `HANDOFF_ROUTE_WAIT=1` 兩個同步模式在 Python 不可用時以 0 結束、沒有寫入上述三個檔案，且假 `python3` 的 log 只有版本探測；版本探測成功但 runtime 啟動失敗時仍以 0 結束且不寫入。新增慢 `python3` 計時案例。把 `pi.sh` 以假 `mv` 讓 route 寫 `loop.yaml` 失敗的案例改寫為 Python 元件測試（design D11）。依 design D10 以 grep 算出 bash 原始碼讀取的環境變數清單，逐一確認 Python 都有讀取。更新 `docs/agent-handoff/architecture.md` 第 31 行「純以 Shell + `jq` 實作」的描述。測試要求：characterization 案例（含慢 `git` 計時案例）在移植前後都通過；`bash tests/test_agent_handoff.sh route`、`notify`、`mixed`、`finish`、`herdr`、`happ`、`pi`、`unit`、`doctor` 與 `all` 通過；環境變數清單比對結果記錄在 task 證據中；route 列做條件式因果檢查（拿掉 Python 檢查時 log 出現 runtime 呼叫而失敗）；慢 `python3` 計時案例做條件式因果檢查（把版本探測移到背景之外時失敗）。

## 8. 移除 bash runtime

- [x] 8.1 先寫案例（Red）：依 design D12，把 `tests/handoff/hookinstall.sh` 第 12 行要求安裝 `lib/handoff.sh`、`lib/kv.sh` 的斷言改為要求它們不存在，並新增案例，每個案例重跑 installer 後的最終狀態都與全新安裝相同（入口與 `handoff_runtime/` 的內容和來源一致、沒有 `lib/`），Claude Code 與 Codex 的 Stop hook 各只有一筆註冊：從舊版安裝（只有 `lib/` 與 bash 入口）升級；`handoff_runtime/` 已裝好、入口仍是舊版且舊 `lib/` 仍在；一個已安裝的入口被截斷成只剩部分內容；`handoff_runtime/` 中一個檔案被截斷。既有的冪等案例保留。測試要求：`bash tests/test_agent_handoff.sh hookinstall` 對現行 installer 在這些案例上失敗；記錄指令、案例名稱、exit code 與失敗原因。
- [x] 8.2 修改 `scripts/handoff/install.sh`，依 design D12 的三步順序安裝，不再安裝 `lib/`；installer 自己的 jq 檢查保留。同一個 task 把 `tests/handoff/install.sh` 第 151 行升級案例的 render 斷言改為執行安裝位置的 Python runtime（design D11），預期的 render 結果、警告與 agent 安裝斷言不變。測試要求：8.1 的案例轉綠；在全新的暫存 HOME 安裝後，第 151 行案例以安裝版 Python runtime 得到原本的 render 結果；`bash tests/test_agent_handoff.sh hookinstall`、`install`、`mixed`、`pi` 與 `all` 通過。
- [x] 8.3 刪除 `scripts/handoff/lib/handoff.sh`。`tests/handoff/lib.sh` 移除 `LIB`，`lset` 改用 Python `kvfile`。`tests/handoff/install.sh` 依 design D11 拆開 fixture：`new_rt` 改為安裝新版 shim 與 package，確認專案 installer 不對新版 runtime 誤報；`rt_oldname` 自行建立含 `github-pr update` 的舊版 `lib/handoff.sh`，「runtime still naming github-pr」的警告案例照常觸發。確認 `harness.sh` 的每個案例都已有對應的 Python 測試後刪除 `harness` 區段（從 `SECTIONS` 與 `LAUNCH` 移除）；「harness 名稱只出現在 harness 層」的結構檢查改為掃描 `handoff_runtime/`，排除 `harness.py` 與 `pi.py`。改寫 `scripts/handoff/README.md` 的維護者擴充指南（Host 與 Harness 註冊表、新增一個 harness 或 host 的步驟）；更新 `docs/architecture.md` 第 79 行的目錄說明與第 85 行的區段數；`docs/agent-handoff/README.md` 的升級說明寫明本版只需在沒有進行中迴圈時重跑 runtime installer，並列出 design Migration Plan 的手動回退步驟。測試要求：`bash tests/test_agent_handoff.sh all` 通過；結構檢查做條件式因果檢查（在非 harness 模組暫時加入一行比對 `"pi"` 的程式，確認失敗後移除）；runtime 不以子程序執行 jq：`rg -n '\bjq\b' scripts/handoff/handoff_runtime scripts/handoff/handoff-shim` 的結果只能是 doctor 的 jq 存在檢查（proposal 要求保留）與描述 jq 等價行為的註解，逐一列出；`rg -n 'lib/handoff\.sh|ho_[a-z_]+' scripts/handoff tests/handoff docs AGENTS.md` 的每個結果逐一列出，只能是描述歷史或升級的說明。

## 9. 整體驗證

- [x] 9.1 在三個環境執行完整測試：macOS 的 `bash tests/test_agent_handoff.sh all`；`bash tests/run_handoff_linux.sh`；macOS 上建立一個暫存目錄，放入指向 `/usr/bin/python3`（3.9.6）的 `python3` symlink 並放在 `PATH` 最前面再跑一次。再執行 `for t in tests/test_*.sh; do bash "$t" || echo "FAIL $t"; done` 與 `openspec validate port-handoff-runtime-to-python --strict`。測試要求：三個環境的 exit code 都是 0、`FAIL` 為 0，Linux 與 Python 3.9 的 `ok` 數量與 macOS 相同；macOS 的 `ok` 數量加上改寫為 Python 的案例數，不少於移植前的 611；其餘測試腳本沒有 FAIL；validate 的 exit code 為 0。
- [ ] 9.2 真實 host 的驗收（假 CLI 無法涵蓋，改以人工步驟驗證）。實作前先在本 Change 的 Work Item 或 PR 記錄以下步驟與預期結果，完成後逐步補上實際結果。Host 用 Xirp（本機正在使用）。前提：一個已登記為 Xirp project 的測試 repo，已執行 `bash scripts/skills/install.sh --target <測試 repo>`，主 worktree 因此有由範例建立的 `.agent-handoff/roles.yaml`（實作者 claude、審查者 codex、host 預設為 xirp）。installer 產生的受追蹤檔案（含 `.gitignore` 的 `/.agent-handoff/` 規則與 `.agents/skills/agent-handoff/`）已提交到 main；之後才從 main 建立 `feature/smoke-handoff`，並在該 branch 提交 OpenSpec Change `smoke-handoff`。實作者的 worktree 由 `handoff-start` 從這個 branch 建立，因此會帶有 writer 與 ignore 規則。步驟與判定：
  1. 以 `bash scripts/handoff/install.sh` 安裝到真實 HOME。判定：exit 0，`~/.config/wk-workflow/handoff/` 沒有 `lib/`。
  2. 在測試 repo 執行 `handoff-doctor`。判定：exit 0，有一行 `ok base` 顯示 Python 版本，有一行 `ok harness` 表示 Claude Code 的 Stop hook 已註冊，沒有 `fail` 行。
  3. 執行 `handoff-start smoke-handoff`。判定：exit 0，`xirp session list` 出現實作者 session，`<repo>-smoke-handoff` worktree 在 `feature/smoke-handoff` 上；在該 worktree 中 `test -x .agents/skills/agent-handoff/scripts/handoff-write` 與 `git check-ignore -q .agent-handoff/` 都成功。
  4. 以 `xirp session message` 請實作者提交一個檔案，確認工作區乾淨後執行 `.agents/skills/agent-handoff/scripts/handoff-write --change smoke-handoff --role implement --status done --head HEAD`，然後停下。判定：實作者停下後 60 秒內，`.agent-handoff/smoke-handoff/routing.log` 有一行包含 `01-implement.yaml action=reviewer:opened:<id>`，且 `xirp session get <id>` 成功。
  5. 確認所有迴圈 worktree 都乾淨後執行 `handoff-cleanup smoke-handoff --abandon --yes`。判定：exit 0；`xirp session list --json` 成功回傳且其中沒有這兩個 session ID（查詢本身失敗時記為「未確認」，不算通過，也不以其他證據代替）；迴圈建立的 worktree 已移除；交件單已移到主 worktree 的 `.agent-handoff/archive/smoke-handoff/`；主 worktree 與 `feature/smoke-handoff` branch 仍存在。

  測試要求：每一步的實際結果與判定逐步記錄；任一步不符時回到對應的 task 修正後重做。

## Workflow follow-up

- 修訂後的 artifacts 需要再一輪設計審查，並由人類核准 design 後才實作。
- 實作與審查通過後，以 `openspec-commit` 封存並同步規格，再依文件變更另行提交。
- 合併後，使用者在沒有進行中迴圈時重跑 `bash scripts/handoff/install.sh` 完成升級。
- 另案處理 proposal 列為範圍外的兩個重送缺口。

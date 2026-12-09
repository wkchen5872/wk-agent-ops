---
type: Decision
title: 全體測試耗時調查與決策
description: 全體測試曾需約 17 分鐘；本文記錄原因、各項處理決策（含 2026-12-09 的 handoff 測試加速）與前後量測數據，供日後調整測試時參考。
tags: [tests, performance, decision, installer]
generated: { by: claude-code/claude-fable-5-2, at: "2026-12-04T23:30:26+08:00" }
sources:
  - id: run-all
    resource: /tests/run_all.sh
    title: 全體測試平行執行入口
  - id: handoff-lib
    resource: /tests/handoff/handoffcases.py
    title: 現行 handoff 測試共用工具
  - id: retired-cleanup
    resource: /openspec/changes/archive/2026-12-03-simplify-retired-cleanup/design.md
    title: simplify-retired-cleanup 設計
  - id: skill-tests
    resource: /docs/conventions.md
    title: 專案慣例 §7 Skill Design and Tests
---

# 全體測試耗時調查與決策

2026-12-03 調查 `tests/` 全體測試為何需要 10 分鐘以上，並逐項處理。
本文說明找到的原因、各自的處理決定，以及處理前後的量測數據。
之後要調整測試速度時，先看「目前的瓶頸」與「量測方法」，避免重做已排除的方向。

## 結論

| 項目 | 處理前 | 處理後 |
| --- | --- | --- |
| 全體測試（逐檔依序執行） | 約 17 分鐘 | — |
| 全體測試（`bash tests/run_all.sh`） | 沒有這個入口 | 211–251 秒 |
| 當時的 handoff Bash 入口單獨執行 | 220 秒 | 125 秒 |
| `test_repo_handoff.sh` 單獨執行 | 105 秒，installer 執行 133 次 | 83 秒，installer 執行 81 次 |

日常執行全體測試用 `bash tests/run_all.sh`。同時執行的測試檔數由 `TEST_JOBS` 控制（預設 CPU 數，最多 8）；
`python3 -I -B tests/handoff/test_all.py` 可單獨執行 handoff suite，平行數由 `HANDOFF_TEST_JOBS` 控制，`run_all.sh` 中預設為 4。[^run-all]

## 量測環境與方法

- 機器：Apple M1、8 核，macOS（Darwin 27.2.0）。Python 3.11.5，由 pyenv 從 `~/.python-version` 選定。
- 耗時為牆鐘秒數。平行執行時各檔會互搶 CPU，單檔耗時波動大；比較某項改動的效果時，以**單獨、依序執行**的數據為準。
- installer 執行次數的量法：以 `BASH_ENV` 掛一個腳本，每個命令列含 `scripts/skills/install.sh` 的 bash 行程記一筆。量次數的那輪不計時。

## 原因與決策

### P-1：pyenv shim 讓每次啟動 python3 多約 0.17 秒

**原因**：`python3` 先找到 `~/.pyenv/shims/python3`。它是 bash 腳本，每次都執行 `pyenv exec`：往上層目錄找 `.python-version`，再跑 exec／which hooks，最後才啟動直譯器。
`python3 -c pass` 經 shim 約 0.18–0.22 秒，直接執行 shim 選中的直譯器約 0.01 秒。handoff 測試會啟動 python3 上千次。

**決策**：每個 handoff 測試區段開始時解析一次 `sys.executable`，在 PATH 最前面放一個 `exec <該路徑> "$@"` 的 sh wrapper。[^handoff-lib]

- 不用 symlink：venv（含 pyenv-virtualenv）只在以自己的路徑啟動時才認得 `pyvenv.cfg`；透過 symlink 啟動會退回基底直譯器，venv 的套件無法 import。已實測。
- 不改用 Homebrew 的 `/opt/homebrew/bin/python3`：它是另一個版本（3.15.2），會改變測試使用的 Python，也綁定特定機器。
- 測試自行組 PATH 的案例（模擬沒有 python3、缺少某工具）不受影響。

**效果**：當時的 handoff Bash 入口單獨執行 220 秒 → 125 秒，801 個斷言全過（commit `82819b6`）。

### P-2：沒有平行執行全體測試的入口

**原因**：當時只有 handoff Bash 入口會平行執行區段，其餘測試檔只能逐一執行。

**決策**：新增 `tests/run_all.sh`，以 `xargs -P` 平行執行所有 `tests/test_*.sh`，讓已知最慢的檔先開始，最後依檔名印出輸出與每檔耗時；有失敗時 exit 1，找不到測試檔時 exit 2（commit `087d575`）。[^run-all]

- 兩層平行同時開滿時（外層 8 個檔、handoff 內部 8 個區段），尖峰約 15 組，超過 8 核，總時間 271 秒。
  `run_all.sh` 中把 `HANDOFF_TEST_JOBS` 預設為 4 後降到 211 秒。當時單獨執行 Bash 入口的預設上限為 8。

### P-3：installer 被反覆執行，主要在測已退役項目的內容比對

**原因**：`install.sh` 每次約 2 秒。退役項目（改名前的 Issue／PR skill 與 agent、拆分前的審查 skill、舊 GitHub 協作指南、
`check-identity.sh`、舊 `acceptance-cases.md`、`commit-scoped`）原本要與出貨版本完全相同才刪除，
測試為每一種「不相同就保留」的情況（改一行、多一個檔、執行位不同、雜湊失敗、sha1／sha256 等）各跑一次完整安裝。

**決策**：已安裝的 skill 由 installer 管理，現役 skill 的本機修改本來就會在每次安裝時被覆蓋；
退役項目改為與之一致——路徑上沒有 symlink、也不是保留中 symlink 的指向時，不論內容都刪除，並逐項回報替代項目。
刪除出貨紀錄 `retired-rename-manifest.txt`、其產生腳本與所有 blob 清單；退役清理的測試集中在 `tests/installer/test_retired_cleanup.py`。
以 OpenSpec change `simplify-retired-cleanup` 修改 `install-profile-cli` 規格後實作（merge `b4f30f3`）。[^retired-cleanup]

- 不採「搬到備份目錄」：可復原，但會多一個需要人清理的目錄。
- 不採「一律不刪只警告」：舊 skill 在刪除前仍可能被觸發。

**效果**：`test_repo_handoff.sh` 單獨執行 105 秒 → 83 秒，installer 執行 133 次 → 81 次。實作 commit `c711b6b` 新增 336 行、刪除 887 行（新增部分含新測試檔與 tasks.md）。

### P-4：grep 文件文字的斷言——不主動清理

**現況**：既有測試仍有約 200 個斷言檢查 skill 或文件含有某段文字（啟發式計數，`tests/repo/test_repo_handoff.py` 佔多數）。

**決策**：不主動清理。這些斷言只是 grep，對測試時間幾乎沒有影響。專案慣例已規定不新增文字斷言，
既有的則在 change 修改到對應的 skill 或文件時一併刪除，不改寫成新文字。[^skill-tests]

## 目前的瓶頸

處理完成後，全體測試的總時間取決於最慢的單一檔：

- 當時的 handoff Bash 入口（平行執行時 211–251 秒）。其中 `pi` 區段最慢；每個案例都重建 git repo 與 loop 設定，並多次啟動 handoff runtime，約 1 秒一個。
- `tests/repo/test_all.py`（循序執行，不平行）。2026-12-04 單獨執行 `repo_resolver` 約 103 秒（236 個案例，沒有單一特別慢的案例）、
  `repo_handoff` 約 63 秒；在 `run_all.sh` 中整檔 243–338 秒。開發時用 `python3 -I -B tests/repo/test_all.py <name>` 只跑相關檔。

handoff 測試中的固定等待（`HANDOFF_CREATE_WAIT=2`、`route.sh` 模擬慢速 git 的 `sleep 5`）尚未量化，也尚未決定是否處理。

## 量測紀錄

### 總時間

| # | 程式版本 | 執行方式 | 外層同時數 | handoff 內部同時數 | 總時間 | 結果 |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | `b586779` | 逐檔計時，`xargs -P4` | 4 | 預設（8） | 約 6 分鐘；各檔合計 1030 秒 | 全過 |
| R2 | `b586779` | handoff 各區段計時，`xargs -P4` | 4 | — | 見下方 handoff 表 | 全過 |
| R3 | `b586779` | 當時的 handoff Bash 入口單獨執行 | — | 預設（8） | 220 秒 | 801 ok |
| R4 | P-1 symlink 版（未採用） | 同 R3 | — | 預設（8） | 134 秒 | 801 ok |
| R5 | P-1 wrapper 版 | 同 R3 | — | 預設（8） | 125 秒 | 801 ok |
| R6 | `82819b6` + `run_all.sh` | `bash tests/run_all.sh` | 8 | 8 | 271 秒 | 24 檔全過 |
| R7 | 同 R6 | `bash tests/run_all.sh` | 8 | 4 | 211 秒 | 24 檔全過 |
| R8 | P-3 實作 | `bash tests/run_all.sh` | 8 | 4 | 251 秒 | 25 檔全過 |
| R9 | `087d575` 對照 P-3 實作 | 各檔單獨依序執行 | 1 | — | 見 P-3 | 全過 |

R8 比 R7 長，是因為當時的 handoff Bash 入口未受 P-3 影響，耗時仍從 211 秒變為 251 秒；同一輪中 `test_repo_handoff.sh` 為 154 秒（R7 為 164 秒）。

### 各測試檔耗時（秒）

| 測試檔 | R1（4 平行） | R6（8／8） | R7（8／4） | R8（8／4） |
| --- | --- | --- | --- | --- |
| 當時的 handoff Bash 入口 | 337 | 263 | 211 | 251 |
| test_repo_handoff.sh | 217 | 271 | 164 | 154 |
| test_repo_resolver.sh | 122 | 167 | 81 | 96 |
| test_change_impl_review.sh | 63 | 117 | 46 | 42 |
| test_work_items.sh | 63 | 113 | 43 | 60 |
| test_agents_dir.sh | 35 | 68 | 25 | 35 |
| test_archive_change.sh | 31 | 56 | 27 | 25 |
| test_retired_cleanup.sh | — | — | — | 28 |
| test_select_change.sh | 25 | 23 | 17 | 20 |
| test_drill_worktree.sh | 22 | 45 | 18 | 22 |
| test_acceptance_bank.sh | 20 | 21 | 14 | 19 |
| test_repo_pr_publication.sh | 20 | 22 | 17 | 19 |
| test_mutation_skills.sh | 19 | 39 | 16 | 22 |
| test_doc_range_resolver.sh | 18 | 41 | 12 | 14 |
| test_workflow.sh | 14 | 15 | 10 | 11 |
| test_queue_next.sh | 7 | 9 | 5 | 6 |
| test_openspec_commit.sh | 6 | 15 | 5 | 6 |
| test_tdd_enforcement.sh | 4 | 6 | 3 | 5 |
| test_git_commit_writer.sh | 2 | 4 | 2 | 1 |
| test_te_prune.sh | 2 | 3 | 2 | 2 |
| 其餘 5 檔 | 各 ≤1 | 各 ≤1 | 各 ≤1 | 各 ≤1 |

### 2026-12-04：合併 `add-agent-start` 後（`40fed6e`）

測試檔已改為每個功能一個 `tests/<feature>/test_all.py`，與上表的檔名不同，所以另列一表。同一台機器、同一套量法。

| # | 執行方式 | 外層同時數 | handoff 內部同時數 | 總時間 | 結果 |
| --- | --- | --- | --- | --- | --- |
| R10 | `bash tests/run_all.sh` | 8 | 4 | 206 秒 | `handoff/test_all.py` 失敗 1 次，其餘全過 |
| R11 | `bash tests/run_all.sh` | 8 | 4 | 218 秒 | 11 檔全過 |
| R12 | `python3 -I -B tests/handoff/test_all.py` 單獨執行 | — | 8 | 127 秒 | 113 units 全過 |
| R13 | 同 R12，`HANDOFF_TEST_JOBS=4`，連跑兩次 | — | 4 | 123、115 秒 | 113 units 全過 |
| R14 | `python3 -I -B tests/agent/test_all.py` 單獨執行 | — | — | 17 秒 | 83 個測試全過 |

R10 的失敗沒有重現：之後單獨執行 3 次、完整執行 1 次都通過。當時沒有保留輸出，不知道是哪一個案例；
推測與滿載時的等待逾時有關，但沒有證據。再出現時先保留 `run_all.sh` 的完整輸出。

| 測試檔 | R10 | R11 | 單獨執行 |
| --- | --- | --- | --- |
| repo/test_all.py | 206 | 218 | — |
| handoff/test_all.py | 202 | 215 | 115–127 |
| installer/test_all.py | 167 | 180 | — |
| notify/test_all.py | 95 | 91 | — |
| openspec-commit/test_all.py | 66 | 61 | — |
| agent/test_all.py（本次新增） | 50 | 41 | 17 |
| test_drill_worktree.sh | 21 | 19 | — |
| workflow/test_all.py | 13 | 11 | — |
| 其餘 3 檔 | 各 ≤2 | 各 ≤2 | — |

- 總時間 206–218 秒，落在先前的 211–251 秒範圍內，沒有變長。總時間仍由最慢的單一檔決定，目前是 `repo` 與 `handoff`。
- `agent` 是這次新增的 suite。單獨 17 秒，其中 `start` 區段 14 秒（47 個案例各建一個暫存 Git repo）、`install` 3 秒，其餘四個區段合計不到 1 秒。
  它在滿載時佔 41–50 秒的 CPU 時間，但不在最慢的路徑上。
- `handoff` 在 `run_all.sh` 中比單獨執行多約 90 秒，原因與先前相同：平行執行時各檔互搶 CPU。

### handoff 各區段耗時（R2，秒）

pi 232、herdr 133、route 92、happ 88、finish 76、notify 57、unit 40、start 36、cleanup 36、mixed 31、
install 25、doctor 22、hookinstall 11、kv 5、write 3、skill 0。另單獨執行 `pi.sh`：184 秒；移除 pyenv 後 118 秒。

## 2026-12-09：handoff 測試加速（speed-up-handoff-tests）

handoff 測試增加到 1001 個測試方法、236 個執行單位，是全體測試中最慢的一組。這一節記錄 OpenSpec change `speed-up-handoff-tests` 的量測方法、基線與每一項處理後的數據。原因與決策見該 change 的 proposal 與 design。[^speed-up]

### 量測方法

量測腳本放在暫存目錄、不提交；照下列方式可以重做。

- **依序執行**：`HANDOFF_TEST_JOBS=1 python3 -I -B tests/handoff/test_all.py`。由一個 Python 父程序啟動它，量牆鐘秒數，並以 `resource.getrusage(RUSAGE_CHILDREN)` 前後相減取得子程序 CPU 秒數（user + sys，含所有被等待的後代程序）。每個類別的秒數取自輸出中各單位的秒數，依 `<模組>.<類別>` 加總。
- **平行執行**：`python3 -I -B tests/handoff/test_all.py`（預設並發數，8 核機器為 8），只量牆鐘秒數。
- **git 啟動次數**：在 PATH 最前面放一個 `git` 包裝程式，每次執行先在記錄檔附加一行再 `exec` 真正的 git，然後平行執行全部測試並數行數。自行組 PATH 的少數測試不經過包裝程式，前後量法相同，可以比較。這一輪不計時。
- **比較**：前後兩組在同一段時間連續量測，並記錄開始與結束時的 1 分鐘負載（`os.getloadavg()[0]`）。機器上常有其他測試同時執行，負載會讓牆鐘秒數差到一倍以上，所以以子程序 CPU 秒數為主要指標。基線一律從 `bf03ea7` 匯出（`git archive`）的副本執行，與修改後的工作區交替量測。
- **測試方法清單**：每個測試檔的方法名稱集合存在 `openspec/changes/archive/2026-12-09-speed-up-handoff-tests/baseline.txt`。每一項完成後以 `unittest` 探索 `tests/handoff/` 產生同格式的清單比對；類別名稱可以改變，方法名稱集合必須相同。
- 量測時不要讓任何程式在 `scripts/` 或 `tests/` 下產生 `__pycache__`：`test_hookinstall_cases` 會比對 runtime 目錄與安裝結果，多出的快取會讓它失敗。基線的第一次依序執行就因量測腳本未加 `-B` 而失敗一個單位，刪除快取後單獨重跑通過。

### 基線（`bf03ea7`）

| 項目 | 數值 | 1 分鐘負載（開始→結束） |
| --- | --- | --- |
| 依序執行牆鐘 | 884 秒 | 31 → 83 |
| 依序執行子程序 CPU | 614 秒 | 同上 |
| 平行執行牆鐘（8 jobs） | 354 秒 | 83 → 132 |
| git 啟動次數 | 14,757 次 | 126 → 95 |
| 測試方法 | 1001 個，236 個執行單位 | — |

依序執行超過 30 秒的類別（秒）：

| 類別 | 秒數 |
| --- | --- |
| `test_herdr_cases.HerdrCases` | 133.0 |
| `test_pi_cases.PiCases` | 88.1 |
| `test_starter_cases.RouteCases` | 68.5 |
| `test_happ_cases.HappCases` | 53.6 |
| `test_route_cases.RouteCases` | 52.9 |
| `test_design_cases.DesignCases` | 41.1 |
| `test_finish_cases.FinishCases` | 38.8 |
| `test_install_cases.InstallCases` | 33.7 |

接近 30 秒的還有 `test_set_cases.ReplaceImplementerCases`（29.7，用 `setUp`，本來就一個測試一個單位）、`test_task_cases.Cleanup`（29.3）、`test_notify_cases.NotifyCases`（27.6）與 `test_cleanup_cases.CleanupCases`（26.8）。

### S-1：共用 Git 專案範本（design D1）

**原因**：每個測試準備 Git 專案都要 `git init`、3 次 `git config`、`add`、`commit`，建立 loop 或專案時再 `add`、`commit` 一次；一個測試約 6–9 次 git。

**決策**：`Sandbox` 在第一次需要時於自己的暫存目錄建 `seed`（已提交 README 與 `.gitignore`）與 `change`（再加上 `add-export` change）兩份範本，設定直接寫入範本的 `.git/config`；`new_repo` 複製 `seed`，`new_loop`、`new_project` 複製 `change`。`design_project` 先切分支才加 change，只換掉其中的 `new_repo`。

- 範本放在每個 `Sandbox`，不跨程序共用：每個執行單位本來就是獨立程序，跨程序要處理同時建立，複雜度不值得。
- 單獨計時同一個程序內連續建立 40 次：`new_loop` 每次 251 → 55 毫秒 CPU，`new_repo` 160 → 20 毫秒。

**效果**（S-1 與基線比較，測試方法集合與 `baseline.txt` 相同，全部通過）：

| 量測 | 基線 | S-1 | 1 分鐘負載 |
| --- | --- | --- | --- |
| git 啟動次數 | 14,757 | 11,066（−25%） | 量次數不受負載影響 |
| 第 1 組：前後連續依序執行，子程序 CPU | 706 秒 | 728 秒 | 12 → 16 → 17 |
| 第 1 組：牆鐘 | 1012 秒 | 1168 秒 | 同上 |
| 第 2 組：同時各自依序執行，子程序 CPU | 815 秒 | 770 秒（−6%） | 153 → 85–93 |
| 第 2 組：牆鐘 | 1941 秒 | 1482 秒 | 同上 |
| 第 3 組：交替依序執行（A-B-B-A），子程序 CPU | 558、505 秒 | 466、474 秒（平均 −12%） | 3.7 → 4.6 → 9.7 → 3.4 → 3.0 |
| 第 3 組：牆鐘 | 658、593 秒 | 551、563 秒 | 同上 |

第 1 組 S-1 反而較高。同一個基線在不同時段量到 614、706、815 秒 CPU，差距比 S-1 省下的部分大，連續量測仍會受負載變化影響；第 2 組改為兩者同時執行，讓雙方承受同樣的背景負載，S-1 較低。之後的比較都採第 2 組的方式，或交替量測（A-B-B-A）。

第 2 組 S-1 一側有失敗，不能當作兩側都成功的證據，所以在負載低的時段另做第 3 組：基線與 S-1 的副本交替依序執行，順序為基線、S-1、S-1、基線，四次都全部通過。S-1 兩次的子程序 CPU 都低於基線兩次，task 2.2 的條件以這一組為準。

第 2 組中 S-1 的副本有一個失敗：`test_route_cases.RouteCases` 的 `tearDownClass` 刪除暫存目錄時，目錄仍有程序在寫入。見 S-2 的 `test_route_50`。

### S-2：沿接力關係拆分長類別（design D2）

**原因**：有 `setUpClass` 的類別整個是一個執行單位，`HerdrCases` 依序 133 秒、`PiCases` 88 秒，平行執行時其他核心只能等它。

**決策**：以暫存的追蹤腳本記錄每個測試讀到哪個先前測試寫入的 `type(self).x`、`cls.x` 或 `self.state.x`，把有讀寫關係的測試留在同一個類別，只在沒有關係跨過的地方切開。`PiCases` 的 `project_number`、`loop_number` 只是命名用的計數器，不算接力。原類別改名為沒有測試的基底類別（`PiBase` 等），保留 `setUpClass` 與輔助方法，拆出的類別繼承它；每個測試方法的內容不變（以 AST 逐一比對）。

| 原類別（基線秒數） | 拆出的類別 |
| --- | --- |
| `HerdrCases`（133.0） | `HerdrStartCases`（01–30）、`HerdrCleanupReuseCases`（31–36）、`HerdrPromptCases`（37–43）、`HerdrFinishRetryCases`（44–48）、`HerdrFinishOnceCases`（49–51）、`HerdrReplaceCases`（52–61） |
| `PiCases`（88.1） | `PiStartCases`（001–048）、`PiRouteFinishCases`（049–075）、`PiSetCases`（076–097）、`PiSetFailureCases`（098–109）、`PiHostDesignCases`（110–120） |
| `test_starter_cases.RouteCases`（68.5） | `RouteBlockedCases`、`RouteCompletionCases`、`RouteHostCases`（測試之間沒有接力，依秒數分組） |
| `HappCases`（53.6） | `HappStartCases`（01–26）、`HappCleanupCases`（27–35）、`HappReuseCases`（36–45） |
| `test_route_cases.RouteCases`（52.9） | `RouteFlowCases`（到 `test_route_49`）、`RouteReportCases`（`test_route_50` 起） |
| `DesignCases`（41.1） | `DesignStartCases`（01–32）、`DesignRoundsCases`（33 起）；`DesignWorkflowCases` 改向 `DesignBase` 借用輔助方法 |
| `FinishCases`（38.8） | `FinishOpenCases`（01–34）、`FinishReplaceCases`（35 起） |
| `InstallCases`（33.7） | `InstallWarningCases`（01–31）、`InstallUpgradeCases`（32 起）；01–31 之間的接力（`none`、`current` 等）延續到 31，無法再切 |

依基線換算，拆出的類別依序執行都不超過 30 秒；接近 30 秒的是 `InstallWarningCases`（約 27 秒）與 `HerdrStartCases`（約 26 秒）。拆出的每個類別單獨執行都通過：在 `tests/handoff/` 下執行 `python3 -B -m unittest <模組>.<類別>`。`-I` 會讓目前目錄不在 import 路徑上而找不到模組，所以這裡不加 `-I`。

- **`test_route_50` 的背景程序**：它讓 hook 在每次 git 都慢 5 秒的環境下返回，hook 的背景路由則繼續執行數十秒。原本類別後面還有約 26 秒的測試，背景程序通常在 `tearDownClass` 前結束；類別變短或測試變快後，刪除暫存目錄時目錄仍有程序寫入，`tearDownClass` 失敗（拆分前的 `RouteCases` 在高負載下也失敗過一次）。改為只在標記檔存在時才慢，測試在檢查完 hook 的返回時間後刪除標記，讓背景路由很快結束；斷言不變。
- 第一次拆分把 `test_route_50` 放在後面只剩約 20 秒的類別，單獨執行偶爾失敗；改切在 `test_route_49`／`test_route_50` 之間，讓後面的測試量與原本相同。
- `test_all.py` 的 `SLOW` 依拆分後的量測改為先啟動含最長單位的模組。

**效果**：拆分前（S-1）與拆分後（S-1 加 S-2，不含 S-3）的副本交替平行執行（A-B-B-A，預設 8 jobs），量測期間沒有執行其他自己的測試：

| 順序 | 版本 | 單位數 | 牆鐘 | 子程序 CPU | 1 分鐘負載 |
| --- | --- | --- | --- | --- | --- |
| A | 拆分前 | 236 | 167 秒 | 807 秒 | 31 → 31 |
| B | 拆分後 | 253 | 169 秒 | 814 秒 | 31 → 36 |
| B | 拆分後 | 253 | 169 秒 | 811 秒 | 36 → 29 |
| A | 拆分前 | 236 | 162 秒 | 800 秒 | 29 → 28 |

**牆鐘沒有低於拆分前**，未達 task 3.4 的原條件。拆分前最長的單位 `PiCases` 為 158 秒，而全部單位秒數合計除以 8 為 161 秒，兩者已幾乎相同：S-1 讓每個單位變快後，平行執行的總時間由總工作量決定，不再由最長的單位決定。拆分後最長的單位降到 60 秒（`InstallWarningCases`），但總工作量不變，每個新類別還多建一次 `Sandbox` 與範本（CPU 約多 1%），所以牆鐘持平。之前一輪 A-B-B-A 與自己的其他測試重疊、負載升到 118，數據不採用。

**使用者決定（2026-12-09）**：保留拆分，task 3.4 的條件改為只跑最長區段 pi（`python3 -I -B tests/handoff/test_all.py pi`，預設並發數）的牆鐘低於拆分前。以同樣兩份副本交替量測：

| 順序 | 版本 | 單位數 | 牆鐘 | 子程序 CPU | 1 分鐘負載 |
| --- | --- | --- | --- | --- | --- |
| A | 拆分前 | 2 | 76.3 秒 | 63.6 秒 | 3.6 → 4.1 |
| B | 拆分後 | 6 | 25.0 秒 | 87.8 秒 | 4.1 → 5.7 |
| B | 拆分後 | 6 | 24.9 秒 | 88.3 秒 | 5.7 → 6.3 |
| A | 拆分前 | 2 | 74.9 秒 | 63.4 秒 | 6.3 → 4.8 |

pi 區段的牆鐘從約 75 秒降到 25 秒，達到新條件。代價是子程序 CPU 多約 38%：拆出的 5 個類別各自建立 `Fixture`、Pi 狀態與 Git 範本。單獨跑 pi 區段（開發時只跑相關區段的常見用法）時核心有空，拆分有效；整組平行執行時核心已滿，拆分的效果被總工作量抵消。

### S-3：runtime 重複的 git 查詢（design D3）

**量測**：在 PATH 前放一個記錄 git 參數、並往上找出呼叫它的 `handoff-*` 程序的包裝程式，平行執行全部 handoff 測試（拆分後，253 個單位）。同一次執行內參數與目錄完全相同的呼叫算重複。

| 指令 | 執行次數 | git 呼叫 | 每次 | 同一次執行內重複 | 其中答案不會變（`--git-common-dir`、`--show-toplevel`） |
| --- | --- | --- | --- | --- | --- |
| handoff-start | 332 | 3252 | 9.8 | 1230 | 693（21%） |
| handoff-write | 691 | 1384 | 2.0 | 0 | 0 |
| handoff-route | 444 | 1733 | 3.9 | 204 | 163（9.4%） |
| handoff-set | 130 | 599 | 4.6 | 198 | 178（30%） |
| handoff-finish | 68 | 377 | 5.5 | 112 | 111（29%） |
| handoff-cleanup | 89 | 309 | 3.5 | 5 | 0 |
| handoff-doctor | 33 | 83 | 2.5 | 46 | 46（55%） |
| handoff-pi-trust | 14 | 40 | 2.9 | 0 | 0 |
| 合計 | | 7777 | | 1795 | 1191（15%） |

start 的 693 次含 3 次在名稱有空格的目錄中的查詢。其餘重複是 `worktree list`（start 482 次）、`rev-parse HEAD` 與 `status --porcelain`，指令本身會改變它們的答案，依 D3 不快取。

**結論：修改**。start、set、finish、doctor 可合併的呼叫都超過該指令的 10%。這兩個查詢都經過 `scripts/agent/agent_runtime/git.py` 的 `toplevel()` 與 `main_worktree()`，所以只改這一處：成功的答案以目錄為鍵留在該次執行的程序內，失敗不保留（目錄可能在同一次執行中才變成 worktree）。route 的比例低於 10%，但共用同一個函式，一併受惠。

**效果**：重新統計 runtime 的 git 呼叫 7777 → 6586（−15%）；start 每次 9.8 → 7.7、set 4.6 → 3.2、finish 5.5 → 3.9、doctor 2.5 → 1.1、route 3.9 → 3.5，重複的查詢只剩上述不快取的種類。handoff 全部 253 個單位與 `tests/agent/test_all.py`（84 個測試）通過。runtime 的修改要等重新安裝 handoff runtime 才會影響實際使用。

### S-4：刪除重複或只測罕見情況的測試（design D4）

候選清單與理由在 `openspec/changes/archive/2026-12-09-speed-up-handoff-tests/test-review.md`。2026-12-09 使用者回覆「刪除候選照你的建議處理」：B2 保留，其餘各組刪除，共 67 個測試，依基線換算約 70 秒（依序執行）。

| 組別 | 刪除的測試 | 理由 |
| --- | --- | --- |
| A1 | `test_route_66`–`70`、`72`、`73` | max_rounds 的解析已由 `test_route.LimitTest` 直接檢查；保留 `test_route_64`、`65`、`71` |
| A2 | `test_route_39`–`48` | 各種無效 Stop payload 都走同一個退回分支；保留 `test_route_37`、`38`、`49` |
| A3 | `test_install_30`、`31` | 與 `test_install_10`、`14` 檢查同一個條件 |
| A4 | `test_mixed_05`–`07` | 與 `test_notify.NotifierChoice` 的 `test_none`、`test_only_unmarked_sh`、`test_only_marked_sh` 重複 |
| A5 | `test_hookinstall_22`、`24` | 與 `test_hookinstall_21`、`23` 走同一段程式 |
| A6 | `test_pi_045`–`047` | Pi 紀錄的各欄位走同一段比較；保留 `test_pi_044`、`048`–`050` |
| A7 | `test_cleanup_18`–`20`、`24`–`26`、`31`–`34`、`38`–`40` | cleanup 重跑情境的 Work Item 版本，與保留的紀錄目錄版本由同一個 `_archive` 處理 |
| B1 | `test_start_18`、`19`；`test_finish_27`–`30`、`34`–`36`；`test_route_23`–`25`；`test_doctor_14`、`15` | 舊設定 `{delivery}` 與舊 finish prompt 的拒絕；保留 `test_start_17` 與單元測試 |
| B3 | `test_herdr_50`；`test_pi_093`、`094`、`099`–`101`、`106`、`108` | 同時執行與雙重失敗的罕見情況 |
| B4 | `test_happ_33`–`37` | Herdr app 審查者重開之後的 cleanup 細節；保留 `test_happ_31`、`32`、`38`、`39` |

- 只被刪除的測試使用的輔助方法一併刪除：`MixedCases.leftover`、`FinishBase.legacy_replace`、`DoctorCases.legacy_field`、`HappBase.stale_loop`、`HappBase.previews`，以及 `test_herdr_cases.py` 中只有 `test_herdr_50` 用到的 import。
- 保留的測試沒有讀取被刪測試設定的共用值（追蹤結果中 `test_cleanup_21` 等讀取 `retry_*` 的關係，是它們自己在 `retry_fixture` 中先寫入的值）。刪除後測試方法集合等於 `baseline.txt` 減去上表（934 個），handoff 全部通過，被修改檔案中的每個類別單獨執行都通過。

### 本次結論

| 項目 | 基線（`bf03ea7`） | 完成後 | 量測方式 |
| --- | --- | --- | --- |
| git 啟動次數（handoff 全部） | 14,757 | 11,066（S-1）；runtime 部分再由 7,777 減為 6,586（S-3） | 包裝程式計數 |
| handoff 單獨平行執行（8 jobs）牆鐘 | 182 秒 | 149 秒 | 前後連續，負載 19 → 29 → 28 |
| handoff 單獨平行執行子程序 CPU | 887 秒 | 720 秒（−19%） | 同上 |
| `bash tests/run_all.sh` 牆鐘 | 317 秒 | 258 秒 | 前後連續，兩側 11 檔全過，負載 13 → 16 → 18 |
| handoff 測試方法 | 1001 | 934（刪除 67 個） | `baseline.txt` 比對 |

- `run_all.sh` 中 handoff 仍是最慢的一檔（317 → 258 秒）。兩側都是本機 repo 的獨立 `git clone`（基線在 `bf03ea7`、完成版在 `e1eb9a0`），並建立本機 `main` 分支：`repo/test_all.py` 以 `git log main` 讀取舊版檔案，沒有 `.git` 或沒有本機 `main` 時會失敗。先前以沒有 `.git` 的匯出副本量到的 293 → 268 秒，因基線有兩檔提早失敗而不採用。
- 主要效果來自 S-1、S-3（減少啟動 git）與 S-4（減少測試）。S-2 在整組平行執行時沒有縮短牆鐘，單獨跑 pi 區段則從約 75 秒降到 25 秒，見 S-2 的效果。

[^run-all]: [`tests/run_all.sh`](../tests/run_all.sh)
[^handoff-lib]: 當時由 Bash 測試的共用工具建立 wrapper。現行 Python 對應實作在 [`handoffcases.py`](../tests/handoff/handoffcases.py)。
[^retired-cleanup]: [simplify-retired-cleanup 設計](../openspec/changes/archive/2026-12-03-simplify-retired-cleanup/design.md)
[^skill-tests]: [專案慣例 §7 Skill Design and Tests](conventions.md#7-skill-design-and-tests)
[^speed-up]: [speed-up-handoff-tests proposal](../openspec/changes/archive/2026-12-09-speed-up-handoff-tests/proposal.md)、[design](../openspec/changes/archive/2026-12-09-speed-up-handoff-tests/design.md)

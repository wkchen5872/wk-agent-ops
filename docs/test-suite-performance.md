---
type: Decision
title: 全體測試耗時調查與決策
description: 全體測試曾需約 17 分鐘；本文記錄原因、四項處理決策與前後量測數據，供日後調整測試時參考。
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
- **測試方法清單**：每個測試檔的方法名稱集合存在 `openspec/changes/speed-up-handoff-tests/baseline.txt`。每一項完成後以 `unittest` 探索 `tests/handoff/` 產生同格式的清單比對；類別名稱可以改變，方法名稱集合必須相同。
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

[^run-all]: [`tests/run_all.sh`](../tests/run_all.sh)
[^handoff-lib]: 當時由 Bash 測試的共用工具建立 wrapper。現行 Python 對應實作在 [`handoffcases.py`](../tests/handoff/handoffcases.py)。
[^retired-cleanup]: [simplify-retired-cleanup 設計](../openspec/changes/archive/2026-12-03-simplify-retired-cleanup/design.md)
[^skill-tests]: [專案慣例 §7 Skill Design and Tests](conventions.md#7-skill-design-and-tests)
[^speed-up]: [speed-up-handoff-tests proposal](../openspec/changes/speed-up-handoff-tests/proposal.md)、[design](../openspec/changes/speed-up-handoff-tests/design.md)

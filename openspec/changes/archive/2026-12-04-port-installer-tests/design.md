# Design

## Context

動機見 proposal.md。影響做法的現況（2026-12-04 逐檔單獨執行，全數通過）。受測對象只有 `scripts/skills/install.sh`（bash），
一律以 `bash install.sh --target <dir> [profiles...]` 執行；執行次數決定耗時。

| 檔案 | 行數 | 基準 `ok` | 安裝次數 | 時間 |
|---|---|---|---|---|
| `test_agents_dir.sh` | 377 | 73 | 17 | 33 秒 |
| `test_installed_sync.sh` | 38 | 5 | 1 | 6 秒 |
| `test_retired_cleanup.sh` | 219 | 106 | 20 | 41 秒 |
| `test_tdd_enforcement.sh` | 41 | 6 | 2 | 8 秒 |
| `test_mutation_skills.sh` | 200 | 59 | 11 | 23 秒 |
| `test_change_impl_review.sh` | 123 | 21 | 20 | 37 秒 |
| `test_work_items.sh` | 353 | 55 | 25 | 44 秒 |

- **輸出**：全部是每案例一行 `ok`／`FAIL`，不中途停止；各檔描述不重複。部分描述含動態值（`installed_sync` 的
  `compared $count installed files`、`agents_dir` 的 `${#partial} output bytes`、`retired_cleanup` 由 label 與路徑組成）。
- **只在失敗時印出**：`agents_dir` l.229、`mutation_skills` l.160 的 cleanup 安裝。
- **重複的 helper**：`ok`／`bad` 7 份；`run_install`、`log_of` 在 `retired_cleanup` 與 `work_items` 完全相同；
  `new_target` 三種寫法（`retired`：`mktemp` 下的 `repo` 以 `git init -b main`；`work_items`：同上再設 local user；
  `mutation`：直接 init mktemp 目錄、不帶 `-b`、回傳 `pwd -P`）；`change_impl` 的 `newproj` 用固定名稱。
  假 `npx` 兩種（`agents_dir` 只 exit 0；`mutation` 記錄 argv、cwd，依 `NPX_EXIT_CODE` 結束）。
- **PATH 假程式**：`agents_dir` 的假 `readlink`（印 `$READLINK_PARTIAL`、exit 67）與假 `rm`（遇特定路徑失敗、其餘轉給真的 rm）；
  `mutation` 以 `NO_NPX_BIN`（只連結 git dirname basename mkdir rsync cp mktemp grep mv find chmod rm）與
  `PATH="$FAKE_BIN:/usr/bin:/bin"` 執行。installer 是 bash，這些假程式必須維持為 PATH 上的可執行檔。
- **累積狀態**：多數區塊是「安裝一次，再做多個檢查」，或「安裝、修改、再安裝」（`agents_dir` l.25–114、worktree 區塊、
  `retired_cleanup` 的 SRC-1／SRC-5、`tdd_enforcement`、`work_items` 2.1／2.2／2.6）。
- **repo 歷史**：`retired_cleanup` 讀 `33d7c80^`、`6c45adc^`（缺歷史時印 `skip`），`change_impl_review` 讀 `a86fcfa`。
- **其他**：`change_impl_review` 用 FIFO 偵測卡住（最多 30 秒輪詢、以 pgrep 殺整個行程樹）、`chmod 000` 後以 `ls -l` 讀權限、
  產生 1 MiB 檔；`agents_dir` 有名稱以換行結尾的 symlink、相對與絕對連結目標；macOS 的 `/var`→`/private/var` 以 `pwd -P` 處理；
  `installed_sync` 以 awk 讀 install.sh 的 `MANAGED_FILES`，並和本 repo 工作樹比較；`work_items` 的「harness hygiene」案例
  檢查所有暫存 target 都在 `TMPROOT` 下。
- **全域 git 設定外洩**：`agents_dir` 的 linked worktree 區塊（l.331–362）沒有隔離 git 設定。開發者全域 `init.templatedir`
  若含 pre-commit hook（例如要求 repository-local `user.name`），`git init` 會把它複製進暫存 repo，l.335–339 的 baseline commit
  因此失敗；git 仍從沒有 commit 的 repo 開出 worktree，案例照樣通過，但跑的不是原本設想的「有 commit 的 repo」。
  2026-12-04 在本機重現。
- `change_impl_review` 的 `'$change-review'` 與 `'/change-review'` 兩案例經 `tr -c 'a-z' 'x'` 後目錄名相同，第二個沿用第一個的目錄；
  第二個案例會重寫 `roles.yaml` 並重新安裝、比對自己寫的內容，結果不受影響，照原樣搬移。
- **措辭斷言**：嚴格算 0 個。邊界案例：`tdd_enforcement` l.36（AGENTS.md 含 `docs/agent-protocol.md`，installer 在 install.sh:697
  讀同一字串）、`work_items` l.216（protocol 提到的文件都有送到 target）、`change_impl_review` l.118（安裝後的 roles.yaml 指向
  `change-impl-review`，handoff runtime 會讀）。三者檢查的是機器會讀的字串或連結是否送達，保留。
- **前例**：`port-repo-tests`、`port-openspec-commit-tests`。

## Goals / Non-Goals

**Goals:**

- 325 個基準案例逐一改寫成 Python 方法，驗證的行為與原本相同；刪除 7 支 Bash 檔。
- 7 份重複的 target／安裝／log helper 收斂成一份。

**Non-Goals:**

- 不改 installer；不新增案例；不改 `change_impl_review` 的目錄命名。
- 不加平行執行（見 Risks）；不 import 其他 feature 的 helper。

## Decisions

### D1. 檔案配置

```
tests/installer/
├── installcases.py
├── test_all.py
├── test_agents_dir.py
├── test_installed_sync.py
├── test_retired_cleanup.py
├── test_tdd_enforcement.py
├── test_mutation_skills.py
├── test_change_impl_review.py
└── test_work_items.py
```

### D2. 一個基準案例對應一個方法

- 方法名 `test_<nnn>`，docstring 第一行是原描述。描述含動態值時，docstring 以 `{…}` 標出該位置（例如
  `compared {count} installed files`），`coverage.md` 註明，完整性檢查把它當成萬用字元比對。
- 迴圈或 helper 產生的案例（`retired_cleanup` 的 `removed` 每次 2 個、`mutation_skills` 的 `assert_profile` 每次 11 個、
  `agents_dir` 的 pair／batch 迴圈）以表格逐列建立方法，每列一個方法、一個 docstring；不用 `subTest`。
- 只在失敗時印出的檢查放進原始碼中緊接其後的案例方法，`coverage.md` 註明。
- 「安裝一次、多個檢查」與「安裝、修改、再安裝」的區塊各為一個類別：安裝在 `setUpClass`，後續步驟依原順序在方法中執行。
- 缺 repo 歷史時 `self.skipTest`，理由與原 `skip` 相同。
- `agents_dir` 的 linked worktree 區塊（D4）在 `setUpClass` 確認 baseline commit 成功；這是環境準備的防護，不是新案例。
- `work_items` 的「harness hygiene」改為檢查本類別建立的所有 target 都在 Sandbox 的暫存根目錄下（同一件事的 Python 版）。

### D3. `tests/installer/installcases.py`

- `ROOT`、`INSTALLER`；
- `Sandbox`：暫存根目錄（`close()` 刪除），`realpath` 後的路徑（取代 `pwd -P`）；
- target 建立照三種原寫法各一個函式（`new_target()`、`new_target(user=True)`、`new_plain_target()`），名稱不同但只此一份；
- `install(target, *profiles, env=, path=)`：回傳 rc 與合併的 stdout+stderr，同時寫 `<target>/../install.log`（`log_of` 讀它）；
- 假程式產生器：`fake_npx(dir, record=False)`、`fake_readlink(dir)`、`fake_rm(dir)`、`restricted_bin(dir, names)`，內容照搬原本的 shell 腳本；
- `sha_of(path)`（`hashlib`，取代 `shasum`／`sum1`）。

`grep -q`（BRE）22 處多為字面字串，改用 `in`；非字面的改寫成 `re` 並列在 `coverage.md`。`grep -A` 視窗、`ls -l | cut -c1-10`、
`readlink -n && printf .` 等以 Python 實作同樣的取值，`coverage.md` 並列原寫法。

### D4. 受測對象照原方式執行

installer 一律以 `bash INSTALLER --target ...` 執行，環境變數（`NPX_ARGS_LOG`、`NPX_CWD_LOG`、`NPX_EXIT_CODE`、`READLINK_PARTIAL`、
`LEGACY_TEST_*`、`GIT_CONFIG_GLOBAL`）照搬。`change_impl_review` 的卡住偵測改用 `subprocess` 的 `timeout=30` 與
`start_new_session=True`（逾時時殺整個行程群組），等價於原本的輪詢與 killtree；`chmod 000` 在 `finally` 還原。

**唯一的環境修正**：`agents_dir` 的 linked worktree 區塊中，所有 git 與 installer 呼叫加上 `GIT_CONFIG_GLOBAL=/dev/null`、
`GIT_CONFIG_NOSYSTEM=1`（與 `tests/openspec-commit/` 測試的 git 隔離相同），讓 baseline commit 在任何機器上都成功，
區塊驗證的是原本設想的「有 commit 的 repo 開出的 linked worktree」。只改環境，不改斷言與案例數。其餘檔案照原樣，不額外加隔離。

### D5. 入口 `tests/installer/test_all.py`

與 `tests/repo/test_all.py` 同樣的行為（discover、循序、`[name...]`、不認得的名稱 exit 2），複製而不 import。
`installed_sync` 是開發時最常單獨跑的（確認改了 template 後有跑 installer），以 `test_all.py installed_sync` 執行。

### D6. 移除與周邊

- 刪除 7 支 `tests/test_*.sh`。
- `tests/run_all.sh`：`SLOW` 拿掉 `test_change_impl_review.sh`、`test_work_items.sh`，加入 `installer/test_all.py`。
- 文件：`AGENTS.md`「相關文件」中 `test_retired_cleanup.sh`、`test_installed_sync.sh`、`test_work_items.sh` 三行改為
  `tests/installer/` 的對應指令；`docs/architecture.md` 指令表的 `installed_sync`、`retired_cleanup` 兩列；
  `docs/test-suite-performance.md` 只改現行指令；`tests/repo/` 中提到舊檔名的註解一併更新。

### D7. TDD 與驗證

同 `port-repo-tests` D8：基準 `baseline.txt`（325 個 `ok`）；新方法應直接通過，失敗就停下檢查、不放寬；每個測試檔一次因果檢查
（例如暫時讓 installer 少複製一個檔、少印一行警告）；`baseline.txt`、`coverage.md`、
`python3 -I -B -m unittest discover -s tests/installer -v` 逐筆對應完整性檢查。

**測試邊界**：每個 target 都在暫存目錄；假 `npx` 取代網路安裝；`installed_sync` 唯讀比較本 repo 工作樹；讀 repo 歷史為唯讀。

## Risks / Trade-offs

- [循序執行約 3 分多鐘] → 開發時用 `test_all.py <name>`。若 `run_all.sh` 因此明顯變慢，另開共用平行執行器的 change
  （把 notify 的執行器抽成共用模組），本 change 不加平行。
- [動態描述讓對照不是純字串相等] → D2 的 `{…}` 標記與 `coverage.md` 註明。
- [合併 helper 時改變了某檔原本的 target 建立方式] → D3 保留三種寫法，不統一成一種。
- [假 readlink／rm 與受限 PATH 在 Python 下設定錯誤，讓案例誤過] → 每檔因果檢查；`coverage.md` 列出每個假程式的使用案例。
- [隔離全域 git 設定後，linked worktree 區塊的案例在本機改變結果] → 隔離後 baseline commit 成功，屬原本設想的情境；
  若案例因此失敗，代表 installer 對有 commit 的 worktree 有問題，停下回報，不放寬斷言。

## Migration Plan

純測試搬移，無資料遷移。開發者改用新指令；回滾以 `git revert`。

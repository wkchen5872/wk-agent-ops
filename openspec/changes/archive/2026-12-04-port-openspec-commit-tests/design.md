# Design

## Context

動機見 proposal.md。影響做法的現況（2026-12-04 逐檔單獨執行，全數通過）：

| 檔案 | 行數 | 基準案例 | 時間 | 受測對象（皆 bash） |
|---|---|---|---|---|
| `test_openspec_commit.sh` | 27 | 3 `ok` | 8 秒 | `scripts/skills/install.sh`，同一 target 裝兩次 |
| `test_archive_change.sh` | 132 | 11 `PASS` | 21 秒 | `openspec-commit/scripts/archive-change`，真的 `openspec` CLI（本機 2.1.1） |
| `test_select_change.sh` | 304 | 40 `PASS` | 22 秒 | `openspec-commit/scripts/select-change` |
| `test_doc_range_resolver.sh` | 309 | 45 `✓` | 16 秒 | `doc-updater/scripts/resolve-range` |

- **輸出格式三種**（`ok`、`PASS`、`✓`），描述在各檔內都不重複。
- **一個案例含多項斷言**：`select_change` 的每個 `check` 同時比 rc 與完整 stdout、index 的 sha、`git stash list`；
  `assert_snapshot`（13 次）與 partial clone 的 fetch 檢查（5 次）只在失敗時印出。
- **遇錯即停**：`doc_range_resolver` 的 `check` 在第一個不符時 `exit 1`；45 個 `✓` 中 43 個來自 `check`／`check_none`，
  l.286 的 `✓` 涵蓋 5 個 `cmp`，l.309 的 `✓` 涵蓋 `filter-was-run` 檢查。`select_change` l.297 的 `[[ ]]` 與 l.245 的
  fixture 防護也會中止整支。
- **累積狀態**：
  - `archive_change`：「result matches a direct openspec archive」與「delta already synced」依賴 l.76 的 CLI 封存；
    「missing／extra argument」沿用已封存的 `$scratch/none`；
  - `select_change`：l.41–124 是同一個逐步改變的 repo（stash、commit、增刪 change 目錄、髒檔、linked worktree），
    l.102–119 的迴圈跨次累積；submodule 與 partial clone 案例讀前面留下的 oid；
  - `doc_range_resolver`：三段線性情境（changes l.54–77、branches l.88–244、dirty l.246–286），預期 SHA 存在變數；
    之後是 outside、filters。
- **環境**：`archive_change`、`select_change`、`doc_range_resolver` 都設 `GIT_CONFIG_NOSYSTEM=1`、`GIT_CONFIG_GLOBAL=/dev/null`、
  `LC_ALL=C` 並清掉 `GIT_DIR` 等；`select_change` 另用 `CLAUDE_PROJECT_DIR`、`GIT_TRACE`、`GIT_ATTR_SOURCE`，整支以 `cd`
  切換目錄。`select_change` 沒有 git-lfs 時印 `SKIP`。`archive_change` 以 `date +%Y-%m-%d` 推算封存目錄，跨午夜會失敗。
- **特殊路徑**：`doc_range_resolver` 的路徑含換行、反斜線與空白、`:(glob)*`，以 `cmp` 比位元組。
- **措辭斷言**：4 支都沒有。
- **前例**：`port-repo-tests`（D1–D8），本 change 沿用其做法。

## Goals / Non-Goals

**Goals:**

- 99 個基準案例逐一改寫成 Python 方法，驗證的行為與原本相同；刪除 4 支 Bash 檔。

**Non-Goals:**

- 不合併、拆分或新增案例；不修正受測程式與既有的跨午夜問題（記錄於 Risks）。
- 不 import `tests/repo/repocases.py`（各 feature 測試可單獨搬動）。

## Decisions

### D1. 檔案配置

```
tests/openspec-commit/
├── commitcases.py
├── test_all.py
├── test_openspec_commit.py
├── test_archive_change.py
├── test_select_change.py
└── test_doc_range_resolver.py
```

目錄名與 skill 同名。測試檔沿用原檔名。

### D2. 一個基準案例對應一個方法

- 方法名 `test_<nnn>`，docstring 第一行是原描述（去掉 `ok`／`PASS`／`✓` 前綴）。
- 一個案例裡的多項斷言（`select_change` 的 rc＋stdout＋index sha＋stash，`doc_range_resolver` l.286 的 5 個 `cmp`）
  留在同一個方法；只在失敗時印出的 `assert_snapshot` 與 fetch 檢查放進原始碼中緊接其後的案例方法，`coverage.md` 註明行號。
- 依累積狀態的案例放在同一個類別，以 `setUpClass` 建立初始狀態、方法照原順序執行。原本遇錯即停的檔案改成各方法
  各自報告；同一類別中前一步失敗時，後續方法可能連帶失敗，這是可接受的（原本是直接停止）。
- 原本中止整支的檢查（`select_change` l.245 fixture 防護、l.297）改為 `setUpClass` 或該方法內的斷言。
- git-lfs 不存在時 `self.skipTest`，理由與原 `SKIP` 相同。

### D3. `commitcases.py`

- `ROOT`、技能腳本路徑；
- `git_env()`：上述 git 隔離環境；
- `run(argv, cwd, env=, stdin=)`：以 bytes 取得 stdout／stderr（`doc_range_resolver` 需要原始位元組），另提供去結尾換行的
  文字版本，對應 `$(...)`；
- `check(case, argv, cwd, rc, stdout)`：rc 與完整 stdout 比對，失敗訊息附 unified diff（取代 `diff -u`）。

不使用行程 cwd：每次呼叫都傳 `cwd=`（原本的 `cd` 改為參數）。`shasum` 改 `hashlib`，`cmp` 改位元組比較，
`touch -t` 改 `os.utime`。

### D4. 受測對象照原方式執行

腳本照原本直接執行；`archive_change` 仍呼叫真的 `openspec` CLI 建立對照組；`select_change` 的 submodule、partial clone
（`file://`、`uploadpack.allowFilter`）、`GIT_TRACE` 解析照原 git 指令。`test_openspec_commit` 仍以 `bash install.sh --target`
執行兩次並以目錄比對（`filecmp.dircmp` 遞迴，或呼叫 `diff -r` 取其 exit code，擇一，須與 `diff -r` 同樣比對檔名與內容）。

### D5. 入口 `tests/openspec-commit/test_all.py`

與 `tests/repo/test_all.py` 同樣的行為（discover、循序、`[name...]` 只跑 `test_<name>.py`、不認得的名稱 exit 2）。
為了讓兩個 feature 可單獨搬動，複製而不 import；兩份各約 30 行。

### D6. TDD 與驗證

同 `port-repo-tests` D8：

- **基準**：逐檔執行原 Bash，輸出存成 `baseline.txt`（99 個案例）。
- 新方法在現有程式上應直接通過；失敗就停下檢查，不放寬斷言。
- **因果檢查**：每個測試檔一次（例如改壞 `select-change` 的一個輸出欄位、`resolve-range` 的一個 SHA 判斷），記在 `coverage.md`。
- **完整性檢查**：`baseline.txt`、`coverage.md`、`python3 -I -B -m unittest discover -s tests/openspec-commit -v` 逐筆對應。

**測試邊界**：暫存目錄與 `file://` 遠端；不連網；git 不讀開發者的全域設定（`test_openspec_commit` 原本沒有隔離，
改寫時照原樣，不額外加隔離）。

## Risks / Trade-offs

- [跨午夜執行 `archive_change` 失敗（既有）] → 照原樣保留，不在本 change 修正。
- [git 版本差異影響 `select_change`（`attr.tree`、`GIT_ATTR_SOURCE`、空名 filter）] → 照原指令；在與基準相同的 git 版本驗收。
- [遇錯即停改為逐方法報告，造成連帶失敗的雜訊] → 只影響失敗時的輸出；全部通過時與原本等價。
- [路徑含換行與反斜線，以文字處理會改變位元組] → D3 以 bytes 比對。
- [兩份 `test_all.py` 重複] → 接受；第三個 feature 需要平行執行時再抽共用模組。

## Migration Plan

純測試搬移，無資料遷移。開發者改用新指令；回滾以 `git revert`。

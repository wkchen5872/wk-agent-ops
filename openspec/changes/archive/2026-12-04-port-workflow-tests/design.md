# Design

## Context

動機見 proposal.md。`tests/test_workflow.sh`（2026-12-04 執行：29 個 `ok`、全部通過、13 秒）的現況：

- **區段與受測對象**（腳本皆 bash，以 `bash <path>` 執行）：
  - branch（l.30–125）：`scripts/workflow/opsx-branch.sh <id>` 在暫存 repo 內執行；`openspec-branch-creator/hook.sh` 以 stdin JSON
    （snake_case 與 Copilot 的 camelCase、`toolArgs` 為 JSON 字串）、`OPSX_BRANCH_BIN=<stub>`、`HOOK_LOG`、`HOOK_EXIT` 執行，
    l.105 另設 `CLAUDE_PROJECT_DIR`。
  - installer（l.131–284）：`scripts/workflow/install.sh`（在複製了 `scripts/` 的暫存 repo，`HOME=<fake> SHELL=/bin/zsh`）、
    `openspec-branch-creator/install.sh` 與 `uninstall.sh`（`HOME=<fake>`）。
  - retire（l.287–395）：wt-*/pm-start 退役清理；fixture 為 `tests/fixtures/workflow-legacy/` 的 7 個原檔
    （SHA-256 須等於 install.sh:29–39 的清單）。
  - completion（l.400–445）：`_opsx-branch`（zsh）複製到暫存 `site` 後以 `zsh -fc` 載入，跑 compinit 讀 `_comps`，或把 `_arguments`
    換成印出參數的 stub；用 `GIT_CEILING_DIRECTORIES`。
- **輸出**：每案例一行 `ok`／`FAIL`，失敗後繼續；第一個參數選區段或 `all`。29 個描述不重複；l.58／62、l.67／71 的 `bad`
  描述與 `ok` 不同，部分 `bad` 附上失敗項目清單。
- **helper**：`ok`、`bad`、`run_section`、`new_repo`（init、local identity、gpgsign off、seed commit）；各區段另有
  `name_of`、`without_names`、`run_branch_install`、`run_install`、`seed_work_data`、`work_data_intact`、`complete_in`。
- **累積狀態**：branch 的 l.44 依賴 l.34 的 repo；4 個 hook 案例共用 `compat_repo`；installer 的 `fake_home` 首次安裝供 l.159–284
  多個案例使用（含 uninstall），l.220 依賴 l.199；retire 的 `upgrade_home` 依序經 l.335→343→347→353；completion 都依賴 l.403 的複製。
- **斷言寫法**：`grep -F`／`-E` 系列 11、`grep -c` 2、jq 讀取約 19、`cksum` 比對 2 組、其餘 `[[ ]]`（相等、包含、`-x`、`-L`、`readlink` 等）
  與 exit code。l.233 在一個案例中以迴圈測三種空值（`null`、`""`、`"   "`）。
- **刻意寬鬆**：l.160、199、210、278 以 `|| true` 忽略安裝的 exit code；l.151、317 只看 exit 0。
- **既有測試問題**：每個區段重設 `trap EXIT`，`all` 時前三個區段的暫存目錄沒刪；branch 區段沒有隔離 git 設定，
  `git init`、commit 與受測的 `opsx-branch.sh` 都讀開發者的 `~/.gitconfig`（含 `init.templatedir` 帶進暫存 repo 的 hook）。
  目前 `new_repo` 有設 local user，開發者的 hook 不擋，所以沒有實際影響。
- **措辭斷言**：0 個。檢查腳本輸出字串（`kebab-case`、`warning`、`Removed legacy`、`manual cleanup`）與 Codex 讀取的
  `statusMessage` 欄位不算措辭。
- **退役清理相關的案例**：l.322（同時驗證 opsx-branch 部署）、343、348、357、380、390；completion 的 l.409、432 部分涉及。

## Goals / Non-Goals

**Goals:**

- 29 個案例逐一改寫成 Python 方法，驗證的行為與原本相同；刪除 `tests/test_workflow.sh`。
- 保留「只跑一個區段」；讓約 2027-03 移除退役清理時，測試端容易找到要刪的部分。

**Non-Goals:**

- 不新增案例、不修正受測腳本；不改變 `|| true` 的寬鬆判斷。

## Decisions

### D1. 一個區段一個測試檔

```
tests/workflow/
├── workflowcases.py
├── test_all.py
├── test_branch.py
├── test_installer.py
├── test_retire.py
└── test_completion.py
```

`test_all.py [section...]` 只跑 `test_<section>.py`，等同原本的區段參數；不認得的名稱列出可用名稱並 exit 2。
其餘行為與 `tests/repo/test_all.py` 相同（discover、循序），複製而不 import。退役清理的案例集中在 `test_retire.py`，
移除退役清理時大部分可整檔刪除（l.322 同時驗證 opsx-branch 部署，需保留該部分；`coverage.md` 標註）。

### D2. 一個基準案例對應一個方法

方法名 `test_<nnn>`（全檔共用原輸出順序編號），docstring 第一行是原描述。依累積狀態的案例放同一類別、`setUpClass` 建立，
方法照原順序。l.233 的三種空值迴圈仍在一個方法內（原本是一個案例），失敗訊息列出哪個值失敗。

### D3. `workflowcases.py`

- `ROOT`、受測腳本路徑；`run(argv, cwd, env=, stdin=)`（回傳 rc、stdout、stderr；可選擇合併 stdout 與 stderr，對應原本的 `2>&1`）；
- `new_repo(path)`：照原 `new_repo`；
- `hook_stub(dir)`：照原內容產生 shell stub（把 `$PWD|$*` 附加到 `$HOOK_LOG`，以 `$HOOK_EXIT` 結束），受測的 hook 透過
  `OPSX_BRANCH_BIN` 執行它，必須維持為可執行檔；
- `cksum` 比對改用 `hashlib` 比較前後內容是否相同（原本也只比前後是否相等）；`pwd -P` 改 `os.path.realpath`；
  jq 讀取改 `json`，保留缺欄位與 `null` 的差別。

每個測試類別有自己的暫存目錄，結束時刪除（順帶不再遺留暫存目錄，這是 Python 版的自然行為，不改變任何斷言）。

### D4. 受測對象照原方式執行

腳本仍以 `bash <path>` 執行；installer 的 `HOME`、`SHELL=/bin/zsh` 與 `|| true` 照搬；completion 仍以 `zsh -fc` 執行原本的 zsh 片段
（含 `${^fpath}/compinit(N:h)`）。

**唯一的環境修正**：branch 區段的所有子行程（`new_repo` 的 git、`opsx-branch.sh`、hook）加上 `GIT_CONFIG_GLOBAL=/dev/null`、
`GIT_CONFIG_NOSYSTEM=1`，不讀開發者的 git 設定。不另設 HOME（受測腳本不讀 HOME 下的其他設定）。只改環境，不改斷言與案例數。

### D5. TDD 與驗證

同 `port-repo-tests` D8：基準 `baseline.txt`（29 個 `ok`）；新方法應直接通過，失敗就停下檢查、不放寬；每個測試檔一次因果檢查
（例如暫時改壞 hook 的一個欄位名、installer 的一個 marker）；`baseline.txt`、`coverage.md`、
`python3 -I -B -m unittest discover -s tests/workflow -v` 逐筆對應完整性檢查。

**測試邊界**：暫存 repo 與假 HOME；branch 區段不讀開發者的 git 設定；不寫開發者的 shell 設定；hook 以 stub 取代真的 `opsx-branch`。

## Risks / Trade-offs

- [zsh 不存在的環境無法跑 completion] → 與現況相同（原本也直接需要 zsh），不新增 skip。
- [使用者的 fpath／compinit 影響 completion 案例] → 照原樣（原本即如此）。
- [合併 stdout／stderr 的順序在 Python 與 bash 下不同] → 需要合併時用 `stderr=subprocess.STDOUT`，與 `2>&1` 相同由單一管道取得。
- [退役清理移除時誤刪 l.322 的部署驗證] → D1 與 `coverage.md` 標註。

## Migration Plan

純測試搬移，無資料遷移。開發者改用新指令；回滾以 `git revert`。

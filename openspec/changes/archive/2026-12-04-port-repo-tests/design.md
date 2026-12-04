# Design

## Context

動機見 proposal.md。影響做法的現況（2026-12-04 逐檔單獨執行，全數通過）：

| 檔案 | 行數 | 基準案例 | 時間 | 受測對象 |
|---|---|---|---|---|
| `test_repo_handoff.sh` | 881 | 300 `ok` | 86 秒 | `install.sh`（約 40 次安裝）、`resolve-repo`、安裝後的文件連結 |
| `test_repo_resolver.sh` | 585 | 236 `ok` | 61 秒 | `template/common/shared-scripts/resolve-repo`（bash） |
| `test_repo_pr_publication.sh` | 210 | 29 `ok` | 16 秒 | 真實 git、`repo-pr/scripts/trailer`、`resolve-repo`、`create.md` 中的 `git commit` 指令 |
| `test_queue_next.sh` | 138 | 11 `ok` | 9 秒 | `repo-issue/scripts/queue-next`（python3） |
| `test_trailer.sh` | 67 | 1 `✓`（遇錯即停，涵蓋 18 個具名斷言） | 1 秒 | `git-commit-writer/scripts/trailer`（bash） |
| `test_template_copies.sh` | 71 | 11 `ok` | 0 秒 | template 內刻意多處保存的區塊（awk 擷取後比對） |

- **案例的識別**：每檔描述都不重複（`sort | uniq -d` 為空）。`queue_next` 的描述含截斷到 45 字的輸入。
- **只在失敗時印出的檢查**：不少斷言沒有自己的 `ok` 行，例如 `repo_handoff` 的 l.117、139、349–358、382–396、
  409–448、473–611；`repo_resolver` 每次 `res` 後的「狀態未變、沒有啟動假程式」；`queue_next` 的 `run_qn` 副作用檢查。
- **累積狀態**：`repo_handoff` 的 4.1（同一 target 裝三次）、`identity-shipped` 供 r03／r04、NT、TG、各「first/second pass」
  迴圈、T21、IT、RT31；`repo_resolver` 多處讀上一個 `res` 留下的全域 `OUT`／`RC`，`d`、`USER_SSH` 跨案例沿用；
  `repo_pr_publication` l.22–109 是同一個 WORK repo 的連續情境。
- **斷言寫法**：`cmp -s` 約 45、`grep -qF` 約 30、`grep -qE` 7、BRE `grep -q` 4（handoff 2、resolver 1、publication 1）、
  `grep -c` 4、`diff` 5、`[[ == ]]` 字串與數值比較（resolver 的主體）、exit code、`stat` 權限、`readlink`、`-ef`。不用 jq。
- **環境相依**：
  - `repo_handoff` 讀 repo 歷史（`git show 5348897:...`、`shipped_at` 需要本地 `main` 與完整歷史）；
  - 依檔案系統與 locale 的 skip（大小寫不敏感、Unicode 別名、`en_US.UTF-8`），本機全部執行、0 個 skip；
  - `chmod` 權限案例在 root 下結果不同；
  - `repo_resolver` 以假 PATH 取代 coreutils（ssh gh ls find sort cat sed awk tr ... 記錄後 exit 99），用 perl `alarm` 逾時，
    BASH_ENV／shopt／GLOBIGNORE 案例與 `probe_glob`（從腳本擷取 `expand_glob()` 在 bash 執行）都要求受測對象維持 bash；
  - 路徑含換行、反斜線，以 `printf %q` 比較。
- **措辭斷言**：嚴格算只有 `repo_handoff` l.761–764、l.769–772 兩個案例（NRS-6.2／6.3，全是措辭），以及
  `template_copies` l.35 一個案例裡檢查標記註解文字的那一項（同案例另有位元相同的比對）。
- **前例**：`port-notify-test-sh-to-python` 與 `port-handoff-tests-to-python`（一個原案例一個方法、docstring 為原描述、
  `coverage.md` 對照、逐檔因果檢查）。

## Goals / Non-Goals

**Goals:**

- 刪除措辭斷言後，每個基準案例改寫成一個 Python 方法，驗證的行為與原本相同；刪除 6 支 Bash 檔。
- 開發時能只跑 repo 的測試，或只跑其中一個測試檔。

**Non-Goals:**

- 不合併、拆分（`trailer` 除外，見 D2）或新增案例；不修正受測程式。
- 不與 `tests/notify/`、`tests/handoff/` 共用 helper 或執行器。

## Decisions

### D1. 檔案配置

```
tests/repo/
├── repocases.py              ← 共用 helper
├── test_all.py               ← 入口
├── test_repo_handoff.py      ← 各檔沿用原檔名
├── test_repo_resolver.py
├── test_repo_pr_publication.py
├── test_queue_next.py
├── test_trailer.py
└── test_template_copies.py
```

沿用原檔名，讓 `git log --follow` 以外的人也能從名稱對上原檔。`tests/fixtures/queue-next/` 留在原處（不搬動 fixture）。

### D2. 一個基準案例對應一個方法

- 方法名 `test_<nnn>`（三位數，原輸出順序），docstring 第一行是原描述；同形狀的連續案例可用表格逐列建立方法
  （每列仍是獨立方法、有自己的 docstring），不用 `subTest`（通過的 `subTest` 不出現在 `-v` 輸出）。
- **只在失敗時印出的檢查**放進原始碼中緊接其後的那個案例的方法（後面沒有案例時放進前一個），`coverage.md` 註明。
- **`trailer`** 原本遇錯即停、只有一行輸出；改為 18 個方法，每個對應一個具名斷言（`check_output` 13、`check_error` 5），
  docstring 是原斷言的名稱。這是唯一拆分，因為原本的一行無法對應到單一斷言。
- 依累積狀態的案例放在同一個類別，共用狀態在 `setUpClass` 建立，方法照原順序執行（三位數編號保證字母序等於原順序）。
- 原本的 `skip` 改成 `self.skipTest(<同樣的理由>)`，條件不變。

### D3. `tests/repo/repocases.py`

只放兩個以上測試檔用到的東西：

- `ROOT`、`TEMPLATE` 路徑；
- `run(argv, cwd=, env=, stdin=)`：回傳 rc、stdout、stderr（UTF-8 文字，去掉結尾換行，對應 `$(...)`）；
- `fake_bin(dir, names)`：建立「記錄名稱後 exit 99」的假程式（resolver、queue_next、publication 共用）；
- `git_env()`：`GIT_CONFIG_NOSYSTEM=1`、`GIT_CONFIG_GLOBAL=/dev/null`、`LC_ALL=C`；
- `new_target()`／`install(target)`：`git init -b main` 後執行 `bash scripts/skills/install.sh --target`，log 寫到 `<target>/../install.log`。

只有一個檔用到的 helper（`shipped_at`、`res`、`publish`、`frame_of` 等）留在該檔。BRE `grep -q` 只有 4 處，逐一改寫成
`re`，不複製 notify 的 `bre()`；改寫列在 `coverage.md` 備註。`grep -F` 改用 `in`。

### D4. 受測對象照原方式執行

- bash 腳本照原本直接執行或經 `bash`；`resolve-repo` 的假 PATH、`env -u GIT_SSH -u GIT_SSH_COMMAND`、`RES_ENV`、perl `alarm`
  逾時照搬（逾時改用 `subprocess` 的 `timeout` 會改變 rc 142 的判斷，所以保留 perl）。
- `probe_glob` 仍用 `sed` 擷取 `expand_glob()` 並以 bash 執行；`repo_pr_publication` 仍從 `create.md` 擷取並執行
  `git commit` 指令（`docs/conventions.md` 允許的例外：文件中的指令被同一個測試實際執行）。
- `publish()`、`check_dest()` 是測試自己的程式，改寫成 Python，git 指令與順序不變。
- `stat` 改用 `os.stat().st_mode & 0o777`，`readlink` 改 `os.readlink`，`-ef` 改 `os.path.samefile`，`shasum` 改 `hashlib`
  （比較的是同一棵樹前後是否相等，不和外部值比對）。

### D5. 措辭斷言先在 Bash 裡刪除

刪除 `repo_handoff` 的兩個案例（「installed skill, agent and protocol agree on progress comments」與「... on fix reports」）
及 `template_copies` l.35 的標記文字檢查，再產生基準。這樣基準就是要移植的全部案例，對照是單純的一對一。

保留的邊界案例（檢查的是連結與名稱是否解析得到，或文件中的指令是否實際可執行，不是措辭）：
`repo_handoff` 的「installed instruction and workflow links resolve」、「every Issue/PR entry a caller names is installed」、
兩個「all relative links and anchors ... resolve」，以及 `repo_pr_publication` 的 scoped commit 案例。

### D6. 入口 `tests/repo/test_all.py`

- 把自己的目錄放進 `sys.path`（`-I` 不含腳本目錄），以 `unittest` discover `tests/repo`，循序執行，`-v` 輸出，任何失敗 exit 1。
- 參數 `[name...]`：`<name>` 只跑 `test_<name>.py`（例如 `trailer`、`repo_resolver`）；不認得的名稱列出可用名稱並 exit 2。
- 不平行（2026-12-04 決定）；全部循序約 3 分鐘（見 Risks）。

### D7. 移除與周邊

- 刪除 6 支 `tests/test_*.sh`。
- `tests/run_all.sh`：`SLOW` 拿掉 `test_repo_handoff.sh`、`test_repo_resolver.sh`，加入 `repo/test_all.py`。
- 文件：`AGENTS.md`「相關文件」的 `test_repo_handoff.sh`、`test_template_copies.sh` 兩行改為 `tests/repo/`；
  `docs/architecture.md` 指令表兩列；`docs/conventions.md` 舉例的 `tests/test_repo_pr_publication.sh`；
  `docs/test-suite-performance.md` 只改現行指令，量測數字不動。

### D8. TDD 與驗證

這是把已通過的斷言從 Bash 搬到 Python，沒有一般意義的 Red（同前例）：

- **基準**：D5 刪除後逐檔執行，完整輸出存成 `baseline.txt`；`trailer` 另列 18 個斷言名稱。
- 每個新方法在現有程式上應直接通過；直接失敗代表搬錯或發現真實回歸，停下檢查，不放寬斷言。
- **因果檢查**：每個測試檔至少一次，暫時改壞它所測的條件（例如 `resolve-repo` 輸出的一個欄位、`trailer` 的一行、
  template 的一個區塊），確認相應方法失敗後還原；結果記在 `coverage.md`。
- **完整性檢查**：`baseline.txt`、`coverage.md`、`python3 -I -B -m unittest discover -s tests/repo -v` 輸出逐筆對應：
  每個方法恰好一次、docstring 等於描述、結果 ok（環境造成的 skip 須與基準的 skip 一致）。
- 不新增測試。`test_all.py` 的參數與 `run_all.sh` 的修改以實際執行驗收。

**測試邊界**：暫存目錄、暫存 HOME、假 PATH 與 `file://` 遠端；不連網、不呼叫真的 gh、ssh，不讀寫開發者的設定。
`repo_handoff` 讀本 repo 的 git 歷史（唯讀）。

## Risks / Trade-offs

- [循序執行約 3 分鐘，成為 `run_all.sh` 裡最慢的一項] → 開發時用 `test_all.py <name>` 只跑相關檔；若整體太慢，
  由後續的共用執行器 change 處理，不在本 change 加平行。
- [BRE、`[[ ]]` glob、`printf %q` 改寫讓斷言變鬆或變嚴] → `coverage.md` 備註逐一並列；逐檔因果檢查。
- [累積狀態拆成方法後順序或共用狀態出錯] → D2 的同類別、`setUpClass`、順序編號；完整性檢查確認每個都執行。
- [依環境的 skip 在其他機器數量不同] → 條件照搬，完整性檢查以「與基準相同環境」為準；Linux 上的差異不在本 change 處理。
- [只在失敗時印出的檢查在搬移時漏掉] → D2 規定歸屬，`coverage.md` 逐條列出原行號。

## Migration Plan

純測試搬移，無資料遷移。開發者改用新指令；回滾以 `git revert`。

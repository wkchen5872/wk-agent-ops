# Design

## Context

動機見 `proposal.md`。影響設計的現況：

- `doc-updater` 有三份各自寫完整流程的定義：可攜 skill、Claude agent（`.md`）、Codex agent（`.toml`）。三份都寫死 `docs/okf-conventions.md`，`tests/test_documentation_authoring.sh` 以字串檢查強制這件事。
- `repo-issue`／`repo-pr` 已有隨 skill 安裝的腳本先例 `scripts/resolve-repo`：只執行 git、不寫檔、輸出 `key=value`，由 `tests/test_repo_resolver.sh` 以暫存 repo 實跑驗證。installer 以 rsync 複製 skill 目錄，保留執行權限。
- `repo-issue-agent`／`repo-pr-agent` 已採用「agent 只讀取並遵循已安裝 skill」的寫法。
- `docs/conventions.md` §7 規定：skill 附的腳本用一般測試、結構用靜態檢查、agent 遵循的指令用 `tests/acceptance/` 的可重播案例；不得新增字串斷言。
- `openspec-commit` 目前傳給 `doc-updater` 的是 `change_id` 與 `archive_path`，並在呼叫前 `git add -A`。使用者已決定它的流程另案重構（Issue #26），本 change 不修改它。

## Goals / Non-Goals

**Goals:**

- 範圍計算可重現、可離線測試，不依賴 agent 自行組 git 指令。
- skill 在任何文件結構的 repo 都能用，不含本 repo 專屬路徑或規範檔名。
- 流程只維護一份。

**Non-Goals:**

- 不修改 `openspec-commit` 的 skill、規格、驗收題庫，以及針對它本身的測試。唯一的例外是 `tests/test_openspec_commit.sh` 中 `doc-updater context` 區段：它斷言的是 doc-updater 的 skill 與 agent 檔案內的舊字串（`git status --short`、`git diff HEAD` 等），doc-updater 改寫後必然失敗，所以隨本 change 移除；該檔其餘檢查不動。它與新版 `doc-updater` 的銜接問題全部留給 Issue #26，包含第一輪設計審查的 F-01（沒有 OpenSpec context 時沒有範圍）與 F-02（中斷後重跑可能提交只更新一部分的文件）。這是使用者的決定。
- 不支援一次指定多個文件目錄，不處理文件目錄與根目錄 `README.md`、`AGENTS.md` 以外的巢狀模組文件。
- 不還原已刪除 branch 的範圍，也不處理以 fast-forward 或 squash 合併的 branch。
- 不修改 `docs/okf-conventions.md` 的內容，也不改 `documentation-authoring` 規格。

## Decisions

### D1 範圍由腳本 `scripts/resolve-range` 計算

放在 `template/common/skills/doc-updater/scripts/resolve-range`，Bash，沿用 `resolve-repo` 的做法。

```
resolve-range --change <id>
resolve-range --branch <name> [--base <ref>]     # --base 預設 main
resolve-range --range <A>..<B>
```

輸出：

```
status=resolved|none
reason=<none 時的原因代碼>
source=change|branch|range
base=<sha，branch／range 才有>
head=<sha，branch／range 才有>
commit=<sha> <subject>          每個非 merge commit 一行，由舊到新
merge=<sha> <subject>           範圍內的 merge commit；其內容未列入 path
path=present|absent <path>      碰過的路徑聯集；present／absent 指 HEAD 是否有該檔
dirty=<path>                    碰過的路徑中有未 commit 修改者
```

結束碼：`0` resolved、`3` none、`64` 用法錯誤。三種來源恰好給一種，否則是用法錯誤。

路徑以原樣輸出，一行一個，`path=present ` 之後到行尾都是路徑，所以空格與反斜線不需要編碼（腳本以 `-z` 讀取 git 輸出，不受 `core.quotePath` 影響）。路徑含換行字元時無法用行式輸出無損表示，腳本回報 `none`（`unsupported-path`），不輸出部分結果。

各來源的算法：

| 來源 | 算法 | `none` 的原因 |
|---|---|---|
| change | 從 `HEAD` 可達、非 merge 的 commit 中，取 subject 為 `<type>(<id>):` 或 `<type>(<id>)!:` 者；scope 以完整字串比對 | 名稱不是 kebab-case、沒有相符的 commit |
| branch | 先找本機 `refs/heads/<name>`，沒有就用 `git remote` 列出的完整名稱逐一比對預設的本機 ref `refs/remotes/<remote>/<name>`，全程不 fetch；base 取 `--base`，沒給則為 `main`；範圍見下方「branch 的範圍」 | branch 不存在、多個 remote 的同名 branch 指向不同 commit、base 不存在、沒有自己的非 merge commit、頂端不在 `HEAD` 的歷史中 |
| range | 兩端都能解析且 `A` 是 `B` 的祖先 | 任一端不存在、順序不對、範圍內沒有非 merge commit、`B` 不在 `HEAD` 的歷史中 |

遠端分支查找僅支援預設 fetch refspec 的目的地。自訂 fetch refspec 可能讓查找漏掉分支，
遠端名稱互為路徑前綴時，重疊的 ref 可能被錯認成另一個遠端的分支。

merge commit 的處理：路徑聯集只取非 merge commit 碰過的檔案；範圍內的 merge commit 以 `merge=` 列出，skill 在回報中說明這些整合改動未被檢視。範圍內只有 merge commit 時回報 `none`（`merge-only`），不回報空的 resolved。

理由：範圍判斷是整個 skill 最容易出錯、也最能機械化的部分，寫成腳本才能用暫存 repo 測每一種邊界。替代方案是在 SKILL.md 列 git 指令讓 agent 執行，但那樣只能靠重播案例驗證，且每個 agent 的拼法會不同。

branch 的範圍一律相對於 base 的歷史計算；`HEAD` 只用來確認頂端在目前 checkout 的歷史中（不在就回報 `none`）。分岔點以 `git merge-base --all` 取得，結果必須恰好一個。

| 情況 | 範圍 |
|---|---|
| 頂端不是 base 的祖先（尚未合併進 base） | `merge-base(base, 頂端)` 到頂端 |
| 頂端是 base 的祖先，且 **base** 的 first-parent 歷史上恰有一個 merge commit `M` 以該頂端為非第一個 parent | `merge-base(M^1, 頂端)` 到頂端；`M` 本身列為 `merge=` |
| 頂端是 base 的祖先，base 的 first-parent 歷史上沒有這樣的 `M`（fast-forward、squash，或 branch 沒有自己的 commit） | `none`（`no-commits`） |
| 同上，但符合的 `M` 不只一個 | `none`（`ambiguous-merge`） |
| 任一步的 `merge-base --all` 回傳不只一個（criss-cross） | `none`（`ambiguous-merge-base`） |
| 任一步的 `merge-base --all` 沒有結果（兩邊沒有共同祖先） | `none`（`no-merge-base`） |

`M` 在 base 的歷史上找，不在 `HEAD` 的歷史上找：同一個頂端可能分別合併進 `main` 與 `release`，`--base release` 時要用 `release` 上的那個 `M`。可達性門檻仍然先適用：頂端不在 `HEAD` 的歷史中時，不論 base 是哪一條都回報 `none`（`head-not-reachable`）。

branch 合併進 base 之後又新增 commit 的情況不需要特別規則，由上表決定：新的頂端不是 base 的祖先，所以走第一列，範圍是上次合併之後新增的 commit。前提和其他情況相同，沒有例外：頂端自 `HEAD` 可達（人在該 branch 上，或在任何歷史含有該頂端的 checkout 上），且 `merge-base --all` 恰好一個。頂端不可達（例如人在尚未合併新 commit 的 base 上）回報 `none`；merge base 不只一個（例如 base 與該 branch 之後又各自合併了同一條較早的分支）回報 `none`（`ambiguous-merge-base`）。

落地的 `M` 可能帶有解衝突的改動；它和範圍內其他 merge commit 一樣列在 `merge=`，內容不計入 `path=`，由 skill 回報為未檢視。

range 來源：`A..A`、或 `A..B` 之間沒有任何 commit 時回報 `none`（`no-commits`）；只有 merge commit 時回報 `none`（`merge-only`）。

base 的預設值是 `main`，由使用者決定：它是寫明的預設值，不是從 repo 狀態推測的結果，branch 從其他分支分出時以 `--base` 指定。`main` 不存在且沒給 `--base` 時回報 `none`（`base-not-found`）。輸出的 `base=` 是實際採用的 commit。

### D2 範圍只決定「看哪裡」，內容以 `HEAD` 為準

commit 清單與路徑聯集用來找出受影響的文件；文件要寫的內容讀 `HEAD` 已提交的檔案。因此 change 來源的 commit 不必連續，同一段程式改了多輪也只反映最後結果。

被移除或改名的名稱由 agent 讀各 commit 的 diff（`git show <sha>`）取得，腳本不解析檔案內容。`path=absent` 直接指出整個被刪除或搬走的檔案。

`dirty=` 列出的路徑，agent 以 `git show HEAD:<path>` 讀取，不讀工作區版本。

branch 與 range 要求終點在 `HEAD` 的歷史中，是為了保證「文件所在的 checkout 含有被描述的程式碼」。代價是：在 `main` 上對一個尚未合併的 branch 執行會得到 `none`，要先切到該 branch。

### D3 目標探索：盤點後比對

1. 列出文件目錄下的檔案，加上根目錄 `README.md`、`AGENTS.md`；讀各檔的標題、frontmatter、連結與引用的圖稿。
2. 以路徑、模組名、指令名、endpoint、欄位名等，比對哪些文件描述了範圍碰過的東西。
3. 以範圍中被移除或改名的名稱搜尋候選文件，找出仍把舊名稱當現況的段落。
4. 每份受影響的文件決定動作：更新、刪除，或為沒有文件的新主題建立文件。

不保留任何「來源路徑對應文件路徑」的表。新建文件的位置與格式比照文件目錄中同類的既有文件。

### D4 文件規範由 agent 在執行時找

SKILL.md 只寫：編輯前找出這個 repo 的文件規範（agent 入口文件、它指向的文件、文件目錄內陳述的慣例），找不到時比照同類既有文件。不出現任何規範檔名。

在安裝了本套件的 repo，`docs/agent-protocol.md` §1 已要求撰寫文件與圖稿時讀 `docs/okf-conventions.md`，所以 OKF 與 SVG 規則會被自然帶入。回報中列出實際依循的規範檔，讓這個不固定的行為可以被觀察。

### D5 目標文件有未 commit 修改時整體停下

選定目標後、第一次編輯前，檢查這些文件是否有未 commit 的修改；有任何一份就全部不編輯並列出。不採「跳過髒的、編輯其餘的」，因為那會留下只更新一半、彼此連結不一致的文件。

目標前置檢查與 D1 的 `dirty=` 都將被 `assume-unchanged` 或 `skip-worktree`
隱藏的修改視為使用者明示要 Git 忽略。Submodule 內部修改與被忽略的檔案也不在狀態檢查範圍。

### D5a 可寫入的範圍

建立、更新、刪除與修正連結之前，逐一檢查目標：

三項檢查各自適用於不同對象：

| 對象 | 檢查 |
|---|---|
| 要更新或刪除的既有檔案 | 是一般檔案；解析 symlink 後的實際路徑在文件目錄內，或就是根目錄的 `README.md`、`AGENTS.md` |
| 要新建的檔案（尚不存在） | 最近一層已存在的上層目錄，解析 symlink 後的實際路徑在文件目錄內；該路徑上沒有任何既有項目（檔案、目錄或 symlink，包含指向不存在目標的 symlink，判斷時不跟隨連結） |
| 以上兩者的路徑 | repo 的規範沒有把這個路徑標為由安裝工具或產生器管理。尚未產生的受管理路徑（例如規範指明 `docs/generated.md` 由產生器輸出）同樣不建立 |

受管理的文件內容若已過時，回報「需由其來源更新」並列出路徑。skill 不內建受管理文件的清單，判定來自 D4 找到的規範。

不符合的目標只是被跳過並回報，不使整次執行停下；這和 D5 不同，因為跳過它們不會留下半套由本次產生的編輯。

這項檢查優先於修正連結的義務：刪除或搬移文件 A 後，若仍引用 A 的文件 B 是被跳過的目標（受管理或越界），B 不修改，B 中殘留的連結和候選範圍外的連結一樣列在回報裡。

### D6 agent 定義改為遵循已安裝 skill

Claude 與 Codex 的 `doc-updater-agent` 內文縮為：接受的輸入、讀取已安裝的 skill（`.claude/skills/doc-updater/SKILL.md` 或 `.agents/skills/doc-updater/SKILL.md`）並遵循、找不到 skill 就停、回報格式。model、tools 與 reasoning effort 不變。

### 資料流

```
caller ── scope + docs_dir (+ change_id / archive_path)
   │
   ▼
resolve-range ── status / commits / paths / dirty
   │  none → 停下回報
   ▼
找出 repo 的文件規範 ─┐
盤點文件目錄 ─────────┼─→ 受影響文件與動作（建立／更新／刪除／無）
讀 commit diff 與 HEAD ┘
   │  目標有未 commit 修改 → 停下回報
   ▼
編輯文件與圖稿、修正連結
   │
   ▼
回報（範圍、規範、變更清單、已做與未做的檢查）；不 commit
```

### TDD 策略與測試邊界

| 對象 | 驗證方式 | 順序 |
|---|---|---|
| `scripts/resolve-range` | 新增 `tests/test_doc_range_resolver.sh`，以暫存 git repo 實跑，比對輸出與結束碼；另驗證執行前後 refs、index、工作區與 config 不變 | 第一個 slice 先建立可呼叫的入口（處理用法錯誤，其餘一律回報 `status=none`、`reason=not-implemented`），再寫行為測試；Red 是輸出與結束碼的斷言差異，不是「找不到指令」。之後每個來源先加測試取得同類的 Red 再實作 |
| 安裝與結構 | 靜態檢查：skill frontmatter、腳本存在且可執行、安裝副本與 template 逐位元相同、agent 指向的 skill 路徑存在 | 與對應實作同一組 task |
| SKILL.md 的指令 | 新增 `tests/acceptance/doc-updater.md`（代號 `DU-NN`），每案有 Fixture、模擬回覆、預期呼叫、禁止、判定；先寫案例與預期判定，再改 SKILL.md，之後重播 | 案例先於 SKILL.md 改寫 |

現有字串斷言的處理：

- `tests/test_documentation_authoring.sh` 檢查三個 doc-updater 入口必須含 `docs/okf-conventions.md` 與 `diagrams` 的迴圈，與 D4 直接衝突，移除。
- `tests/test_openspec_commit.sh` 的 `doc-updater context` 區段檢查的是 doc-updater 的 skill 與 agent 檔案中的 `git status --short`、`git diff HEAD` 等字串，對應被移除的行為，移除；`archive_path` 的讀取改由重播案例涵蓋。該檔針對 `openspec-commit` 本身的檢查不動。

不新增任何字串斷言。重播結果依 `tests/acceptance/README.md` 記在 Work Item 或 PR，不寫進 `docs/`。

## Risks / Trade-offs

- [沒寫 scope 的 commit 用 change 名稱撈不到] → 腳本列出實際撈到的 commit，回報中照列；使用者改給 commit 範圍。
- [squash merge 後 scope 只剩一個 commit 或消失] → 同上，改用 commit 範圍；不嘗試還原。
- [以 fast-forward 或 squash 合併的 branch、同一頂端在 base 上被合併多次、criss-cross 或沒有共同祖先的歷史，都算不出範圍] → 各有明確的原因代碼並停下，提示改用 change 名稱或 commit 範圍；不嘗試挑一個候選。
- [branch 合併進 base 後又新增 commit 時，範圍只含上次合併之後的 commit，不含已合併的部分；若此時 merge base 不只一個則停下] → 這是 merge-base 的正常結果；回報列出 `base=` 與 commit 清單，要涵蓋先前的部分就改給 commit 範圍。
- [落地的 merge commit 若帶有解衝突的改動，這些改動不在 `path=` 內] → 列為 `merge=` 並在回報中說明未檢視。
- [規範探索的結果不固定] → 回報列出依循的規範檔；運行一段時間後再評估是否需要收緊。
- [誤刪文件] → 刪除只發生在工作區且不 commit，回報逐一列出刪除與理由，可用 `git restore` 復原。
- [本 change 落地後，`openspec-commit` 的規格與 skill 仍描述 staging 是為了讓 `doc-updater` 從 `git diff HEAD` 看到新檔，與新行為不符；沒有 `change_id` 或 change 沒有自己的 commit 時 `doc-updater` 會停下；`doc-updater` 產生的文件仍被緊接的 commit 收入] → 使用者已決定另案重構，Issue #26。本 change 不為此加規則。
- [手動呼叫必須給範圍，比現在多一步] → 這是刻意的；沒給時 skill 會詢問。

## Migration Plan

1. 依 tasks 修改 `template/`，執行 `bash scripts/skills/install.sh` 更新 `.claude/`、`.agents/`、`.codex/agents/`。
2. 下游 repo 重跑 installer 即取得新版；沒有資料或設定需要轉換。
3. 回復方式：revert 本 change 的 commit 後重跑 installer。

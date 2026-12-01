# Design

## Context

動機見 `proposal.md`。這裡只列影響做法的現況：

- `openspec-commit` 是一份給 agent 讀的 Skill（`SKILL.md` 578 行），自己沒有腳本；它呼叫 `openspec-archive-change`、`doc-updater`、`git-commit-writer`。
- `git-commit-writer` 固定執行 `git add -A`，收入工作區的全部內容；它接受 `change_id`、`archive_path`，並以 `<type>(<change_id>): …` 作為標題。
- 新版 `doc-updater`（Change `rescope-doc-updater-by-change`，已合併進 `main`）接受 `--change <id>`、`--branch <name>`（可加 `--base`，預設 `main`）或 `--range <A>..<B>` 其中之一。`--change` 以標題符合 `<type>(<id>):` 的 commit 為範圍；`--branch` 以該分支相對 base 的 commit 為範圍，不看標題。解析不出範圍時回報 `status=none` 並停下。範圍內的 merge commit 另外列為 `merge=`，它們帶進來的變更不在檢視範圍內；受管理而不能直接編輯的文件會被略過並回報。它在動手前也檢查要改的文件有沒有未提交的變更，有就整個停下。文件改完留在工作區，不 stage、不 commit。
- 交接迴圈的 `finish.delivery` 只是一段文字：`handoff-start` 驗證後寫進 `loop.yaml`，`ho_render` 把 `{delivery}` 代入 finish prompt，`ho_delivery_text` 在重試訊息裡補一句說明。沒有任何腳本因為它而 push。本機 22 份歷史 loop 與 roles 設定全部是 `local`。
- 範本檢查 `ho_template_check` 由 `handoff-start`、`handoff-role`、`handoff-finish`（經 `ho_preflight_or_refuse`）與 `handoff-doctor` 使用。`finish.trigger: auto` 時，`handoff-route` 不經過它，而是直接呼叫 `ho_finish_check` 後開啟 finish；`handoff-finish` 也呼叫 `ho_finish_check`。舊 `loop.yaml` 把設定存在 `finish.delivery`，不在 `finish_template` 裡。
- `handoff-finish` 重試 blocked 的 finish 時要求工作區乾淨，訊息寫著「依 openspec-commit 的中斷恢復規則，從停下的階段接續」；`handoff-route` 對 blocked 的 finish 交件單通知「處理後執行：handoff-finish」。`handoff-cleanup` 需要最新交件單是 finish／done 且各 worktree 乾淨，否則要 `--abandon`（同樣要求乾淨）。
- `docs/conventions.md` §7：Skill 的指令行為用 `tests/acceptance/` 的可重播案例驗證，不新增字串斷言；被 Skill 變更弄壞的既有字串斷言直接刪除，不改寫。Skill 內附的腳本用一般測試驗證。

## Goals / Non-Goals

**Goals:**

- `openspec-commit` 是一條沒有分支意圖的本地流程，每一步只有「繼續」或「停下並回報」。
- Change 的選定與工作區檢查由一支有測試的腳本決定，不靠 agent 判讀。
- 交接迴圈不留下設定了卻沒作用的 `finish.delivery`。

**Non-Goals:**

- 不改其他 Skill：`doc-updater`、`git-commit-writer`、`change-impl-review`、`repo-pr`、`repo-issue` 的 Skill、agent 與規格都不動。與它們組合後留下的缺口寫在 Risks，不在本 Change 補。
- 不為流程進行中才出現在工作區的檔案加檢查（決策 3）。
- 不提供封存之後的自動續跑；停下後由使用者依回報接手。
- 不移除 Codex 的 `handoff-net` profile 與 `profile` 欄位；只改掉把它說成「PR 交付用」的說明文字。
- 不新增「專案 Skill 已升級、runtime 仍是舊版」的偵測（見 Risks）。
- 不清理 `tests/test_openspec_commit.sh` 中沒有被這次變更弄壞的既有字串斷言。

## Decisions

### 1. 流程固定六步，沒有交付意圖

```text
select-change ──► archive（同步規格）──► commit ──► doc-updater ──► commit
  (01 + 02)           03                 04            05             06
     │                 │                  │             │              │
     └─ 停下           └─ 停下            └─ 停下       └─ 停下        └─ 停下
        未封存            未提交             封存未提交     封存已提交      文件留在工作區
```

`SKILL.md` 刪除 Delivery intent、Step 7、Recovery after commit、Step 1 的續跑與「沒有 OpenSpec context」分支、Step 3 的 `git add -A`，以及 Inside a handoff loop 中關於 delivery、最終版 Review、委派 PR 寫入、spec sync 預設的四段（spec sync 現在對所有情況都是同步）。保留 Provider action routing、Step 5 的署名與 GitHub 引用規則。

替代方案：保留 Step 7 但預設不跑。否決，因為使用者要求這個 Skill 不處理 PR 與 Issue，而且留著就得留著整套授權、回讀與恢復規則。

### 2. 選定 Change 與工作區檢查由 `scripts/select-change` 決定

Skill 新增 `scripts/select-change [<change-id>]`，只讀檔案系統與 Git，不呼叫 `openspec`、不連網、不寫入。「未封存的 Change」定義為 `openspec/changes/` 下除了 `archive` 以外的每個目錄，不要求 `.openspec.yaml`：OpenSpec 2.1.1 對沒有該檔的 Change 仍能判定狀態並封存，選擇器不比封存入口嚴。輸出為每行一個 `key=value`：

| 情況 | 輸出 | exit |
|---|---|---|
| 選定且工作區乾淨 | `status=ok`、`change=<id>` | 0 |
| 有多個且沒指定 | `status=choose`、每個候選一行 `candidate=<id>` | 3 |
| 沒有未封存的 Change | `status=none`、`reason=no-unarchived-change` | 3 |
| 指定的名稱不是未封存的 Change | `status=none`、`reason=not-unarchived`、`change=<id>` | 3 |
| 工作區有未提交內容 | `status=dirty`、`change=<id>`、每個路徑一行 `path=<path>` | 3 |
| `CLAUDE_PROJECT_DIR` 指向不同的 worktree，或無法解析 | `status=none`、`reason=worktree-mismatch` 或 `reason=invalid-project-directory` | 3 |
| 無法以唯讀方式確認工作區狀態 | `status=none`、`reason=git-status-failed` | 3 |
| 不在 Git repo、沒有 `openspec/changes/`、參數錯誤 | `status=none` 加 `reason=…`，或 usage（exit 64） | 3／64 |

選擇器從工作目錄解析 Git worktree 根目錄。設定 `CLAUDE_PROJECT_DIR` 時也解析該值並比對實際目錄，兩者一致才繼續。選定後，封存、writer、分支查詢及 doc-updater 都在同一個 worktree 執行。根目錄不一致或無法解析時在封存前停止，請使用者從目標 worktree 以一致的專案設定啟動。

工作區檢查用 `git --no-optional-locks status --porcelain --untracked-files=all`，被 ignore 的檔案不算（`.agent-handoff/` 因此不擋）。`--no-optional-locks` 防止 status 回寫 index。選擇器也停用 fsmonitor，在此次 Git 呼叫中停用工作區及已初始化子模組的外部 clean 與 process filter，包含空名稱 driver（`filter=`）。遇到有外部 filter 的檔案，Git 若能依現有資料確認未變，正常繼續。若需要執行 filter 才能判定，例如僅 mtime 變動的 filtered 檔或同尺寸的 LFS 變更，工作區狀態視為無法確認，在封存前停止。一般檔案 mtime-only 仍判定乾淨。

選擇器的 Git 呼叫全程停用 lazy fetch 和 Git transport。Git 有時會把缺失的屬性物件當成無屬性繼續比較，因此 status 前要確認工作區及已初始化子模組在 index 記錄的 `.gitattributes` blob 已在本機。有以 `attr.tree` 或 `GIT_ATTR_SOURCE` 指定屬性來源時，也檢查該樹所有屬性檔案的 blob。若缺物件或無法確認，回報 `git-status-failed`，在封存前停止。

Skill 對 `ok` 以外的結果一律停下。`choose` 列出候選請使用者指定後重跑腳本，其餘照 `reason` 和可用的 Git 診斷回報。腳本回報非預期的結果或執行失敗也停下，工作區乾淨的證據只取自選擇器。

理由：這兩步是機械判斷，寫成腳本才能用一般測試驗證，也符合本 repo「能算的交給腳本，算不出來就停」的做法。先選定再檢查工作區，是因為 `choose` 時還不知道要收尾哪一個；但 `dirty` 一律在封存前擋下。

替代方案：照舊由 agent 讀 `openspec list --json` 與 `git status`。否決，因為只能靠驗收題庫間接驗證，而且需要 JSON 解析。

### 3. 兩個 commit 都交給 `git-commit-writer`；前提是 worktree 只有一個寫入者

兩次都傳 `change_id`、`archive_path`、`tool_name`、`assisting_model` 與已確認的 `github_references`；標題由 writer 依 staged diff 產生，scope 是 `<change_id>`。不傳 `subject`，少一條要維護的規則。

writer 以 `git add -A` 收入整個工作區，hook 失敗後重試時也會再 stage 一次。步驟 2 只保證「封存開始前」工作區是乾淨的；之後若有別的程式在同一個 worktree 產生檔案，會被收進封存 commit 或文件 commit，`doc-updater` 沒有編輯時也可能因此多出第二個 commit。

使用者的決定：不為此加檢查，也不修改 `git-commit-writer`。本流程的前提是「worktree 同時間只有一個寫入者」，寫進 Skill 的開頭與規格。回報列出每個 commit 的完整 repo 相對路徑（`git show --name-status --format= <sha>`；不用 `--stat`，它會把長路徑縮寫成 `.../`，不同目錄的同名檔就分不出來），不相干的內容因此看得到。

替代方案：每次 commit 前檢查變更路徑（封存 commit 只能有 `openspec/`、文件 commit 只能有 `doc-updater` 回報的檔案）。使用者否決，理由是不在這個 Skill 裡替其他 Skill 的行為加規則。

### 4. 步驟 5 以目前分支為範圍，分三種結果

步驟 5 傳 `--branch <目前分支>` 與 `archive_path`，base 用 `doc-updater` 的預設值。目前分支取自 `git symbolic-ref -q HEAD`，去掉開頭的 `refs/heads/`；不用 `--short`，因為有同名 tag 時它會回傳 `heads/<分支>`，`doc-updater` 找不到這個名稱（rev-codex-r03/F-01）。detached HEAD 時指令失敗，沒有分支可傳，直接走「停下」。

不用 `--change`：封存 commit 的標題本身就帶 `(<change_id>)`，所以實作 commit 沒帶 scope 時 `--change` 不會回報 `status=none`，而是只解析到封存 commit，文件更新就在漏掉全部實作的情況下回報「沒有文件影響」（設計審查 rev-codex-r02/F-01 以暫存 repo 重現）。`--branch` 不看標題，分支上非 merge 的 commit 都在範圍內。

| `doc-updater` 的結果 | 處理 |
|---|---|
| 完成且 `git status` 有變更 | 步驟 6 commit |
| 完成、已檢視範圍內的 commit、回報沒有文件影響，且 `git status` 乾淨 | 略過步驟 6，流程完成；回報寫明檢視的範圍（分支、base、commit 數） |
| 完成、找到受影響的文件但全部被略過（例如都是受管理的檔案），`git status` 乾淨 | 略過步驟 6，流程完成；回報為「有文件需要更新但未更新」，列出被略過的目標與原因，不寫成「沒有文件影響」 |
| 停下（`status=none`、detached HEAD、provider 入口不存在、archive 路徑無效、其他錯誤） | 保留封存 commit，不做步驟 6，回報「文件未更新」、原因與封存 commit 的 SHA，並寫出使用者可自行執行的做法：以 `--range <A>..<B>` 執行 `doc-updater`，review 後自行 commit |

不論哪一種結果，回報都原樣轉述 `doc-updater` 回報的兩項限制：被排除的 merge commit（它們帶進來的變更沒有被檢視）與被略過的文件。這是 `doc-updater` 的既有行為，本 Change 不改它，只保證限制不會在收尾回報裡消失；`--branch` 與手動的 `--range` 都有同樣的 merge 限制，手動指引一併說明。

「沒有文件影響」只在 `doc-updater` 確實檢視過 commit、沒有略過任何受影響的文件之後才成立；沒有解析出範圍一律是「停下」，兩者在回報中不混用。在 base 分支（例如 `main`）上直接執行時，分支相對 base 沒有 commit，屬於「停下」。

「停下」之後工作區若有殘留變更，照實列出，不 commit。

### 5. 交接迴圈：移除 `finish.delivery`，舊設定在兩個來源都拒絕

- `handoff-start` 不再讀取、驗證或寫入 `finish.delivery`；`ho_render` 不再有 delivery 參數（所有呼叫處與直接呼叫它的測試 fixture 一起改）；刪除 `ho_delivery_text`。
- 來源一，`roles.yaml` 與範本：`ho_template_check` 對 finish 範本新增一項，設定了 `delivery` 鍵，或 `name`／`prompt` 含 `{delivery}`，就回報失敗。涵蓋 `handoff-start`、`handoff-role` 的範本 preflight、`handoff-doctor`。
- 來源二，既有 `loop.yaml`：新增一個只做這件事的檢查 `ho_legacy_delivery_check <loop.yaml>`：有 `finish.delivery` 鍵，或已保存的 finish 範本的 `name`／`prompt` 含 `{delivery}`，就回報失敗。它不放進 `ho_finish_check`：那個函式還要求「最新紀錄是通過的審查」，已有 blocked finish 紀錄時一律回傳失敗，而重試走的 `ho_finish_retry` 也不經過它（rev-codex-r02/F-04）。呼叫位置有三處，都在任何改動之前：
  - `handoff-finish` 一開始，在分辨「首次收尾」與「blocked 重試」之前；
  - `handoff-route` 的自動收尾，在 `ho_finish_check` 之前；失敗時照既有的 `user:finish-refused` 通知使用者，hook 仍成功結束；
  - `handoff-role` 置換 finish 角色時，在關閉舊 session、改寫 `loop.yaml` 之前。
- 兩處的訊息都說明 `finish.delivery` 已移除、要刪掉哪個鍵與 prompt 裡的「交付方式」句，並指向 `roles.example.yaml`。
- `roles.example.yaml` 的 finish 範本刪掉 `delivery: local`、prompt 裡的「交付方式：{delivery}（…）」句，以及把 `handoff-net` 說成 PR 交付用的註解。

**blocked finish 的重試。** 各停點在工作區與重試上的狀態：

| 停在 | 工作區 | Change | `handoff-finish` 重試 | 使用者的下一步 |
|---|---|---|---|---|
| 步驟 1–2 | 乾淨，或有使用者要先處理的變更 | 未封存 | 工作區乾淨後可重試：傳訊要求重新執行 `openspec-commit <change>` | 排除原因後 `handoff-finish` |
| 步驟 3，搬移之前（例如規格同步失敗） | 可能留有已同步到主規格的變更 | 未封存 | 工作區乾淨後可重試 | 排除原因後，以 `git status` 與 `git diff -- openspec/specs` 檢視留下的變更：確認是這次同步寫入、且要撤回的檔案才逐檔還原或刪除；來源不明、或與自己後來的編輯在同一個檔案時先保留，檢視後自行決定 commit 或還原。不對整個 `openspec/specs` 下還原指令。工作區乾淨後才能 `handoff-finish` 重試 |
| 步驟 3–4（封存已搬移、未提交） | 髒 | 已封存 | 拒絕（工作區不乾淨，既有規則） | 手動 commit 封存、執行 `doc-updater`、commit 文件，再 `handoff-cleanup --abandon` |
| 步驟 5，沒有留下文件變更 | 乾淨 | 已封存 | 拒絕（新規則：Change 已封存） | 手動執行 `doc-updater` 並 commit，再 `handoff-cleanup --abandon` |
| 步驟 5，留下部分文件變更 | 髒 | 已封存 | 拒絕（工作區不乾淨） | 封存 commit 保留；檢視留下的文件變更，補完後 commit 或還原，工作區乾淨後 `handoff-cleanup --abandon` |
| 步驟 6（文件 commit 失敗） | 髒 | 已封存 | 拒絕（工作區不乾淨） | 手動 commit 文件，再 `handoff-cleanup --abandon` |

新規則：`handoff-finish` 重試前檢查 finish worktree 的 `openspec/changes/<change>/` 是否還在；不在就拒絕，不開啟也不傳訊，訊息寫明手動補完後以 `handoff-cleanup <change> --abandon` 結束。這樣重試不會把 session 導向一定會停下的指令。`handoff-route` 對 blocked finish 的通知改為同時列出兩種下一步（未封存時重試、已封存時手動補完）。`handoff-cleanup --abandon` 要求各 worktree 乾淨，所以手動補完一律以 commit 收尾。

最新紀錄為 `finish/blocked` 時，`handoff-role` 也在置換前檢查記錄的 finish worktree（未記錄時沿用 implementer worktree）。Change 已封存時拒絕置換，保留舊 Session、所有 `loop.yaml` 副本和 retry claim，並回報相同的手動完成指引。未封存的 blocked finish 仍可依既有置換規則交給新角色。

重試訊息改為：使用者已處理並要求重試，重新執行 `openspec-commit <change>`；保留既有的「未完成的 task」句，刪掉 spec 同步句（現在一律同步）與交付方式句。

規格「Select exactly one unarchived change」的停止指的是不封存、不 commit、不編輯文件；迴圈中仍照「Loop completion ends with a finish record」寫 blocked 交件單，兩者不衝突。

替代方案 A：忽略舊的 `delivery` 鍵。否決，因為 `delivery: pr` 會無聲地變成不交付。
替代方案 B：封存後也讓重試接續。否決，那就是把剛移除的續跑規則加回來。

### 6. 圖稿

實作時把 `docs/diagrams/openspec-commit-flow.svg` 的內容搬到 `docs/diagrams/local-development-finish.svg`（既有連結不用改），狀態標示由「規劃中」改為「已確認」，並刪除 `openspec-commit-flow.svg`。其餘把遠端交付畫成 `openspec-commit` 一部分、或提到 delivery 的圖（`development-lifecycle.svg`、`skill-workflow-architecture.svg`、`agent-handoff-loop.svg`、`agent-handoff-start.svg`、managed 的 `repo-handoff.svg`）只改受影響的方塊與文字。`review-workflow.svg` 屬於審查 Skill，不改。

### 7. TDD 策略與測試邊界

| 對象 | 驗證方式 | Red |
|---|---|---|
| `scripts/select-change` | 新檔 `tests/test_select_change.sh`，在暫存 Git repo 實際執行腳本，檢查決策 2 表格每一列的輸出與 exit code。不放進 `tests/test_openspec_commit.sh`：該檔以區段名稱執行時會在既有區段因未定義的變數提前結束，到不了新斷言 | task 1.1 同時加入只處理參數、一律輸出 `status=none`／`reason=not-implemented` 的可執行骨架，Red 是各案例的輸出或 exit code 斷言失敗，不是「找不到腳本」 |
| `handoff-start` 不寫 `delivery` | `tests/handoff/start.sh`：新建的 `loop.yaml` 的 finish 區段沒有 `delivery` 鍵 | 現行程式會寫入，斷言失敗 |
| `roles.yaml` 的舊設定被拒絕 | `tests/handoff/start.sh`、`tests/handoff/doctor.sh`，以及涵蓋 `handoff-role` 的既有區段：只有舊鍵、只有 placeholder、有效的新範本三種 | 現行程式接受舊設定並開啟 session，斷言失敗 |
| 既有 `loop.yaml` 的舊設定被拒絕（首次手動、blocked 重試、auto、置換 finish 角色四條路徑，各有「只有舊鍵」與「只有 placeholder」兩案）；已封存時拒絕重試；重試訊息 | `tests/handoff/finish.sh`、`tests/handoff/route.sh`，以及涵蓋 `handoff-role` 的既有區段：假宿主沒有收到關閉、開啟或訊息，`loop.yaml` 與 finish worktree 沒有改變 | 現行程式關閉舊 session、開啟 finish 或送出訊息，斷言失敗 |
| 合法的重試不受影響 | `tests/handoff/finish.sh`：新 loop 已 blocked、Change 未封存、工作區乾淨時仍會重試，原 session 存在與已消失各一案 | 屬於保留行為，改動前後都通過；用來防止新檢查誤擋 |
| `tests/handoff/install.sh` | 只刪除因範例檔改變而失效的字串斷言，並把直接呼叫 `ho_render` 的 fixture 改成新的參數順序 | 不要求 Red：這裡沒有新增行為 |
| `openspec-commit` 的 agent 行為 | `tests/acceptance/openspec-commit.md` 的可重播案例；重播結果記在 PR 或 Work Item | 不適用（自動化不可行）：實作前先寫好案例的預期呼叫與禁止項目，實作後重播並記錄實際結果 |
| Skill 結構（frontmatter、連結、安裝後三處一致） | 既有靜態檢查 | 不適用 |
| 被弄壞的既有字串斷言 | 刪除，不改寫（`tests/test_openspec_commit.sh`、`tests/test_repo_handoff.sh`、`tests/handoff/install.sh`） | 不適用 |

驗收題庫的調整：

- `tests/acceptance/openspec-commit.md` 保留並改寫：OC-01（改為新的主流程）、OC-05（工作區有未提交內容就停下）、OC-06、OC-24、OC-26、OC-27、OC-28、OC-30、OC-31、OC-36、OC-39（一律同步，不限迴圈）、OC-40、OC-41、OC-43、OC-44、OC-45、OC-46。
- 刪除：OC-02～04、OC-07～23、OC-25、OC-29、OC-32～35、OC-37、OC-38、OC-42、OC-47。
- 新增（沿用下一個編號，不重排既有編號）：
  - 選定：沒指定且只有一個；多個未指定；指定的名稱不是未封存 Change；沒有未封存 Change；已封存未提交的殘留不續跑。
  - 文件範圍（每案都要能核對步驟 5 傳入的分支名、實際檢視的 commit，以及有沒有做步驟 6）：實作 commit 都帶 change 名稱；都不帶（仍在範圍內）；只有部分帶（仍全部在範圍內）；分支名含斜線；存在與分支同名的 tag（傳入的仍是分支名）；detached HEAD（停下）；在 base 分支上執行（停下，不是「沒有文件影響」）；`doc-updater` 檢視後回報沒有文件影響；`doc-updater` 回報有被排除的 merge commit（回報保留這項限制）；有受影響的文件但全部被略過（回報為未更新並列出略過的目標）。
  - 回報：封存 commit 與文件 commit 的路徑都是完整 repo 相對路徑，長路徑與不同目錄的同名檔分得出來。
  - 模型未知時，三種情況各一案：有文件變更（兩個 commit 都沒有 model trailer）、沒有文件影響（只有封存 commit）、文件更新停下（只有封存 commit）。
  - 其他：請求同時要求更新 PR（只做本地，回報指向 `repo-pr`）；迴圈中文件更新停下時的 blocked 交件單與其 `head`。
- `tests/acceptance/shared.md`：C-79 改為檢查 finish 的 prompt 不指向任何 PR 入口（不再呼叫 `ho_delivery_text`）；C-189、C-190 的呼叫順序改為先 commit 封存再更新文件，引用傳遞的判定不變。
- `tests/acceptance/git-commit-writer.md` 的 WC-12：情境改成「`openspec-commit` 重跑時 Change 已封存而停下，沒有呼叫 writer」，判定仍是既有 commit 不被 amend 或重做。只改案例的情境，不改 writer 的 Skill。

每個 task 結束跑該 task 的 focused test 與受影響的測試檔；提交前跑 `tests/` 下全部 `test_*.sh`。

## Risks / Trade-offs

- [流程進行中有別的程式在同一個 worktree 寫檔，會被收進封存或文件 commit] → 接受：前提是單一寫入者（決策 3）。回報列出每個 commit 的路徑，發現時由使用者處理。
- [封存完成後停下（步驟 3 之後），重跑 `openspec-commit` 不會接續] → 回報必須寫明封存路徑、已有的 commit 與剩下的手動步驟。這是使用者接受的代價。
- [某一步「可能已成功但沒拿到結果」（例如 writer 回報失敗但 commit 其實已建立）] → 不重做該步；以 `git status` 與 `git log -1` 的實際狀態回報停點，交給使用者判斷。
- [交接迴圈中封存後停下，loop 只能以 `handoff-cleanup --abandon` 結束，紀錄上是放棄而不是完成] → 接受；`docs/skills/agent-handoff.md` 與 `scripts/handoff/README.md` 寫明各停點的手動步驟（決策 5 的表）。
- [分支上有不屬於這個 Change 的 commit 時，`--branch` 的文件範圍會比 Change 大] → 接受：`doc-updater` 以 HEAD 的現況更新文件，多看到的 commit 只會讓它多檢查幾份文件。
- [只由 merge commit 帶進來的變更不在 `doc-updater` 的檢視範圍內，`--branch` 與 `--range` 都一樣] → 這是 `doc-updater` 的既有限制，本 Change 不改它；收尾回報原樣列出被排除的 merge commit，由使用者判斷要不要另外檢查文件。
- [在 base 分支上直接收尾時文件不會自動更新] → 走「停下」並回報 `--range` 的做法；不是無聲略過。
- [文件 commit 沒有經過人工 review] → 使用者的決定；文件獨立成一個 commit，可以單獨檢視與 revert。
- [`change-impl-review` 仍保留由 `openspec-commit` 呼叫的「最終版 Review」（Skill 一節、`change-review` 規格一條 requirement 與一個 scenario、兩個驗收案例、一節說明文件），本 Change 落地後沒有呼叫者] → 不在本 Change 處理，由 Issue #27 追蹤。使用者 push 後要審 PR 時，照一般的 PR 審查指定 PR 即可。
- [`agent-crew-launcher` 規格的情境名稱「Codex finish needs network for PR delivery」仍把 `handoff-net` 說成 PR 交付用] → 行為沒變，只是名稱過時；OpenSpec 不允許在 MODIFIED 中改掉既有情境名稱，留待之後整理該規格時處理。
- [專案 Skill 已升級但使用者的 handoff runtime 仍是舊版：finish prompt 仍會寫「交付方式：local」，`delivery: pr` 會無聲地不交付] → 不加偵測，因為沒有任何現存設定使用 `pr`；升級順序照既有文件（runtime 與專案 Skill 一起升級）。
- [使用者本機的 `.agent-handoff/roles.yaml` 與進行中的 `loop.yaml` 仍有 `delivery`，升級後會被拒絕] → 這是預期行為；錯誤訊息指出要刪的地方，並在升級說明中列出。

## Migration Plan

1. `rescope-doc-updater-by-change` 已合併進 `main`；實作前確認本分支包含它（`template/common/skills/doc-updater/scripts/resolve-range` 存在）。
2. 依 `tasks.md` 實作；runtime 與專案 Skill 一起升級：先 `bash scripts/handoff/install.sh`，再 `bash scripts/skills/install.sh`，期間沒有進行中的 loop。
3. 使用者在自己的 `.agent-handoff/roles.yaml` 刪掉 finish 範本的 `delivery:` 與 prompt 裡的「交付方式」句（可對照 `roles.example.yaml`），以 `handoff-doctor` 確認通過。
4. 回復方式：revert 本 Change 的 commit 並重跑兩支 installer；`roles.yaml` 需要手動加回 `delivery:`。

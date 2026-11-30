# Design

## Context

`simplify-post-format-and-trailers` 歸檔後，`github-issue` 與 `github-pr` 的貼文格式已經簡化，但兩個 skill 仍然綁著平台與工具：

- **名稱**：skill、兩組委派 agent、規則檔、managed 文件與圖、文件頁、驗收題庫、兩支測試都以 `github` 命名。目前 repo 中（不含歷史紀錄與已安裝副本）有 60 多個檔案引用這些名稱。
- **指令**：`github-issue/SKILL.md` 有 14 行、`github-pr/SKILL.md` 有 16 行 `gh` 指令散在各步驟中；本文另有一段說明「用 MCP 時自行換成對應的工具」。
- **目標**：skill 的操作表把「explicit repository」列為 create 的前提。規格本身只要求「以完整的 host／owner／repo 明確傳給工具」，沒有要求由使用者指明。
- **工具**：規格只說「可用的 gh 或 GitHub MCP」，兩者都可用時沒有規定先用哪一個。
- **回讀**：規格要求每一次寫入都以回傳的識別碼再讀一次並比對內容。`change-review` 與 `openspec-commit` 的規格依賴其中的 Review 回覆與 Closure 回讀（前者 14 處、後者 7 處提到）。
- **安裝**：`scripts/skills/install.sh` 用 `rsync` 複製、不加 `--delete`，所以改名後舊目錄會留在已安裝的專案裡。installer 已有兩段「只移除未修改的舊檔」的邏輯（`check-identity.sh`、舊的 `acceptance-cases.md`），用 git blob id 比對。
- **交接迴圈**：runtime 的收尾 prompt（`scripts/handoff/lib/handoff.sh` 的 `ho_delivery_text`）與 `roles.example.yaml` 都寫著 `github-pr update`。專案自己的 `.agent-handoff/roles.yaml` 只在不存在時複製一次，之後由使用者自行編輯。

使用者已確認的決定記在 Work Item `WI-20261130-issue-queue-skills` 的 D-006、D-009、D-012、D-013。

## Goals / Non-Goals

**Goals**

- 兩個 skill 與所有相關檔案改用不含平台的名稱，並讓已安裝的專案在重跑 installer 後不留下未修改的舊副本。
- 不必指明 repository 就能操作；推斷由腳本每次執行，不留設定檔。
- 工具的選擇有固定順序；本文與工具指令分開，新增一種工具時只需要加一份參考檔。
- 回讀的成本與寫入的風險相稱。
- 遇到 GitLab 時明確停止。

**Non-Goals**

- label、assignee、認領、原生相依、`Closes`（下一個 change）。
- GitLab 的任何指令或測試。
- 其他 skill 的名稱前綴。
- 貼文格式、trailer、關聯寫法（上一個 change 已定，這次不動）。
- OpenSpec capability 目錄的改名（見 D9）。

## Decisions

### D1：名稱對照；先做純改名，再做行為變更

| 類別 | 現在 | 改成 |
|---|---|---|
| skill | `github-issue`、`github-pr` | `repo-issue`、`repo-pr` |
| agent（Claude `.md`、Codex `.toml`） | `github-issue-agent`、`github-pr-agent` | `repo-issue-agent`、`repo-pr-agent` |
| 規則檔 | `.claude/rules/github-handoff.md` | `.claude/rules/repo-handoff.md` |
| managed 文件與圖 | `docs/github-handoff.md`、`docs/diagrams/github-handoff.svg` | `docs/repo-handoff.md`、`docs/diagrams/repo-handoff.svg` |
| 文件頁 | `docs/skills/github-{issue,pr}.md` | `docs/skills/repo-{issue,pr}.md` |
| 驗收題庫 | `tests/acceptance/github-{issue,pr}.md` | `tests/acceptance/repo-{issue,pr}.md` |
| 測試 | `tests/test_github_handoff.sh`、`tests/test_github_pr_publication.sh` | `tests/test_repo_handoff.sh`、`tests/test_repo_pr_publication.sh` |

- 以 `git mv` 改名，保留歷史。三個共用區塊的標記（`shared-frame`、`attribution-trailers`、`review-identity`）註解裡的 skill 名稱一併更新；區塊內容不變。
- skill 的標題與說明仍會提到 GitHub：這次實際支援的平台只有 GitHub，觸發詞（「建立 issue」「開 PR」等）也不變。名稱不含平台，內容照實說明目前支援什麼。
- 案例代號前綴 `GI-`、`GP-` 不動：測試以代號當錨點，改了只有成本。
- `docs/agent-protocol.md` 會散布到其他專案，內容改了 skill 名稱，版本由 2.8.0 升為 2.9.0。
- **順序**：第 1 組 task 只改名、不改行為，改完後全部既有測試（改名後）必須通過，才開始後面的行為變更。這樣改名的差異與行為的差異不會混在同一個 commit 裡。

**不採用**：保留舊名稱當別名。兩套名稱並存會讓 Agent 觸發到舊的那一份，也讓之後每次修改都要改兩處。

### D2：推斷腳本 `scripts/resolve-repo`

放在兩個 skill 各自的 `scripts/` 下，兩份內容逐位元相同，由測試比對（與共用區塊的做法一致）。skill 必須自足，所以不放在共用位置。

**介面**

```
resolve-repo [--remote <name>]
```

標準輸出為 `key=value`，每行一筆：

```
status=resolved          # resolved | ambiguous | none
reason=                  # 見下表；resolved 時為空
host=github.com
host_confirmed=yes       # yes | no
owner=acme
repo=widgets
platform=github          # github | gitlab | unknown
remote=origin
source=single            # single | same-repo | default | named
cli=gh                   # 該平台的 CLI 是否在 PATH 上：gh | none（只查 PATH，不執行）
candidate=origin github.com/acme/widgets github confirmed
push=origin github.com/acme/widgets confirmed
pushread=origin github.com/acme/widgets confirmed
```

- `candidate=` 每個 remote 一行，任何狀態都會列出。URL 解析不出來的 remote 寫成 `candidate=<remote> unparsed`。
- `push=` 每個 remote 的每個 push 目的地一行，同樣標明 host 是否已確認；解析不出來的寫成 `push=<remote> unparsed`（見「push 目的地」）。
- `pushread=` 緊接在每一行 `push=` 之後：git 讀取那個 push 目的地時實際會連到的位置，以及它的 host 是否已確認（見「push 目的地」）。
- 輸出只含由 URL 推得的 host／owner／repo，不轉抄原始 URL，URL 中的帳號與 token 不會出現。
- exit code：`0` resolved、`2` ambiguous、`3` none。
- 只執行 `git`；不執行 `ssh`、`gh` 或其他程式，不連網、不讀 credential、不寫任何檔案或 git config。

| `status` | `reason` | 情況 |
|---|---|---|
| `none` | `not-a-repository` | 不是 git repo |
| `none` | `no-remote` | 沒有 remote |
| `none` | `unparsed` | 沒有一個 remote 的 URL 解析得出來，或 `--remote` 指定的 remote URL 解析不出來 |
| `none` | `unknown-remote` | `--remote` 指定的 remote 不存在（不改用別的 remote） |
| `ambiguous` | `several-repositories` | 多個不同的 repo，沒有可用的預設 |
| `ambiguous` | `conflicting-defaults` | 兩個以上的預設紀錄指向不同的 repo |
| `ambiguous` | `default-not-unique` | 預設紀錄沒有 host，而且對得上不只一個候選 |
| `ambiguous` | `unparsed-remote` | 有 remote 解析不出來，不能確定只有一個 repo |

**URL 解析**

- 用 `git remote get-url <name>` 取 URL，所以 `url.<base>.insteadOf` 的改寫會被套用。
- 支援 `https://host/owner/repo(.git)`、`ssh://[user@]host[:port]/owner/repo(.git)`、`[user@]host:owner/repo(.git)` 三種形式。
- 最後一段是 repo，之前的全部是 owner（GitLab 的子群組會有多段）。
- `https://`、`ssh://` 形式的 host 或路徑含 `%` 時視為解析不出來：git 會先解碼再使用，腳本不解碼，不能以 git 不會使用的名稱回報。scp 形式由 git 原樣交給 ssh，保留字面值。URL 中的帳號與密碼部分在判斷前就去掉，不論是否編碼。

**SSH 別名與 host 的確認**

不呼叫 `ssh -G`：它會評估 `Match exec`，可能執行使用者設定中的任意指令，腳本無法保證唯讀。改為把 SSH 設定檔當成文字讀取，而且只在能排除其他可能時才算確認。

- 以 HTTPS 連線的 remote 不受 SSH 設定影響，host 照原樣採用，`host_confirmed=yes`。
- 以 SSH 連線的 remote（`ssh://` 與 scp 形式），讀取使用者的設定檔（預設 `~/.ssh/config`）與系統的設定檔（預設 `/etc/ssh/ssh_config`）：
  0. git 被設定成改用別的 SSH 指令時，上述兩個檔案不一定是實際生效的設定：`git config --get core.sshCommand` 有值，或環境變數 `GIT_SSH_COMMAND`、`GIT_SSH` 有值，一律 `host_confirmed=no`。只檢查有沒有值，不執行也不輸出它的內容。
  1. 任一個檔案存在但讀不到，或含有 `Match`、`Include`、`CanonicalizeHostname`：無法排除其他規則，`host_confirmed=no`。
  2. 否則找出所有「適用於這個 host 而且設定了 `HostName`」的項目：`Host` 的樣式（字面、`*`、`?`，含 `!` 否定的項目一律視為可能適用）對得上這個 host 的區塊，以及寫在任何 `Host` 之前的全域 `HostName`。
     每個項目分成「確定適用」與「可能適用」：樣式裡沒有 `!` 否定、而且有一個樣式對得上，或全域的 `HostName`，是確定適用；樣式裡有任何 `!` 否定的項目，不論否定是否排除這個 host，一律算可能適用（腳本不重現 SSH 的否定規則）。
     樣式含字母、數字與 `. _ - * ?` 以外的字元（例如引號、方括號、行尾註解）的項目，同樣一律算可能適用：OpenSSH 與 Bash glob 對它們的解讀可能不同。`HostName` 必須是單一個只含字母、數字、`.`、`-` 的主機名，否則不採用（引號、註解、`%` 代換都算）。讀不懂的行（例如指令名稱被引號包住）讓兩個檔案的判斷都視為無法排除其他規則，同第 1 點。`Host` 樣式保留原本的大小寫，與 git 傳給 SSH 的原始 host（同樣保留 URL 上的大小寫）做大小寫敏感的比對；輸出的 repository host 在比對之後才轉成小寫。
     - 有任何「可能適用」的項目：`no`。
     - 沒有任何適用的項目：host 有「.」時照原樣採用（`yes`）；沒有「.」時視為無法確認的別名（`no`）。
     - 恰好一個確定適用的項目，而且 `HostName` 不含 `%` 代換：採用該 `HostName`（`yes`）。字面別名與有「.」的 host 都適用同一條規則。
     - 超過一個，或 `HostName` 含代換：`no`。SSH 以先出現的為準，但腳本不重現完整的優先規則，寧可回報無法確認。
- `host_confirmed=no` 時 `host` 保留 URL 上的原字串，平台為 `unknown`；skill 不自行推測，直接詢問（D3）。push 目的地套用同一套判斷。

**多個 remote 的決定順序**

1. `--remote <name>`：直接採用（`source=named`）；不存在為 `none/unknown-remote`，解析不出來為 `none/unparsed`，都不改用別的 remote。
2. 沒有一個 remote 解析得出來：`none/unparsed`（不論 remote 有幾個）。
3. 有些解析得出來、有些不行：`ambiguous/unparsed-remote`。
4. 所有 remote 解析出同一個 host／owner／repo：採用（`single` 或 `same-repo`）。此時預設紀錄不影響結果，無效的紀錄直接忽略。
5. 預設紀錄 `remote.<name>.gh-resolved`（`gh repo set-default` 寫入）：值為 `base` 指該 remote 自己的 repo；值為 `host/owner/repo` 必須與某個候選完全相同；值為 `owner/repo` 必須恰好對上一個候選。
   所有有效的預設紀錄指向同一個候選時採用（`source=default`）；指向不同候選為 `conflicting-defaults`；沒有 host 且對上多個為 `default-not-unique`；對不上任何候選或值的形式無法辨識的紀錄視為不存在。
6. 其餘情況為 `several-repositories`。**不依名稱或順序猜測**：fork 的情況下 `origin` 與 `upstream` 哪一個才是開 Issue 的地方，因人而異。

`gh-resolved` 只是 git config 裡的一個值，沒有安裝 `gh` 的人也可以用 `git config remote.upstream.gh-resolved base` 設定。實作時要以 `gh` 的文件或原始碼確認這個設定的寫法與值的形式，並把確認結果寫進測試的 fixture 說明。

**push 目的地**

- 目標 repo 的推斷只看 fetch 端（`git remote get-url <name>` 的結果，也就是第一個 `url`）。push 目的地另外回報：對每個 remote 執行 `git remote get-url --push --all <name>`，每個結果解析後輸出一行 `push=`。
- 只有一個 `url`、沒有 `pushurl` 的 remote，push 目的地也可能與 fetch 不同：`url.<base>.pushInsteadOf` 只改寫 push。`--push --all` 的結果已包含這個改寫，所以同樣以它為準。
- 沒有設定 `pushurl` 的 remote 也可能有多個目的地：同一個 remote 設了兩個 `url` 時，fetch 只用第一個，push 會推到全部。所以不能以「沒有 `pushurl`」推定只有一個目的地，一律以 `--push --all` 的結果為準。
- 每個 push 目的地另外算出「讀取它時實際會連到哪裡」：`git ls-remote --get-url <push URL>`（離線，只套用 `insteadOf` 改寫），結果再走一次同樣的 URL 解析與 host 確認，輸出為 `pushread=`。
  讀取端的 host 要獨立確認：push 走 HTTPS 而讀取被改寫成 SSH 時，兩者的 host／owner／repo 字面可以相同，但 SSH 那一端可能因為別名或 `core.sshCommand` 而無法確認。
- 這是為了 `repo-pr create`：git 以 remote 名稱 push 時會推到該 remote 的**所有** push URL；fetch 與 push 也可以指向不同的 repo。只看第一個 URL 會漏掉其餘目的地。

**平台判斷**（只看已確認的 host）

- `github.com`、結尾為 `.ghe.com`：`github`。
- `gitlab.com`、第一段為 `gitlab` 的 host（例如 `gitlab.example.com`）：`gitlab`。
- 其他，以及 `host_confirmed=no`：`unknown`。

**不採用**

- 推斷一次後寫成設定檔：使用者已決定每次算（D-012）。設定檔會過期，而且檔案該不該進 git 沒有好答案。
- 用 `gh repo view` 取得目標：需要連網與登入，而且只有 `gh` 的使用者能用。
- 多個 remote 時預設 `origin`：在 fork 的 checkout 裡會把 Issue 開到自己的 fork。
- 用 `ssh -G` 解析別名：見上。

### D3：明確指示優先；解不出來就停下來問

- 優先順序：這次任務中使用者指明的 repo → 專案規則明寫的 repo（例如預設分支上 `AGENTS.md` 的明文）→ 推斷結果。以完整 URL 指定的 Issue 或 PR，直接以該 URL 的 repo 為目標。
- 指明的 repo 與 checkout 不同時照指明的做，並在回報中說明兩者不同。
- 請求與本機資訊對不起來（例如只講了部分名稱，而候選中沒有相符的）時停下來問，不猜。
- `ambiguous`、`none`，或唯一候選的 `host_confirmed=no`：列出找到的候選與 `reason`，在任何遠端呼叫、push 或 commit 之前詢問；並提示設定預設 repo 後下次不必再問。
- 推斷出的目標一律以完整的 host／owner／repo 明確傳給工具。工具自己的預設 repo 不能取代它。既有的「只比對 host 不夠」與 fork 的 base／head 核對不變。
- `repo-pr`：推斷結果是 **base** repo。head repo 仍由 head 分支實際發布的位置決定（既有規則），兩者可以不同。
- `repo-pr create` 在 stage、commit、push 之前，先確認 head 分支要推送的 remote 的**全部** push 目的地（`push=` 各行）：必須恰好一個、host 已確認（不是 `unconfirmed` 或 `unparsed`），而且是已確認的 head repo。
  已確認的 head repo 只有兩種：推斷出的 base 本身（在同一個 repo 開 PR 的一般情況），或使用者在這次任務中指明為 head 的 repo（fork）。
  有多個目的地，或唯一的目的地不屬於這兩種，就在 commit 與 push 之前停下來回報；不修改 remote 設定。既有 Step 5 的 `git remote get-url --push` 改為讀取全部目的地。
- **寫入與讀取必須證明落在同一個 repo。** git 對「讀」與「寫」套用不同的 URL 改寫，三個指令的實際對象可能不同：
  - `git push <remote>` 的目的地就是 `git remote get-url --push --all <remote>` 回報的那些（已含 `pushInsteadOf`；有明確 `pushurl` 時用 `pushurl`）。
  - `git ls-remote <remote>` 讀的是 fetch URL；fetch 指向 base、push 指向 fork 時，它會到 base 上找 head 分支。
  - 把 push URL 直接交給 `git push <URL>` 也不可靠：git 會把它當成一般 URL 再套一次 `pushInsteadOf`，可能推到別處。
  因此：
  1. **寫入一律經由 remote 名稱**（`git push <remote> HEAD:refs/heads/<head-branch>`），目的地以 `--push --all` 的結果為準，而且已核對為恰好一個、已確認的 head。不把 URL 直接交給 `git push`。
  2. **讀取的對象是那個目的地的 URL**（`git ls-remote <目的地 URL> refs/heads/<head-branch>`）。使用之前必須成立：對應的 `pushread=` 解析得出來、它自己的 host 已確認，而且與核對過的 `push=` 是同一個 host／owner／repo。
     兩端各自確認之後才比對；讀取端的 host 未確認時，即使字面上的 host／owner／repo 相同也不算成立。
  3. 第 2 項不成立，或任何一步解析不出來：在任何遠端讀取、stage、commit、push 之前停下來詢問，回報兩端的 repo 與未確認的原因，不修改 remote 設定。
  發布前檢查 ref 是否已存在、發布後回讀 SHA，都用第 2 項的讀取方式。URL 只作為 git 的參數，不寫進回報或貼文。
  需要發布尚未上傳的 predecessor base 分支時，對 base 套用同一套規則：經由 remote 名稱寫入、目的地核對為 base、讀取的位置證明是同一個 repo。

### D4：工具順序固定；被拒絕與結果不明都不換工具

**選擇順序（寫入之前）**

1. 這次任務中使用者指名的工具，或專案規則明寫的工具。
2. 平台的 CLI（GitHub 為 `gh`）。
3. 該平台已設定的 MCP。

五種情況分開處理：

| 情況 | 發生時點 | 處理 |
|---|---|---|
| 工具不可用：未安裝、未登入目標 host | 寫入之前 | 回報，改看順序中的下一個工具 |
| 缺少這次需要的操作 | 寫入之前 | 回報缺口，改看下一個工具 |
| 平台明確拒絕這個操作（權限資訊已明示不允許，或寫入的回應是拒絕） | 寫入之前或之後 | 該操作停止並回報；**不經其他工具再試** |
| 寫入結果不明（逾時、沒有可辨認的結果） | 寫入之後 | 先查實際狀態；確定之前不重送，也不換工具重送 |
| 權限資訊不完整，但沒有已知的拒絕 | 寫入之前 | 照授權執行，以實際回應判斷（既有規則） |

- 改看下一個工具不擴大授權。偏好或回應較慢不算不可用。
- 被明確指名的工具不可用時不自行改用別的，回報原因。
- 平台為 `unknown` 時：明確指示指出平台，或選定的 GitHub 工具在自己的情境中確認它服務這個 host（例如 `gh` 已設定該 host），才視為 GitHub 繼續；否則詢問。

這與現行規則一致：現行 `github-pr` 已規定「拒絕不經另一個工具重送」「缺少操作時可改用另一個已設定的工具」。這次新增的只有「兩者都可用時先用哪一個」，以及把未安裝與未登入也列為可以往下的情況（現行規格的「gh is unavailable but MCP is usable」已允許）。

CLI 排在 MCP 前面的理由：CLI 的指令可以完整寫在參考檔裡並離線檢查；MCP 的工具名稱因伺服器而異，只能描述所需的能力。

這段規則與 D3 寫成兩個 skill 共用的區塊 `<!-- target-and-tool:start -->`…`<!-- target-and-tool:end -->`，兩份逐位元相同，由測試比對。

### D5：本文寫動作，參考檔寫指令

`SKILL.md` 用動作名稱描述遠端操作，不出現指令列。每個 skill 的 `references/` 下每種工具一份：

- `tool-gh.md`：每個動作一段，內容是現在散在本文裡的 `gh` 指令，維持 `-R <host>/<owner>/<repo>` 與 `--hostname <host>`。
- `tool-github-mcp.md`：每個動作寫明所需的能力與參數，並以官方 GitHub MCP server 的工具名稱為例，註明名稱因伺服器而異；找不到對應能力時視為缺少該操作（D4 表中的第二種情況）。
  實作時以官方文件確認工具名稱，不憑記憶填寫。
- `tool-gitlab.md`：只寫「尚未支援」，沒有任何指令（D6）。

動作清單（名稱在實作時可微調，但三處必須一致）：

| skill | 動作 |
|---|---|
| `repo-issue` | `tool.check`、`issue.search`、`issue.read`、`issue.create`、`issue.comment`、`comment.read`、`issue.close` |
| `repo-pr` | `tool.check`、`pr.find`、`pr.read`、`compare.read`、`pr.create`、`pr.edit-body`、`pr.comment`、`comment.read`、`pr.close` |

- 選定工具之後才讀那一份參考檔，不讀其他工具的。
- 測試比對三個集合：`SKILL.md` 提到的動作、`tool-gh.md` 的動作、`tool-github-mcp.md` 的動作，必須相等；`SKILL.md` 中不得有以 `gh ` 開頭的指令列。
- Git 的 commit 與 push 不是遠端平台的動作，仍寫在 `repo-pr` 的本文裡。

**不採用**：把兩個 skill 的工具參考合成一份共用檔。兩者的動作不同，合併後每個 skill 都會帶著用不到的內容，也破壞自足。

### D6：GitLab 只留位置

- 平台為 `gitlab` 時，兩個 skill 在任何遠端呼叫之前停止，回報「GitLab 尚未支援」，並指出 `tool-gitlab.md`。
- 不嘗試以 `gh` 或 GitHub MCP 操作，也不組出 `glab` 指令。
- 這次沒有 GitLab 的測試替身；只測「停止並回報」。

### D7：回讀分兩級

| 等級 | 寫入種類 | 確認方式 |
|---|---|---|
| 完整回讀（與現在相同） | 建立 Issue；建立 PR；更新 PR 說明；關閉 Issue 或 PR；Review 回覆；Closure；批准紀錄 | 以回傳的識別碼從平台再讀一次，核對目標與內容或狀態 |
| 確認回傳結果 | Issue 的進度留言；PR 的 Changes（修正回報）與一般進度回覆 | 工具回報成功，且回傳的 URL 指向預期的 host／owner／repo 與那一張 Issue 或 PR；不再讀取內容 |

- **只有明確屬於那三種的留言才用「確認回傳結果」**：Issue 的進度留言、PR 的 Changes 回覆、PR 的進度回覆。其餘一律完整回讀，包括分類不明的留言，以及同時符合兩級的留言（例如既回報修正又帶 Closure、Review 或批准紀錄）。
- 兩級共通：逾時、沒有回傳 URL、URL 指向別處、或回讀失敗，都視為結果不明，先查實際狀態，不重送，也不換工具重送。
- **委派 agent 的回報要寫明用了哪一級**（`read-back` 或 `returned-url`）。`confirmed` 的定義由「回讀吻合」改為「通過了這個寫入適用的確認等級」；`unconfirmed`、`failed` 不變。
  呼叫端要把貼文當成後續步驟的依據時（審查紀錄、ready-to-merge、關閉），必須同時收到 `confirmed` 與 `read-back`。
  `change-review` 與 `openspec-commit` 委派的都是 Review 回覆、PR 說明更新與 Closure，本來就屬於完整回讀，所以它們的行為與規格不變；這一條是防止日後有人把證據塞進進度留言。
- **對外的政策文字要一致。** `docs/agent-protocol.md` §1 與規則檔 `repo-handoff.md` 現在寫「每次寫入後回讀結果」，改為「每次寫入後依 skill 定義的等級確認結果」；`tests/test_repo_handoff.sh` 中檢查 protocol 含有 `read the result back` 的斷言同步調整。
  `github-change-handoff` 規格「Permission metadata is incomplete」場景中的「validate its response and stored result」也改為依等級確認。

**與先前討論的差異（使用者已同意，Work Item D-016）**：先前的提案是「一般留言降級」。盤點規格後發現 Review 回覆、Closure 與批准紀錄的回讀被 `change-review` 和 `openspec-commit` 當成後續步驟的前提（例如「回讀不符則該輪為 blocked」「先確認 Closure 再關閉」）。
把它們也降級會改到那兩個 capability 的行為，所以這三種留言維持完整回讀；建立 Issue 也維持。實際降級的只有進度留言與修正回報。

### D8：舊副本的清理與警告

**清理對象**（都在目標專案內）

- skill 目錄：`.claude/skills/github-{issue,pr}/`、`.agents/skills/github-{issue,pr}/`。
- agent：`.claude/agents/github-{issue,pr}-agent.md`、`.codex/agents/github-{issue,pr}-agent.toml`。
- 規則檔：`.claude/rules/github-handoff.md`、`.agents/rules/github-handoff.md`。
- managed 文件：`docs/github-handoff.md`、`docs/diagrams/github-handoff.svg`。

**出貨紀錄**

現有的兩段清理是「一個固定路徑對一份 blob 清單」。這次有多個路徑與整個目錄，共用一份平鋪的 blob 清單會出錯：使用者在舊 skill 裡多放一個檔案，只要內容剛好等於另一個出貨過的檔案，逐檔比對就會全部命中。
所以比對必須綁定路徑，目錄還要綁定版本。紀錄放在 `scripts/skills/retired-rename-manifest.txt`，由 git 歷史以固定的指令產生（指令寫在檔頭），有三種行：

```
F <目標相對路徑> <mode> <blob>                 # 單一檔案：該路徑出貨過的一個版本
S <skill> <版本代號> <相對路徑> <mode> <blob>   # skill 目錄的一份完整快照中的一個檔案
X <skill> <相對路徑> <mode> <blob>              # 曾在該路徑出貨、後來從範本移除的檔案
```

- 「出貨過的版本」定義為：`main` 的歷史中，每一個改動過該路徑的 commit 當時的內容。來源路徑是 `template/common/` 下的對應位置（已安裝的副本是它的逐位元複本）。
- `S` 的一個版本代號對應該 skill 目錄在某個 commit 的完整檔案清單。
- `<mode>` 是 git 記錄的檔案模式（`100644` 或 `100755`）。blob 只涵蓋內容，同一份內容改了執行權限後 blob 不變，所以權限必須另外比對：已安裝的檔案是否可執行，要與 `<mode>` 一致。
- 出貨過的檔案類型只有一般檔案；出貨過的子目錄只有這些檔案路徑的上層目錄。
- 測試從歷史重新產生並與檔案逐行比對；歷史不完整（shallow clone）時該測試明確跳過並印出原因。

**判斷方式**

- 單一檔案：是一般檔案，且 blob 與執行權限等於該**同一路徑**的某一行 `F`，才刪除。內容等於別的路徑出貨過的檔案不算。
- skill 目錄整個一起判斷，全部成立才移除：
  1. 目錄內每個項目都是一般檔案或目錄；有 symlink、裝置檔或其他類型就保留。
  2. 存在一個版本 `V`，`V` 列出的每個路徑都在目錄裡，而且 blob 與執行權限相同。
  3. 目錄裡不屬於 `V` 的每個檔案，都有一行相同 skill、相同路徑、相同 blob 與權限的 `X`（installer 不刪多出來的檔案，舊版本留下的檔案會這樣殘留）。
  4. 目錄裡的每個子目錄，都是第 2、3 項認可的某個檔案的上層目錄。空的子目錄、或只裝著未認可內容的子目錄，表示有人動過，整個保留。
  任何一項無法證明就整個保留。不同版本的檔案混在一起時第 2 項不成立。不做部分刪除：留下缺檔的 skill 比留下完整的舊 skill 更難判斷。
- 路徑上任何一層是 symlink 就不動並回報（沿用現有的逐層檢查）。
- 舊 `acceptance-cases.md` 在較早的版本裡是這兩個 skill 的一部分，後來移除，所以在出貨紀錄裡是 `X` 行，由這個整目錄的程序一併判斷。
  既有的「舊題庫清理」步驟用的是跨 skill 的 blob 清單、不比對權限、也不看同目錄的其他檔案，會繞過上面的規則；因此把 `github-pr`、`github-issue` 從那個步驟的清單移除，它只繼續處理 `openspec-commit`、`git-commit-writer`、`change-review` 三個 skill。
  結果：舊 skill 目錄整個相符時連同題庫一起移除；只要有任何一處對不上（包含題庫的權限被改過，或同目錄另一個檔案被改過），整個目錄連同題庫原樣保留。
- 保留時回報新名稱；skill 目錄另外提醒「舊 skill 在刪除前仍可能被觸發」。
- 冪等：第二次執行不再刪任何東西；保留的項目每次都回報同樣的訊息。

**警告（不修改）**

- 目標專案的 `.agent-handoff/roles.yaml` 含有 `github-pr` 或 `github-issue`：警告並指出新名稱。這個檔案是使用者的，installer 不改。
- 使用者已安裝的交接迴圈 runtime 仍在 prompt 裡寫 `github-pr`：沿用上一個 change 的警告機制，多檢查這個字樣，提示先升級 runtime。兩層仍然只支援同版一起升級。

**不採用**

- 直接 `rm -rf` 舊目錄：目標專案可能改過這些檔案，installer 不能替使用者決定丟掉。
- 平鋪的 blob 清單：無法分辨「出貨的檔案」與「內容相同但放在別處的檔案」。

### D9：OpenSpec capability 目錄不改名

`openspec/specs/github-issue`、`github-pr`、`github-change-handoff` 維持原名。OpenSpec 的 delta 只能改名 requirement，不能改名 capability；要改就得把整份規格（合計 1100 多行）以「全部移除」加「全部新增」的方式搬到新目錄，
審查時無法分辨哪些是搬移、哪些是修改。這三個目錄是規劃用的識別碼，不會安裝到其他專案，也不影響 skill 的觸發。

日後若要改，可以在沒有其他修改的獨立 change 裡做，那時整份搬移就容易核對。

**順帶修正**：`github-pr` 規格的「Metadata operations do not inherit create publication side effects」因為含有舊名稱而必須修改。
它的敘述與一個 scenario 還寫著「dual session Author fields」「both Author session fields」，是上一個 change 移除 Author 區塊時漏改的字樣，與同一份規格的「PR posts have no Handoff or Author block」矛盾。這次改成「the shared trailer」。

### D10：交接迴圈的文字

- `scripts/handoff/lib/handoff.sh` 的 `ho_delivery_text` 與 `roles.example.yaml` 的收尾 prompt 把 `github-pr update` 改成 `repo-pr update`。
- 沒有其他 runtime 行為變更。因為 prompt 文字屬於 runtime 層，升級仍須兩層一起做，順序與上一個 change 相同。

## 資料流

```
使用者請求（可能指明 repo 或工具）
        │
        ▼
scripts/resolve-repo ──► status / host / owner / repo / platform / candidate…
        │
        ├─ 使用者或專案規則指明 repo ──► 以指明的為準
        ├─ ambiguous / none / host 未確認 ──► 列出候選，詢問，停止
        ├─ platform=gitlab ──► 回報尚未支援，停止
        ▼
選定工具（指示 → gh → MCP；只有不可用才往下），讀該工具的參考檔
        │
        ▼
既有的寫入檢查（目標、操作、授權、已知阻礙）
        │
        ▼
寫入 ──► 依種類確認：完整回讀，或確認回傳的 URL
        │
        ├─ 被拒絕 ──► 停止並回報，不換工具
        └─ 結果不明 ──► 查實際狀態，不重送
```

## TDD 策略與測試邊界

- **推斷腳本**：新增 `tests/test_repo_resolver.sh`。在暫存目錄建立 git repo 與各種 remote，直接執行腳本並比對輸出與 exit code。SSH 設定以環境變數指定的檔案路徑提供給腳本（預設 `~/.ssh/config`），測試使用暫存的設定檔。
  PATH 上放一組被呼叫就失敗的假 `ssh` 與假 `gh`，證明腳本沒有執行它們。這一層是真正的可執行測試。
- **skill 本文與參考檔**：沿用現有的文字斷言（共用區塊逐位元相同、動作集合相等、本文無指令列、兩級回讀的分類各自出現在正確的操作裡）。
- **installer**：沿用 `tests/test_acceptance_bank.sh` 的做法，在暫存的目標專案放入各種舊副本，執行 installer 後檢查檔案與訊息；第二次執行檢查冪等。
- **題庫**：`tests/acceptance/` 新增或改寫對應案例，依 `tests/acceptance/README.md` 離線重播，結果寫在 Work Item。
- **改名的 Red 必須是「新入口無法被找到」，不是測試路徑寫錯。** 做法：新增斷言，把範本安裝到暫存的目標專案後檢查 (a) `repo-issue`、`repo-pr` 兩個 skill、兩組 agent、規則檔與 managed 文件以新名稱存在，frontmatter 的 `name` 與目錄名相同；
  (b) 其他 skill、agent 定義、runtime prompt 與 `roles.example.yaml` 提到的每個入口名稱，都對得上一個已安裝的 skill 或 agent。改名前 (a) 因新名稱不存在而失敗、(b) 通過；只改入口不改呼叫端時 (b) 失敗。既有的其他斷言在兩個階段都應通過，作為對照。
- **順序避免「規則先於它所依賴的檔案」**：
  - 改名時，測試直接讀取的題庫檔與題庫 README 中的入口名稱，和入口本身在同一個 task 改名；規則檔裡指向整合說明的路徑、整合說明裡指向兩個入口的連結也在同一個 task 更新，並以暫存安裝走完「protocol → 規則檔 → 整合說明 → 已安裝的 skill」整條讀取鏈。
  - 推斷、操作前提與平台檢查在每個入口各自一次啟用：同一個 task 裡加入共用區塊、讓 Step 2／3 引用它、移除「必須指明 repository」的前提、加上 GitLab 與未知平台的停止規則。先改 `repo-issue`，再改 `repo-pr`；兩份區塊逐位元相同的斷言在第二個入口完成時加入。
  - 每個 skill 把指令移出本文的那個 task，同時提供 `gh` 與 MCP 兩份參考檔（現行規則允許選 MCP，所以兩份都必須在場），並把原本在本文中檢查指令的斷言移到參考檔。
  - 回讀分級先改「上層政策與委派的回報格式」，讓它們與現行的全部回讀相容（政策改為「依 skill 定義的等級確認」，agent 回報多一個等級欄位、目前一律是 `read-back`）；再分別在 Issue 與 PR 啟用降級，每次同時改入口與它的 agent。
    這樣任何一個 task 結束時，入口、agent 與上層政策說的是同一件事。
- **本 repo 已安裝的副本在過渡期的狀態**：改名的 task 結束時就執行專案 installer，讓 `.claude/`、`.agents/`、`.codex/agents/` 取得新名稱（現有測試會比對已安裝副本與範本）。舊名稱的已安裝副本在清理功能完成（第 2 組）之前會並存，這是預期的過渡狀態，由第 2 組結束時的重新安裝移除。
- **切片邊界**：每個 task 結束時跑該 task 的測試與受影響的測試檔；第 1 組結束時跑全部測試。
- **完整檢查**：`rc=0; for t in tests/test_*.sh; do if [ "$t" = tests/test_agent_handoff.sh ]; then bash "$t" all || rc=1; else bash "$t" || rc=1; fi; done; exit $rc`。
- **舊名稱的掃描是一個測試，不是人工判讀**：`tests/test_repo_handoff.sh` 掃描「目前生效的受管來源」——`template/`、`scripts/`、`tests/`、`docs/`、`AGENTS.md`、`README.md`——並以明確的允許清單排除：清理邏輯、它的出貨紀錄與測試 fixture、installer 檢查舊 runtime 與 `roles.yaml` 的字樣、文件中的升級說明。
  不掃描 `openspec/`（進行中的 delta 與 RENAMED 的 `FROM`、歷史紀錄、capability 目錄名）、`work-items/`、`.agent-handoff/`。本 repo 已安裝的位置另外斷言：沒有舊名稱的檔案（本 repo 沒有修改過的舊副本，所以應全部被移除）。
  測試附一個反例：在暫存副本中放入一處舊名稱，掃描必須報出它。
- **不直接改已安裝的副本**：只改 `template/common/` 與 `scripts/`，由 installer 更新 `.claude/`、`.agents/`、`.codex/agents/`。

## Risks / Trade-offs

- [改名範圍大，容易漏改] → 先做純改名並跑全部測試；最後以掃描舊字樣收尾，逐筆歸類（歷史紀錄、清理邏輯與其測試、capability 目錄名、迴圈 runtime 警告所檢查的字樣）。
- [其他專案自己的規則或 prompt 提到舊名稱] → installer 只能警告 `roles.yaml`；其餘寫在文件的升級說明。舊 skill 未修改時會被移除，Agent 找不到舊名稱會改用新名稱的說明觸發。
- [修改過的舊 skill 與新 skill 並存，Agent 觸發到舊的] → 保留時的訊息明講這個後果；不替使用者刪。
- [`gh-resolved` 的寫法因 `gh` 版本而異] → 實作時以文件或原始碼確認，兩種值的形式都處理；無法辨識的值視為沒有預設，結果是 `ambiguous` 而不是猜錯。
- [SSH 別名無法靜態判斷] → `host_confirmed=no`，skill 詢問，不猜。使用 `Match`、`Include` 或萬用字元設定別名的人每次都會被問；他們可以在請求或專案規則中寫明 repo，或改用完整 host 的 remote URL。
- [一個 remote 有多個 push 目的地，或 push 到別的 repo] → `repo-pr create` 在 commit 與 push 之前核對全部目的地，不符就停。
- [進度留言不再回讀，寫入內容被截斷時不會發現] → 工具回報成功且 URL 正確時，內容與送出的一致是平台的保證；逾時與不明結果仍然要查。需要當證據的留言維持完整回讀。
- [MCP 參考檔的工具名稱過時] → 參考檔以能力描述為主、名稱為例；名稱對不上時依能力找，找不到視為缺少該操作。
- [出貨紀錄漏列某個歷史版本] → 測試從歷史重算並比對；漏列的後果是該副本被保留並回報，不會誤刪。
- [安裝來源不是 `main` 上的版本（例如從功能分支安裝）] → 該副本對不上任何出貨版本，被保留並回報，由使用者自行刪除。

## Migration Plan

1. 確認沒有進行中的交接迴圈。
2. 執行 `bash scripts/handoff/install.sh`（runtime 的 prompt 改用新名稱）。
3. 在每個專案執行 `bash scripts/skills/install.sh`：安裝新名稱，移除未修改的舊副本，回報保留的項目與 `roles.yaml` 的警告。
4. 依回報處理：自行刪除或合併修改過的舊副本；把 `roles.yaml` 與專案自己的規則中的舊名稱改成新名稱。
5. 有 fork 或多個 remote 的 checkout，設定一次預設 repo（`gh repo set-default`，或 `git config remote.<name>.gh-resolved base`）。

**回復**：以 `git revert` 回到改名前的版本後，依同樣順序重跑兩層 installer。已被移除的舊副本會重新安裝；新名稱的副本不在舊版 installer 的清理範圍內，需要手動刪除 `repo-*` 的目錄與檔案。這一點寫進文件的升級說明。

## Open Questions

沒有。先前列出的兩題使用者已於 2026-11-30 同意（Work Item D-016）：回讀只降級進度留言與修正回報（D7）；OpenSpec capability 目錄這次不改名（D9）。

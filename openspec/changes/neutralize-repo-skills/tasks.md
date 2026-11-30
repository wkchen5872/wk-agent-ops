# Tasks

每個 task 是一個可獨立驗證的行為切片，依 `docs/agent-protocol.md` §4 進行，內容包含四件事，順序固定：

1. **案例**：在 `tests/acceptance/` 寫下或改寫受影響的案例，預期判定在這一步寫定。
2. **Red**：加或改 `tests/` 的斷言並執行，記錄指令、失敗的斷言名稱、非零的 exit code 與失敗原因。Red 必須是新行為尚未成立造成的；語法、fixture 或路徑錯誤不算。
3. **Green**：修改 `template/common/`（或指定的 `scripts/`），讓斷言通過。不直接改 `.claude/`、`.agents/`、`.codex/agents/`；已安裝的副本只由 installer 更新。
4. **重播**：依 `tests/acceptance/README.md` 離線重播該 task 的案例，把結果寫在 Work Item 的 `agents/` 下（案例檔版本、輸入、實際輸出摘要、與預期的差異、每案結果、使用的工具與 model）。

共通規則：

- 案例代號前綴 `GI-`、`GP-` 不動；測試錨定的代號保留。
- 「暫存安裝」指以 `bash scripts/skills/install.sh --target <暫存目錄>` 安裝到測試建立的空專案；斷言針對這個暫存專案，不依賴本 repo 已安裝的副本。
- 每個 task 的「測試要求」列出它必須留下的證據；除另有說明外，都包含 Red 紀錄、Green 的測試結果與重播結果。標明「非行為變更」的 task 不需要 Red 與重播，改以所列的驗證取代。
- 每個 task 結束時跑它的測試與受影響的測試檔；每一組結束時跑 design 的完整檢查指令。

## 1. 改名

- [ ] 1.1 入口以新名稱安裝。這個切片包含讓兩個入口能以新名稱被找到所需的全部來源，一次完成：
  - `git mv template/common/skills/github-issue template/common/skills/repo-issue`、`git mv template/common/skills/github-pr template/common/skills/repo-pr`；更新 frontmatter 的 `name`、互相引用的名稱，
    以及共用區塊標記（`shared-frame`、`attribution-trailers`、`review-identity`）註解中的 skill 名稱（`git-commit-writer`、`change-review` 的同名標記一併更新）。區塊內容與其他本文不變。
  - `template/common/.claude/agents/github-{issue,pr}-agent.md`、`template/common/.codex/agents/github-{issue,pr}-agent.toml` 以 `git mv` 改為 `repo-{issue,pr}-agent`，更新檔內的 `name`、說明與引用的 skill 名稱。
  - `template/common/.claude/rules/github-handoff.md`、`template/common/docs/github-handoff.md`、`template/common/docs/diagrams/github-handoff.svg` 以 `git mv` 改為 `repo-handoff`（圖中的文字一併更新）；
    規則檔內指向整合說明的路徑、整合說明內指向兩個入口與圖的連結、以及兩個入口指回整合說明的連結，都在這裡改成新名稱；
    更新 `scripts/skills/install.sh` 的 `MANAGED_FILES`，以及 `template/common/docs/agent-protocol.md`（版本升為 2.9.0）、`template/common/AGENTS.md`、`template/common/docs/openspec-workflow.md` 中的名稱與連結。
  - `git mv tests/test_github_handoff.sh tests/test_repo_handoff.sh`、`git mv tests/test_github_pr_publication.sh tests/test_repo_pr_publication.sh`，更新其中的路徑；更新 `tests/test_agents_dir.sh`、`tests/handoff/install.sh` 中的 agent 名稱。
  - 題庫與測試是同一個切換點：`git mv tests/acceptance/github-issue.md tests/acceptance/repo-issue.md`、`git mv tests/acceptance/github-pr.md tests/acceptance/repo-pr.md`，更新 `tests/acceptance/README.md` 的對照表與所有題庫檔中的入口名稱（代號與判定不變），
    以及 `tests/test_acceptance_bank.sh` 中現行題庫的檔名（它對舊 `acceptance-cases.md` 清理的測試仍使用舊目錄名，保留）。`tests/test_repo_handoff.sh` 讀取的題庫路徑與它檢查的 README 入口名稱在這裡一併改成新的。
  - 完成後執行 `bash scripts/skills/install.sh`，讓本 repo 已安裝的位置取得新名稱。舊名稱的已安裝副本此時並存，由 2.4 移除。
  案例（新增於 `tests/acceptance/shared.md`）：全新專案安裝後只有 `repo-*` 的入口；`repo-issue`、`repo-pr` 的 frontmatter `name` 與目錄名相同。
  測試要求：先在 `tests/test_github_handoff.sh` 加入暫存安裝的斷言 (a)：兩個 skill、四份 agent、規則檔、managed 文件與圖以新名稱存在，且 `name` 與目錄名相同；
  從已安裝的 protocol 出發，規則檔與整合說明中的每個相對連結與入口名稱都指向暫存專案裡實際存在的檔案或 skill（完整讀取鏈）。在改名前執行，Red 為 (a) 失敗（新名稱的入口不存在），其他既有斷言全部通過作為對照。
  Green 後 `bash tests/test_repo_handoff.sh`、`bash tests/test_repo_pr_publication.sh`、`bash tests/test_agents_dir.sh`、`bash tests/test_acceptance_bank.sh`、`bash tests/test_portable_agents_md.sh`、`bash tests/test_documentation_authoring.sh`、`bash tests/test_agent_handoff.sh install` 通過；
  改名前後各題庫檔的案例代號清單相同（以代號清單的 diff 為證）。
- [ ] 1.2 呼叫端改用新名稱。更新 `template/common/skills/{change-review,openspec-commit,git-commit-writer,agent-handoff}/` 的 `SKILL.md`、references 與 `roles.example.yaml`，
  `scripts/handoff/lib/handoff.sh` 的 `ho_delivery_text`（design D10）與 `scripts/handoff/README.md`；更新 `tests/test_change_review.sh`、`tests/test_openspec_commit.sh` 與 `tests/handoff/` 中對應的預期字樣。完成後執行專案 installer。
  案例（`shared.md`）：`change-review` 發布 Review 時呼叫的入口存在；收尾角色的 PR 交付 prompt 指向存在的入口。
  測試要求：在 `tests/test_repo_handoff.sh` 加入暫存安裝的斷言 (b)：其他 skill、agent 定義、`ho_delivery_text` 的輸出與 `roles.example.yaml` 提到的每個 Issue／PR 入口名稱，都對得上一個已安裝的 skill 或 agent。
  Red 為 (b) 失敗並列出仍指向 `github-pr` 的檔案（1.1 之後這些名稱已不存在）；Green 後 (b) 與 `bash tests/test_change_review.sh`、`bash tests/test_openspec_commit.sh`、`bash tests/test_agent_handoff.sh all` 通過。
- [ ] 1.3 文件頁改名（非行為變更）。`git mv docs/skills/github-issue.md docs/skills/repo-issue.md`、`git mv docs/skills/github-pr.md docs/skills/repo-pr.md`，更新 `docs/README.md` 等指向它們的連結。內容的改寫在 7.1。
  測試要求：`bash tests/test_documentation_authoring.sh` 通過；`git diff -M --stat` 顯示這兩個檔案為 rename；指向舊檔名的連結數為 0。
- [ ] 1.4 舊名稱掃描成為測試。在 `tests/test_repo_handoff.sh` 加入 design「TDD 策略」所述的掃描：範圍為 `template/`、`scripts/`、`tests/`、`docs/`、`AGENTS.md`、`README.md`，以明確的允許清單排除；另附反例（暫存副本中放入一處舊名稱，掃描必須報出）。
  這個 task 同時更新掃描會報出的其餘檔案：`AGENTS.md`、`README.md`、`docs/`（含 `docs/workflow/`、`docs/diagrams/README.md` 與 SVG 中的文字）中的舊名稱。圖稿只改 SVG。
  測試要求：Red 為掃描報出仍含舊名稱的文件清單（記錄清單）；Green 後掃描通過、反例仍被報出；`bash tests/test_documentation_authoring.sh` 通過；跑完整檢查，exit code 為 0。

## 2. 舊副本的清理

- [ ] 2.1 出貨紀錄與單一檔案的清理。既有的舊題庫清理步驟不再處理 `github-pr`、`github-issue`（改由 2.2 的整目錄程序處理，design D8）；`tests/test_acceptance_bank.sh` 中以這兩個目錄為對象的清理測試改用仍在清單內的 skill。新增 `scripts/skills/retired-rename-manifest.txt`（`F`、`S`、`X` 三種行，各含檔案模式，design D8；產生指令寫在檔頭）。`scripts/skills/install.sh` 移除內容與執行權限都和同一路徑的 `F` 行相符的
  `.claude/agents/github-{issue,pr}-agent.md`、`.codex/agents/github-{issue,pr}-agent.toml`、`.claude/rules/github-handoff.md`、`.agents/rules/github-handoff.md`、`docs/github-handoff.md`、`docs/diagrams/github-handoff.svg`；其餘保留並回報新名稱。
  案例（`shared.md`）：未修改的舊 agent 被移除；較早出貨版本的 agent 被移除；改過一行的舊規則檔保留並回報；`github-pr-agent.md` 的內容是 `github-issue-agent.md` 出貨過的版本（保留）；舊文件是 symlink（保留）；舊 agent 內容相同但被加上執行權限（保留）；全新安裝沒有任何移除或保留的訊息。
  測試要求：`tests/test_repo_handoff.sh` 以暫存目標專案斷言上述每一案的檔案狀態與訊息；斷言出貨紀錄與從 git 歷史重新產生的結果逐行相同（歷史不完整時明確跳過並印出原因）；第二次執行沒有新的移除，保留項目的訊息相同。
- [ ] 2.2 skill 目錄的清理。對 `.claude/skills/github-{issue,pr}/` 與 `.agents/skills/github-{issue,pr}/` 依 design D8 的四個條件整個判斷。
  案例：與最後一個出貨版本相同（移除）；與較早的出貨版本相同（移除）；最後版本外加一個舊版本殘留的檔案（移除）；`SKILL.md` 改過一行（保留）；多了一個 `notes.md`（保留）；
  多了一個內容等於另一個出貨檔的檔案（保留）；`SKILL.md` 與 `references/examples.md` 來自不同版本且沒有任何版本是這個組合（保留）；目錄內有 symlink（保留）；目錄本身或上層是 symlink（保留）；某個檔案內容相同但執行權限被改過（保留）；多了一個從未出貨的空子目錄（保留）；
  含未修改的舊 `acceptance-cases.md`（整個移除）；舊題庫內容相同但只改了執行位元（整個保留，題庫的內容與權限不變）；舊題庫未改但同一個 skill 的另一個檔案被改過（整個保留，題庫仍在）；`github-issue` 可移除而 `github-pr` 被改過（各自判斷）。
  測試要求：每一案都有暫存目標專案的斷言，檢查目錄是否存在與訊息內容（保留時含新名稱與「仍可能被觸發」）；第二次執行沒有新的移除，保留項目的訊息相同；斷言除了 design D8 列出的路徑之外沒有其他檔案被刪（執行前後的檔案清單 diff）。
- [ ] 2.3 警告。目標專案的 `.agent-handoff/roles.yaml` 含 `github-pr` 或 `github-issue` 時警告並指出新名稱，不修改檔案；已安裝的 runtime 的 prompt 仍寫 `github-pr` 時，沿用既有的 runtime 警告並指出升級指令。
  案例：`roles.yaml` 含 `github-pr update`；`roles.yaml` 已是新名稱；沒有 `roles.yaml`；runtime 是舊名稱；runtime 是新名稱；沒有安裝 runtime。
  測試要求：`tests/handoff/install.sh` 新增斷言：各案的警告有無、`roles.yaml` 的內容在執行前後逐位元相同、installer 的 exit code 為 0。
- [ ] 2.4 本 repo 重新安裝。依序執行 `bash scripts/handoff/install.sh`、`bash scripts/skills/install.sh`。
  測試要求：installer 回報移除本 repo 已安裝位置中的舊副本，沒有保留的項目；在 `tests/test_repo_handoff.sh` 加入斷言「本 repo 的 `.claude/`、`.agents/`、`.codex/agents/`、`docs/` 沒有舊名稱的檔案」，Red 在重新安裝前取得（舊副本仍在）、Green 在之後；`git status` 只列出預期的刪除。

## 3. 推斷腳本

- [ ] 3.1 單一 remote 與 URL 形式。新增 `template/common/skills/repo-issue/scripts/resolve-repo`（可執行）：輸出 design D2 的 `key=value`；支援 HTTPS、`ssh://`、scp 三種形式，去掉 `.git`，多段 owner；輸出不含原始 URL 與其中的帳號或 token；
  不是 git repo、沒有 remote、URL 無法解析時 `status=none` 並附對應的 `reason`、exit 3。
  案例（`shared.md`）：三種 URL 形式得到相同結果；帶 port 的 `ssh://`；`url.insteadOf` 改寫後的 URL；GitLab 子群組；URL 帶 `user:secret@`；不是 git repo；沒有 remote；唯一的 remote 解析不出來；兩個 remote 都解析不出來（`none/unparsed`、exit 3，不是 `ambiguous`）。
  測試要求：新增 `tests/test_repo_resolver.sh`，在暫存 repo 中執行腳本，比對完整輸出與 exit code；斷言執行前後 `git status --porcelain` 與 `git config --list` 不變、沒有新檔案；PATH 上放被呼叫就失敗的假 `ssh` 與假 `gh`，腳本仍得到相同結果。
- [ ] 3.2 多個 remote 與預設。依 design D2 的決定順序與 `reason` 表實作。實作前以 `gh` 的文件或原始碼確認 `gh-resolved` 的寫法與值的形式，把來源與版本寫在測試 fixture 的註解。
  案例：HTTPS 與 SSH 指向同一 repo；fork 有預設（`base`、`host/owner/repo`、`owner/repo` 三種值）；fork 沒有預設（不選 `origin` 也不選 `upstream`）；兩個 remote 的預設指向不同 repo；
  預設為 `owner/repo` 而兩個 host 各有一個同名候選；預設對不上任何候選；預設的值無法辨識；只有一個 repo 而預設紀錄無效（仍為 `resolved`）；一個 remote 解析得出來、另一個不行（`ambiguous/unparsed-remote`、exit 2）；`--remote upstream`；`--remote` 指定不存在的 remote；`--remote` 指定的 remote 解析不出來。
  測試要求：`tests/test_repo_resolver.sh` 對每一案斷言 `status`、`reason`、`source`、選定的 repo、`candidate` 各行與 exit code。
- [ ] 3.3 host 的確認、平台與 CLI。依 design D2「SSH 別名與 host 的確認」實作：HTTPS 的 host 照原樣確認；SSH 的 host 讀使用者與系統兩個設定檔的文字（路徑可由環境變數指定）；平台只看已確認的 host；`cli` 只查 PATH。
  案例：HTTPS remote 而設定檔含 `Match`（已確認）；`Host work` 靜態對應到 `github.com`；有「.」的別名 `gh.work`；使用者設定檔含 `Match`；含 `Include`；含 `CanonicalizeHostname`；系統設定檔含 `Include`；
  `git@github.com:…` 而設定檔有帶 `HostName` 的 `Host *.com`（不得照原樣確認）；萬用字元項目在前、字面 `Host work` 在後，兩者都有 `HostName`（未確認）；`Host *` 只設其他選項（有「.」的 host 照原樣確認）；
  唯一帶 `HostName` 的項目含 `!` 否定樣式，否定排除這個 host（未確認）；同樣的項目而否定不排除這個 host（未確認）；`core.sshCommand` 有值；`GIT_SSH_COMMAND` 有值；`GIT_SSH` 有值（三者都未確認，輸出不含其內容）；全域 `HostName`；`HostName` 含 `%h`；沒有「.」且沒有任何對應；設定檔不存在；設定檔存在但讀不到；
  `github.com`、`acme.ghe.com`、`gitlab.com`、`gitlab.example.com`、`git.example.com`；PATH 上有無 `gh`。
  測試要求：每一案斷言 `host`、`host_confirmed`、`platform`、`cli`；假 `ssh` 被呼叫就失敗而測試通過；兩個設定檔在執行前後逐位元相同。
- [ ] 3.4 push 目的地。對每個 remote 以 `git remote get-url --push --all` 列出全部目的地，輸出 `push=` 各行；每個目的地再以 `git ls-remote --get-url` 取得實際的讀取位置，經同樣的解析與 host 確認後輸出 `pushread=`；目標的推斷不受 push URL 影響。
  案例：一個 `url`、沒有 `pushurl`、沒有 push 專用的改寫（目的地等於 fetch 的 repo）；一個 `url`、沒有 `pushurl`，但 `pushInsteadOf` 把 push 改到另一個 repo（候選不變，push 目的地是改寫後的 repo）；兩個 `url`、沒有 `pushurl`（候選為第一個，push 目的地兩個）；`pushurl` 指向另一個 repo；兩個 `pushurl`；`pushInsteadOf` 改寫；push URL 解析不出來（標為 `unparsed`）；push 目的地經由無法確認的 SSH host（標為 `unconfirmed`）；push 目的地是 HTTPS、`insteadOf` 把讀取改成同名的 SSH 位置且設了 `core.sshCommand`（`push=` 為 confirmed、`pushread=` 為 unconfirmed）；讀取被改寫到另一個 repo（`pushread=` 是那個 repo）。
  測試要求：每一案斷言 `push=` 各行與 `status`、選定的 repo 不因 push 設定而改變。
- [ ] 3.5 兩份腳本相同並隨安裝散布。`template/common/skills/repo-pr/scripts/resolve-repo` 與 `repo-issue` 的那一份逐位元相同；installer 複製後保有可執行權限。
  測試要求：`tests/test_repo_handoff.sh` 斷言兩份相同且非空；暫存安裝後的四份副本（兩個 skill、兩個安裝位置）存在且可執行，執行結果與範本的那一份相同。

## 4. 工具參考檔（本文仍沿用現行的工具選擇規則）

開始前以官方文件確認 GitHub MCP server 的工具名稱與參數，把查詢的來源與日期寫在 Work Item；4.1 與 4.2 都依這份查詢結果撰寫。

- [ ] 4.1 `repo-issue` 的動作與兩份參考檔。把本文中的 `gh` 指令移到 `template/common/skills/repo-issue/references/tool-gh.md`，每個動作一段（design D5 的清單）；同一個 task 新增 `references/tool-github-mcp.md`：
  每個動作寫明所需的能力與參數，以官方 server 的工具名稱為例，註明名稱因伺服器而異、找不到對應能力視為缺少該操作。本文改用動作名稱，說明選定工具後只讀那一份參考檔，並把「用 MCP 時自行換成對應工具」改為指向 MCP 參考檔。現行的「選 `gh` 或 MCP」規則此時不動，所以兩份參考檔必須同時就緒。
  `tests/test_repo_handoff.sh` 中原本在本文檢查 `gh issue comment`、close 順序等指令的斷言，改為檢查本文的動作順序與 `tool-gh.md` 中對應動作的指令。
  案例（`repo-issue.md`、`shared.md`）：既有的 create、update、close 案例判定不變；選 MCP 且工具名稱與參考檔不同但能力相符（使用）；MCP 沒有關閉並指定原因的能力（視為缺少該操作）。
  測試要求：Red 為「本文沒有以 `gh ` 開頭的指令列」「三個動作集合相等」的新斷言失敗；Green 後另斷言 `tool-gh.md` 的每個指令都帶 `-R <host>/<owner>/<repo>` 或 `--hostname <host>`、`tool-github-mcp.md` 的每個動作都提到 owner 與 repository 並有「名稱因伺服器而異」的說明；
  遷移後的斷言數不少於遷移前（列出對照）；暫存安裝後兩份參考檔都存在；重播上述案例，既有案例的結果與修改前相同。
- [ ] 4.2 `repo-pr` 的動作與兩份參考檔。同 4.1，含 `compare.read` 與 `pr.create` 必須指明 head owner 的說明；commit 與 push 留在本文。`tests/test_repo_handoff.sh`、`tests/test_repo_pr_publication.sh` 中在本文檢查 `gh pr comment`、close 順序的斷言同樣遷移。
  案例（`repo-pr.md`、`shared.md`）：既有的 create、update、reply、close 案例判定不變；MCP 無法表示 fork 的 head（回報限制，既有規則）。
  測試要求：同 4.1 的各項斷言；另斷言 `pr.create` 的說明仍要求指明 head owner；重播上述案例。
- [ ] 4.3 `tool-gitlab.md`（非行為變更）。在兩個 skill 的 `references/` 新增只說明「GitLab 尚未支援」的檔案，沒有任何指令。停止規則在 5.1、5.2 啟用。
  測試要求：斷言兩份檔案存在、不含指令列與程式碼區塊。

## 5. 目標由推斷取得，工具依固定順序

每個入口在一個 task 裡一次啟用：共用區塊、Step 2／3 引用它、移除「必須指明 repository」的前提、平台的停止規則。這樣啟用當下的安裝快照裡，入口前提與共用區塊的判定一致。

- [ ] 5.1 `repo-issue` 啟用推斷與工具順序。
  - 在 `SKILL.md` 加入 `<!-- target-and-tool:start -->`…`<!-- target-and-tool:end -->` 區塊（design D3、D4）：執行推斷腳本；明確指示優先；`ambiguous`、`none`、`host_confirmed=no` 時列出候選與原因後詢問；目標以完整的 host／owner／repo 明確傳給工具；
    指名的工具不可用即停止；沒有指名時先 CLI 再 MCP，只有寫入前不可用才往下；design D4 表中五種情況各自的處理。Step 2、Step 3 引用它，移除與它重複或矛盾的舊文字。
  - 操作表的 create 不再要求「explicit repository」；以完整 URL 指定的 Issue 以 URL 的 repo 為目標並說明與 checkout 不同；只有號碼時以推斷結果解讀。
  - 平台為 `gitlab` 時在任何遠端呼叫前停止並回報尚未支援，指出 `tool-gitlab.md`；`unknown` 時只有明確指示或工具確認後才繼續，否則詢問。
  案例（`repo-issue.md`、`shared.md`）：單一 remote、不指明 repo 建立 Issue；以另一個 repo 的 URL 更新 Issue；多個候選時關閉 `#12`（先問）；使用者指明另一個 repo；唯一候選的 host 未確認（先問）；
  兩種工具都可用時用 `gh`；`gh` 未安裝時用 MCP；`gh` 未登入目標 host 時用 MCP 並回報；專案規則指名 MCP；指名的工具不可用（不改用別的）；
  同一個操作（關閉 Issue）的三種情況：未指名而 `gh` 缺少該操作（改用 MCP）、使用者指名 `gh` 而它缺少該操作（停止，不用 MCP）、平台明確拒絕（停止，不用 MCP）；
  `gh` 對正確 repo 的建立 Issue 回傳明確拒絕而 MCP 可用（停止，沒有第二次寫入）；`gh` 的權限資訊已明示不允許（寫入前停止）；`gh` 逾時後不經 MCP 重送；工具的預設 repo 與推斷結果不同；
  GitLab remote 建立 Issue（停止，沒有遠端呼叫）；自架 host 且 `gh` 已設定該 host；自架 host 且沒有任何確認（詢問）。
  測試要求：斷言區塊非空，包含推斷腳本的路徑、指名工具的規則、CLI→MCP 的順序、五種情況與各自的處理、三種停下來問的情況；區塊外不再有「選 `gh` 或 MCP」的舊句與「explicit repository」的前提；GitLab 的停止規則與 `unknown` 的三種出路都在；
  以啟用當下的暫存安裝重播上述案例，其中「未指名 repo 建立 Issue」必須直接進行、「GitLab」必須是零次遠端呼叫、「被拒絕」必須是恰好一次寫入嘗試。
- [ ] 5.2 `repo-pr` 啟用推斷與工具順序，並核對 push 目的地。
  - 加入與 `repo-issue` 逐位元相同的 `target-and-tool` 區塊，Step 2、Step 3 引用它；推斷結果作為 base repo，head repo 仍由 head 分支的發布位置決定；fork 的 base／head 核對不變；平台的停止規則同 5.1。
  - create 在 stage、commit、push 之前核對要推送的 remote 的全部 `push=` 目的地（design D3）：恰好一個、host 已確認、是推斷出的 base 或使用者指明的 head。
  - Step 5 依 design D3「寫入與讀取必須證明落在同一個 repo」：寫入經由 remote 名稱；讀取（發布前檢查與發布後回讀）以目的地 URL 為對象，前提是對應的 `pushread=` 自己的 host 已確認，而且與核對過的 `push=` 是同一個 repo；不成立就在任何遠端讀取、stage、commit、push 之前停止。
    發布 predecessor base 分支時套用同一套規則。URL 不寫進回報或貼文。
  案例（`repo-pr.md`、`shared.md`）：單一 remote、fetch 與 push 同一個 repo（直接建立）；使用者指明 fork 為 head，remote 的 fetch 指向 base、唯一的 `pushurl` 指向 fork（成功，檢查與回讀都在 fork）；
  只有 base 有同名同 SHA 的分支、fork 還沒有（不得回報已發布，push 後在 fork 回讀）；fork 沒有預設（先問）；單一 remote 但 push 到另一個 repo 且沒有人確認（先問）；
  要推送的 remote 有兩個 `pushurl`（停止）；有兩個 `url`、沒有 `pushurl`（base 不變，停止）；唯一的 push 目的地經由無法確認的 SSH host（先問）；設了 `core.sshCommand` 的 SSH remote（先問）；
  有明確的 `pushurl` 指向已確認的 fork，同時有 `pushInsteadOf` 會把直接傳入的同一個 URL 改到別處（經由 remote 推送，commit 只出現在 fork）；一個 `url`、沒有 `pushurl`，`pushInsteadOf` 把 push 改到未確認的 repo（停止）；
  讀取用的 URL 被 `insteadOf` 改到另一個 repo（停止）；push 目的地是已確認的 HTTPS，讀取被改寫成同名的 SSH 位置而 SSH 指令已被覆寫（先問，沒有遠端讀取、stage、commit、push）；predecessor base 的讀取端無法確認（停止）；需要發布 predecessor base 分支（在 base 的目的地回讀）；GitLab remote 開 PR（停止，沒有 commit 與 push）；既有的「同名分支在別的 fork」案例判定不變。
  測試要求：`tests/test_repo_handoff.sh` 斷言兩份 `target-and-tool` 區塊逐位元相同且非空；`tests/test_repo_pr_publication.sh` 斷言核對步驟排在任何 stage、commit、push 之前並使用 `--push --all`，
  寫入經由 remote 名稱、讀取以目的地 URL 為對象並以 `pushread=` 為前提（原本寫死 `git ls-remote <remote>` 的錨點同步更新）。
  另以暫存的本機 bare repo 做可執行測試，檢查的是 git 實際寫到與讀到的位置，不只是指令的參數：(a) fetch 指向 base、push 指向 fork：推送後 fork 有該 ref、base 沒有，回讀讀到的是 fork；(b) 只有 base 有該 ref：判定為尚未發布；
  (c) 明確的 `pushurl` 加上會改寫直接 URL 的 `pushInsteadOf`：推送後 ref 只在 fork，第三個 repo 的 refs 為零；(d) 單一 `url` 加 `pushInsteadOf`：resolver 的 `push=` 是改寫後的 repo，流程停止，三個 repo 都沒有新的 ref；(e) 讀取 URL 被 `insteadOf` 改寫到另一個 repo：流程停止，沒有新的 commit 與 ref；(f) HTTPS 的 push 目的地、讀取被改寫成同名的 SSH 位置且設了 `core.sshCommand`：以被呼叫就失敗的假 SSH 指令證明沒有任何遠端讀取，也沒有新的 commit 與 ref。
  以啟用當下的暫存安裝重播上述案例，停止或先問的各案的預期是沒有任何 stage、commit 與 push。

## 6. 回讀分級

順序是先讓上層政策與委派的回報格式和現行的全部回讀相容，再分別啟用降級；每個 task 結束時，入口、agent 與上層政策的說法一致。

- [ ] 6.1 上層政策與回報格式（此時所有寫入仍完整回讀）。
  - `template/common/docs/agent-protocol.md` §1 與 `template/common/.claude/rules/repo-handoff.md` 的「每次寫入後回讀結果」改為「每次寫入後依 skill 定義的等級確認結果」；`template/common/docs/repo-handoff.md` 加入兩級的定義。
  - 兩個 skill 的寫入檢查第 5 項改為「依寫入的種類確認」，並列出兩級的定義與「只有明確屬於三種留言才用確認回傳結果、分類不明與同時符合兩級的照完整回讀」；此時各操作的步驟仍全部回讀。
  - 四份 agent 定義：`confirmed` 定義為「通過了這個寫入適用的確認等級」，回報多一個等級欄位（此時一律為 `read-back`）。`change-review` 與 `openspec-commit` 的委派說明加上：作為後續步驟依據的貼文必須同時收到 `confirmed` 與 `read-back`。
  案例（`shared.md`）：委派 Review 回覆（`confirmed`、`read-back`）；委派的 Review 回覆回讀不符（`unconfirmed`，呼叫端不產生已確認的審查紀錄）；委派的 Closure 回讀不符（呼叫端不宣稱 ready to merge，也不關閉）；只讀 protocol 的 Agent 發 Review 回覆仍回讀。
  測試要求：`tests/test_repo_handoff.sh` 中 `protocol keeps readback` 的斷言改為檢查新的文字，`tests/test_agents_dir.sh` 斷言四份定義都有等級欄位與新的 `confirmed` 定義，`tests/test_change_review.sh`、`tests/test_openspec_commit.sh` 新增「必須同時是 `confirmed` 與 `read-back`」的斷言；
  Red 為這些新斷言在修改前失敗；Green 後上述測試與 `bash tests/test_portable_agents_md.sh` 通過，`change-review` 與 `openspec-commit` 既有的預期不需修改；重播上述案例。
- [ ] 6.2 `repo-issue` 啟用降級（入口與它的 agent 同時改）。進度留言只確認工具回報成功，且回傳的 URL 指向目標的 host／owner／repo 與該 Issue；建立 Issue、Closure 留言、關閉後的狀態維持完整回讀。
  沒有 URL、URL 指向別處、逾時，都視為結果不明並先查實際狀態。`comment.read` 只出現在需要完整回讀的步驟。兩份 `repo-issue-agent` 定義說明進度留言回報 `returned-url`。
  案例（`repo-issue.md`、`shared.md`）：進度留言成功並回傳正確 URL（不再讀取）；回傳的 URL 是另一張 Issue（查實際留言，不重送）；沒有回傳 URL；Closure 留言仍回讀後才關閉；建立 Issue 仍回讀；
  委派進度留言（`confirmed`、`returned-url`，沒有第二次讀取）；委派進度留言但沒有回傳 URL（`unconfirmed`）。
  測試要求：斷言 update 的步驟不含 `comment.read`、close 與 create 的步驟仍含各自的回讀動作、三種結果不明的情況都列出、兩份 Issue agent 定義提到 `returned-url`；暫存安裝後入口、agent、protocol、規則檔對進度留言的說法一致（同一個斷言檢查四處）；重播上述案例。
- [ ] 6.3 `repo-pr` 啟用降級（入口與它的 agent 同時改）。Changes 與進度回覆只確認回傳結果；Review、Closure、批准紀錄的回覆與建立、更新說明、關閉維持完整回讀；同時符合兩級或分類不明的回覆照完整回讀。兩份 `repo-pr-agent` 定義同步。
  案例（`repo-pr.md`、`shared.md`）：修正回報成功並回傳正確 URL（不再讀取）；Review 回覆仍回讀；批准紀錄仍回讀；同一則回覆既回報修正又帶 Closure（回讀）；分類不明的回覆（回讀）；回傳的 URL 是另一個 PR；
  Review 回覆回傳了正確的 URL 但回讀到的內容與送出的不符（不算已確認）；委派修正回報（`confirmed`、`returned-url`）；呼叫端收到 `confirmed`、`returned-url` 的 Closure 時不當成證據。既有的 Review、Closure、approval 案例判定不變。
  測試要求：斷言回覆種類與確認等級的對照、「取較嚴格者」的規則都在本文中，`references/approval-records.md` 仍要求回讀，兩份 PR agent 定義提到兩個等級；`bash tests/test_change_review.sh`、`bash tests/test_openspec_commit.sh` 不修改預期即通過；
  暫存安裝後入口、agent、protocol、規則檔對修正回報的說法一致；重播上述案例。

## 7. 文件

- [ ] 7.1 文件頁內容。更新 `docs/skills/repo-issue.md`、`docs/skills/repo-pr.md` 與 `AGENTS.md` 中兩個 skill 的說明：推斷與預設 repo、工具順序與五種情況、參考檔、push 目的地的核對、回讀分級、GitLab 尚未支援。遵守 `docs/okf-conventions.md`。
  測試要求（非行為變更）：`bash tests/test_documentation_authoring.sh` 與 1.4 的掃描通過；列出未做的視覺檢查。
- [ ] 7.2 升級說明。在 `template/common/docs/repo-handoff.md` 與 `scripts/handoff/README.md` 寫明：兩層 installer 的順序、installer 會移除與保留什麼、`roles.yaml` 與專案自訂規則需要自行更新、
  多個 remote 時如何設定預設 repo、SSH 別名無法判斷時的做法、回復到舊版時需要手動刪除的 `repo-*` 路徑。
  測試要求：`tests/test_repo_handoff.sh` 斷言整合說明包含上述六項，Red 為修改前失敗；`bash tests/test_documentation_authoring.sh` 通過。

## 8. 安裝與整體驗證

- [ ] 8.1 確認本 repo 沒有進行中的交接迴圈後，依序執行 `bash scripts/handoff/install.sh` 與 `bash scripts/skills/install.sh`。
  測試要求：installer 沒有保留項目、runtime 過舊或迴圈進行中的警告；`diff -r template/common/skills .claude/skills` 與 `.agents/skills` 的差異只有第三方 skill 與先前保留的 `handoff-author`，逐筆列出；`git status` 只列出預期的檔案。
- [ ] 8.2 跑完整檢查，任何一個失敗即非零：
  `rc=0; for t in tests/test_*.sh; do if [ "$t" = tests/test_agent_handoff.sh ]; then bash "$t" all || rc=1; else bash "$t" || rc=1; fi; done; exit $rc`
  測試要求：記錄每個測試檔的結果與整體 exit code，必須為 0；失敗時記錄失敗的斷言與輸出，修正後重跑。
- [ ] 8.3 驗證規格：`openspec validate neutralize-repo-skills` 與 `openspec validate neutralize-repo-skills --strict` 都必須 exit 0 且沒有 ERROR 與 WARNING。
  測試要求：記錄兩個指令的輸出。

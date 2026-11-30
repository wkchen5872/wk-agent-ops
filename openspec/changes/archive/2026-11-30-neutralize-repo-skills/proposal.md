# Proposal

## Why

`github-issue` 與 `github-pr` 兩個 skill 把 GitHub 與 `gh` 寫進了三個地方：名稱、本文中的每一段指令、以及「使用者必須指明 repository」這條前提。結果是：

- 每次開 Issue 或 PR，Agent 都要先問或先猜目標 repo，即使 `git remote` 已經說得很清楚。
- 本文混著規則與 `gh` 指令，用 GitHub MCP 的人要自己把每一段翻成對應的呼叫；日後要支援 GitLab，只能整份複製再改。
- 每一則留言都要再抓一次內容比對，一般的進度留言也不例外，多花一次遠端呼叫，卻沒有對應的風險。

這個 change 把兩個 skill 改成不綁平台的名稱與結構：本文只寫「要做什麼」，實際指令放在每種工具一份的參考檔；目標 repo 與平台由一支腳本從 `git remote` 推斷；工具的選擇有固定順序；回讀依寫入的種類分級。GitLab 這次只留位置，遇到時明確回報尚未支援。

## What Changes

### 名稱（**BREAKING**）

- skill `github-issue`、`github-pr` 改名為 `repo-issue`、`repo-pr`。
- 委派用的 agent `github-issue-agent`、`github-pr-agent`（Claude `.md` 與 Codex `.toml`）改名為 `repo-issue-agent`、`repo-pr-agent`。
- 文件與測試跟著改名：`docs/github-handoff.md`、`docs/diagrams/github-handoff.svg`、`.claude/rules/github-handoff.md`、`docs/skills/github-{issue,pr}.md`、
  `tests/acceptance/github-{issue,pr}.md`、`tests/test_github_handoff.sh`、`tests/test_github_pr_publication.sh`，都把 `github` 換成 `repo`。
- 所有引用舊名稱的地方一併更新：`change-review`、`openspec-commit`、`git-commit-writer`、`agent-handoff` 的 skill 與範例、交接迴圈 runtime 的收尾 prompt、
  `docs/agent-protocol.md`（版本號升一版）、`AGENTS.md`、`README.md` 與其他文件、圖稿。
- 不改名的部分：驗收題庫的案例代號前綴 `GI-`、`GP-`；OpenSpec 的 capability 目錄 `github-issue`、`github-pr`、`github-change-handoff`（理由見 design D9）。

### 舊副本的清理

- 專案 installer 會移除已安裝位置中舊名稱的 skill 目錄、agent 定義、規則檔與兩份 managed 文件，但只移除與「同一個路徑曾經出貨的版本」內容和執行權限都相同的副本。
- 舊 skill 目錄整個一起判斷：必須與某一個出貨版本的整份內容相符（另外只允許舊版本殘留、後來從範本移除的檔案）。改過的、多了檔案或子目錄的、權限被改過的、混用不同版本檔案的、含 symlink 的，整個保留並回報新名稱。
- 專案自己的 `.agent-handoff/roles.yaml`（不受 installer 管理）若還寫著舊名稱，installer 只警告，不修改。
- 交接迴圈 runtime 與專案 skill 仍然只支援同版一起升級；runtime 的 prompt 還寫著舊 skill 名稱時，專案 installer 印出警告。

### 目標 repo 與平台的推斷

- 兩個 skill 各附一支內容相同的腳本 `scripts/resolve-repo`，每次執行時從本機的 `git remote` 算出 host、owner、repository 與平台，不寫任何設定檔，不連網，也不執行 `git` 以外的程式。
- 只有一個 repo 時直接採用；多個 remote 指向不同 repo 時，採用 `gh repo set-default` 記在 git config 裡的那一個；仍無法決定時列出候選並停下來問。
  預設紀錄互相衝突或對上不只一個候選、部分 remote 解析不出來、或以 SSH 連線的 host 無法從設定檔靜態確認時，同樣停下來問，不猜。對不上任何候選的預設紀錄視為不存在；只剩一個 repo 時仍直接採用。
- 腳本另外列出每個 remote 的全部 push 目的地。`repo-pr create` 在 commit 與 push 之前核對：目的地必須恰好一個、host 已確認，而且是已確認的 head repo；否則停止。沒有另設 push URL 的 remote 也可能有多個目的地，一律以 git 回報的全部目的地為準。
- 使用者在這次任務中指明的 repo，或專案規則明寫的 repo，優先於推斷結果。
- 推斷出來的目標仍然以完整的 host／owner／repo 明確傳給工具；「只比對 host 不夠」與 fork 的 base／head 核對都不變。

### 工具的選擇與參考檔

- 這次任務或專案規則明確指名了工具時，就用那一個；它不可用就停下來回報，不自行改用別的。
- 沒有指名時順序固定：先用該平台的 CLI（GitHub 為 `gh`），再用 MCP。CLI 在寫入之前就不可用（沒安裝、未登入目標 host、缺少所需的操作）時，在同一份授權內改看 MCP；都不行就回報並停止。
  平台明確拒絕這個操作，或寫入的結果不明時，不換工具再試（與現行規則相同）。
- `SKILL.md` 本文只用動作名稱描述要做的事，不再出現 `gh` 指令。每個 skill 的 `references/` 下，每種工具一份參考檔，列出每個動作的實際指令或呼叫：
  `tool-gh.md`、`tool-github-mcp.md`，以及只說明「尚未支援」的 `tool-gitlab.md`。
- 平台是 GitLab 時，兩個 skill 在任何遠端呼叫之前停止，回報尚未支援，不嘗試用 GitHub 的工具，也不猜指令。

### 回讀分級

- **完整回讀（不變）**：建立 Issue、建立 PR（含 head SHA、base／head repo 與 fork 的核對）、更新 PR 說明、關閉 Issue 或 PR（狀態與原因），
  以及作為後續步驟依據的留言：Review 回覆、Closure、批准紀錄。
- **只確認回傳結果**：其餘的留言（Issue 的進度留言、PR 的修正回報與一般進度回覆）。工具回報成功，且回傳的 URL 指向預期的 host／owner／repo 與那一張 Issue 或 PR，就算確認，不再另外抓內容比對。
- 同一則留言同時符合兩級時採完整回讀；委派 agent 的回報寫明用了哪一級，要當成後續步驟依據的貼文只接受完整回讀。
- 兩種等級都維持：逾時或結果不明時先查實際狀態，不重送，也不換工具重送。
- `docs/agent-protocol.md` 與規則檔中「每次寫入後回讀」的文字，改為「依 skill 定義的等級確認」。

### 不在這次範圍

- label、assignee、認領、找下一張票、原生相依關係與 `Closes`（下一個 change）。
- 任何 GitLab 指令。
- 其他 skill 的名稱前綴。

## Acceptance criteria

1. 安裝後的 skill、agent、規則檔與文件都使用新名稱。目前生效的受管來源（`template/`、`scripts/`、`tests/`、`docs/`、`AGENTS.md`、`README.md`）中，除了舊副本清理邏輯與其出貨紀錄和測試、installer 檢查舊版所用的字樣、文件中的升級說明之外，沒有舊名稱；
   這項檢查是一個附反例的測試。`openspec/`、Work Item 與目標專案中被保留並回報的舊副本不在檢查範圍。
2. 在只有一個 remote 的 repo 裡，不指明 repository 就能完成 Issue 與 PR 的各項操作，寫入的目標與 `git remote` 一致。
3. 多個 remote 指向不同 repo 且沒有可用的預設時，skill 列出候選並在任何遠端呼叫前停下；push 目的地不只一個或不是已確認的 head 時，`repo-pr create` 在 commit 與 push 之前停下。
4. remote 指向 GitLab 時，skill 在任何遠端呼叫前回報尚未支援。
5. `SKILL.md` 本文沒有 `gh` 指令；本文用到的每個動作在 `tool-gh.md` 與 `tool-github-mcp.md` 都有對應，反之亦然。
6. 進度留言與修正回報寫入後不再有第二次讀取；Review 回覆、Closure、批准紀錄、建立與關閉操作的回讀行為與現在相同。
   工具明確拒絕寫入時，不會經另一個工具出現第二次寫入。
7. 在已安裝舊版的專案重跑 installer：未修改的舊副本被移除；修改過的、多了檔案的、混用不同版本檔案的、含 symlink 的保留並回報；再跑一次沒有任何變化。
8. `tests/test_*.sh` 全部通過；`openspec validate neutralize-repo-skills` 與 `--strict` 都沒有錯誤與警告。

## Capabilities

### New Capabilities

- `repo-target-resolution`：從本機 git 設定推斷目標 repo 與平台的腳本、固定的工具順序、每種工具一份的參考檔，以及尚未支援的平台的處理方式。

### Modified Capabilities

- `github-issue`：skill 與 agent 改名；目標由推斷取得；本文不含工具指令；回讀分級。
- `github-pr`：同上；base／head 的核對保留。
- `github-change-handoff`：工具的選擇順序；共用規則引用的名稱。
- `change-review`：引用的 PR 入口名稱。
- `openspec-commit`：引用的 PR 入口名稱。
- `install-profile-cli`：移除未修改的舊名稱副本；`roles.yaml` 的警告。
- `agent-handoff-records`：runtime 的 prompt 使用新名稱；installer 對舊 runtime 的警告多一種情況。

## Impact

- **來源**：`template/common/skills/{github-issue,github-pr}/`（改名並重組）、`template/common/.claude/agents/`、`template/common/.codex/agents/`、
  `template/common/.claude/rules/`、`template/common/docs/`、`template/common/skills/{change-review,openspec-commit,git-commit-writer,agent-handoff}/`。
- **腳本**：`scripts/skills/install.sh`（清理、警告、managed 檔案清單）、`scripts/handoff/lib/handoff.sh`（收尾 prompt 的名稱）。
- **測試與題庫**：`tests/test_github_handoff.sh`、`tests/test_github_pr_publication.sh`、`tests/acceptance/github-{issue,pr}.md` 改名；
  `tests/test_change_review.sh`、`tests/test_openspec_commit.sh`、`tests/test_acceptance_bank.sh`、`tests/test_agents_dir.sh`、`tests/handoff/install.sh` 更新名稱；新增推斷腳本的測試。
- **文件**：`AGENTS.md`、`README.md`、`docs/`（含 `docs/workflow/`、`docs/skills/`、`docs/diagrams/` 的 SVG）。
- **其他專案**：重跑兩層 installer 後取得新名稱。專案自己寫的規則或 prompt 若提到舊名稱，需要自行更新；installer 只對 `roles.yaml` 提出警告。
- **相依**：不新增外部相依。推斷腳本只用 `git` 與 POSIX 工具；SSH 別名只從 `~/.ssh/config` 的文字靜態判斷，不執行 `ssh`。

# Tasks

每個 task 是一個可獨立驗證的行為切片，依 `docs/agent-protocol.md` §4 進行：先在 `tests/acceptance/` 寫定案例與預期，再加斷言取得 Red（記錄指令、失敗的斷言名稱、非零的 exit code 與原因），
然後只改 `template/common/`，最後依 `tests/acceptance/README.md` 離線重播案例，結果寫在 Work Item 的 `agents/` 下。不直接改 `.claude/`、`.agents/`、`.codex/agents/`。

共通規則：

- 兩份腳本（`template/common/skills/repo-issue/scripts/resolve-repo`、`template/common/skills/repo-pr/scripts/resolve-repo`）必須逐位元相同；每個 task 都同時改兩份，並在結束時跑 `bash tests/test_repo_resolver.sh` 與 `bash tests/test_repo_handoff.sh`。
- 每個切片啟用一種明確的能力，並同時實作它需要的停止條件；尚未支援的寫法在該切片結束時必須仍然是無法確認。Red 只能來自「應該能確認卻還不能」的正向案例。已經正確的負例標明為回歸保護，不算 Red。
- 測試只使用自己的暫存目錄：設定檔以 `RESOLVE_REPO_SSH_CONFIG`、`RESOLVE_REPO_SSH_SYSTEM_CONFIG` 指向暫存檔，被引入的檔案也放在暫存目錄下；`HOME` 設為暫存目錄，所以 `~/` 路徑也落在暫存目錄內；不讀真實的 `~/.ssh` 與 `/etc/ssh`。
- 每一案都檢查：設定檔與被引入的檔案在執行前後逐位元相同；暫存 repo 的工作目錄沒有新檔案；design「TDD 策略」列出的替身程式沒有任何一個被呼叫。
- 每個正向案例配一個對照案例（只改關鍵的一行，預期變成無法確認），證明斷言分得出兩者。

## 1. 跟進 Include

- [x] 1.1 測試替身擴大（非行為變更）。`tests/test_repo_resolver.sh` 執行腳本時的 `PATH` 改為只含 `git` 與一組被呼叫就留下記號的替身：`ssh`、`gh`、`ls`、`find`、`sort`、`cat`、`sed`、`awk`、`tr`、`dirname`、`basename`、`readlink`、`stat`、`realpath`。
  測試要求：現行腳本下 `bash tests/test_repo_resolver.sh` 仍全部通過（證明腳本目前就沒有呼叫這些程式）；另加一個自我檢查：故意在測試中呼叫一個替身，記號檢查必須報出，之後移除該呼叫。
- [x] 1.2 全域範圍、明確路徑的 `Include`。`load_ssh_config` 依 design D1、D2 跟進：`Include` 必須在自己的檔案裡出現在任何 `Host` 行之前；路徑為絕對路徑、相對於起點設定檔目錄的路徑，或使用者設定中的 `~/`；一行可有多個以空白分隔的路徑；
  被引入的檔案讀完後恢復外層的範圍；「不存在」必須能被證明（design D3 的逐段檢查），讀不到或不是一般檔案即無法確認。
  這個切片同時實作它的停止條件：`Include` 在 `Host` 行之後；值含 `#`、反斜線、引號、`%`、`$`、`{`、`}`、`[`、`]`、`~user`，或系統設定中的 `~/`。**此時含 `*` 或 `?` 的路徑、以及被引入的檔案裡的任何 `Include`，一律仍為無法確認。**
  案例（`tests/acceptance/shared.md`，並改寫 `repo-issue.md` 中以 `Include` 為例的既有案例）：
  - 正向：使用者設定全域引入一個檔案，檔案把 `work` 對應到 `github.com`；引入的檔案不存在而上層目錄可進入（視為沒有引入，`git@github.com:` 已確認）；同上而上層目錄能進入但不能列舉（明確路徑不需要列舉，仍視為沒有引入）；一行兩個路徑；相對路徑；`~/` 路徑；
    被引入的檔案開了不相干的 `Host` 區塊，外層之後的全域 `HostName` 仍是全域（結果依 `confirm_host` 的既有規則，並與「把該 `HostName` 寫在 `Include` 之前」的結果相同）；外層有兩個全域 `Include`，第一個檔案開了 `Host` 區塊，第二個仍被跟進。
  - 回歸保護（預期無法確認）：`Include` 在 `Host` 行之後；`Include <不存在的檔案> # <存在且會把 host 對應到別處的檔案>`（註解後的檔案不得被讀取；與拿掉 `#` 的版本配對，後者依規則讀取兩個路徑）；`Include <存在的檔案> # 說明文字`；路徑含以反斜線跳脫的空格；含引號；含 `%h`；含 `$HOME`；含 `[ab]`；含 `{a,b}`；`~other/x`；系統設定中的 `~/x`；對到的是目錄；對到的檔案讀不到；上層目錄不能進入；
    被引入的檔案含 `Match`；含 `CanonicalizeHostname`；含無法解讀的行；被引入的檔案裡還有 `Include`；路徑含 `*`；HTTPS remote 搭配上述任一種（仍為已確認）。
  測試要求：現有的「user configuration with Include」斷言（`Include ~/.ssh/extra`，檔案不存在）改寫為正向案例。改寫前記錄它在現行腳本下通過；改寫後連同其他正向案例在現行腳本下執行取得 Red（預期 `host_confirmed=yes`，實際 `no`）。
  回歸保護的各案在修改前後都必須通過。Green 後每一案斷言 `host`、`host_confirmed`、`platform`；重播上述案例。
- [x] 1.3 最後一段的萬用字元。依 design D3：只支援 `*` 與 `?`，只在最後一段；以 Bash 內建的路徑展開放進陣列，不經 `eval`、不呼叫外部程式；展開集中在一個函式並在離開時恢復 `set -f` 與其他選項；所在目錄不存在視為沒有引入，存在但不能進入或不能列舉即無法確認。
  **被引入的檔案裡的 `Include` 仍為無法確認。**
  案例（`shared.md`）：
  - 正向：系統設定為全域 `Include <目錄>/*` 加不含 `HostName` 的 `Host *`，目錄是空的（`git@github.com:` 已確認，平台 `github`）；同上而目錄不存在；萬用字元對到一個把 `work` 對應到 `github.com` 的檔案；
    對到兩個檔案、只有一個有適用的 `HostName`（已確認），把兩個檔名對調後結果相同；對到檔名含空白的檔案；對到檔名含換行的檔案（當成一個檔案讀取，其中的 `HostName` 生效）；隱藏檔不被 `*` 對到。
  - 回歸保護（預期無法確認）：萬用字元所在的目錄能進入但不能列舉（與 1.2「明確路徑、同樣的目錄」的正向案例成對）；目錄存在但不能進入；萬用字元出現在目錄那一段；對到兩個檔案且兩者都有適用的 `HostName`；對到的其中一個檔案讀不到；對到的檔案含 `Match`。
  - 範圍隔離：設定同時有萬用字元的 `Include` 與 `Host *`，暫存 repo 的工作目錄裡有檔案；`Host *` 仍以樣式比對，沒有被展開成檔名（結果與沒有那行 `Include` 時相同）。
  測試要求：現有的「system configuration with Include」斷言改寫為「系統預設形狀」的正向案例，同樣先記錄現行腳本下的結果。Red 為正向案例在 1.2 結束時仍是 `no`；Green 後各案通過；不能列舉與不能進入的案例在以 root 執行測試時明確跳過並印出原因；重播上述案例。
- [x] 1.4 巢狀引入，連同深度與循環的停止條件。被引入的檔案裡位於全域範圍的 `Include` 依同一套規則跟進（相對路徑仍以起點目錄為基準）；引入鏈最多 16 個檔案，第 17 層無法確認；同一個檔案在自己的鏈中再次出現即無法確認。
  案例（`shared.md`）：
  - 正向：兩層引入，第二層把 `work` 對應到 `github.com`；恰好 16 層，最後一層有對應；同一個檔案被兩條不同的鏈各引入一次（不是循環，照常讀取）；巢狀檔案在另一個目錄、它的相對路徑取起點目錄的檔案。
  - 回歸保護（預期無法確認）：第 17 層；檔案引入自己；兩個檔案互相引入；巢狀檔案在自己的 `Host` 行之後才 `Include`；巢狀檔案含 `Match`。
  - 既有行為的回歸：push 目的地是 HTTPS、讀取被改寫成同名的 SSH 位置且設了 `core.sshCommand`，仍為 `push=` confirmed、`pushread=` unconfirmed（確認三種位置各自判斷）。
  測試要求：Red 為正向案例在 1.3 結束時仍是 `no`。深度與循環的案例設定執行時間上限，逾時視為失敗（不得以逾時當成通過）；Green 後各案通過；重播上述案例。

## 2. 說明文字

- [x] 2.1 更新 `template/common/skills/repo-issue/SKILL.md`、`template/common/skills/repo-pr/SKILL.md` 與 `template/common/docs/repo-handoff.md` 中提到 `Include` 的說明：全域範圍、路徑能確定的 `Include` 會被跟進；其餘情況會被詢問。
  被詢問時的兩種做法都要寫：在專案規則中寫明 repo；或把 `Include` 移到設定檔開頭，並說明這會讓原本只在某個 `Host` 區塊適用時才引入的內容變成全域引入，只適合本來就想全域引入的情況。
  兩份 `SKILL.md` 的 `target-and-tool` 共用區塊若有改動，兩份必須仍逐位元相同。
  測試要求：`tests/test_repo_handoff.sh` 新增斷言：三處都不再有「含 `Include` 即無法確認」的說法，提到全域範圍的 `Include` 會被跟進，並包含「移到開頭會變成全域引入」的提醒；Red 為修改前失敗；既有的共用區塊相同斷言通過；`bash tests/test_documentation_authoring.sh` 通過。

## 3. 安裝與整體驗證

- [x] 3.1 確認本 repo 沒有進行中的交接迴圈後執行 `bash scripts/skills/install.sh`。
  測試要求：installer 沒有警告；`diff -r template/common/skills .claude/skills` 與 `.agents/skills` 的差異只有第三方 skill 與先前保留的 `handoff-author`；`git status` 只列出預期的檔案。
- [x] 3.2 在本 repo 執行安裝後的 `.claude/skills/repo-issue/scripts/resolve-repo`，把輸出（owner 遮蔽）記在 Work Item。若 `host_confirmed` 仍為 `no`，逐一檢查是哪一條規則造成的並記錄；這一步是觀察，結果取決於使用者自己的設定檔，不作為通過與否的條件。
- [x] 3.3 跑完整檢查，任何一個失敗即非零：
  `rc=0; for t in tests/test_*.sh; do if [ "$t" = tests/test_agent_handoff.sh ]; then bash "$t" all || rc=1; else bash "$t" || rc=1; fi; done; exit $rc`
  測試要求：記錄每個測試檔的結果與整體 exit code，必須為 0。
- [x] 3.4 `openspec validate follow-ssh-config-includes` 與 `--strict` 都必須 exit 0 且沒有 ERROR 與 WARNING。

## 4. 修正：第 1 輪審查（codex-ssh-includes-r01）

- [x] 4.1 F-01：萬用字元的比對規則固定，不受 Bash 啟動檔（`BASH_ENV`）設定的 `failglob`、`dotglob`、`nocaseglob`、`extglob` 或 `GLOBIGNORE` 影響；離開展開時恢復外層的選項、`GLOBIGNORE`、`IFS` 與 `set -f`。
  測試要求：`tests/test_repo_resolver.sh` 對每一種選項各有預設與啟動時設定的成對案例（C-185）；Red 為修改前啟動時設定的五案失敗；兩份 resolver 與安裝副本逐位元相同。
- [x] 4.2 F-02：兩份 `SKILL.md` 的共用區塊與 `docs/repo-handoff.md` 寫明：移到開頭只適用於原因是 `Host` 行之後、路徑能靜態解讀且確實要全域引入的 `Include`；路徑無法解讀或其他原因時寫明 repo；完整 host 的 SSH URL 仍讀 SSH 設定，只在原因是沒有對應的別名時有用（C-186）。
  測試要求：`tests/test_repo_handoff.sh` 新增對應斷言，Red 為修改前失敗；共用區塊仍逐位元相同；`bash tests/test_documentation_authoring.sh` 通過。
- [x] 4.3 重跑 `bash scripts/skills/install.sh`、3.3 的完整檢查與 3.4 的 `openspec validate`（含 `--strict`）。

## 5. 修正：第 2 輪審查（codex-ssh-includes-r02）

- [x] 5.1 F-01：唯讀的 `GLOBIGNORE` 不造成 shell 錯誤。唯讀的空值不過濾任何檔案，照常展開；唯讀的非空值無法解除，也無法以內建功能得知它隱藏了哪些檔案（解除它需要啟動另一個程式，違反只執行 `git` 的保證），所以 host 無法確認。選項在動到 `GLOBIGNORE` 之前保存（解除 `GLOBIGNORE` 會關掉 `dotglob`），離開時恢復。腳本開頭把 `IFS` 設回空白，啟動檔改過的 `IFS` 不影響 `Include` 一行多個路徑的切分。
  測試要求：`tests/test_repo_resolver.sh` 的 C-187 各案，以及直接執行 `expand_glob` 確認呼叫前後的選項、`GLOBIGNORE`、`set -f` 相同（含唯讀的情況）；Red 為修改前失敗。
- [x] 5.2 F-02：兩份 `SKILL.md` 只在 `status=ambiguous` 時提到設定預設 repo，並寫明預設 repo 不會確認 host；`host_confirmed=no` 時只建議寫明 repo（C-186）。
  測試要求：`tests/test_repo_handoff.sh` 新增對應斷言，Red 為修改前失敗；共用區塊仍逐位元相同。
- [x] 5.3 重跑 `bash scripts/skills/install.sh`、3.3 的完整檢查與 3.4 的 `openspec validate`（含 `--strict`）。

## 6. 修正：第 3 輪審查（codex-ssh-includes-r03）

- [x] 6.1 F-01：唯讀的非空 `GLOBIGNORE` 之下，先以不受 `GLOBIGNORE` 過濾的內建 `compgen -G` 判斷是否對到任何檔案（只用它的結果代表「有或沒有」，不用它的輸出當檔名）：沒有對到就視為沒有引入並繼續；有對到才無法確認。`compgen` 不是內建時無法確認。這讓 delta spec 的「System default configuration」與「Wildcard that matches nothing」在唯讀設定下也成立。
  測試要求：`tests/test_repo_resolver.sh` 新增唯讀設定下的系統預設形狀（預期已確認）與「只對到會被隱藏的檔案」（預期無法確認）；Red 為修改前前者失敗；C-187 更新。
- [x] 6.2 F-02：兩份 `SKILL.md` 只在 `reason=several-repositories` 時提到設定預設 repo；其他原因（衝突的預設、對到多個候選、無法解析的 remote）列出候選並詢問，`host_confirmed=no` 時建議寫明 repo（C-186、C-188）。
  測試要求：`tests/test_repo_handoff.sh` 新增對應斷言，Red 為修改前失敗；共用區塊仍逐位元相同。
- [x] 6.3 重跑 `bash scripts/skills/install.sh`、3.3 的完整檢查與 3.4 的 `openspec validate`（含 `--strict`）。

## 7. 修正：第 4 輪審查（codex-ssh-includes-r04）

- [x] 7.1 F-01：唯讀 `GLOBIGNORE` 之下的 `compgen -G` 只接受一個樣式字串，所以先把字面目錄中的 `*`、`?`、`[`、`]`、`\` 跳脫，只讓最後一段當樣式；否則目錄名稱含方括號時會誤判為「沒有對到」並照原樣確認。
  測試要求：`tests/test_repo_resolver.sh` 以名稱含方括號的基準目錄、相對路徑 `Include conf.d/*.conf` 測三案：預設選項（套用對應）、唯讀設定且有對到（無法確認）、唯讀設定且目錄為空（已確認）；Red 為修改前第二案實得 `github.com yes github`；C-187 更新。
- [x] 7.2 重跑 `bash scripts/skills/install.sh`、3.3 的完整檢查與 3.4 的 `openspec validate`（含 `--strict`）。


# Proposal

## Why

`neutralize-repo-skills` 的推斷腳本 `resolve-repo` 規定：SSH 設定檔含有 `Include` 時，以 SSH 連線的 host 一律視為無法確認。合併後在本 repo 實測，`git@github.com:…` 的 remote 得到 `host_confirmed=no`、`platform=unknown`。

原因不在使用者的自訂設定。macOS 預設的 `/etc/ssh/ssh_config` 就帶一行 `Include /etc/ssh/ssh_config.d/*`，Debian 與 Ubuntu 的預設也有。在這些系統上，只要 remote 用 SSH，這條規則必然觸發，於是 Issue 與 PR 的每次操作都會先詢問目標。
「不必指明 repository」這個目標目前只有 HTTPS remote 做得到。原本的測試使用暫存的設定檔，沒有涵蓋系統預設檔的形狀，所以沒有發現。

## What Changes

- `Include` 不再讓 host 一律無法確認。腳本改為把被引入的檔案也當成文字讀進來，套用與主設定檔相同的規則。仍然只讀文字，不執行 `ssh`，不連網。
- 只跟進位於「全域範圍」的 `Include`：它在自己的檔案裡出現在任何 `Host` 行之前，而且引入它的每一層檔案也是在全域範圍引入它的。被引入的檔案讀完後，外層回到 `Include` 那一行原本的範圍；被引入的檔案開的 `Host` 區塊不會延續到外層。
- 能解讀的路徑：絕對路徑；相對路徑（相對於這條引入鏈起點的設定檔所在的目錄，也就是使用者設定的 `~/.ssh` 或系統設定的 `/etc/ssh`，巢狀的檔案也用同一個基準）；使用者設定中以 `~/` 開頭的路徑。
  萬用字元只支援 `*` 與 `?`，而且只能出現在路徑的最後一段。一行可以列多個以空白分隔的路徑。被引入的檔案可以再 `Include`，最多 16 層。
- 路徑沒有對到任何檔案時視為沒有引入內容，但前提是能證明「真的沒有」：通往它的每一層目錄都能進入；有萬用字元時，實際要列舉的那個目錄還必須能列舉。
- 以下情況維持無法確認：`Include` 不在全域範圍；這一行含 `#`（行尾註解的文字不會被當成路徑）；路徑含反斜線、引號、`%`、`$`、`{`、`[`、`~user`，萬用字元出現在目錄那幾段，或系統設定中使用 `~/`；被引入的檔案讀不到；通往它的某一層目錄不能進入；萬用字元實際要列舉的目錄不能列舉；超過 16 層或循環引入；被引入的檔案含 `Match`、`CanonicalizeHostname` 或無法解讀的行。
- 其他確認規則都不變：`Match`、`CanonicalizeHostname`、git 改用別的 SSH 指令、可能適用的否定樣式、多個適用的 `HostName`、含代換的 `HostName`，仍然使 host 無法確認。HTTPS 的 host 仍然照原樣確認。
- 文件與 skill 本文中「設定檔含 `Include` 就會被詢問」的說明改為新的規則。

### 不在這次範圍

- 其他讓 host 無法確認的規則。
- 在輸出中說明無法確認的原因。
- label、assignee、認領等工作佇列功能（下一個 change）。

## Acceptance criteria

1. 系統設定檔只有全域的 `Include /etc/ssh/ssh_config.d/*` 與不含 `HostName` 的 `Host *`（macOS 與 Debian 系預設的形狀）、而且引入的目錄是空的或不存在時，`git@github.com:owner/repo.git` 得到 `host_confirmed=yes`、`platform=github`。
2. 被引入的檔案把別名靜態對應到另一個 host 時得到已確認的對應；被引入的檔案開了 `Host` 區塊之後，外層接著寫的全域 `HostName` 仍被視為全域。
3. 上述「維持無法確認」的每一種情況都得到 `host_confirmed=no`。
4. 腳本仍然不執行 `git` 以外的程式（測試以一組被呼叫就留下記號的替身驗證，不只 `ssh` 與 `gh`），不寫任何檔案；兩份副本逐位元相同。
5. 在本 repo 執行安裝後的腳本並記錄實際結果；若仍為未確認，指出是哪一條規則造成的。
6. `tests/test_*.sh` 全部通過；`openspec validate follow-ssh-config-includes` 與 `--strict` 都沒有錯誤與警告。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `repo-target-resolution`：SSH host 的確認規則中，`Include` 由「一律無法確認」改為「能靜態跟進就跟進」。

## Impact

- **來源**：`template/common/skills/repo-issue/scripts/resolve-repo` 與 `template/common/skills/repo-pr/scripts/resolve-repo`（兩份相同）；兩個 skill 的 `SKILL.md` 與 `template/common/docs/repo-handoff.md` 中提到 `Include` 的說明。
- **測試與題庫**：`tests/test_repo_resolver.sh`；`tests/acceptance/repo-issue.md`、`tests/acceptance/shared.md` 中以 `Include` 為例的案例。
- **其他專案**：重跑 `scripts/skills/install.sh` 後取得新腳本。這次不改交接迴圈的 runtime，不需要重跑 `scripts/handoff/install.sh`。
- **相依**：不新增。

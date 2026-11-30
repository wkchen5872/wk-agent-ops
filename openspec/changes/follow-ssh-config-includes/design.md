# Design

## Context

`resolve-repo` 的 `load_ssh_config` 依序讀使用者設定檔（預設 `~/.ssh/config`，可用 `RESOLVE_REPO_SSH_CONFIG` 指定）與系統設定檔（預設 `/etc/ssh/ssh_config`，可用 `RESOLVE_REPO_SSH_SYSTEM_CONFIG` 指定），逐行取出關鍵字。
遇到 `Match`、`Include`、`CanonicalizeHostname` 就設定 `SSH_BLOCKED=1` 並結束；否則記下每個 `HostName` 與它所在的 `Host` 樣式，之後由 `confirm_host` 判斷。腳本開頭有 `set -f`，不做路徑展開，避免 `Host *` 被展開成檔名。

[查詢資料] 本機的 `/etc/ssh/ssh_config` 第 21 行是 `Include /etc/ssh/ssh_config.d/*`，之後有一個 `Host *` 區塊；`/etc/ssh/ssh_config.d/` 沒有檔案。使用者的 `~/.ssh/config` 另有 3 個 `Include`。
[查詢資料] `tests/test_repo_resolver.sh` 現有兩個案例斷言「含 `Include` 即未確認」（使用者設定檔與系統設定檔各一）。

`ssh_config(5)` 對 `Include` 的規定：可以列多個路徑；路徑可含萬用字元，使用者設定中的相對路徑相對於 `~/.ssh`，系統設定中的相對於 `/etc/ssh`；可以寫在 `Match` 或 `Host` 區塊內做條件式引入；被引入的內容視同出現在該位置。

## Goals / Non-Goals

**Goals**

- 系統預設的 `Include` 不再讓所有 SSH remote 無法確認。
- 維持唯讀、離線、只執行 `git` 的保證。
- 無法確定結果時仍然回報無法確認。

**Non-Goals**

- 重現 OpenSSH 的完整設定解析。
- 其他確認規則的調整。
- 輸出無法確認的原因。

## Decisions

### D1：在 `Include` 的位置展開被引入的檔案

讀到 `Include` 時，把每個路徑對應的檔案依序以同一個逐行程序讀入，效果等同其內容寫在這個位置。所有既有規則（`Match`、`CanonicalizeHostname`、無法解讀的行、`HostName` 的蒐集）對被引入的內容同樣適用。

這只對「寫在任何 `Host` 區塊之前」的 `Include` 成立，見 D3。

**不採用**：呼叫 `ssh -G`。它會評估 `Match exec`，可能執行任意指令（前一個 change 已排除）。

### D2：路徑的解讀

- 一行可以有多個以空白分隔的路徑，依序處理。
- 絕對路徑照用；`~/` 開頭換成 `$HOME/`；其他視為相對路徑，相對於**寫著這行 `Include` 的那個設定檔所在的目錄**。
  預設路徑下，使用者設定檔在 `~/.ssh`、系統設定檔在 `/etc/ssh`，與 OpenSSH 的規定一致；測試以環境變數指定設定檔時，相對路徑跟著那個檔案的目錄。被引入的檔案裡的相對路徑，沿用最外層設定檔的目錄（OpenSSH 的行為）。
- 萬用字元 `*`、`?`、`[…]` 只在這一步展開，結果依字典順序。腳本平時是 `set -f`；展開時用不經 `eval` 的方式（例如 `compgen -G`），展開完立刻恢復，路徑字串不會被當成指令執行。
- 沒有對到任何檔案（明確路徑不存在，或萬用字元沒有符合的）：視為沒有引入內容，繼續。
- 以下路徑無法靜態解讀，host 視為無法確認：含 `%`（OpenSSH 的代換記號）、含 `$`（環境變數）、含引號、`~user` 形式。

### D3：維持無法確認的情況

| 情況 | 理由 |
|---|---|
| `Include` 寫在某個 `Host` 區塊之後（也就是在區塊內） | 被引入的內容只在該區塊適用時生效，裡面若再有 `Host` 行，作用範圍的規則腳本不重現 |
| 路徑含 `%`、`$`、引號或 `~user` | 無法靜態得知實際路徑 |
| 對到的項目存在但讀不到，或不是一般檔案 | 內容未知 |
| 巢狀深度超過 16（OpenSSH 的上限），或同一個檔案在引入鏈中再次出現 | 無法確定 OpenSSH 的實際行為 |
| 被引入的檔案含 `Match`、`CanonicalizeHostname`，或有無法解讀的行 | 與主設定檔相同的既有規則 |

「在區塊內」的判斷採最保守的定義：只要目前這個檔案或外層檔案在這行 `Include` 之前出現過 `Host` 行，就算在區塊內。被引入的檔案自己開了 `Host` 區塊之後，回到外層時也視為已在區塊內。
這會讓「先引入一個含 `Host` 區塊的檔案，再引入第二個檔案」的設定得到無法確認；這是刻意的取捨，OpenSSH 在這種情況下的作用範圍不是腳本要重現的。

### D4：其餘規則與輸出都不變

- `confirm_host` 的判斷（確定適用、可能適用、恰好一個靜態 `HostName`、有「.」的 host 照原樣）不動。
- 輸出的 key 不增不減；`push=`、`pushread=` 沿用同一個 `confirm_host`，自動得到新行為。
- 兩份腳本仍逐位元相同。

## TDD 策略與測試邊界

- 全部在 `tests/test_repo_resolver.sh`，沿用 `hc` 的做法：暫存的使用者與系統設定檔、暫存的 git repo、被呼叫就失敗的假 `ssh` 與假 `gh`。被引入的檔案放在同一個暫存目錄下。
- 現有兩個「含 `Include` 即未確認」的斷言是舊行為的規格，改寫為新行為的案例；改寫前先確認它們在現行腳本下通過，改寫後在現行腳本下失敗（Red），再改腳本（Green）。
- 另加一個「系統預設形狀」的回歸案例：系統設定檔為 `Include <目錄>/*` 加上不含 `HostName` 的 `Host *`，目錄為空與目錄不存在各一。
- 每一案都沿用既有的檢查：假 `ssh` 沒有被呼叫、設定檔在執行前後逐位元相同；另外檢查被引入的檔案也沒有被改動、工作目錄沒有新檔案。
- 安裝後在本 repo 執行一次真實的腳本，結果記在 Work Item；這一步是觀察，不是斷言，因為結果取決於使用者自己的設定檔。

## Risks / Trade-offs

- [腳本對 `Include` 的解讀與 OpenSSH 有出入] → 只跟進頂層的 `Include`，其餘回報無法確認；錯誤的方向只會是「多問一次」，不會把未確認的 host 當成已確認，除非被引入的檔案內容被誤讀。誤讀的風險與主設定檔相同，沿用同一個逐行程序。
- [使用者的 `Include` 寫在 `Host` 區塊之後] → 仍然每次被詢問。可以把 `Include` 移到設定檔開頭，或在專案規則中寫明 repo。文件會說明。
- [萬用字元展開讀到大量檔案] → 只讀文字、逐行處理；沒有額外防護的必要。

## Migration Plan

1. 在每個專案重跑 `bash scripts/skills/install.sh`。不需要重跑 `scripts/handoff/install.sh`。
2. 回復：`git revert` 後重跑同一個 installer。

## Open Questions

無。

# Tasks

每個 task 是一個可獨立驗證的行為切片，依 `docs/agent-protocol.md` §4 進行：先在 `tests/acceptance/` 寫定案例與預期，再加斷言取得 Red（記錄指令、失敗的斷言名稱、非零的 exit code 與原因），
然後只改 `template/common/`，最後依 `tests/acceptance/README.md` 離線重播案例，結果寫在 Work Item 的 `agents/` 下。不直接改 `.claude/`、`.agents/`、`.codex/agents/`。

兩份腳本（`template/common/skills/repo-issue/scripts/resolve-repo`、`template/common/skills/repo-pr/scripts/resolve-repo`）必須逐位元相同；每個 task 都同時改兩份，並在結束時跑 `bash tests/test_repo_resolver.sh` 與 `bash tests/test_repo_handoff.sh`。

## 1. 跟進頂層的 Include

- [ ] 1.1 頂層 `Include` 的內容視同寫在該位置。`load_ssh_config` 讀到寫在任何 `Host` 行之前的 `Include` 時，依 design D1、D2 讀入對應的檔案：一行多個路徑、絕對路徑、`~/`、相對於設定檔目錄的路徑、萬用字元依字典順序展開（不經 `eval`，展開後恢復 `set -f`）、
  被引入的檔案中的頂層 `Include`；沒有對到檔案時視為沒有引入內容。此時其餘的 `Include`（design D3 的各種情況）仍照現行規則一律未確認，所以這個切片結束時沒有任何情況比現在寬鬆到規格之外。
  案例（`tests/acceptance/shared.md`，並改寫 `repo-issue.md` 中以 `Include` 為例的既有案例）：系統設定為 `Include <目錄>/*` 加不含 `HostName` 的 `Host *`，目錄是空的；同上而目錄不存在；使用者設定引入的檔案把 `work` 對應到 `github.com`；
  一行兩個路徑；相對路徑；`~/` 路徑；萬用字元對到兩個檔案（依字典順序，兩者都有適用的 `HostName` 時為未確認）；被引入的檔案再引入另一個檔案；明確路徑不存在。
  測試要求：`tests/test_repo_resolver.sh` 現有的「user configuration with Include」「system configuration with Include」兩個斷言改寫為上述案例。改寫前記錄它們在現行腳本下通過；改寫後在現行腳本下執行取得 Red（新案例預期 `host_confirmed=yes` 而實際為 `no`）。
  Green 後每一案斷言 `host`、`host_confirmed`、`platform`；沿用既有檢查（假 `ssh` 與假 `gh` 沒有被呼叫、兩個設定檔執行前後逐位元相同），另加被引入的檔案逐位元相同、暫存 repo 的工作目錄沒有新檔案；重播上述案例。
- [ ] 1.2 無法靜態跟進的 `Include` 維持未確認。依 design D3 逐項確認並補上尚未被 1.1 的保守預設涵蓋的判斷：`Include` 出現在 `Host` 行之後（同一個檔案，或外層檔案，或被引入的檔案開了 `Host` 區塊之後回到外層）；路徑含 `%`、`$`、引號、`~user`；
  對到的項目讀不到或不是一般檔案；巢狀超過 16 層；循環引入；被引入的檔案含 `Match`、`CanonicalizeHostname` 或無法解讀的行。
  案例（`shared.md`）：上述每一種各一案，預期都是 `host_confirmed=no`、`platform=unknown`；另一案為 HTTPS remote 搭配無法跟進的 `Include`（仍為已確認）。
  測試要求：每一案一個斷言。其中在 1.1 結束時已經是未確認的案例不算 Red，標明為回歸保護；必須取得 Red 的是 1.1 的實作會誤判為已確認的案例（至少包含「被引入的檔案開了 `Host` 區塊之後，外層再有 `Include`」與「循環引入」），記錄它們在 1.1 結束時的實際輸出。
  循環與深度的案例設定執行時間上限，逾時視為失敗；重播上述案例。

## 2. 說明文字

- [ ] 2.1 更新 `template/common/skills/repo-issue/SKILL.md`、`template/common/skills/repo-pr/SKILL.md` 與 `template/common/docs/repo-handoff.md` 中提到 `Include` 的說明：頂層的 `Include` 會被跟進；寫在 `Host` 區塊之後或無法靜態解讀的才會被詢問，並說明可以把 `Include` 移到設定檔開頭或在專案規則中寫明 repo。
  兩份 `SKILL.md` 的 `target-and-tool` 共用區塊若有改動，兩份必須仍逐位元相同。
  測試要求：`tests/test_repo_handoff.sh` 新增斷言：三處都不再有「含 `Include` 即無法確認」的說法，並提到頂層 `Include` 會被跟進；Red 為修改前失敗；既有的共用區塊相同斷言通過；`bash tests/test_documentation_authoring.sh` 通過。

## 3. 安裝與整體驗證

- [ ] 3.1 確認本 repo 沒有進行中的交接迴圈後執行 `bash scripts/skills/install.sh`。
  測試要求：installer 沒有警告；`diff -r template/common/skills .claude/skills` 與 `.agents/skills` 的差異只有第三方 skill 與先前保留的 `handoff-author`；`git status` 只列出預期的檔案。
- [ ] 3.2 在本 repo 執行安裝後的 `.claude/skills/repo-issue/scripts/resolve-repo`，把輸出（owner 遮蔽）記在 Work Item。若 `host_confirmed` 仍為 `no`，逐一檢查是 design D3 的哪一種情況造成的並記錄；這一步是觀察，結果取決於使用者自己的設定檔，不作為通過與否的條件。
- [ ] 3.3 跑完整檢查，任何一個失敗即非零：
  `rc=0; for t in tests/test_*.sh; do if [ "$t" = tests/test_agent_handoff.sh ]; then bash "$t" all || rc=1; else bash "$t" || rc=1; fi; done; exit $rc`
  測試要求：記錄每個測試檔的結果與整體 exit code，必須為 0。
- [ ] 3.4 `openspec validate follow-ssh-config-includes` 與 `--strict` 都必須 exit 0 且沒有 ERROR 與 WARNING。

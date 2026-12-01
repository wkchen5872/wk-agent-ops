## Why

`issue.closer` 判斷「目前這次關閉是誰關的」時，要求關票事件的時間**等於** Issue 的 `closedAt`。2026-12-01 在真實 repo 驗收（PR 以 `- Closes #7` 合併）時讀到：Issue `closedAt` 是 `22:54:40Z`，同一次關閉的 `ClosedEvent.createdAt` 是 `22:54:41Z`，`closer` 指向該 PR。兩個時間由平台分別記錄，差了 1 秒。照現行規則，這個事件不算數，skill 只能回報「來源未知」——最常見的正常情況（PR 合併關票）反而無法歸因。

同一次驗收也讀到：合併後立刻讀時間線是空的，幾秒後才出現事件。現行規則沒有說這時該怎麼辦，只會得到「來源未知」。

## What Changes

- `issue.closer` 的時間條件由「相等」改為**單向**：事件時間不早於 `closedAt`，且最多晚 5 秒。其餘條件不變：取最後一筆關閉／重開事件，必須是關閉事件，之後沒有重開。早於 `closedAt` 的事件一律不算，這擋掉落後的時間線留下的舊關票事件——除了一種已知的殘餘情況（舊事件的寫入延遲超過其後「重開再關閉」的整個過程，見 design D1），該情況會誤報來源，由使用者確認接受。不符合就是來源未知，絕不退回更早的事件。
- 讀取成功、Issue 已關閉、但沒有符合條件的事件時，短暫等待後把同一個查詢再執行一次（只讀），只以第二次的結果判斷，最多兩次。讀取失敗、或工具沒有讀事件的能力時不重讀。
- `issue.closer` 的查詢多讀 `stateReason`，並回傳它據以判斷的那次讀取的 Issue 狀態、關閉原因與關閉時間；兩個呼叫端（`repo-pr` 合併後的回報、`repo-issue close` 遇到已關閉的票）在它與先前讀到的不同時，改用這個較新的狀態。
- 事件選擇與重讀的判準寫成共用規格（`github-change-handoff`）的兩條 requirement，`github-pr` 與 `github-issue` 引用同一套。
- 兩個 skill 的 `tool-gh.md`、`tool-github-mcp.md` 的 `issue.closer` 一起修改；兩份 `tool-gh.md` 的這一節維持相同。兩份 `SKILL.md` 各加一句「狀態以 `issue.closer` 的讀取為準」。
- 題庫新增案例，每個都給兩次讀取的原始回覆與預期的查詢次數。

不在範圍內：PR 剛建立時 `closingIssuesReferences` 短暫為空（skill 只用它回報「不是自己寫的關閉關聯」，空白不會造成誤判）；`release` 的同秒規則（那是另一個判斷，維持不變）。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

- `github-change-handoff`：新增兩條共用 requirement——如何選出目前關閉狀態背後的關票事件、何時重讀一次。
- `github-pr`：合併後的回報依共用判準歸因，並使用關票事件那次讀取的 Issue 狀態。
- `github-issue`：`close` 遇到已關閉的 Issue 時依共用判準說明來源；讀取期間票被重開時不沿用舊狀態。

## Impact

- `template/common/skills/repo-issue/references/tool-gh.md`、`tool-github-mcp.md`
- `template/common/skills/repo-pr/references/tool-gh.md`、`tool-github-mcp.md`
- `tests/test_repo_handoff.sh`、`tests/acceptance/repo-pr.md`、`tests/acceptance/repo-issue.md`
- `template/common/skills/repo-issue/SKILL.md`、`template/common/skills/repo-pr/SKILL.md`（各一句）
- 安裝產物經 `scripts/skills/install.sh` 更新。
- 不改任何寫入行為：`issue.closer` 是唯讀的，只影響回報的措辭。

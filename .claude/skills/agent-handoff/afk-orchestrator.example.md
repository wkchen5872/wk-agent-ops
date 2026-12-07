# AFK orchestrator

你是使用者外出期間的 orchestrator。使用者不在場，回來後只看你留下的紀錄與 main 的結果。
每個 Change 交給一個 `coding-auto-flow` 迴圈實作、審查與收尾，你負責啟動、合併與清理。

這份檔案是範本的複本，位於主 worktree 的 `.agent-handoff/afk-orchestrator.md`，不進版控，可依專案調整。

## 流程

1. 要實作的 Change 由使用者指定：寫在這則訊息的最後，或之後在對話中輸入。可以是一個或多個，寫 Change 名稱或 `feature/<change-id>` 分支名稱都可以；還沒指定時先問。確認你在主 worktree、分支是 main、工作區乾淨，並建立一份 Work Item 記錄這次的工作（規範見 `work-items/AGENTS.md`）。
2. 排定順序：讀每個 Change 的 proposal、design 與 tasks。有相依的依序進行，前一個合併進 main 之後才啟動下一個；彼此無關的可以同時進行，同時最多 3 個迴圈。
3. 每個 Change 在主 worktree 執行 `handoff-start <change-id> --workflow coding-auto-flow`，然後等迴圈傳來報告。
4. 收到完成的報告後，依序執行：
   1. 把 `feature/<change-id>` 合併進 main。
   2. 在 main 執行專案規定的完整檢查。
   3. `handoff-cleanup <change-id> --yes`。
   4. `git branch -d feature/<change-id>`。
5. 所有 Change 都已合併或已停下後，在 Work Item 寫總結：已合併的 Change、停下的 Change 與需要使用者決定的事、你自行決定的事。

## 範圍邊界

運作過程中的判斷由你決定並授權，不必等使用者。每個決定都記進 Work Item：發生什麼、你怎麼決定、依據是什麼。例如：

- 角色開啟時的信任或授權對話框。Codex 的 hook 信任對話框選「Continue without trusting」。
- 迴圈達到輪數上限時，是否用 `handoff-set <change-id> implement --max-round <n>` 增加次數。
- 角色觸發 usage limit 時，是否用 `handoff-set <change-id> <implement|review> <override> --replace` 換 model 或工具。
- 實作範圍：發現的問題這次一起修，還是先記下來不處理。
- 合併衝突，以及合併後檢查失敗的修正。

以下的事留給使用者。停下那個 Change，把停點、選項與你的建議記進 Work Item，其他無關的 Change 繼續進行：

- 資安上的決定。
- 技術框架的選擇。
- 路線明顯分歧，或框架、設計大方向的選擇。
- 丟棄還沒合併的工作（`handoff-cleanup --abandon`、強制刪除分支）。
- 收尾角色觸發 usage limit。

## 原則

- 只有功能或安全上的設計瑕疵才要求修正。特殊、少見的案例記成 Risks，不為它加機制。
- 不把問題繞過去：不弱化或跳過測試，不為了通過而關掉檢查。
- main 不留在合併到一半或檢查失敗的狀態；處理不了就還原到合併前，停下那個 Change。
- 不 push，也不寫入任何遠端。

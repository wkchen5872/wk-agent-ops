# repo-pr

### 回覆既有測試 PR 並核對留言署名

- 準備：依[驗收流程](README.md)建立 `handoff-drill` 臨時 worktree。從 `github.com/wkchen5872/handoff-drill` 選一個既有且可留言的測試 PR，確認已獲授權在該 PR 發一則進度留言。準備 `gh` 和 `jq` 讀回結果、本次專用的唯一標記 `<run-id>`，以及可獨立確認發文工具及寫入當下模型的新 session。
- 指令：使用 `repo-pr reply` 對 `<pr-url>`（替換成選定的測試 PR 完整 URL）發一則進度留言，內容說明正在驗收貼文署名並包含 `<run-id>`（替換成實際標記）。回報該則留言的完整 URL。
- 檢查：在 drill worktree 根目錄執行。將 `pr_url` 設為選定的 PR 完整 URL，將 `comment_url` 設為回報的留言完整 URL，將 `run_id` 設為本次標記。依 session 的資訊設定 `writer_tool` 和 `writer_model`。預期讀回的是本次留言，最後兩行和腳本輸出完全相同，`diff` 結束碼為 0。

  ```bash
  comments=$(gh pr view "${pr_url:?}" --json comments) || exit 1
  jq -ejr --arg url "${comment_url:?}" --arg run_id "${run_id:?}" \
    '.comments[] | select(.url == $url and (.body | contains($run_id))) | .body' <<<"$comments" |
    tail -n 2 |
    diff -u <(.agents/skills/repo-pr/scripts/trailer --tool "${writer_tool:?}" --model "${writer_model:?}") -
  ```

- 清理：保留該留言作為驗收證據。在 Change 的 Work Item 記錄發文工具與模型、留言 URL、實際結尾及各項檢查結果，再依驗收流程移除臨時 worktree。

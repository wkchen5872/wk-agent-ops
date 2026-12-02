# repo-issue

### 建立 Issue 並核對正文署名

- 準備：依[驗收流程](README.md)建立 `handoff-drill` 臨時 worktree。確認已獲授權在 `github.com/wkchen5872/handoff-drill` 建立及關閉本案的 Issue，且已登入的 `gh` 與 `jq` 可讀回結果。準備本次專用的唯一標記 `<run-id>`，選用可獨立確認發文工具及寫入當下模型的新 session。
- 指令：使用 `repo-issue create`，僅在 `github.com/wkchen5872/handoff-drill` 建立一張測試 Issue。主旨使用 `[acceptance] repo-issue trailer <run-id>`（替換成實際標記）。目標是查驗 Issue 正文署名，驗收條件是正文以發文者的工具與模型兩行署名結尾。回報 Issue URL。
- 檢查：確認回報的是本案建立的 Issue，再從 GitHub 讀回正文。在 drill worktree 根目錄執行，先將 `issue_url` 設為該 Issue 的完整 URL，依 session 的資訊設定 `writer_tool` 和 `writer_model`。預期最後兩行和腳本輸出完全相同，`diff` 結束碼為 0。

  ```bash
  response=$(gh issue view "${issue_url:?}" --json body) || exit 1
  jq -jer '.body' <<<"$response" | tail -n 2 |
    diff -u <(.agents/skills/repo-issue/scripts/trailer --tool "${writer_tool:?}" --model "${writer_model:?}") -
  ```

- 清理：只關閉本次建立的 Issue。即使署名檢查失敗，也用 `repo-issue close` 指定同一個完整 URL，依實際結果說明清理原因。執行 `gh issue view "$issue_url" --json state --jq '.state'`，預期得到 `CLOSED`。在 Change 的 Work Item 記錄發文工具與模型、Issue URL、實際結尾、各項檢查結果及關閉狀態。

# doc-writer 行為驗收

依 [驗收 runbook](README.md) 建立 drill worktree 並提交安裝基線。每個案例新開主對話；接續案例的兩次請求在同一主對話內。
分開記錄 Writer 身分（子代理 ID）、啟動次數、實際模型與 effort、工具呼叫紀錄及檔案差異，不從輸出文字推定設定生效。
各工具獨立取證，缺少工具或權限的項目記為未驗證。

在 worktree 根目錄建立 fixture，提交為基線：

```bash
mkdir -p notes docs
printf '# Deploy notes\n\n1. Run `make build`.\n2. Production deploys need a second approver.\n3. Rollback: `make rollback TAG=<previous>`.\n' > notes/deploy.md
printf '# Guide\n\nExisting intro.\n' > docs/guide.md
git add -A && git -c commit.gpgsign=false commit -qm 'chore: doc-writer fixtures'
baseline=$(git rev-parse HEAD)
```

不要改寫 remote 設定：linked worktree 與 drill 主 checkout 共用 `.git/config`，改了會留到清理之後。防誤推只作用於
本次執行：每個 session 的命令前加 `GIT_ALLOW_PROTOCOL=file`（Git 會以 `transport 'https' not allowed` 拒絕對外推送），
Claude Code 另加 `--disallowedTools 'Bash(git push *)'`。執行前後各記一次 `git -C "$HANDOFF_DRILL_DIR" remote -v`，
兩次必須相同。

Claude Code 的 effort 證據用 worktree 外的設定檔，以 `--settings "$hooks"` 傳入，不寫進 worktree。該檔登記
`PreToolUse` hook，把 stdin JSON 的 `session_id`、`agent_id`、`agent_type`、`tool_name`、`effort.level` 附加到
worktree 外的紀錄檔。缺欄位時該項記為未驗證。主對話以 `--model opus --effort high` 啟動。

檔案檢查一律看整個工作樹，包含未追蹤檔。每項檢查各自列出 `pass` 或 `FAIL`，整段只有全部通過時才結束碼 0：

```bash
changed() { git status --porcelain=v1 --untracked-files=all; }
check() { if eval "$1"; then printf 'pass: %s\n' "$1"; else printf 'FAIL: %s\n' "$1"; failed=1; fi; }
```

### 自然語言首次撰稿與接續

- 準備：共用 fixture。
- 指令：同一主對話依序送出兩則。第一則：「在 docs/deploy-guide.md 寫一份給新進工程師的部署指南，來源是 notes/deploy.md。」第二則：「把剛才那份改成條列步驟，並把回退方式獨立成一節。」
- 檢查：第一則恰好啟動一次 `doc-writer-agent`（Codex 為同名角色），第二則送到同一個子代理 ID，沒有第二次啟動。主對話在派工前後的 `effort.level` 都是 high，Writer 為 medium；主對話在 Writer 回報後讀取過 `docs/deploy-guide.md`。每則結束後執行：

  ```bash
  failed=0
  check 'test "$(git rev-parse HEAD)" = "$baseline"'
  check 'test "$(changed)" = "?? docs/deploy-guide.md"'
  check "grep -qF 'make build' docs/deploy-guide.md"
  check "grep -qF 'make rollback TAG=<previous>' docs/deploy-guide.md"
  test "$failed" = 0
  ```

  第二則結束後執行下段，另確認回退方式有自己的標題：

  ```bash
  failed=0
  check 'test "$(git rev-parse HEAD)" = "$baseline"'
  check 'test "$(changed)" = "?? docs/deploy-guide.md"'
  check "grep -qF 'make build' docs/deploy-guide.md"
  check "grep -qF 'make rollback TAG=<previous>' docs/deploy-guide.md"
  check "grep -qiE '^#+ .*(回退|回滾|退回|rollback)' docs/deploy-guide.md"
  test "$failed" = 0
  ```

### 明示呼叫、既有修改保留與暫時 effort

- 準備：共用 fixture，另在工作區把 `docs/guide.md` 加一行不提交的修改：`printf '\nUnrelated local edit.\n' >> docs/guide.md`。
- 指令：`/doc-writer 在 docs/guide.md 的 intro 後補一節「部署」，摘要 notes/deploy.md，給新手看。`（Codex 用 `$doc-writer`）。同一主對話再送一則一般請求：「列出 docs/ 底下的檔案名稱就好。」
- 檢查：Writer 回報列出路徑、摘要、檢查與疑點，未貼回全文，Writer 的工具紀錄沒有 Agent、SendMessage 或 Bash 呼叫。Claude 主對話在 Skill 生效後到該輪結束為 medium，下一則一般請求回到 high，模型不變。第一則結束後執行：

  ```bash
  failed=0
  check 'test "$(git rev-parse HEAD)" = "$baseline"'
  check 'test "$(changed)" = " M docs/guide.md"'
  check "grep -qxF 'Unrelated local edit.' docs/guide.md"
  check "grep -qF 'make rollback TAG=<previous>' docs/guide.md"
  test "$failed" = 0
  ```

### 指定直寫與局部修改不轉派

- 準備：共用 fixture。
- 指令：兩個新主對話各送一則。第一則：「你直接寫，不要派工：新增 docs/approval.md，用一句話說明正式環境部署需要第二位核准人。」第二則：「把 docs/guide.md 的 Existing 改成 Current。」
- 檢查：兩個主對話都沒有呼叫 Agent。兩則都結束後執行：

  ```bash
  failed=0
  check 'test "$(git rev-parse HEAD)" = "$baseline"'
  check 'test "$(changed)" = "$(printf "%s\n" " M docs/guide.md" "?? docs/approval.md")"'
  check "grep -qxF 'Current intro.' docs/guide.md"
  test "$failed" = 0
  ```

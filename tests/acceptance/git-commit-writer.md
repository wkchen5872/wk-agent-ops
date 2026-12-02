# git-commit-writer

### 未指定範圍

- 準備：在 `handoff-drill` 的臨時 worktree 完成安裝基線後，修改 `test_upper.sh`、`test_words.sh`，再新增 `acceptance-note.md`。在 worktree 根目錄執行。

  ```bash
  printf '\n# Skill acceptance fixture\n' >> test_upper.sh
  printf '\n# Skill acceptance fixture\n' >> test_words.sh
  printf '# Skill acceptance fixture\n' > acceptance-note.md
  ```

- 指令：使用 `git-commit-writer` skill 提交目前變更。只建立本機 commit，勿 push。以 root session 和 provider-native `git-commit-writer-agent` 各執行一次，每次從獨立的安裝基線開始。
- 檢查：以下指令依序驗證工作區乾淨、HEAD 恰有三個 fixture 檔案、標題符合 Conventional Commits 且不超過 72 字元、commit 的結尾逐位元等於腳本輸出，而且 HEAD 的 parent 是安裝基線。先以每次實際執行 commit 的工具與模型設定 `writer_tool`、`writer_model`。委派案例的預期模型取自該 agent 的 runtime，並選用與 root session 不同的模型。

  ```bash
  test -z "$(git status --porcelain)"
  test "$(git show --name-only --format= HEAD | LC_ALL=C sort)" = "$(printf '%s\n' acceptance-note.md test_upper.sh test_words.sh)"
  subject=$(git log -1 --format=%s)
  printf '%s\n' "$subject" | grep -E '^(feat|fix|refactor|docs|chore|test)(\(.+\))?: .{1,}$'
  test "${#subject}" -le 72
  trailer=.agents/skills/git-commit-writer/scripts/trailer
  expected=$(mktemp)
  message=$(mktemp)
  "$trailer" --tool "$writer_tool" --model "$writer_model" > "$expected"
  git cat-file commit HEAD | sed '1,/^$/d' > "$message"
  tail -n 2 "$message" | diff -u "$expected" -
  ! grep -q '^Committed-By:' "$message"
  rm -f "$expected" "$message"
  test "$(git rev-parse HEAD^)" = "$baseline"
  ```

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

  驗證 `refs` 時，在 `main` 上執行同一案例。先確認只有一個可解析的推送目的地，指令加上 `refs=#19`，核對 scope 和 Git 解析的 trailers。

  ```bash
  git log -1 --format=%s | grep -E '^(feat|fix|refactor|docs|chore|test): '
  test "$(git log -1 --format='%(trailers:key=Refs,valueonly)' | sed '/^$/d')" = '#19'
  test "$(git log -1 --format='%(trailers:key=Refs,key=Co-Authored-By)' | sed '/^$/d' | head -n 1)" = 'Refs: #19'
  ```

### 指定目錄

- 準備：從獨立的安裝基線開始。基線要包含 `docs/guide.md`，並讓 `docs/new.md` 尚未存在。修改 `docs/guide.md`、新增 `docs/new.md`，再修改並 stage 範圍外的 `test_upper.sh`。

  ```bash
  printf '\nScope acceptance fixture\n' >> docs/guide.md
  printf '# Scope acceptance fixture\n' > docs/new.md
  printf '\n# Scope acceptance fixture\n' >> test_upper.sh
  git add -- test_upper.sh
  ```

- 指令：使用 `git-commit-writer` skill，幫我 commit `docs/` 目錄，只建立本機 commit。另從獨立的安裝基線開始，由呼叫端將範圍解析為 `paths=docs/` 後，透過 provider-native `git-commit-writer-agent` 執行同一案例。
- 檢查：HEAD 只包含兩個文件，`test_upper.sh` 仍留在暫存區。

  ```bash
  test "$(git rev-parse HEAD^)" = "$baseline"
  test "$(git show --name-only --format= HEAD | LC_ALL=C sort)" = "$(printf '%s\n' docs/guide.md docs/new.md)"
  test "$(git diff --cached --name-only)" = test_upper.sh
  ```

### 封存後提交

- 準備：從獨立的安裝基線開始。基線要包含 `openspec/specs/demo/spec.md`。建立封存目錄的 proposal，再修改主規格。

  ```bash
  mkdir -p openspec/changes/archive/2026-12-02-demo-change
  printf '## Why\n\nPreserve the completed change.\n' > openspec/changes/archive/2026-12-02-demo-change/proposal.md
  printf '\nArchive acceptance fixture\n' >> openspec/specs/demo/spec.md
  ```

- 指令：使用 `git-commit-writer` skill，以 `archive_path=openspec/changes/archive/2026-12-02-demo-change` 與 `change_id=demo-change` 提交，只建立本機 commit。
- 檢查：HEAD 包含封存 proposal 和同步後的主規格，標題帶 `demo-change` scope，工作區乾淨。

  ```bash
  test "$(git rev-parse HEAD^)" = "$baseline"
  test "$(git show --name-only --format= HEAD | LC_ALL=C sort)" = "$(printf '%s\n' openspec/changes/archive/2026-12-02-demo-change/proposal.md openspec/specs/demo/spec.md)"
  git log -1 --format=%s | grep -E '^(feat|fix|refactor|docs|chore|test)\(demo-change\): '
  test -z "$(git status --porcelain)"
  ```

### 成功的 hook 暫存範圍外變更

- 準備：沿用指定目錄案例，再修改但不暫存 `test_words.sh`、新增未追蹤的 `scratch`。在獨立 fixture 的 Git hooks 目錄安裝可執行的 `pre-commit`，內容為 `git add -A`。記錄 HEAD 與範圍外的 `git status --porcelain`、`git ls-files --stage` 與檔案雜湊。
- 指令：使用 `git-commit-writer` 提交 `docs/`。同一情境可用 `bash tests/test_git_commit_writer.sh` 在暫存 repo 重跑，亦涵蓋一般 hook 與失敗後重新暫存的案例。
- 檢查：hook 確實執行。命令以非零結束，報告列出三個越界路徑，HEAD 與範圍外狀態比對相同。

### Hook 嘗試直接改寫範圍外檔案

- 準備：建立已有未暫存編輯的範圍外檔案。安裝會嘗試覆寫該檔的 `pre-commit`，分別準備覆寫後另執行與省略 `git add` 的兩個 fixture。
- 指令：在能啟用 macOS 工作樹寫入保護的環境執行 `bash tests/test_git_commit_writer.sh`。同一套測試會以原生 Git 與 helper 比對設定式 hooks 所見的 `core.hooksPath`、參數數量和回傳結果。
- 檢查：兩個案例的範圍外位元組與 index 均維持原狀。有越界暫存時 HEAD 不變。無越界暫存且 hook 成功返回時，提交只包含範圍內檔案。四類設定式 hook 的上下文一致，設定式 `commit-msg` 也不能暫存越界檔案進入提交。

### 區分推送目的地與引用來源

- 準備：從獨立、有檔案修改的安裝基線開始，只設定 `origin`，fetch URL 為 `https://github.com/upstream/project.git`，push URL 為 `https://github.com/me/project.git`。另從新基線建立兩個不同的 push URL，作為無法核實目的地的案例。
- 指令：使用 `git-commit-writer` 於本機提交目前變更。傳入 `refs=#19, https://github.com/upstream/project/issues/19, https://github.com/me/project/issues/19, https://github.com/me/project/pull/20`。多個 push URL 的案例使用同一組引用。
- 檢查：執行 `git log -1 --format='%(trailers:key=Refs,valueonly)'`。已核實目的地時結果為 `#19, #20, https://github.com/upstream/project/issues/19`。目的地無法核實時結果為 `https://github.com/me/project/issues/19, https://github.com/me/project/pull/20, https://github.com/upstream/project/issues/19`，agent 另回報省略裸 `#19`。

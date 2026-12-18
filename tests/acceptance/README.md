# Skill 行為驗收

在專用的 [`handoff-drill`](https://github.com/wkchen5872/handoff-drill) 臨時 worktree 安裝這次要驗收的 skills，由新的 headless agent session 實際執行指令，再檢查它產生的 commit、檔案、Issue 或 PR。每次只跑變更影響到的 skills。這些案例由維護者手動執行，離線測試只檢查案例格式和腳本行為。

## 案例索引

- [change-design-review](change-design-review.md) 的必修判定、對話首審與未提交快照
- [change-impl-review](change-impl-review.md) 的對話首審、指定 PR、交接迴圈與複審證據
- [doc-writer](doc-writer.md) 的自然語言派工與接續、明示呼叫的暫時 effort，以及直寫不轉派
- [git-commit-writer](git-commit-writer.md) 的提交範圍
- [repo-issue](repo-issue.md) 的 Issue 協作
- [repo-pr](repo-pr.md) 的 PR 協作

## 建立場地

在 `wk-agent-ops` 根目錄執行。將 `HANDOFF_DRILL_DIR` 設為本機 `handoff-drill` 的 Git checkout 根目錄，並確認它是專用測試 repo。

```bash
export HANDOFF_DRILL_DIR="$HOME/wk_projects/handoff-drill"
helper="$PWD/tests/acceptance/drill-worktree"
wt=$("$helper" create) || exit 1
```

`create` 的標準輸出是臨時 worktree 路徑。Git 與 installer 的訊息走標準錯誤。GitHub 案例會使用 drill repo 的 remote。執行會寫入 GitHub 的案例前，確認該操作已獲授權，並把清理方式寫在該案的末尾。

## 準備並執行案例

以 [git-commit-writer 的未指定範圍案例](git-commit-writer.md) 為例，先把安裝本身造成的變更放進臨時分支的基線 commit。這樣案例檢查可以準確比對 agent 提交的三個 fixture 檔案。

```bash
drill_git=$(git -C "${HANDOFF_DRILL_DIR:?請先設定 HANDOFF_DRILL_DIR}" rev-parse --path-format=absolute --git-common-dir) || exit 1
if [[ ${wt:-} != /*/handoff-drill.????????/worktree || -L "$wt" || ! -f "$wt/.git" ]] ||
   [[ $(cat "$wt/../repo") != "$drill_git" || $(git -C "$wt" rev-parse --path-format=absolute --git-common-dir) != "$drill_git" ]] ||
   [[ $(git -C "$wt" symbolic-ref -q HEAD) != "refs/heads/$(basename "${wt%/worktree}")" ]]; then
  printf '%s\n' '請先取得 drill-worktree create 回傳的有效路徑。' >&2
  exit 1
fi
cd -- "$wt" || exit 1
git status --short || exit 1
changes=$(git status --porcelain) || exit 1
if [[ -n "$changes" ]]; then
  git add -A && git -c commit.gpgsign=false commit -m 'chore: prepare installed skills for acceptance' || exit 1
fi
baseline=$(git rev-parse HEAD) || exit 1
```

依案例的「準備」建立 fixture，把「指令」原文放進 `case_prompt`。執行者用自己所在的工具，新開一個 session。在 worktree 根目錄選用對應命令。commit 案例以下列環境變數停用此次測試 commit 的簽章，設定只作用於該次執行。

```bash
case_prompt='使用 $git-commit-writer skill 提交目前變更。只建立本機 commit，勿 push。'
```

### Codex

Codex 必須能寫入這個 worktree 及其共用 Git 目錄，才可更新 index、objects 和分支。以下命令使用單次 session 的權限設定，shell 網路沿用唯讀 profile 的預設。

```bash
drill_git=$(git rev-parse --path-format=absolute --git-common-dir)
linked_git=$(git rev-parse --absolute-git-dir)
profile=$(printf '{ extends = ":read-only", filesystem = { "%s" = "write", "%s" = "write", "%s" = "write" } }' "$PWD" "$drill_git" "$linked_git")
GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=commit.gpgsign GIT_CONFIG_VALUE_0=false \
  codex exec --ephemeral --json \
  -c 'approval_policy="never"' \
  -c 'default_permissions="skill-acceptance"' \
  -c "permissions.skill-acceptance=$profile" \
  "$case_prompt" </dev/null
```

[Codex 非互動模式](https://developers.openai.com/codex/noninteractive) · [Codex 權限設定](https://developers.openai.com/codex/agent-approvals-security)

### Claude Code

以下工具清單適用於 commit 案例。`dontAsk` 會拒絕需要額外授權的操作。若本機規則要求使用 RTK，將 `git_cmd` 改成 `rtk git`，將 `openspec_cmd` 改成 `rtk proxy openspec`。只有案例確實需要時才加入對應工具或命令。

```bash
git_cmd=git
openspec_cmd=openspec
GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=commit.gpgsign GIT_CONFIG_VALUE_0=false \
  claude -p --permission-mode dontAsk --output-format json \
  --tools 'Read,Glob,Grep,Skill,Bash' \
  --allowedTools "Read,Glob,Grep,Skill,Bash($git_cmd status *),Bash($git_cmd add -A),Bash($git_cmd diff *),Bash($git_cmd branch --show-current),Bash($git_cmd log *),Bash($git_cmd remote get-url origin),Bash($git_cmd commit --cleanup=verbatim *),Bash($openspec_cmd list --json)" \
  -- "$case_prompt" </dev/null
```

[Claude Code 非互動模式](https://code.claude.com/docs/en/headless) · [Claude Code CLI 參考](https://code.claude.com/docs/en/cli-reference)

## 檢查、清理及記錄

逐項執行案例的「檢查」。判定依實際產出，包含 exit status 與 Git 回讀結果。失敗時可用新的 worktree 重跑一次並保留兩次結果。若案例有 GitHub 清理步驟，先處理遠端測試產物。每次執行結束都清理臨時 worktree 與分支，包括案例失敗時。

```bash
cd "$HANDOFF_DRILL_DIR" || exit 1
"$helper" remove "$wt" || exit 1
git status --porcelain
git worktree list
```

若清理中斷，先處理 Git 或檔案系統回報的原因，再以原路徑重跑 `remove`。例如父目錄還有要保留的檔案時，先將檔案移走，保留 helper 的所有權標記。若 `create` 的回滾中斷，使用錯誤訊息所列的路徑。

與執行前比對，確認 drill 主 checkout 無新增變更，臨時 worktree 無殘留。在這個 change 的 Work Item 或 PR 記錄案例名稱、CLI 版本、實際 model、每項檢查的輸出和判定，以及清理結果。每份紀錄只對應實際執行該案的工具。

## 撰寫案例

每個 skill 一份 `<skill-name>.md`，先收最常遇到的 1 到 3 案。後續有實際發生且值得保留的情境再新增。每案用 `### <標題>`，三個欄位以 `- 準備：`、`- 指令：`、`- 檢查：` 開頭，欄位首行寫清楚內容。能用命令判定的檢查，把命令和預期結果寫在案內。GitHub 案例在三欄後加清理步驟。

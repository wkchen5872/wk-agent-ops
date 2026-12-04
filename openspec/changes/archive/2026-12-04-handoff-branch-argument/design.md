# Design

## Context

`commands/` 下的 `start`、`cleanup`、`finish`、`role`、`doctor` 各自解析位置參數，再用 `[a-z0-9]+(-[a-z0-9]+)*` 檢查 change-id；
之後所有程式（`start`、`design`、`finish`、`cleanup`）都以 `"feature/" + change` 推回 branch。
動機見 proposal.md「Why」。

## Goals / Non-Goals

**Goals:**

- 在參數解析這一處把 `feature/<change-id>` 轉成 change-id，之後的流程完全不變。

**Non-Goals:**

- 不在 `loop.yaml` 記錄 branch；不改 `design`、`finish`、`route`、`cleanup` 內推算 branch 的方式。

## Decisions

### D1 一個共用函式，放在 `handoff_runtime/__init__.py`

```python
def change_from_arg(arg: str) -> str:
    """feature/<change-id> or <change-id> → <change-id>; any other prefix is refused."""
```

- 去掉一個開頭的 `feature/`；剩下的字串若含 `/`，拋 `HandoffError("takes feature/<change-id> or a change id, got '<arg>'")`。
- 不在這裡檢查 kebab-case：各指令既有的檢查與錯誤訊息保留，`feature/`、`feature/a/b` 自然落到既有的拒絕路徑
  （`feature/a/b` 剩下的 `a/b` 含 `/`，由本函式拒絕；`feature/` 剩下空字串，由既有檢查拒絕）。
- 放在 `HandoffError` 旁邊，五個 command 都已經從 `..` 匯入它，不新增模組。

替代方案：

- **沿用 `add-agent-start` 的 `agent_runtime.branch.resolve`**：它接受 `fix/`、`session/`，並會建立 branch。
  handoff 內部固定 `feature/<change-id>`，接受其他前綴就得在 `loop.yaml` 記錄 branch，並改 finish、cleanup、design。使用者已選只收 `feature/`。
- **讀 branch 上的 `openspec/changes/` 找 change**：可支援 branch 與 change 不同名，但多一次 Git 查詢與「零個／多個」的錯誤處理；
  目前 branch 預設與 change 同名，不需要。

### D2 在 `main()` 拿到位置參數後立刻轉換

`start.main` 在檢查 kebab-case 之前呼叫 `change_from_arg`，因此 `--design` 與一般迴圈共用結果；
`cleanup`、`finish`、`role`、`doctor` 的 `main` 同樣在 kebab-case 檢查之前呼叫（`doctor` 只在有給 change 時）。轉換失敗時，還沒讀 `roles.yaml`、沒查 Git，也沒有建立任何東西。

### TDD 策略與測試邊界

- 單元（`tests/handoff/test_cli.py` 或同層新檔）：`change_from_arg` 的四種輸入——`x`、`feature/x`、`fix/x`、`feature/a/b`。
- 行為（`tests/handoff/test_start_cases.py`、`test_cleanup_cases.py`，用既有的 fixture 與假 CLI）：
  - `handoff-start feature/add-export` 與 `add-export` 產生相同的 worktree 與 `loop.yaml`；
  - `handoff-start fix/add-export` 非零結束且沒有 worktree、session、loop；
  - `handoff-start feature/add-export --design` 開設計迴圈；
  - `handoff-cleanup feature/add-export --yes` 清理已完成的迴圈；
  - `handoff-finish`、`handoff-role`、`handoff-doctor` 以 `feature/add-export` 呼叫時與給 change-id 結果相同，給 `fix/…` 時拒絕。
- 先寫行為案例跑出 Red（目前因 kebab-case 檢查而拒絕 `feature/add-export`），再實作。
- 不測 `--help` 與文件的文字內容。

## Risks / Trade-offs

- [以後要支援 `fix/` 等前綴] → 屆時需要在 `loop.yaml` 記錄 branch 並改所有推算 branch 的地方；本函式是五個指令共用的入口，改動點明確。
- [使用者在 branch 名稱與 change 不同名的 repo 使用] → 會照舊報「branch 不存在」或「branch 上沒有 change」，不會誤判。

## Migration Plan

重跑 `bash scripts/handoff/install.sh`。舊寫法不變，不需要遷移；回滾只需還原五個 command 的參數解析。

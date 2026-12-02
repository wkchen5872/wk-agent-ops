# Agent Handoff Runtime — 腳本與維護者指南

本目錄存放多 Agent 交接迴圈的本機 Runtime 腳本與 Stop hook（`handoff-start`、`handoff-role`、`handoff-finish`、`handoff-cleanup`、`handoff-doctor`、`handoff-route`）。

- **使用者安裝、設定與指令教學**：請參閱 **[docs/agent-handoff/README.md](../../docs/agent-handoff/README.md)**。
- **Skill 端交件單規格（`handoff-write`）**：請參閱 **[docs/skills/agent-handoff.md](../../docs/skills/agent-handoff.md)**。

---

## 維護者擴充指南（For maintainers）

交接迴圈拆分為三個正交維度：**Session Host** × **Harness（AI 工具 CLI）** × **Model**。
`scripts/handoff/lib/handoff.sh` 將實作細節集中於以下兩個區塊，各指令只透過這些介面互動：

- **Hosts 區塊**（`# --- session hosts`）：`ho_host_open`、`ho_host_message`、`ho_host_exists`、`ho_host_close` 依宿主分派；未獲宿主確認送達的提示皆透過宿主中立的 `ho_unconfirmed_keep`、`ho_unconfirmed_file` 與 `ho_unconfirmed_guard` 處理。
- **Harnesses 區塊**（`# --- harness`）：集中所有與特定 AI CLI（`claude`、`codex`、`pi`）相關的判斷（`HANDOFF_HARNESSES`、`ho_harness_*`、`ho_override_*`）。`tests/handoff/harness.sh` 會驗證此區塊之外不得直接比對 harness 名稱或呼叫 `ho_pi_*`。

### 新增一個 Harness 的步驟

1. 將新名稱加入 `HANDOFF_HARNESSES`，並在各 `ho_harness_*` 函式補上分支；若 override 格式或 `roles.yaml` 欄位有新增，同步更新 `ho_override_valid`、`ho_override_fields` 與 `HANDOFF_HARNESS_KEYS`。
2. 更新 `ho_template_check` 的錯誤訊息，以及 `handoff-start`、`handoff-role` 的 `--help` 用法說明。
3. 僅在該工具需要開立前檢查、worktree 設定檔或交件單 `agent` 區塊時（如 Pi），於對應 hook 補上分支。
4. 在 `tests/handoff/harness.sh` 補齊測試案例，執行 `bash tests/test_agent_handoff.sh harness` 與完整測試 `bash tests/test_agent_handoff.sh`。

---

## Upgrading from the earlier entry names

Issue 與 PR 入口已從 `github-issue`、`github-pr` 更名為 `repo-issue`、`repo-pr`。請在沒有進行中迴圈時依序一起升級兩層：

1. 先執行 `bash scripts/handoff/install.sh` 升級本機 Runtime，再於各專案執行 `bash scripts/skills/install.sh` 升級專案 Skill。在 Runtime 未升級前，專案安裝程式會警告其仍指向 `github-pr`。
2. 專案內的 `.agent-handoff/roles.yaml` 由你自行維護，安裝程式僅會警告不會自動修改；請手動將其中的 `github-pr`、`github-issue` 改為 `repo-pr`、`repo-issue`。
3. 若須回退至舊版，請 `git revert` 後依相同順序重跑兩支安裝程式，並手動刪除新產生的 `repo-*` 目錄與檔案（詳見專案內的 `docs/repo-handoff/README.md`）。

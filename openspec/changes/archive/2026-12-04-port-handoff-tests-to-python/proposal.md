# Proposal

## Why

handoff 的 runtime 已是 Python，測試卻大多還是 Bash：`tests/handoff/` 的 16 個區段（約 3,000 行，691 個案例）
加上共用的 `lib.sh`，由 `tests/test_agent_handoff.sh` 調度；只有 `unit` 區段（219 個案例）是 Python，而且它的
fixture 仍要 source `lib.sh`。依 2026-12-04 的決定，每個工具的測試放在 `tests/<feature>/`，入口是
`tests/<feature>/test_all.py`；handoff 入口要等區段改寫成 Python 時一起換，這就是那個 change。

它也是 `handoff-python-entrypoints`（拿掉 bash 入口 `handoff-shim`）的前置：先有整套 Python 測試，
入口切換時只需改一處呼叫方式。

## What Changes

- 16 個 Bash 區段的 691 個案例逐一改寫成 `tests/handoff/test_<section>_cases.py` 的 `unittest` 方法，
  **沿用相同的 fixture、輸入與斷言**。符合 design D7 的審查例外依規則暫時刪除。測試照舊從外部執行 `scripts/handoff/` 的入口與
  `handoff-write`，呼叫方式集中在共用 helper。
- `lib.sh` 改寫成 Python helper `tests/handoff/handoffcases.py`；`unit/` 的 19 個檔搬到 `tests/handoff/`，
  `loopfixture.py` 改用 Python helper，不再 source `lib.sh`。
- 新入口 `python3 -I -B tests/handoff/test_all.py [section...]`：平行執行全部或指定區段，平行數仍用
  `HANDOFF_TEST_JOBS`。
- 建立對照表 `coverage.md`：逐筆記錄實際執行並通過的 Python 方法，或依 D7 標為「暫時刪除」。
- 刪除 `tests/test_agent_handoff.sh`、`tests/handoff/*.sh`（含 `lib.sh`）與 `tests/handoff/unit/run.py`。
  **BREAKING**（僅開發者指令）：`bash tests/test_agent_handoff.sh [section]` 改為
  `python3 -I -B tests/handoff/test_all.py [section]`。
- `tests/run_all.sh` 經由既有的 `tests/*/test_all.py` 收入 handoff；`tests/run_handoff_linux.sh` 改呼叫新入口。
- 更新文件：`AGENTS.md`、`docs/architecture.md`、`docs/conventions.md`、`scripts/handoff/README.md`、
  `docs/test-suite-performance.md` 中指向舊入口或 `lib.sh` 的地方。

### Non-goals

- 不修改 `scripts/handoff/` 的程式與入口（`handoff-shim` 留給 `handoff-python-entrypoints`）。改寫時發現程式問題，
  記錄下來交給使用者決定。
- 不改 `tests/handoff/fakes/` 的假 CLI（它們模擬外部程式，語言無關；部分仍用 jq）。
- 不改寫 `tests/` 頂層其他 Bash 測試。

支援的 AI CLI 工具不受影響（只改測試）：Claude Code、Codex、Antigravity、Pi，以及 xirp、herdr、herdr-app 宿主。

驗收條件：

- `tests/test_agent_handoff.sh` 與 `tests/handoff/*.sh` 已刪除；repo（封存除外）沒有程式或文件仍要求執行它們。
- `coverage.md` 的 691 個原案例等於在 `python3 -I -B -m unittest discover -s tests/handoff -v` 中實際執行並通過的
  方法，加上依 D7 標為「暫時刪除」的列。原 `unit` 的 219 個案例照常通過。
- `python3 -I -B tests/handoff/test_all.py`、`python3 -I -B tests/handoff/test_all.py route` 與 `bash tests/run_all.sh` 通過。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

（無；handoff 的 spec 沒有測試相關需求，只改測試與開發者文件，`.openspec.yaml` 設 `skip_specs: true`。）

## Impact

- 測試：`tests/handoff/` 新增 16 個 `*_cases.py`、`handoffcases.py`、`test_all.py`；`unit/` 搬上一層；刪除 Bash 區段與入口。
- 腳本：`tests/run_all.sh`、`tests/run_handoff_linux.sh`。
- 文件：上列五份。
- 相依：測試不再直接用 jq；`fakes/` 仍需要 jq（現況不變）。

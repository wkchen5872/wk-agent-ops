# Proposal

## Why

handoff 的 runtime 已是 Python，但 7 個入口（`handoff-start`、`handoff-route` 等）仍經由 bash 的 `handoff-shim`
轉接。它保留下來的理由是：宿主以 `bash <檔案>` 呼叫 hook，以及沒有可用的 Python 時要由不依賴 Python 的程式回應
（`port-handoff-runtime-to-python` design D2）。2026-12-03 的決定是 repo 腳本收斂到 Python 3.9，notify 已改成
「沒有 python3 ≥ 3.9 就拒絕安裝、hook 直接註冊 `python3 <file>`」；handoff 比照辦理後，bash 入口就沒有必要。

本 change 依賴 `port-handoff-tests-to-python`：測試已是 Python，入口呼叫集中在 `handoffcases.py` 的
`entry()`／`run_entry()`／`run_write()`。

## What Changes

- `scripts/handoff/handoff-shim` 改寫成 Python 入口（仍以檔名分派，7 個 symlink 不變）。它先以 3.9 以前也能解析的語法
  檢查版本：版本不足時照現行規則回應（route exit 0、pi-trust exit 1、cleanup 印到 stderr、其餘印 `fail base`），
  足夠才載入 `handoff_runtime`。
- `handoff-route` 的 hook 模式在 Python 中完成「讀完 payload、背景執行 runtime、前景立刻 exit 0」。
- **BREAKING** 沒有 `python3` 時，入口無法啟動（由系統回報找不到 `python3`），不再印出 `fail base`；
  改由安裝器把關：`scripts/handoff/install.sh` 在 `python3` 不存在或低於 3.9 時拒絕安裝、不做任何變更。
- 安裝器把 Stop hook 註冊為 `python3 "<HOME_DIR>/handoff-route"`（Claude Code、Codex、Antigravity），並移除自己先前註冊的
  `bash "<HOME_DIR>/handoff-route"`，每個宿主仍只有一筆。Pi trigger（`pi/wk-handoff.ts`）改以 `python3` 執行
  `handoff-route` 與 `handoff-pi-trust`。
- runtime 訊息中寫死的 `bash ~/.config/wk-workflow/handoff/handoff-route --foreground` 改為
  `python3 ~/.config/wk-workflow/handoff/handoff-route --foreground`。
- 測試：`handoffcases.py` 的入口呼叫改為新方式；Python 不可用的測試只保留「版本過舊」，改以 Python 直接驗證；
  安裝器與 Pi trigger 的測試改為新指令與舊註冊的移除。
- 文件：`scripts/handoff/README.md`、`docs/agent-handoff/` 中提到 bash 入口或 Python 不存在時行為的段落。

### Non-goals

- `scripts/handoff/install.sh` 本身仍是 bash（另開 change 改寫）。
- 不改 handoff runtime 的路由、啟動、收尾行為。
- 不處理「安裝後 Python 被移除或降版」以外的極端情況；版本過舊仍照現行規則回應。

支援的 AI CLI 工具：Claude Code、Codex、Antigravity（Stop hook），Pi（trigger）。Codex 的 hook 定義改變後需在 `/hooks`
重新信任，安裝器既有的提示已涵蓋。

## Capabilities

### New Capabilities

（無）

### Modified Capabilities

- `agent-handoff-doctor`：Python 不存在、無法執行時改由安裝器把關，入口只處理版本過舊。
- `agent-handoff-routing`：安裝器需要 Python 3.9、以 `python3` 註冊 hook 並移除舊的 bash 註冊。

## Impact

- 程式：`scripts/handoff/handoff-shim`、`scripts/handoff/install.sh`、`scripts/handoff/pi/wk-handoff.ts`、
  `handoff_runtime/commands/route.py`、`handoff_runtime/commands/design.py`。
- 測試：`tests/handoff/handoffcases.py`、`test_cli.py` 與 doctor／hookinstall／pi／route／design 的 `*_cases.py`。
- 使用者機器：重跑 `scripts/handoff/install.sh` 後，hook 註冊改變；Codex 需重新信任 hook。

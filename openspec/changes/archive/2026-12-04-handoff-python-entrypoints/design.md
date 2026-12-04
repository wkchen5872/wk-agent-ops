# Design

## Context

動機見 proposal.md。前置：`port-handoff-tests-to-python` 已完成，測試全是 Python，入口呼叫集中在
`tests/handoff/handoffcases.py` 的 `entry()`／`run_entry()`／`run_write()`。

現況：

- `scripts/handoff/handoff-shim`（bash，48 行）：7 個入口是指向它的 symlink，`install.sh` 以 `install -m 0755` 複製內容。
  它依檔名分派、找 runtime 目錄（旁邊有 `handoff_runtime/` 就用旁邊的，否則 `~/.config/wk-workflow/handoff`）、
  以 `python3 -I -B -c` 探測版本，然後 `exec python3 -I -B -c "$BOOT" "$rt" "$cmd" "$@"`。
  Python 不可用時的回應：route exit 0；pi-trust exit 1；cleanup 印到 stderr、exit 1；finish／role／start 印
  `handoff-<cmd>: fail base ...` 到 stderr、exit 1；doctor 印 `fail base ...` 到 stdout、exit 1。
- route 的 hook 模式：前景讀完 stdin，把「版本檢查＋runtime」放到背景（stdin／stdout／stderr 接 `/dev/null`、`disown`），
  前景 exit 0；`--foreground` 或 `HANDOFF_ROUTE_WAIT=1` 同步執行。
- `install.sh`：`HOOK_CMD="bash \"$HOME_DIR/handoff-route\""`；Claude Code 與 Codex 經 `scripts/workflow/lib.sh` 的
  `_register_settings_hook`，以**完全相同的 command** 判斷是否已註冊；Antigravity 以 jq 判斷任何含 `handoff-route` 的
  Stop command 即視為已註冊。安裝器目前不檢查 Python。
- Pi trigger `pi/wk-handoff.ts`：`pi.exec("bash", [handoff-pi-trust, cwd])` 與
  `pi.exec("bash", ["-c", 'printf "%s" "$1" | bash "$2"', ..., handoff-route])`。
- doctor 的 harness 檢查以「command 含 `handoff-route`」判斷 hook 是否註冊（`harness.py`），不看 `bash`／`python3`。
- `tests/handoff/test_cli.py` 從 shim 讀出 `BOOT=` 那一行來啟動 runtime。
- runtime 訊息：`commands/route.py:73`、`commands/design.py:61` 寫死 `bash ~/.config/wk-workflow/handoff/handoff-route --foreground`。

## Goals / Non-Goals

**Goals:**

- 入口、hook 註冊與 Pi trigger 都只用 `python3`；版本過舊時的回應與現行相同。
- 既有安裝重跑 `install.sh` 後，每個宿主只剩一筆以 `python3` 執行的 handoff hook。

**Non-Goals:**

- 不改寫 `install.sh` 為 Python；不改 `_register_settings_hook` 的共用行為（notify 也用它）。
- 不為「沒有 `python3`」提供入口層的訊息（見 D1）。

## Decisions

### D1. 單一 Python 入口檔，保留檔名分派與 symlink

`handoff-shim` 的內容改為 Python（`#!/usr/bin/env python3`），7 個 symlink 與 `install.sh` 的複製方式不變。

- 檔案開頭到版本檢查之間只用 3.0 起都能解析的語法（不用 f-string、型別註記、`from __future__ import annotations`），
  並設 `sys.dont_write_bytecode = True`，與原本的 `-B` 相同。
- 版本不足 3.9 時，依 Context 列出的現行規則回應，訊息文字不變（原本的 `(found python3 3.8.x)` 說明照舊）。
  探測失敗（exit 非零、沒有版本）的分支不再存在：能執行這個檔就已經有可運作的 `python3`。
- 版本足夠後：依同樣規則找 runtime 目錄，插入 `sys.path[0]`，呼叫 `handoff_runtime.cli.main([cmd] + argv)`。
- 不用 `-I`：直接執行腳本時，工作目錄不會進 `sys.path`（只有腳本所在目錄），原本以 `-I` 防的「worktree 裡放
  `json.py`」不會發生。`PYTHON*` 環境變數屬使用者自己的設定，不另外處理。
- 替代方案：7 個獨立 Python 檔 → 7 份相同的版本檢查，不採用（與原 D2 同理由）。
  入口寫成 `.py` 檔名 → 已安裝的路徑與文件都要改，沒有收益，不採用。

**沒有 `python3` 時**：`/usr/bin/env` 或宿主回報找不到 `python3`，入口不執行任何動作。安裝器已要求 Python 3.9（D3），
這只會發生在安裝後移除 Python 的情況，依使用者「不為極端情況設計」的原則不另處理。Stop hook 會由宿主顯示一次失敗，
不影響 agent。

### D2. route 的背景執行

hook 模式（沒有 `--foreground`、`HANDOFF_ROUTE_WAIT` 不是 `1`）：

1. 讀完 stdin（非 tty 時）。
2. 把 payload 寫進暫存檔，以它作為 stdin 啟動同一入口的同步模式：
   `subprocess.Popen([sys.executable, <本入口路徑>, *原參數], env={..., "HANDOFF_ROUTE_WAIT": "1"})`，
   `start_new_session=True`，stdout／stderr 接 `/dev/null`。暫存檔交給 Popen 後即刪除（子行程已持有開啟的檔案）。
3. 前景不等待，exit 0。任何例外都吞掉並 exit 0。

同步模式照舊：讀 payload、執行 runtime、一律 exit 0。

- 替代方案：`os.fork()` → 子行程繼承前景的 stdin／stdout，要逐一重導，且在 macOS 上 fork 後再做事的風險較高；
  以 pipe 傳 payload → payload 大於 pipe buffer 時前景會卡住。採用暫存檔。
- 版本過舊時，前景直接 exit 0，不啟動背景（等同 hook 沒安裝，與現行相同）。

### D3. 安裝器：先檢查 Python，再以 `python3` 註冊並就地換掉舊註冊

- `install.sh` 開頭（建立任何目錄之前）以 `python3 -c` 取得版本，缺少或低於 3.9 就印出
  `❌ Python 3.9 or later is required as python3 (<實際情況>)` 並 exit 1。
- `HOOK_CMD="python3 \"$HOME_DIR/handoff-route\""`；`OLD_HOOK_CMD="bash \"$HOME_DIR/handoff-route\""`。
- **就地換掉**：註冊前，對 Claude Code、Codex 的設定檔與 Antigravity 的 hooks 檔，把 `type == "command"` 且
  `command == OLD_HOOK_CMD` 的 handler 的 `command` 改成 `HOOK_CMD`，其他欄位（含 `statusMessage`、`timeout`、matcher）
  不動。之後照舊呼叫 `_register_settings_hook`，它看到完全相同的 command 就不新增；Antigravity 的「含 `handoff-route`」
  判斷也照舊。只比對完全相同的舊 command，使用者自訂的其他寫法不碰。
- 這段轉換寫成 install.sh 內的一個 jq 函式（install.sh 已依賴 jq），三個檔案共用；檔案不存在或不是合法 JSON 時
  沿用既有流程的處理。
- 替代方案：先刪舊的再新增 → 會遺失自訂 `statusMessage` 與位置，且要另外處理空群組，不採用。

### D4. Pi trigger

`pi/wk-handoff.ts` 改為 `pi.exec("python3", [join(HANDOFF_DIR, "handoff-pi-trust"), event.cwd])` 與
`pi.exec("bash", ["-c", 'printf "%s" "$1" | python3 "$2"', ...])`。後者仍經 `bash -c` 只為把 payload 接到 stdin
（`pi.exec` 不提供 stdin），不是入口；若 `pi.exec` 支援 stdin 輸入則直接傳入，實作時依 Pi 的 API 決定，行為相同。

### D5. 訊息與文件

- `route.py:73`、`design.py:61` 的 `bash ~/.config/...` 改成 `python3 ~/.config/...`。
- `scripts/handoff/README.md`、`docs/agent-handoff/` 中描述 bash 入口、`handoff-shim` 或沒有 Python 時行為的段落同步更新。

### D6. 測試（TDD）

測試已是 Python；本 change 是行為變更，依 §4 先 Red：

| 行為 | 測試（Red 的理由） |
|---|---|
| 入口是 Python、版本過舊時的回應 | 以 `runpy.run_path(entry, run_name="__main__")` 並 patch `sys.version_info=(3, 8, 0)`、`sys.argv[0]` 為各入口名，斷言 exit code 與訊息（同 notify `test_setup_entry.py` 的做法）。現行入口是 bash，`runpy` 無法執行 → Red |
| hook 模式立即返回、背景完成路由 | 既有 route 測試以 `HANDOFF_ROUTE_WAIT=1` 為主；新增一個：hook 模式下前景在 runtime 完成前 exit 0，之後 `.routed` 出現（以輪詢等待上限判斷）。對 bash 版也會通過 → 屬既有行為的保護，不作 Red，先跑確認綠 |
| 安裝器要求 Python | `py_unusable missing`／`3.8` 的 PATH 下執行 `install.sh`，斷言 exit 1、訊息、暫存 HOME 沒有任何新檔 → Red |
| 以 `python3` 註冊、就地換掉舊註冊 | hookinstall：全新安裝的 command 是 `python3 "..."`；舊的 `bash "..."`（含自訂 `statusMessage` 與無關 hook）升級後只剩一筆 python3 且其他欄位不變；重跑冪等 → Red |
| Pi trigger | pi：假 Pi 記錄的 exec 指令是 `python3` → Red |
| 訊息 | route／design 中斷言修復指令的案例改為 `python3 ...` → Red |

- 隨入口變更而**移除**的測試：Python「不存在」「探測 exit 非零」「沒有版本」三種情境下入口的回應（spec 已改由安裝器把關），
  在 `coverage.md` 不適用；於本 change 的 tasks 驗證紀錄列出被移除的方法與理由。
- `handoffcases.py`：`entry()` 不變（路徑相同），`run_entry()` 以 `python3 <entry>` 或直接執行皆可，維持直接執行以同時驗證 shebang。
  `nopy_path`、假 `python3`（PYSHIM）只留下過舊版本需要的部分。
- `test_cli.py`：不再從 shim 讀 `BOOT=`；改為直接執行入口檔驗證相同結果。

**測試邊界**：暫存 HOME、`fakes/`；安裝器測試只寫暫存 HOME，不碰開發者的 `~/.claude`、`~/.codex`、`~/.gemini`、`~/.pi`。

## Risks / Trade-offs

- [安裝後移除 Python，hook 由宿主顯示失敗] → 接受（D1）；doctor 無法執行時，使用者會看到系統的 `python3` 錯誤。
- [Codex 的 hook 定義改變，需要重新信任] → 安裝器既有提示已說明；README 補一句升級時要重新信任。
- [使用者手動改過舊 hook 的 command] → 只換完全相同的舊 command；其餘保持原樣，doctor 的 harness 檢查仍以含 `handoff-route` 判斷。
- [背景子行程的暫存檔殘留] → 子行程開啟後立即刪除；Popen 失敗時在前景刪除。

## Migration Plan

1. 合併後重跑 `bash scripts/handoff/install.sh`：檢查 Python、覆蓋入口、就地換掉三個宿主的 hook command。
2. 在 Codex `/hooks` 重新信任「Agent 交接派送」；Pi 執行 `/reload`；Antigravity 開新 session。
3. 回滾：`git revert` 後重跑舊版 `install.sh`。舊版以完全相同的 command 判斷，會再新增一筆 bash 註冊，需手動刪除
   python3 那筆（記入 README 的回滾說明）。

# Tasks

每個 task 依 `docs/agent-protocol.md` §4 與 design D10 執行：

- **保留下來的行為**：同一組斷言先在 Bash 實作上通過（基準），呼叫換到 Python 後仍通過。找不到 Python 模組或函式的失敗是接線問題，不記為 Red。
- **新增或改變的行為**：測試先在舊 Bash 實作（或已接線的最小入口）上因目標行為失敗，記錄指令、案例名稱、exit code 與失敗原因，再實作到通過。

Task 結束時執行受影響的測試；全部 task 結束時執行完整檢查（見 6.x）。

測試指令縮寫：

- `T-SH`：`bash scripts/notify/telegram/test.sh`（需要 jq）
- `T-PY`：`python3 -I -B -m unittest discover -s scripts/notify/tests -v`
- `T-HO`：`bash tests/test_agent_handoff.sh mixed` 與 `bash tests/test_agent_handoff.sh pi`

## 1. Package 骨架、入口與 config

- [x] 1.1 建立 `scripts/notify/notify_runtime/`（`__init__.py` 含 `NotifyError`、`proc.py`、`cli.py` 只認得子指令並印出用法）與只會呼叫 `cli.main` 的最小入口 `scripts/notify/telegram/setup.py`。測試要求：新增 `test_setup_entry.py`，以 `runpy.run_path` 把 `sys.version_info` 換成 `(3, 8, 0)` 執行入口，斷言 exit 1、stderr 含「需要 Python 3.9 以上」、暫存 HOME 與 repo 無新檔。先在最小入口上記錄因缺少檢查而照常執行的 Red，再加入 D2 的檢查得到 Green；未知子指令 exit 非零並印出用法。`T-PY` 通過。
- [x] 1.2 實作 `config.py` 的讀取（D6：Bash 載入取一般值、照搬 `_notify_file_value` 與 `notify_category_value` 的類別規則）。測試要求：`test_config.py` 先以舊 `config.sh`／`source` 對 `NOTIFY_LEVEL=$'attention_required'`、`TELEGRAM_BOT_TOKEN=foo#bar`、`NOTIFY_LEVEL=`（環境變數另設值）、`NOTIFY_LEVEL="$PREFERRED_LEVEL"`（環境變數提供值）、類別新舊 key 組合取得基準值，再斷言 Python 讀到相同的值。`T-PY` 通過。
- [x] 1.3 實作 `config.py` 的寫入（`update_keys` 可同時刪除舊 key、依前綴刪除、拒絕換行與 NUL）。測試要求：`test_config.py` 涵蓋含空白、引號、`$`、反引號、反斜線的值經 `bash -c 'source'` 讀回原值；未改動的行逐位元組保留；mode 600；以 Python 寫入介面直接提供含換行與含 NUL 的值，兩者都被拒絕且檔案逐位元組不變（含換行的案例先以舊 `update_config_key` 記錄它會寫入的 Red）。`test_settings.py` 的 `test_atomic_update_preserves_literal_shell_characters` 改呼叫 Python 寫入。`T-PY` 通過。
- [x] 1.4 更新 `docs/conventions.md` §8 為 repo 的 Python 規範，列出兩個 package 並說明 notify 的 `NotifyError` 與 `setup.py` 入口。測試要求：無程式行為；以閱讀確認 §8 與 D1–D3 一致，連結有效。

## 2. 宿主設定檔基礎與 Claude Code

- [x] 2.1 實作 `jsonfile.py`：嚴格 JSON 讀取（拒絕 `NaN`、`Infinity`、讀成無限大的數字）、依宿主表驗證到事件項目的巢狀結構、每次執行的備份（第一次寫入前備份、之後不覆蓋、備份失敗則不寫入、目錄 0700、檔案 0600、保留最近 10 次）、同目錄原子寫入並設定 D7 權限、jq 相容輸出。測試要求：`test_jsonfile.py` 涵蓋語法錯誤、非物件、`NaN`、`1e400`、`1e-400`、`1.00000000000000001`、事件項目的 `hooks` 為字串都回報驗證失敗且檔案逐位元組不變；含 `15`、`-3`、`0.25`、`1.50` 的檔案照常寫入且值不變；同一次執行寫入同一檔案兩次後，備份等於執行前內容；以不可寫的備份目錄模擬備份失敗時，原檔不變、回報跳過、既有備份仍在、不留下空的 run 目錄、不清理舊備份；內容不變時不寫入也不建立備份；第 11 次備份後只剩 10 個目錄；權限以實際 mode 驗收；明列 fixture 與 jq 輸出逐位元組相同。`T-PY` 通過。
- [x] 2.2 在 `hosts.py` 實作宿主表、指令產生、Claude Code 註冊與解除註冊、舊 Gemini 清理，以及回傳完成／跳過／未偵測的結果。測試要求：`test.sh` 新增以 `python3 -I -B -c` 呼叫 `notify_runtime` 函式的 helper，Claude 與 Gemini 相關的 registry 案例改呼叫 Python（斷言不改，先確認在 Bash 上通過）；`test_hosts.py` 新增：Claude 無效 JSON 原樣保留、回報跳過、Codex 仍註冊（先在舊 `register_hook` 上記錄檔案被改寫成 `{}` 的 Red）；改變內容時產生備份。`T-SH`、`T-PY` 通過。

## 3. 宿主註冊：Codex、Antigravity、Copilot、Pi 與狀態

- [x] 3.1 在 `hosts.py` 實作 Codex 註冊與解除註冊（含 `statusMessage` 補名稱與 fix-hooks 的重建、結構驗證）。測試要求：`test.sh` 的 Codex registry 與 `NAME_HOME` 案例改呼叫 Python，斷言不改；`test_settings.py` 中 `source registry.sh; unregister_hook_codex` 改呼叫 Python；`test_hosts.py` 新增 Codex `hooks` 型別錯誤時保留原檔並跳過；以 fix-hooks 修復含自訂名稱的既有 Codex hooks 後，本次備份等於修復前內容（含自訂名稱）。`T-SH`、`T-PY` 通過。
- [x] 3.2 實作 Antigravity Stop hook、statusLine 觀察器（含衝突保留）與 `clear_antigravity_notify_state`。測試要求：`test.sh` 的 Antigravity registry、衝突與狀態清除案例改呼叫 Python；`test_hosts.py` 新增 hooks 檔合法、settings 檔驗證失敗時，completion 完成、approval 跳過且摘要分列。`T-SH`、`T-PY` 通過。
- [x] 3.3 實作 Copilot 註冊與解除註冊與 Pi extension 安裝與移除（擁有標記、symlink 與 `PI_CODING_AGENT_DIR`）。測試要求：`test.sh` 的 Copilot 與 Pi registry 區段改呼叫 Python；`test_hosts.py` 新增 Copilot 語法錯誤與 JSON 陣列兩種情況都保留原檔並回報跳過。舊 `register_hook_copilot` 的 Red 依輸入記錄：語法錯誤以逐位元組比對（舊版重建檔案）；陣列以「已跳過」回報斷言（舊版 jq 失敗後檔案剛好保留，但沒有跳過回報）。`T-SH`、`T-PY` 通過。
- [x] 3.4 實作 `show_hook_status`、`register_hook`、`unregister_hook` 的整體流程與已完成／已跳過摘要（偵測條件不變）。測試要求：`test.sh` 的全域 register、status、conflict、LIFE-DETECT-01 案例改呼叫 Python；`test_hosts.py` 新增一個宿主跳過時摘要分成兩張清單、跳過的宿主不在已完成清單（先在舊實作上記錄沒有跳過清單的 Red）；合法的 Codex 檔備份失敗時，以及備份成功但寫入失敗時（以可控的寫入失敗模擬），Codex 檔逐位元組不變、摘要列出 Codex 的跳過原因、Claude 仍列為完成；已含 owned 項目而不需寫入的檔案列為完成。另以現有 Gemini 清理 fixture 驗收：install 時合法的舊 Gemini 檔移除 owned 項目、保留無關設定，並列為清理完成。`T-SH`、`T-PY` 通過。

## 4. 部署與 Codex 檢查器 runtime

- [x] 4.1 實作 `deploy.py`：`deploy_notify_files`（檔案清單與現在相同）、`ensure_codex_runtime`（照舊以 `PATH` 上的 `python3` 建 venv，D9）、`show_codex_wait_status`（以 `json` 解析 probe 結果）、`remove_codex_notify_runtime`。測試要求：`tests/handoff/mixed.sh` 與 `pi.sh` 改呼叫 Python 部署函式；`test.sh` 中涉及部署與 runtime 的案例改呼叫 Python；`T-SH`、`T-HO` 通過。

## 5. 選單、update、install 與 uninstall

- [x] 5.1 實作 `menu.py`（通知類型草稿、顯示、說明、儲存，文字與 `settings.sh` 相同）與 `setup.py update` 的全部子指令與互動選單。測試要求：`test_settings.py` 的 `update()` 改以 `sys.executable` 絕對路徑執行 `setup.py update`，以假 `python3` 阻擋 venv 的兩案照舊並仍證明進入建立失敗分支、舊通知可用；`test_codex_wait.py` 的 `update.sh status` 改執行 `setup.py update status`；`test.sh` 中以 stdin 驅動 `update.sh` 的案例（LIFE-UPDATE-02/03、LIFE-CONFIG-01、LIFE-TPL-01、LIFE-STATUS-02 等）改執行 `setup.py update`，斷言不改；新增：`NOTIFY_LEVEL=$'attention_required'` 時儲存類別選單後等級不變。`T-SH`、`T-PY` 通過。
- [x] 5.2 實作 `telegram.py`（curl 從 stdin 讀取憑證，D8）與 `setup.py install` 精靈與摘要。測試要求：`test.sh` 的 install 案例與 SEC-ARGV-03 改執行 `setup.py install`（假 `curl` 照舊，斷言不改）；`test_settings.py` 的 `test_fresh_setup_uses_grouped_menu` 改執行 `setup.py install`；新增黑箱案例：偵測到 Codex 時 install 輸出含「Review and trust Codex hooks with /hooks」。`T-SH`、`T-PY` 通過。
- [x] 5.3 實作 `setup.py uninstall`：單一宿主失敗不中止、結束時重新掃描剩餘 owned 項目、有剩餘就保留部署檔並列出與提示重跑（D5）。測試要求：`test.sh` 的 uninstall 案例（LIFE-UNINSTALL-01、LIFE-TPL-04 等）與 `test_settings.py` 的 `test_uninstall_cleans_owned_runtime_state_only` 改執行 `setup.py uninstall`；`test_uninstall.py` 新增：(a) Claude 設定無效且仍有 owned 項目、Codex 檔合法時，Claude 檔不變、Codex 項目被移除、輸出提示重跑，部署的 hook 保留（必要斷言）；舊 `uninstall.sh` 的 Red 以「Codex 項目被移除」與「重跑提示」斷言記錄（舊版在 `set -e` 下停在 Claude）。(b) 拒絕移除 Copilot 時，Copilot 項目與部署的 hook 都保留、輸出列出 Copilot 項目。(c) Claude 設定只有尾逗號錯誤、無法確認是否仍有 owned 項目時，部署的 hook 保留、輸出列出該檔為無法確認。(d) 處理完剩餘項目後重跑，owned 項目與部署檔都被移除。`T-SH`、`T-PY` 通過。
- [x] 5.4 刪除 `telegram/install.sh`、`update.sh`、`uninstall.sh`、`lib/registry.sh`、`settings.sh`、`runtime.sh` 與 `config.sh` 的寫入函式；刪除 `test.sh` 中 grep 這些腳本字樣的 `assert_file_contains`／`assert_file_not_contains` 案例（不改寫）；`update` 選單第 7 項仍執行 `test.sh`。測試要求：`rg -n 'registry\.sh|settings\.sh|runtime\.sh|telegram/(install|update|uninstall)\.sh' scripts tests` 的命中不得包含現行安裝流程引用；排除 `hook.sh`、`pi/ai-notify.ts` 的既有註解，以及 `tests/fixtures/` 內的歷史 fixture。`T-SH`、`T-PY`、`T-HO` 通過。
- [x] 5.5 更新文件與指令：`template/common/.claude/commands/notify-setup.md`（再以 `bash scripts/skills/install.sh` 安裝到 `.claude/commands/`）、`docs/notify/`、`docs/hooks/*`、`docs/architecture.md`、`scripts/notify/README.md`、`README.md`。改用 `python3 scripts/notify/telegram/setup.py …`，說明需要 Python 3.9 以上、安裝不需要 jq（`test.sh` 與選單第 7 項仍需要）、驗證失敗的宿主會被跳過、備份位置與保留數量。只說明舊 Bash 腳本已移除，不寫舊腳本完整路徑。測試要求：`rg -n 'telegram/(install|update|uninstall)\.sh' docs README.md scripts template .claude` 無結果；`diff template/common/.claude/commands/notify-setup.md .claude/commands/notify-setup.md` 無差異；`bash tests/test_work_items.sh` 等受 installer 影響的測試通過。

## 6. 整合檢查

- [x] 6.1 新增 `test_no_jq.py`（D10）：由目前 `PATH` 建立只差 jq 的兩個 symlink bin 目錄，前面放同一個假 `curl` 與假 `python3`，兩組使用相同的暫存 HOME、repo 與宿主偵測資料；以絕對路徑直譯器依序執行 `setup.py install`、`update fix-hooks`、`update status`、`uninstall`，比較兩組的 status 輸出與每一步後各宿主檔案的 JSON，並各自符合預期內容。測試要求：先以同一個無 jq fixture 在舊 `install.sh` 上記錄在產品 jq 檢查失敗（`jq is required`）的 Red；`T-PY` 通過。
- [x] 6.2 執行完整檢查：`T-SH`、`T-PY`、`T-HO`、`bash tests/run_all.sh`，全部通過；記錄結果。
- [x] 6.3 人工驗收（可重放）：有 Python 3.8 以下直譯器時，執行 `<舊版 python> scripts/notify/telegram/setup.py install`，預期 stderr 印出需要 Python 3.9 以上、exit 1、`~/.config/ai-notify` 無變化；沒有該直譯器時記錄未執行與原因。

## Workflow follow-up

- 設計審查通過並取得使用者核准後才開始實作。
- 實作完成後依 `openspec-commit` 封存與提交。
- 下一個 change：`port-notify-hook-to-python`。

## 第 1 輪驗證紀錄

- Bash 基準，`bash scripts/notify/telegram/test.sh` exit 0，336/336。保留原行為斷言，刪去七個僅檢查退役腳本字樣的斷言。
- 1.1 Red，`python3 -I -B -m unittest discover -s scripts/notify/tests -p test_setup_entry.py -v` exit 1。`test_old_python_exits_before_import_or_writes` 在最小入口得到 0，預期 1。
- 1.2 基準，以 Bash `source` 舊版共用 config 函式並執行 `read_config` 和 `notify_category_value`，三組既有設定均符合預期。涵蓋 ANSI-C 引號、空值蓋過環境值、引用環境變數、含 `#` 的值、類別新舊鍵優先序。
- 1.3 Red，在同一 config fixture 改用舊 Bash 的 `update_config_key` 執行 `test_rejects_newline_and_nul_without_writing`，exit 1。換行被寫成 Bash ANSI-C 引號值，逐位元組比對失敗。NUL 無法經 argv 傳入舊 Bash，直接以 Python 寫入介面驗收拒絕與原檔保留。
- 2.1–3.4 Red，`python3 -I -B /tmp/wk-notify-host-red.py -v` exit 1，七個對照案例的行為斷言失敗。舊流程改寫了無效的 Claude 與 Copilot 設定，對 Copilot 陣列未回報跳過，Codex 無效結構與數值未依預期跳過，寫入前未備份，備份失敗無法阻止寫入，摘要缺少跳過清單。
- 5.3 Red，在同一卸載 fixture 改用舊 Bash 入口執行 `test_invalid_claude_settings_does_not_block_codex_cleanup`，exit 1。Codex owned hook 仍在，輸出缺少重跑提示。
- 6.1 Red，在同一 `test_no_jq.py` 的無 jq fixture 改用舊 Bash 入口執行 `test_lifecycle_is_equivalent_without_jq`，exit 1。預期成功，舊版印出 `ERROR: jq is required but not installed.`。
- 6.3 本機 PATH、系統及 Homebrew 的可用 Python 與 pyenv 版本未找到 Python 3.8 以下，未執行舊直譯器人工驗收。`test_old_python_exits_before_import_or_writes` 以 `runpy` 模擬 3.8.0，驗證 exit 1、stderr 版本訊息與暫存 HOME、repo 通知目錄未產生新檔。

### 最終驗收

- `T-SH` exit 0，329/329。新版通過保留的全部 Bash 基準斷言。
- `T-PY` exit 0，123/123。並行初跑出現既有授權 hook 的計時斷言失敗，獨立執行完整套件通過。`test_hosts.py` 與 `test_uninstall.py` 之後以外部 Pi 目錄作為測試邊界重跑，11/11 通過，外部 fixture 逐位元組未變。
- `T-HO` 的 `mixed`、`pi` 都是 exit 0。`bash tests/run_all.sh` exit 0，25 個測試檔通過，包含 `test_work_items.sh`。
- Python 3.9.6 的入口、config、通知設定選單、無 jq 生命週期、移除專項通過。另以 Python 3.9.25 執行完整套件時，既有 Codex 測試的直譯器 symlink 脫離 venv，無法匯入 `websocket`，並行執行也有計時失敗。此執行不作為完整套件通過的依據。
- 5.4 掃描排除核准的兩處註解及歷史 fixture 後，無現行安裝流程引用。5.5 文件與命令無退役入口路徑，`/notify-setup` 安裝副本與範本逐位元組相同。
- `openspec validate port-notify-installer-to-python --strict` exit 0。12 項新增或修改需求和 3 項改名需求均對照實作與測試。核准設計檔、Bash hook、Codex checker 和 Pi extension 來源經 Git 差異確認一致。

## 第 2 輪審查修正

- [x] R02.1，`codex-port-notify-installer-to-python-r02/F-01`：一般修復只重建已存在的 owned Copilot hooks。離線黑箱驗收涵蓋拒絕選裝後修復、明確選裝和修復舊 owned 項目。
- [x] R02.2，`codex-port-notify-installer-to-python-r02/F-02`：按使用者核准的 D5 調整，保留部署 hook 時，清除舊 Telegram 設定並原子寫入停用值。以實際保留的 hook、合成環境憑證和假 curl 驗收停發，再完成卸載。
- [x] R02.3，`codex-port-notify-installer-to-python-r02/F-03`：Copilot 父目錄不可存取時，修復與卸載皆回報路徑與原因後繼續。驗收包含掃描無法確認、保留部署檔、清理其他狀態，以及恢復權限後重跑。

### Red 證據

受審 HEAD 為 `eaf53a24386a3b3335ef5e8dca1557d53197c09a`。以下皆在修正產品前以暫存 HOME 和測試資料執行。

- F-01。`python3 -I -B -m unittest discover -s scripts/notify/tests -p test_no_jq.py -k test_copilot_repair_requires_an_existing_owned_hook -v` exit 1。安裝時拒絕後 Copilot 檔案相同，一般修復卻新增通知而使原檔比對失敗。
- F-02、F-03。`python3 -I -B -m unittest discover -s scripts/notify/tests -p test_uninstall.py -v` exit 1。`test_declining_copilot_removal_disables_retained_hook` 的假 curl 在部分卸載後仍被呼叫。`test_inaccessible_copilot_settings_are_skipped_until_permissions_restored` 的修復、卸載兩個子案例皆因 `Permission denied` 回傳 1，預期繼續並回傳 0。

- F-02 的移除重跑另外驗證部署檔暫時不可刪除的情境。修正清理順序前，卸載 exit 1 且 hook 仍在，但停用值已消失。改為成功刪除部署檔後才移除停用值，重跑案例通過。

### Green 證據

- `python3 -I -B -m unittest discover -s scripts/notify/tests -v` exit 0，125 項通過。移除重跑故障案例另以 `test_uninstall.py` 重跑，4 項通過。
- 系統 Python 3.9.6 的 `test_uninstall.py` 與 `test_no_jq.py` 均為 exit 0，合計 6 項通過。F-02 以假 curl 驗收，未向 Telegram 發送。
- `openspec validate port-notify-installer-to-python --strict` 與 `git diff --check` 通過。OpenSpec 22/22。Git 差異確認 Bash hook、部署 Bash 共用 config、Codex checker 和 Pi extension 來源未變動。
- `bash scripts/notify/telegram/test.sh` exit 0，329/329。
- `bash tests/run_all.sh` exit 0，25/25 測試檔，含 handoff 的 `mixed` 與 `pi`。

## 第 3 輪審查修正

- [x] R03.1，`codex-port-notify-installer-to-python-r02/F-02`：有剩餘宿主引用時，先原子寫入停用值，再執行可能失敗的清理。個別清理失敗時回報未完成的項目並繼續其他可執行的清理，保留部署檔與停用值，提示重跑。以獨立的 Antigravity 狀態及 Codex runtime 權限故障驗收首次部分卸載，確認保留的 hook 不呼叫假 curl，並驗證恢復權限後可完整卸載。

- Red。在暫存目錄匯出受審版 `dff6ce11260d763ceb1737ca5d79721840b316d4` 的通知模組，只套用兩個新案例後執行 `python3 -I -B -m unittest discover -s scripts/notify/tests -p test_uninstall.py -k cleanup_failure_leaves_hook_disabled -v`，exit 1。兩個 mode `0500` 案例都保留舊 Telegram 憑證並各呼叫一次假 curl。
- Green。受影響的 Python 43 項均通過，涵蓋 config、hosts、no-jq、uninstall、settings、setup entry、Codex status probe。兩個權限案例都回傳 1 並列出失敗與重跑提示、清除可處理的項目、保留 Copilot 設定與部署檔、呼叫假 curl 零次，恢復權限後可完整卸載。Python 3.9.6 的卸載套件另通過 6 項。
- 沿用 `dff6ce1` 的 84 項 Python 授權等待、Codex checker 與 JSON 結果。三份測試及其直接用到的 Bash hook、部署 Bash 函式庫、事件表、範本、Codex checker 與 JSON 模組經 Git 差異確認一致。經 Python setup 的 Codex status 案例已重跑。
- `bash scripts/notify/telegram/test.sh` exit 0，329/329。`bash tests/run_all.sh` exit 0，25/25。OpenSpec 23/23，strict validation 與 `git diff --check` 均通過。

## 第 4 輪審查修正

- [x] R04.1，`codex-port-notify-installer-to-python-r02/F-02`：Pi extension 探測或移除的權限錯誤列入逐項失敗，保留部署與停用值，繼續可執行的宿主和 runtime 清理並提示重跑。重放 Pi 父目錄 mode `000`、Copilot 仍有引用的首次卸載，驗證假 curl 呼叫為零及恢復權限後完整移除。重跑先前兩個 mode `0500` 案例。

- Red。受審版 `de7ea89ac5d4019e154e0dea37b5963ee993deae` 執行 `python3 -I -B -m unittest discover -s scripts/notify/tests -p test_uninstall.py -k inaccessible_pi_extension -v`，兩個 Pi 父目錄 mode `000` 案例均提前中止，未處理 Copilot 或清理，並各呼叫假 curl 一次。另匯出同一受審版並套用新版測試，執行 `-k unreadable_pi_extension_file`，exit 1，原因是舊版將 Pi 檔案讀取失敗誤判為已完成卸載。
- Green。受影響的 Python 47 項通過，涵蓋 config、hosts、no-jq、uninstall、settings、setup entry、Codex status probe。Pi 父目錄及 extension 檔案 mode `000` 皆回傳 1，列出 Pi 路徑、原因及重跑提示，完成其他可處理的清理，保留且停用部署。測試涵蓋同意、拒絕與 Pi 故障時在 Copilot 確認時結束輸入，確認假 curl 零次及恢復權限後完整卸載。先前兩個 mode `0500` 案例仍通過。Python 3.9.6 的卸載套件另通過 10 項。
- 沿用 84 項既有 Python 證據。授權等待、Codex checker 和 JSON 的三份測試，以及 Bash hook、Bash 函式庫、事件表、範本、Codex checker 與 JSON 模組經 Git 差異確認一致。唯一經 Python setup 的 Codex status 案例已重跑。設計與 delta spec 維持核准版本。
- `bash scripts/notify/telegram/test.sh` exit 0，329/329。OpenSpec 24/24。Strict validation 與 `git diff --check` 通過。

- [x] R04.2，`codex-port-notify-installer-to-python-r02/F-02` 整類修正：依使用者追加核准的順序，確認後先原子停用，停用失敗時停止；之後逐個解除註冊、掃描與清理操作處理例外，繼續獨立步驟、列出未完成及重跑提示，最後確認部署 hook 已移除才清除停用值。以參數化故障注入驗證各步驟都受同一停發保證涵蓋，另驗證停用寫入失敗時不開始後續操作。保留 R03.1 和 R04.1 的案例。

- Red。在受審版加上初步 Pi 權限修正的暫存快照，套用參數化測試，執行 `python3 -I -B -m unittest discover -s scripts/notify/tests -p test_uninstall.py -k unexpected_uninstall_failure -v`。12 個故障位置造成 47 個斷言失敗，包含停用順序、假 curl 呼叫、獨立清理與重跑提示。停用寫入故障案例在該快照回傳 0，預期 1。
- Green。相同測試驗證 5 個全域宿主、Pi、Copilot、剩餘宿主掃描、Antigravity 狀態、Codex runtime、部署檔與停用設定移除等 12 個位置。進入每個位置前 config 已停用。例外後 exit 1、列出未完成、繼續獨立步驟。保留 hook 時假 curl 為零。移除停用設定失敗時，hook 已移除且停用值仍在。恢復後重跑均完成。
- 停用寫入的故障注入驗證 exit 1、只有停用動作曾被嘗試，所有原檔逐位元組相同。卸載測試在 Python 3.11.5 和 3.9.6 各通過 12 項，含前輪的實際權限案例。
- 最終重跑。受影響的 Python 測試 49/49，已有 84 項依 R04.1 的輸入比對沿用。Shell 通知套件 329/329，`bash tests/run_all.sh` 25/25 測試檔，含 handoff 的 `mixed`、`pi`。OpenSpec 25/25，strict validation 與 `git diff --check` 通過。

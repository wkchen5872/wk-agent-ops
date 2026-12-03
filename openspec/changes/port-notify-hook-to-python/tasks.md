# Tasks

前置：`port-notify-installer-to-python` 已合併並封存。

每個 task 依 `docs/agent-protocol.md` §4 與 design D10 執行：

- **基準**：任何 task 結束時，`NOTIFY_HOOK_IMPL=bash`（task 5.2 前的預設值）的完整 `T-SH`、`T-PY` 都通過。
- **保留下來的行為**：同一組斷言先以 Bash 通過，再以 Python 通過；task 3.5 是整套等價檢查點。找不到 Python 模組或函式的失敗是接線問題，不記為 Red。
- **新增或改變的行為**：測試先在舊實作上因目標行為失敗，記錄指令、案例名稱、exit code 與失敗原因，再實作到通過。

測試指令縮寫：

- `T-SH`：`bash scripts/notify/telegram/test.sh`
- `T-SH2`：`NOTIFY_HOOK_IMPL=bash bash scripts/notify/telegram/test.sh` 與 `NOTIFY_HOOK_IMPL=python bash scripts/notify/telegram/test.sh`
- `T-PY`：`python3 -I -B -m unittest discover -s scripts/notify/tests -v`
- `T-HO`：`bash tests/test_agent_handoff.sh mixed`、`notify`、`pi`

## 1. 前置與測試切換

- [ ] 1.1 Rebase 到含前置 change 封存結果的 main。以實際更新的主 spec 重新合併比對：把「Registered commands keep their form」改為 MODIFIED 並以 python 形式取代，保留原需求中無關的情境；檢查 Codex 名稱、其他宿主條文對指令形式的描述與新形式一致；確認 design 引用的前置 change 模組名稱、讀取函式與部署函式的介面與實際程式相符，不符時先修訂 design。測試要求：`openspec validate port-notify-hook-to-python --strict` 通過。
- [ ] 1.2 在 `test.sh` 與 `scripts/notify/tests/` 加入 `NOTIFY_HOOK_IMPL`（`bash`／`python`，預設 `bash`）選擇被測 hook 與建立對應部署布局的 helper（design D10 表中「task 4.1 之前」的兩種布局，`python` 布局放完整的舊 `wait.py` 為 `codex-wait.py`）。測試要求：預設值下 `T-SH`、`T-PY` 全部通過，記錄基準結果。

## 2. Hook 入口與基礎模組

- [ ] 2.1 新增最小入口 `scripts/notify/telegram/hook.py`（找 package、`--self-check`、呼叫 `notify_runtime.hook.main`）與 `payload.py`、`events.py`、`model.py`。測試要求：`test_payload.py` 以 jq 實際輸出為預期值，涵蓋空字串、`null`、`false`、數字、`true`、物件、缺欄位與多個候選 key；`test_model.py` 涵蓋 spec 列出的 Claude ID 與別名；`test_events.py` 涵蓋精確 key、`<prefix>:*` 後備與 `handoff:attention` 缺列。只要求這三個檔案與基準通過。
- [ ] 2.2 在入口加入 D1 的版本守衛。測試要求：`test_hook_entry.py` 以 `runpy.run_path` 把 `sys.version_info` 換成 `(3, 8, 0)`，涵蓋：參數 `codex-stop` 印 `{}`；`antigravity-stop` 印 `{"decision":"stop"}`；`antigravity-statusline` 加 `agent_state: running` 印 `running`；`agent_state` 缺少、為空字串或為 `false` 都印 `antigravity`；沒有參數、payload 為 `{"hook_event_name":"Antigravity-StatusLine"}` 印 `antigravity`；payload 不是 JSON 時 `codex-stop` 仍印 `{}`；全部 exit 0 且沒有呼叫 curl。先在最小入口上記錄照常 import 執行的 Red。只要求此檔與基準通過。

## 3. 事件流程、範本、授權與 transcript

- [ ] 3.1 移植 `render.py`（原 `template.sh`）與一般事件的流程：開關、`NOTIFY_LEVEL`、Telegram 檢查、範本值（不含 transcript 模型）、送出與 dry-run、送出紀錄、控制回應；config 讀取依 D3 傳入 hook 的 key 清單並套用環境優先 key。測試要求：`test_render.py` 涵蓋跳脫、單次代換、空 placeholder 行、使用者範本選擇；`test_hook_config.py` 涵蓋只在 config 設定的 rearm 與 delivery log、環境非空時覆蓋三個 key、環境為空時用檔案值、config 不存在、新舊類別 key、`NOTIFY_STATE_DIR` 只有環境值／只有檔案值／兩者都有／config 寫 `"$NOTIFY_STATE_DIR/custom"`／config 不存在，預期值先以 Bash hook 取得；另驗收同一環境下 Bash 與 Python hook 使用同一個 state 目錄。只要求這兩個檔案與基準通過。
- [ ] 3.2 移植 `transcript.py`（Claude 紀錄的未完成 tool call、tool_result、最後 model）、AskUserQuestion 辨識與 transcript 模型。測試要求：`test_transcript.py` 以 Bash 的 jq 結果為預期值；`test_no_jq.py` 的 hook 部分以只差 jq 的兩個 symlink bin 目錄，固定 delay 0 與 AskUserQuestion transcript，Bash hook 在無 jq 目錄下送出 authorization、沒有模型（Red），Python 在兩個目錄都送出 question 並帶模型。只要求這兩個檔案與基準通過。
- [ ] 3.3 移植 `authwait.py`（marker、鎖、判定、`--auth-check` 上下文含送出設定、順序、啟動失敗處理、`--auth-clear`）與 Claude、Antigravity 的延遲授權。測試要求：`test_authwait.py` 涵蓋 transcript 已完成、未完成、不可讀三種判定（0 次、1 次 authorization、1 次 authorization-unconfirmed），marker 換 ID 時舊 worker 不送出，慢速送出期間新訊號可取鎖，重複訊號被吸收；只在 config 設定憑證與 delivery log 時恰好送出一次且紀錄的 event key 正確（先以只傳判定資料的 worker 記錄 Red）；等待中修改 config 仍用開始時的值；上下文超過 8 KB、`Popen` 失敗、pipe 寫入失敗三種情況，本次 marker 都被移除、主 hook 立即返回中立回應、下一次合法訊號重新開始等待，且已被新等待取代的 marker 不被刪除；處理失敗時 marker 鎖被另一個程序持有（測試控制其釋放時點）：主 hook 在鎖釋放前已返回中立回應，釋放後 `--auth-clear` 只刪除本次 ID 的 marker、下一次合法訊號可開始等待；持鎖期間 marker 已換成新 ID 時，新 marker 保留；worker 使用啟動它的 release：hook 啟動後 `current` 切換一次、以及到期前快速切換兩次，worker 都以原 release 的範本送出；`test_upgrade.py` 的等待部分涵蓋 Bash 建立的等待在 Python Stop 時清除、無 request ID 的重複訊號不送出、存活的 Bash 鎖不被破除、Bash 背景檢查跨升級到期恰好送出一次（沒有使用者範本，升級在該等待開始後、到期前完成全部部署步驟）。只要求這兩個檔案與基準通過。
- [ ] 3.4 移植 hook 端的 Codex 檢查器啟動（以 Python 組 trigger，worker 仍是搬移前的 `wait.py`）。測試要求：`test_no_jq.py` 新增 Codex 部分：以離線 worker fixture（`TELEGRAM_ENABLED=true`、非 dry-run、假 curl、已部署 checker、記錄 stdin 的假 venv python）先證明有 jq 時 Bash hook 記錄 trigger，再以只差 jq 的目錄記錄 Bash 未啟動的 Red，Python 兩組都啟動且 trigger 相同。只要求此檔與基準通過。
- [ ] 3.5 等價檢查點。測試要求：`T-SH2` 兩組全部通過；`NOTIFY_HOOK_IMPL=bash` 與 `python` 下的 `T-PY` 全部通過，包括 `test_authorization_wait.py`、`test_settings.py` 的 hook 案例與 `test_codex_wait.py` 的 permission、question 實際送出案例（`python` 布局中由完整的舊 `wait.py` 經轉呼叫回呼 Python hook）；記錄兩組結果。

## 4. 切換呼叫者與部署

- [ ] 4.1 把 `codex/wait.py` 移入 `notify_runtime/codex_wait.py`（config 讀取不動），`codex/wait.py` 只剩讀 `current/` 的入口 stub；`send()` 改呼叫 `telegram-notify.py`；`ensure_codex_runtime` 與 status 加上 venv 版本檢查（D8）；測試 helper 的 `python` 布局改為 D10 表中「task 4.1 之後」，`bash` 布局保留搬移前的 `wait.py` 副本。測試要求：`test_codex_wait.py` 兩組通過，並新增在部署布局中以與 setup 不同直譯器建立的 venv 驗收 `probe`、`start → run → send`、`stop`；新增 venv 版本檢查案例，先以舊健康檢查接受 3.8 假 venv 記錄 Red，再驗收重建與重建失敗時回報未就緒、其他通知照常。`T-SH2`、`T-PY` 通過。
- [ ] 4.2 修改 `deploy` 依 D1 的部署順序：建立 release、`--self-check`、切換 `current`、寫入 stub、以 `os.replace` 放入轉呼叫 `telegram-notify.sh`（原始碼 `telegram/forwarder.sh`）；不刪除任何 release，也不刪除舊的 `lib/`、`events.tsv`、`templates/`；失敗時停在原地。測試要求：`test_deploy.py` 涵蓋第一次升級與重跑時建立 release 失敗、自我檢查失敗：回報失敗，且 `current`、stub、`.sh`、`codex-wait.py`、舊 `events.tsv` 與範本、`lib/`、宿主指令都不變（Red 取自只複製、不分 release 也不檢查的最小新 deploy）；第一次升級失敗後經舊指令送 Codex Stop 仍有通知、PermissionRequest 仍啟動 checker（回歸）；重跑失敗後兩種形式的指令仍執行原 release（回歸）；部署後所有先前的 release 與舊的 `lib/`、`events.tsv`、`templates/` 都仍在；建立已久的 release A 在切換到 B、再切到 C 後，固定在 A 的等待仍以 A 的範本恰好送出一次；轉呼叫以 `codex-stop` 驗收參數與 stdin 傳遞、輸出與 exit code 等於 `.py`，`PATH` 沒有 `python3` 時 exit 0 且無輸出（舊完整 hook 印 `{}`，作為 Red），capability 標記行存在。`T-SH2`、`T-PY`、`T-HO` 通過。
- [ ] 4.3 修改 `hosts`：python 形式指令、辨識兩種形式、一般註冊原地改寫與同事件去重、fix-hooks 重建（D5）、寫出新形式前的自我檢查（D1）。測試要求：`test_hosts.py` 新增並先在舊 `hosts` 上記錄 Red 的項目：全新註冊只有 python 形式；install 時含自訂名稱 `我的完成提醒` 的舊 Codex codex-stop 改寫且名稱保留、只有一筆；Codex Stop 同時有自訂名稱的舊形式與預設名稱的新形式時，只留一筆新形式、名稱為 `我的完成提醒`、位於舊項目位置；fix-hooks 時同一項目變成一筆預設名稱的 python 形式；Antigravity statusLine 舊形式被取代；Copilot `bash` 欄位被改寫；status 認得 python 形式；uninstall 移除兩種形式；只有 Bash 部署時獨立 `update copilot-hooks` 不改檔案並回報需要先安裝。回歸項目（不要求 Red）：重跑一般註冊不寫入、不備份；被跳過的檔案不動；有剩餘項目時保留整套 Python hook。`T-SH` 的 registry 案例與 LIFE-UPDATE-03 改以 python 形式為預期值後，兩組 `T-SH2` 通過；`T-PY` 通過。
- [ ] 4.4 修改 `pi/ai-notify.ts` 以 `python3` 執行 `telegram-notify.py`，並確認 Pi extension 只在部署順序第 6 步安裝。測試要求：`test.sh` 的 `PI-EXT-*` 案例通過（Node 版本不足時照舊標示未執行）；`T-HO` 的 `pi` 通過。

## 5. 延遲量測、回退驗收與移除 Bash

- [ ] 5.1 依 D9 量測 `antigravity-statusline`、`codex-stop`、Claude `notification` 各 30 次的牆鐘時間中位數，比較 `NOTIFY_HOOK_IMPL=bash` 與 `python`。測試要求：記錄指令、機器與結果；Python 版不得較慢，較慢時先套用 D3 備案再量，仍較慢就停止並回報。
- [ ] 5.2 刪除 `telegram/hook.sh`、`lib/config.sh`、`lib/template.sh`、`lib/authorization.sh`；`NOTIFY_HOOK_IMPL` 只保留 `python` 並設為預設；刪除只檢查 Bash 原始碼字樣的測試案例（不改寫）；改寫 `openspec/specs/notify-test-harness/spec.md` 的 Purpose，不再指名 `hook.sh`。測試要求：`rg -n 'hook\.sh|lib/(config|template|authorization)\.sh' scripts tests` 只剩 `tests/fixtures/notify/` 的舊版 fixture；`T-SH`、`T-PY`、`T-HO` 通過。
- [ ] 5.3 回退驗收：`test_upgrade.py` 的回退部分以離線 fixture 依 design Migration Plan 的六個步驟執行，涵蓋全域宿主與兩個已選用 Copilot 的 repo；第 5 步以 `git worktree` 取出本 change 第一個 commit 的父 commit，執行其中的 `setup.py install`。測試要求：每一步之後斷言各宿主與 repo 的指令指向的檔案存在或屬於 design 說明的暫時中斷；結束時沒有指向 `telegram-notify.py` 的項目，讀回全域與兩個 repo 的 `bash` 形式指令並各送一次對應事件（dry-run）都有通知輸出，config 的憑證與無關 key 與備份相同，宿主設定中的無關項目不變；`T-PY` 通過。

## 6. 文件與整合檢查

- [ ] 6.1 更新 `docs/notify/`、`docs/hooks/*`、`docs/architecture.md`、`scripts/notify/README.md`：hook 指令形式、部署配置與切換順序、過渡期轉呼叫、升級步驟（install 保留 Codex 名稱、fix-hooks 重設名稱、Codex 重新信任）、回退步驟、hook 需要 Python 3.9 以上且不需要 jq。測試要求：`rg -n 'bash .*telegram-notify\.sh' docs scripts/notify/README.md` 只剩說明過渡期轉呼叫的段落；文件中的指令以暫存 HOME 實際執行一次。
- [ ] 6.2 執行完整檢查：`T-SH`、`T-PY`、`T-HO`、`bash tests/run_all.sh` 全部通過；`openspec validate port-notify-hook-to-python --strict` 通過；記錄結果。
- [ ] 6.3 人工驗收（可重放）：在本機以暫存 HOME 安裝後，各觸發一次 Claude Code Stop、Codex Stop 與 handoff attention（`TELEGRAM_DRY_RUN=true`），確認輸出與升級前相同；有 Python 3.8 以下直譯器時，以它執行 `telegram-notify.py codex-stop` 確認輸出 `{}` 並 exit 0，沒有時記錄未執行與原因。

## Workflow follow-up

- 設計審查通過並取得使用者指示後，於前置 change 封存後開始實作。
- 實作完成後依 `openspec-commit` 封存與提交。
- 下一個 change：`handoff-call-notify-python`。

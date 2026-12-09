# 測試檢視：刪除候選（task 5.1）

本清單列出重複，或只測罕見情況的 handoff 測試，供使用者逐項決定保留或刪除。實作只刪除核准的項目（design D4），未核准的一律保留。

- **秒數**：依序執行一個測試的秒數。有 `setUpClass` 的類別只量得到整個類別的時間，所以每個測試另外單獨追蹤計時，再依該類別的基線總秒數等比例換算。「0.0」表示不到 0.05 秒，通常是只檢查前一個測試留下結果的測試。
- **基線**：`bf03ea7` 依序執行全部 handoff 測試，牆鐘 884 秒、子程序 CPU 614 秒（見 `docs/test-suite-performance.md`）。下列 73 個候選合計約 72 秒。
- 「決定」欄是使用者的決定：2026-12-09 使用者回覆「刪除候選照你的建議處理」，即 B2 保留，其餘各組刪除（orchestrator 記錄於主 worktree 的 `.agent-handoff/speed-up-handoff-tests-test-decisions.md`）。刪除結果見 `docs/test-suite-performance.md` 的 S-4。

## A. 與其他測試重複

### A1. max_rounds 數字解析：與單元測試 `test_route.LimitTest` 重複

`test_route.LimitTest.test_numbers_read_as_bash_did` 與 `test_limit` 已直接檢查前後空白、八進位與無效值的解析。下列整合測試各自建立一個 loop，只為了再走一次同樣的解析。保留 `test_route_64`、`65`（整合路徑上的「未到上限／到上限」）與 `71`（無效值的停止與紀錄）。

| 測試 ID | 驗證內容 | 秒數 | 決定 |
| --- | --- | --- | --- |
| `test_route_cases.RouteCases.test_route_66` | max_rounds 前有兩個空白：round 2 停止 | 1.0 || 刪除 |
| `test_route_cases.RouteCases.test_route_67` | 同上：round 1 送回實作者 | 0.6 || 刪除 |
| `test_route_cases.RouteCases.test_route_68` | max_rounds 後有空白：round 2 停止 | 1.1 || 刪除 |
| `test_route_cases.RouteCases.test_route_69` | `010`（八進位 8）：round 7 送回實作者 | 2.8 || 刪除 |
| `test_route_cases.RouteCases.test_route_70` | `010`：round 8 停止 | 3.0 || 刪除 |
| `test_route_cases.RouteCases.test_route_72` | `2#10` 視為無效 | 0.6 || 刪除 |
| `test_route_cases.RouteCases.test_route_73` | `abc` 視為無效 | 0.6 || 刪除 |

### A2. Stop payload 的各種無效形狀：都走同一個退回分支

`handoff-route` 以 `raw_field(payload, "cwd") or CLAUDE_PROJECT_DIR or 工作目錄` 決定目錄。空字串、非 JSON、沒有 cwd、cwd 為 `""`／`null`／`false` 都得到空值，走同一行。保留 `test_route_37`、`38`（空 payload，有／沒有 `CLAUDE_PROJECT_DIR`）與 `49`（有效 cwd 優先）。

| 測試 ID | 驗證內容 | 秒數 | 決定 |
| --- | --- | --- | --- |
| `test_route_cases.RouteCases.test_route_39` | `not json {`，有 `CLAUDE_PROJECT_DIR` | 0.8 || 刪除 |
| `test_route_cases.RouteCases.test_route_40` | `not json {`，沒有 `CLAUDE_PROJECT_DIR` | 0.7 || 刪除 |
| `test_route_cases.RouteCases.test_route_41` | `{"hook_event_name":"Stop"}`，有 | 0.6 || 刪除 |
| `test_route_cases.RouteCases.test_route_42` | 同上，沒有 | 0.5 || 刪除 |
| `test_route_cases.RouteCases.test_route_43` | `{"cwd":""}`，有 | 0.6 || 刪除 |
| `test_route_cases.RouteCases.test_route_44` | 同上，沒有 | 0.5 || 刪除 |
| `test_route_cases.RouteCases.test_route_45` | `{"cwd":null}`，有 | 0.5 || 刪除 |
| `test_route_cases.RouteCases.test_route_46` | 同上，沒有 | 0.5 || 刪除 |
| `test_route_cases.RouteCases.test_route_47` | `{"cwd":false}`，有 | 0.6 || 刪除 |
| `test_route_cases.RouteCases.test_route_48` | 同上，沒有 | 0.5 || 刪除 |

### A3. installer 的「沒有警告」：同一句檢查做了兩次

| 測試 ID | 驗證內容 | 與哪個重複 | 秒數 | 決定 |
| --- | --- | --- | --- | --- |
| `test_install_cases.InstallCases.test_install_30` | 目前版本的 runtime 不出現 runtime 警告 | `test_install_10` 已在另一個 repo 檢查同一句不出現 | 0.9 || 刪除 |
| `test_install_cases.InstallCases.test_install_31` | 沒有安裝 runtime 不出現 runtime 警告 | `test_install_14` 檢查完全相同的條件 | 0.9 || 刪除 |

### A4. 通知 hook 的選擇：與單元測試 `test_notify.NotifierChoice` 重複

`MixedCases` 實際執行兩個 installer 再路由。下列三項的判斷（沒有 hook、只有舊 `.sh` 未標記／已標記）`NotifierChoice.test_none`、`test_only_unmarked_sh`、`test_only_marked_sh` 已直接檢查。保留 `test_mixed_01`–`04`、`08`（真的安裝與送出）。

| 測試 ID | 驗證內容 | 秒數 | 決定 |
| --- | --- | --- | --- |
| `test_mixed_cases.MixedCases.test_mixed_05` | 從未安裝 notifier：不送出、路由不變 | 2.4 || 刪除 |
| `test_mixed_cases.MixedCases.test_mixed_06` | 只有未標記的舊 `telegram-notify.sh`：不執行 | 2.2 || 刪除 |
| `test_mixed_cases.MixedCases.test_mixed_07` | 只有已標記的舊 `telegram-notify.sh`：不執行 | 1.9 || 刪除 |

### A5. Antigravity hooks 的參數變化

| 測試 ID | 驗證內容 | 與哪個重複 | 秒數 | 決定 |
| --- | --- | --- | --- | --- |
| `test_hookinstall_cases.HookinstallCases.test_hookinstall_22` | 自訂群組中 2 個註冊兩次安裝後都保留 | `test_hookinstall_21` 以 1 個註冊走同一段程式 | 1.1 || 刪除 |
| `test_hookinstall_cases.HookinstallCases.test_hookinstall_24` | `{"Stop":{}}` 的格式錯誤被拒且不修改 | `test_hookinstall_23` 以 `null` 走同一個拒絕分支 | 0.7 || 刪除 |

### A6. Pi 紀錄與範本不符：每個欄位各一個測試

比對 provider、model、effort、billing 是同一段比較，不符時都送一則通知並標記已處理。保留 `test_pi_044`（provider）、`048`（缺 agent 區塊）、`049`（unknown 值）、`050`（缺 session ID）。

| 測試 ID | 驗證內容 | 秒數 | 決定 |
| --- | --- | --- | --- |
| `test_pi_cases.PiCases.test_pi_045` | model 不符：一則通知並寫出 model | 0.7 || 刪除 |
| `test_pi_cases.PiCases.test_pi_046` | effort 不符 | 0.7 || 刪除 |
| `test_pi_cases.PiCases.test_pi_047` | billing 不符 | 0.6 || 刪除 |

### A7. cleanup 重跑：同一情境的 Work Item 版本

cleanup 失敗後重跑的 symlink 情境，每一種都有「紀錄目錄」與「Work Item」兩個版本，由同一個 `_archive` 處理，只差目的地。下列為 Work Item 版本；紀錄版本（`test_cleanup_15`–`17`、`21`–`23`、`27`–`30`、`35`–`37`）與 `rootlink`（`41`–`43`）保留。這組也屬於罕見情況（cleanup 先失敗、再重跑）。

| 測試 ID | 驗證內容 | 秒數 | 決定 |
| --- | --- | --- | --- |
| `test_cleanup_cases.CleanupCases.test_cleanup_18` | rerun-work-item：移除被拒，保留 worktree 與 symlink | 1.0 || 刪除 |
| `test_cleanup_cases.CleanupCases.test_cleanup_19` | rerun-work-item：重跑完成 | 1.1 || 刪除 |
| `test_cleanup_cases.CleanupCases.test_cleanup_20` | rerun-work-item：封存中仍是 symlink | 0.0 || 刪除 |
| `test_cleanup_cases.CleanupCases.test_cleanup_24` | relink-work-item：失敗那次已封存檔案 | 0.8 || 刪除 |
| `test_cleanup_cases.CleanupCases.test_cleanup_25` | relink-work-item：重跑完成 | 0.2 || 刪除 |
| `test_cleanup_cases.CleanupCases.test_cleanup_26` | relink-work-item：封存保有 symlink 與目標 | 0.0 || 刪除 |
| `test_cleanup_cases.CleanupCases.test_cleanup_31` | unlink-work-item：失敗那次封存了 symlink | 0.9 || 刪除 |
| `test_cleanup_cases.CleanupCases.test_cleanup_32` | unlink-work-item：重跑完成 | 0.2 || 刪除 |
| `test_cleanup_cases.CleanupCases.test_cleanup_33` | unlink-work-item：封存為新內容的一般檔案 | 0.0 || 刪除 |
| `test_cleanup_cases.CleanupCases.test_cleanup_34` | unlink-work-item：原連結目標未被改動 | 0.0 || 刪除 |
| `test_cleanup_cases.CleanupCases.test_cleanup_38` | dirlink-work-item：失敗那次封存目錄與 symlink | 0.9 || 刪除 |
| `test_cleanup_cases.CleanupCases.test_cleanup_39` | dirlink-work-item：重跑被拒並保留 worktree | 0.2 || 刪除 |
| `test_cleanup_cases.CleanupCases.test_cleanup_40` | dirlink-work-item：封存未變、未穿過連結寫入 | 0.0 || 刪除 |

## B. 只測罕見情況

### B1. 舊版設定 `{delivery}`、舊 finish prompt 的拒絕

舊設定遷移用的檢查，在每個入口與每個時機各測一次。`test_model.ModelTest.test_legacy_delivery_in_loop`、`test_workflows.ValidateTest.test_stage_name_keeps_delivery_check` 等單元測試與 `test_start_17` 仍會檢查。建議保留 `test_start_17`，其餘為候選。

| 測試 ID | 驗證內容 | 秒數 | 決定 |
| --- | --- | --- | --- |
| `test_start_cases.StartCases.test_start_18` | start 拒絕舊 finish prompt | 0.3 || 刪除 |
| `test_start_cases.StartCases.test_start_19` | start 拒絕舊 finish name | 0.3 || 刪除 |
| `test_finish_cases.FinishCases.test_finish_27` | 第一次 finish 拒絕舊 delivery | 0.4 || 刪除 |
| `test_finish_cases.FinishCases.test_finish_28` | 第一次 finish 拒絕舊 prompt | 0.4 || 刪除 |
| `test_finish_cases.FinishCases.test_finish_29` | finish 重試拒絕舊 delivery | 0.7 || 刪除 |
| `test_finish_cases.FinishCases.test_finish_30` | finish 重試拒絕舊 prompt | 1.4 || 刪除 |
| `test_finish_cases.FinishCases.test_finish_34` | finish 換角色拒絕舊範本 | 1.1 || 刪除 |
| `test_finish_cases.FinishCases.test_finish_35` | finish 換角色拒絕舊 delivery | 1.4 || 刪除 |
| `test_finish_cases.FinishCases.test_finish_36` | finish 換角色拒絕舊 prompt | 1.3 || 刪除 |
| `test_route_cases.RouteCases.test_route_23` | 自動 finish 拒絕舊 delivery | 0.6 || 刪除 |
| `test_route_cases.RouteCases.test_route_24` | 自動 finish 拒絕舊 prompt | 0.6 || 刪除 |
| `test_route_cases.RouteCases.test_route_25` | 自動 finish 拒絕缺 host 的舊 delivery | 0.6 || 刪除 |
| `test_doctor_cases.DoctorCases.test_doctor_14` | doctor 對舊 delivery 判 fail | 0.2 || 刪除 |
| `test_doctor_cases.DoctorCases.test_doctor_15` | doctor 對舊 prompt 判 fail | 0.1 || 刪除 |

### B2. 以 Python 3.8 執行各入口

每個入口的訊息格式不同，所以不是完全重複；但 Python 3.8 環境本身很罕見，而且這組幾乎不花時間（每個不到 0.1 秒），刪除對速度沒有幫助。列出只為完整，建議保留。保留 `test_doctor_28`（doctor）與 `53`（route 前景，exit 0）時，下列為候選。

| 測試 ID | 驗證內容 | 秒數 | 決定 |
| --- | --- | --- | --- |
| `test_doctor_cases.DoctorCases.test_doctor_33` | pi-trust 以 3.8 執行 exit 1 | 0.0 || 保留 |
| `test_doctor_cases.DoctorCases.test_doctor_37` | cleanup 以 3.8 執行，stderr 說明需求 | 0.0 || 保留 |
| `test_doctor_cases.DoctorCases.test_doctor_41` | finish 以 3.8 執行，fail base 行 | 0.0 || 保留 |
| `test_doctor_cases.DoctorCases.test_doctor_45` | start 以 3.8 執行，fail base 行 | 0.0 || 保留 |
| `test_doctor_cases.DoctorCases.test_doctor_49` | set 以 3.8 執行，fail base 行 | 0.0 || 保留 |
| `test_doctor_cases.DoctorCases.test_doctor_57` | route（wait 模式）以 3.8 執行 exit 0 | 0.0 || 保留 |

### B3. 競態與雙重失敗

同時執行、或一次失敗後再遇到另一個失敗的情況。專案目前的方向是常見路徑為主，罕見競態記為 Risks。

| 測試 ID | 驗證內容 | 秒數 | 決定 |
| --- | --- | --- | --- |
| `test_herdr_cases.HerdrCases.test_herdr_50` | 兩個重疊的 handoff-finish 只送出一次重試 | 5.4 || 刪除 |
| `test_pi_cases.PiCases.test_pi_093` | Xirp 既不刪除也不確認舊 session 已消失時保留 loop.yaml | 1.3 || 刪除 |
| `test_pi_cases.PiCases.test_pi_094` | Xirp 查詢失敗時仍嘗試刪除舊 session | 1.5 || 刪除 |
| `test_pi_cases.PiCases.test_pi_106` | 無法讀取的 Xirp session 清單不能證明舊 session 已消失 | 1.5 || 刪除 |
| `test_pi_cases.PiCases.test_pi_108` | Xirp 清單後接無法解析的輸出，同上 | 1.4 || 刪除 |
| `test_pi_cases.PiCases.test_pi_099` | 刪除舊 session 後 loop.yaml 寫入失敗：exit 非零並指出重跑 | 1.5 || 刪除 |
| `test_pi_cases.PiCases.test_pi_100` | 上一項之後重跑，把這一輪交給新審查者 | 1.0 || 刪除 |
| `test_pi_cases.PiCases.test_pi_101` | 另一份 loop.yaml 寫入失敗時保留舊 session 供重跑 | 1.6 || 刪除 |

### B4. Herdr app 中審查者重開過後的 cleanup

審查者被重開過，而且空間或分頁中又有使用者自己加的東西時，cleanup 要關哪些分頁。保留 `test_happ_31`、`32`、`38`、`39`（一般 cleanup 與使用者分頁的基本情況）。

| 測試 ID | 驗證內容 | 秒數 | 決定 |
| --- | --- | --- | --- |
| `test_happ_cases.HappCases.test_happ_33` | 重開後的 cleanup 關閉含舊分頁的空間並移除舊 terminal | 2.9 || 刪除 |
| `test_happ_cases.HappCases.test_happ_34` | app 已不顯示的舊 terminal 仍從 herdr-core 移除 | 2.9 || 刪除 |
| `test_happ_cases.HappCases.test_happ_35` | 空間中有使用者分頁：舊分頁一併關閉、使用者分頁保留 | 3.2 || 刪除 |
| `test_happ_cases.HappCases.test_happ_36` | 另一個空間的舊分頁加使用者分頁：只關舊分頁 | 3.1 || 刪除 |
| `test_happ_cases.HappCases.test_happ_37` | 只有 loop 資源的舊空間被預覽並關閉 | 3.0 || 刪除 |

## 未列入

- 只檢查前一個測試結果的小測試（例如 `test_finish_19`–`22` 分項檢查同一個情境）：幾乎不花時間，合併也省不了準備步驟。
- 各 host 的基本開啟、路由、cleanup 與 handoff-set 測試：屬於常見路徑。

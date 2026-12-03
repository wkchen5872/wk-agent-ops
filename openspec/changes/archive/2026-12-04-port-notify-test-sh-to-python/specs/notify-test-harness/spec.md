## MODIFIED Requirements

### Requirement: notify 測試套件
notify 的自動化測試 SHALL 是 `scripts/notify/tests/` 下的 Python `unittest` 套件，以 `python3 -I -B -m unittest discover -s scripts/notify/tests` 執行，利用 `TELEGRAM_DRY_RUN=true`、假 curl 與暫存 HOME 驗證部署的通知 hook、安裝流程與 Pi extension（Node 無法執行 TypeScript 時標為 skip），無需真實 Telegram 連線。全部通過時 exit 0，有任何失敗時 exit 非 0。`tests/run_all.sh` SHALL 經由 `tests/test_notify.sh` 執行這個套件。

#### Scenario: 執行所有測試並顯示結果
- **WHEN** 執行 `python3 -I -B -m unittest discover -s scripts/notify/tests -v`
- **THEN** 每個測試案例顯示名稱與結果，失敗時顯示期望與實際內容，最後顯示總數

#### Scenario: 全部通過時 exit 0
- **WHEN** 所有測試案例通過
- **THEN** 指令 exit 0

#### Scenario: 有失敗時 exit 1
- **WHEN** 至少一個測試案例失敗
- **THEN** 指令 exit 非 0，`tests/run_all.sh` 將 notify 列為失敗


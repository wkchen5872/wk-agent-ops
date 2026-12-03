# Spec Delta

## MODIFIED Requirements

### Requirement: notify 測試套件
notify 的自動化測試 SHALL 是 `tests/notify/` 下的 Python `unittest` 套件，以 `python3 -I -B tests/notify/test_all.py` 執行全部測試（也可用 `python3 -I -B -m unittest discover -s tests/notify` 執行），利用 `TELEGRAM_DRY_RUN=true`、假 curl 與暫存 HOME 驗證部署的通知 hook、安裝流程與 Pi extension（Node 無法執行 TypeScript 時標為 skip），無需真實 Telegram 連線。全部通過時 exit 0，有任何失敗時 exit 非 0。`tests/run_all.sh` SHALL 直接執行 `tests/notify/test_all.py`；`scripts/notify/` 下 SHALL NOT 再有測試套件。

#### Scenario: 執行所有測試並顯示結果
- **WHEN** 執行 `python3 -I -B tests/notify/test_all.py`
- **THEN** 每個測試單元顯示名稱、耗時與結果（ok、skip 或 FAIL），失敗時顯示該單元的完整輸出，最後顯示總數

#### Scenario: unittest discover 仍可執行
- **WHEN** 執行 `python3 -I -B -m unittest discover -s tests/notify -v`
- **THEN** 跑出與 `test_all.py` 相同的測試案例，且載入 `test_all.py` 不會啟動第二次執行

#### Scenario: 全部通過時 exit 0
- **WHEN** 所有測試案例通過
- **THEN** 指令 exit 0

#### Scenario: 有失敗時 exit 1
- **WHEN** 至少一個測試案例失敗
- **THEN** 指令 exit 非 0，`tests/run_all.sh` 將 `notify/test_all.py` 列為失敗

#### Scenario: setup 選單執行同一套件
- **WHEN** 在 `setup.py update` 選單選擇第 7 項
- **THEN** 執行的是 `tests/notify/` 的測試套件

# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: hook.sh dry-run 模式`
- TO: `### Requirement: 通知 hook dry-run 模式`

## MODIFIED Requirements

### Requirement: test.sh — hook 行為測試腳本
`scripts/notify/telegram/test.sh` SHALL 提供自動化測試，利用 `TELEGRAM_DRY_RUN=true` 驗證部署的通知 hook 在各種情境下的輸出，無需真實 Telegram 連線。測試結果以 PASS / FAIL 顯示，所有 PASS 時 exit 0，有任何 FAIL 時 exit 1。

#### Scenario: 執行所有測試並顯示結果
- **WHEN** `bash scripts/notify/telegram/test.sh` 執行
- **THEN** 每個測試案例顯示 `✓ PASS: <name>` 或 `✗ FAIL: <name>` 及期望 vs 實際內容，最後顯示總結（N passed, M failed）

#### Scenario: 全部通過時 exit 0
- **WHEN** 所有測試案例通過
- **THEN** 腳本 exit 0

#### Scenario: 有失敗時 exit 1
- **WHEN** 至少一個測試案例失敗
- **THEN** 腳本 exit 1（方便 CI 整合）

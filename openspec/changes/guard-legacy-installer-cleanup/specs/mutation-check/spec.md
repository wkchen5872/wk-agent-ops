# Spec Delta

## MODIFIED Requirements

### Requirement: Legacy mutation skills 與人工紀錄採保守遷移
當安裝根目錄以下直到目標本身均無符號連結時，installer SHALL 精確移除自身曾安裝的 `mutation-setup` 與 `mutation-check` 目標目錄，但 MUST NOT 刪除其他 skills。既有 `.mutation-state` 中的人工 equivalent 或 deferred 理由 MUST 保留為 legacy record，除非使用者明確確認已轉存並要求清理。

#### Scenario: 重跑新版 installer
- **WHEN** 目標專案仍有 installer 產生的 legacy mutation skill 目錄，且其清理路徑均無符號連結
- **THEN** 只移除兩個 legacy 目錄，其他自有、第三方或使用者 skill 維持不變

#### Scenario: 目標專案有既有 mutation state
- **WHEN** migration 發現 `.mutation-state` 或 `openspec/.mutation-state`
- **THEN** installer 保留檔案並在文件中說明其 legacy 狀態，不自動刪除人工 decisions

#### Scenario: 舊 Skill 清理路徑含連結
- **WHEN** 任一 legacy mutation skill 的目標或祖先目錄是符號連結
- **THEN** installer 保留並回報該項與連結，其他一般路徑仍按原條件清理

# Proposal

## Why

重跑 installer 時，舊版清理步驟可能沿著專案內的符號連結刪除專案外資料，也可能把使用者保留的連結本身移除。[Issue #22](https://github.com/wkchen5872/wk-agent-ops/issues/22)

## What Changes

- 清理舊 agent、rule、mutation 與 entropy Skill、entropy 狀態檔及 GitHub identity 腳本時，逐項檢查安裝根目錄以下的路徑。遇到符號連結就保留並指出位置。
- 一般路徑維持原有清理條件；驗收包含混合路徑與重跑。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `install-profile-cli`：定義上述清理及空目錄移除的路徑條件。
- `mutation-check`：讓既有 legacy migration 要求與 installer 的連結保留條件一致。

## Impact

涉及 `scripts/skills/install.sh` 與 installer 行為測試。同步寫入（含 rsync）、第三方套件安裝以及其他退役項目的版本辨識規則維持原範圍。

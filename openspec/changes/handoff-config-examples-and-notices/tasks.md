## 1. Runtime：已不使用的設定與 `--config`

- [ ] 1.1 測試先行：`roles.yaml` 有最上層 `host` 時 `handoff-start` 不拒絕，角色開在啟動 Session 的宿主；保留 Red 輸出
- [ ] 1.2 `model.py`：新增「已不使用的設定」表（第一列為最上層 `host`，每列註明加入的版本）與回傳 `warn` 訊息的函式；`moved_settings_check` 不再拒絕最上層 `host`
- [ ] 1.3 測試先行：`handoff-doctor --config` 的五種情況（範例檔 `ok`、階段缺 `prompt`、兩個檔案各有問題、最上層 `host` 的 `warn`、與 change id 合用被拒絕）；保留 Red 輸出
- [ ] 1.4 `commands/doctor.py`：實作 `--config`（design D2），一般的 `handoff-doctor` 也列出同樣的 `warn`

## 2. 安裝程式

- [ ] 2.1 測試先行：三個範例檔每次覆寫到 `.agent-handoff/`，使用者的三個檔案不變；保留 Red 輸出
- [ ] 2.2 `install.sh`：寫入範例檔（design D1）
- [ ] 2.3 測試先行：設定需要修改時安裝完成並以結束碼 2 結束、只有 `warn` 時結束碼 0、runtime 不支援 `--config` 時略過；保留 Red 輸出
- [ ] 2.4 `install.sh`：執行 `handoff-doctor --config` 並轉述（design D4）；移除三段自行比對，刪除對應的測試

## 3. 文件與驗證

- [ ] 3.1 更新 `docs/agent-handoff/configure.md`、`scripts/handoff/README.md` 與 `README.md` 的安裝與升級說明；更新 `roles.example.yaml` 中「最上層 host 被拒絕」的註解；在 `docs/conventions.md` 記下移除設定的規則（先提醒一版再拒絕）
- [ ] 3.2 執行 `bash scripts/skills/install.sh`，確認 `installed_sync` 通過
- [ ] 3.3 執行 `bash tests/run_all.sh`

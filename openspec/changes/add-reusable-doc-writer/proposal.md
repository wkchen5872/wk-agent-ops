# Proposal

## Why

使用者希望在高推理強度的主對話中直接要求寫文件，無須記得切換模型或切回。每次另開寫手、重述來源及轉貼全文都會增加往返，應優先沿用同一個可用的寫手。

## What Changes

- 新增共用 `doc-writer` Skill 和專案 Writer 角色。一般撰寫與改稿自動優先委派，能在目前專案與工作樹安全接續時就重用，沒有可用 Writer 才建立。
- Writer 直接完成授權範圍內的文件與檢查，回報摘要與待確認處。主 Agent 保留判斷及關鍵驗收，少量局部修正可直接完成。
- 原生支援時由 Skill 暫時使用 medium effort。模型可以不變，能力缺失不妨礙寫作，使用者不用手動切換。
- 驗收涵蓋首次建立、接續改稿、無法重用、禁止遞迴、指定直接寫、工具降級及原有 `doc-updater` 的分流。

## Capabilities

### New Capabilities

- `doc-writer`：跨工具的文件委派、接續、原生 effort 補強及交付。

### Modified Capabilities

無。沿用既有文件規範、安裝契約及依已提交變更同步文件的流程。

## Impact

影響 common 範本中的受管協議、Skill、Claude Code 與 Codex 角色、Antigravity 寫作指引，以及安裝副本、驗收案例和使用文件。沿用現有 installer 與原生 Agent 能力，不新增常駐服務、Hook、外部相依或跨 Session 的共享識別碼。

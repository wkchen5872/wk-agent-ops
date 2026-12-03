# Proposal

## Why

交接迴圈的角色目前只能用 Claude Code、Codex 或 Pi 執行。herdr 與 Herdr 桌面 app 已經可以啟動 Antigravity CLI（`agy`），
`hc send` 也實測能傳訊給它，所以 Antigravity 欠缺的只有 handoff 這一側：角色範本無法指定 Antigravity，
agent 停下時也不會觸發 `handoff-route`。

## What Changes

- 新增 harness `agy`（Antigravity CLI）：`roles.yaml` 的角色範本可以寫 `harness: agy`，以 `agy --model <model> --effort <effort>`
  啟動，`--impl`／`--review` override 也接受 `agy:<model>:<effort>`。harness 名稱與執行檔同名，和 `claude`、`codex`、`pi` 一致。
- Antigravity 角色只能開在 `herdr` 或 `herdr-app` host。範本寫 `xirp`（包含未設定 host 而使用預設值）時，範本檢查失敗，
  不開任何 session，因為 Xirp 無法啟動 Antigravity。
- 觸發：installer 把 `handoff-route` 登記為 Antigravity 的 Stop hook（`~/.gemini/config/hooks.json`，具名群組），可重複執行。
- `handoff-route` 讀得懂 Antigravity 的 hook 輸入：session 用 `conversationId`；背景工作還沒結束（`fullyIdle: false`）時觸發的 Stop
  不派送也不標記；第一次派送只由交件者本人（以 herdr pane 或 Herdr app terminal 辨識）的 Stop 觸發；
  routing log 記錄可歸屬的 Stop 回報的 `modelName`。實測結果見 design。
- `handoff-doctor` 對 Antigravity 角色檢查：`agy` 指令存在、Stop hook 已登記、host 不是 `xirp`；herdr 角色的 integration 檢查對應 herdr 的 `antigravity-cli`。
- 文件：`docs/agent-handoff/` 的設定與 host 說明、`roles.example.yaml` 的範例、`scripts/handoff/README.md`。

不在範圍內：在 Xirp 上執行 Antigravity；修改 `scripts/trailer` 等署名腳本（未知工具名稱原樣輸出，已可運作）。

驗收條件：

- `implement` 範本設為 `harness: agy`、`host: herdr-app` 時，`handoff-start` 在 Herdr app 開出執行 `agy` 的實作者 tab，
  並送出 prompt；實作者寫完交件單停下後，hook 開啟審查者並送出審查 prompt。
- Antigravity 的背景工作還在執行時觸發的 Stop，不派送也不標記交件單。
- 以 `--review agy:<model>:<effort>` 把 Codex 審查者換成 Antigravity 時，`loop.yaml` 的 prompt 由 `$<skill>` 改為 `/<skill>`。
- 角色範本為 `harness: agy` 且 host 是 `xirp` 時，`handoff-doctor` 與 `handoff-start` 回報 `fail`，不開任何 session。
- 未登記 Antigravity Stop hook 時，`handoff-doctor` 回報 `fail harness` 並提示執行 `scripts/handoff/install.sh`。
- 原本沒有登記時，installer 重跑後恰有一個登記；已有登記（包括改名的群組或多筆）時檔案不變；其他群組的 JSON 值不變。
- 既有的 Claude Code、Codex、Pi 迴圈行為不變，既有測試全部通過。

支援的 AI CLI：Claude Code、Codex（Stop hook，不變）、Pi（觸發器不變），新增 Antigravity CLI（Stop hook）。

## Capabilities

### New Capabilities

- `agent-handoff-antigravity`：Antigravity 角色的範本規則、可用的 host、Stop hook 的觸發與略過條件，以及 doctor 檢查。

### Modified Capabilities

- `agent-handoff-routing`：Stop hook 觸發來源與 installer 的登記對象加入 Antigravity；未閒置的 Stop 不派送；可歸屬的 Stop 的模型與 session 可來自 hook 輸入。
- `agent-crew-launcher`：合法 harness 加入 `agy`（未知 harness 的錯誤訊息列出四個值），override 換成 Antigravity 時 skill 呼叫改為 `/<skill>`。

## Impact

- 程式：`scripts/handoff/handoff_runtime/harness.py`（新增 `Agy` harness、override 格式、herdr integration 名稱）、`hosts/herdr.py`
  （integration 檢查改用 harness 宣告的名稱）、`commands/route.py`（讀取 Antigravity hook 輸入、略過條件與模型）、
  `scripts/handoff/install.sh`（登記 Stop hook）、`commands/start.py`／`commands/role.py` 的 `--help`。bash shim 不變。
- 測試：`tests/handoff/unit/test_harness.py`、route 的離線測試，以及 `tests/handoff/fakes/` 新增假的 `agy`。
- 文件：`docs/agent-handoff/configure.md`、`docs/agent-handoff/hosts.md`、`docs/agent-handoff/README.md`、`scripts/handoff/README.md`、
  `template/common/skills/agent-handoff/roles.example.yaml`。
- 外部依賴：Antigravity CLI（選用，只有 `harness: agy` 需要）。實測版本為 `agy` 1.5.22。

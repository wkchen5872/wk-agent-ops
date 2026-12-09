## Why

交接迴圈給角色的任務文字現在寫死在 runtime：`prompts.py` 有六段內建任務（實作、審查、收尾、設計審查、任務迴圈的實作與審查），`commands/route.py` 另有六段第二輪起的訊息，`workflows.py` 還內建三個 workflow。專案的 `workflows.yaml` 只能改掉其中一部分，第二輪起的訊息完全改不到。使用者要在自己的 repo 定義角色與流程時，做什麼事、用哪個 Skill 都被程式決定了。

這是三個依序 change 的第二個。第一個（`unify-handoff-record-status`）已把交件單改成單一 `status`。這個 change 把任務文字全部移到設定檔，第三個才放寬階段的名稱與數量。

## What Changes

- 每個階段的 `prompt` 必填，只寫這個階段要做的主要工作。每一輪都送同一段，第一輪與之後各輪不再是兩套文字。
- 用哪個 Skill、從什麼角度做事，寫在角色的 `instructions`。範例的 `engineer`、`reviewer`、`closer`、`design_review` 補上對應內容。
- 每則交給角色的訊息由三段組成：階段的 `prompt`、角色的 `instructions`、runtime 固定加上的結尾。結尾只說明如何寫這個階段的交件單，以及角色啟動時的工具與 model。
- 新增佔位符 `{record}`：這次交過來的交件單的絕對路徑。角色自己去讀它的 `note` 與報告。
- **BREAKING** runtime 不再內建 workflow 與任務文字。`.agent-handoff/workflows.yaml` 不存在時 `handoff-start` 拒絕啟動。
- **BREAKING** 階段沒寫 `prompt` 時拒絕啟動，指出 workflow 與階段。runtime 不補文字。
- 專案安裝程式在 `workflows.yaml` 不存在時，從範例複製一份，做法與 `roles.yaml` 相同。已存在的檔案不修改。
- 設計審查迴圈：審查階段與由 starter 擔任的實作階段都寫 `prompt`。審查退回時，作者收到的是實作階段的 `prompt`。
- 任務迴圈：`workflows.yaml` 新增頂層鍵 `task_default`，指定 `handoff-start --name` 預設使用的 workflow。範例新增 `task-review-flow` 與角色 `task_engineer`、`task_reviewer`。
- **BREAKING** 不再把 prompt 開頭的 Skill 呼叫（`/skill`、`$skill`、`/skill:name`）換成角色所用工具的寫法。prompt 與 instructions 照原文送出；範例用文字說明要用的 Skill。換工具時 Session 名稱仍會跟著換。
- 專案安裝程式新增兩個警告：已安裝的 runtime 仍內建 workflow（太舊）；既有的 `workflows.yaml` 有階段沒寫 `prompt`。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `agent-handoff-workflows`：workflow 只從專案的 `workflows.yaml` 讀取；每個階段必填 `prompt`；訊息的組成；`task_default`；安裝程式建立 `workflows.yaml`。
- `agent-handoff-routing`：每一輪交給角色的訊息都是該階段的訊息，不再有另一套後續訊息。
- `agent-handoff-design-loop`：設計審查的任務文字來自 workflow 與角色；作者的修正請求來自實作階段的 `prompt`。
- `agent-handoff-task-loop`：任務迴圈使用 `task_default` 指定的 workflow；任務文字來自該 workflow。
- `agent-handoff-antigravity`：override 成 Antigravity 時不再改寫 prompt 的 Skill 呼叫。
- `agent-crew-launcher`：換工具時只換 Session 名稱；範例角色的提交規則移到 `instructions`；角色不得設定 `prompt` 的訊息不再提內建任務。

## Impact

- Runtime：`scripts/handoff/handoff_runtime/` 的 `prompts.py`、`workflows.py`、`launch.py`、`commands/route.py`、`commands/start.py`、`commands/design.py`、`commands/finish.py`、`commands/doctor.py`、`commands/role.py`。
- Skill 範本：`template/common/skills/agent-handoff/` 的 `workflows.example.yaml`、`roles.example.yaml`、`SKILL.md`，以及安裝後的兩份副本。
- 專案安裝程式：`scripts/skills/install.sh`（建立 `workflows.yaml`、兩個警告）。
- 測試：`tests/handoff/` 的測試環境要放入 `workflows.yaml`；`tests/installer/` 新增安裝與警告的測試。
- 文件：`docs/agent-handoff/configure.md`、`docs/agent-handoff/README.md`、`scripts/handoff/README.md`、`AGENTS.md`。
- 升級：runtime 與專案 Skill 必須一起升級。既有的 `workflows.yaml` 要手動補上每個階段的 `prompt`，既有的 `roles.yaml` 要手動把「用哪個 Skill」寫進 `instructions`。進行中的迴圈先完成或清理再升級。

## 驗收條件

1. 沒有 `workflows.yaml` 的 repo 執行 `handoff-start add-export`：結束碼非零，訊息指出缺少的檔案與範例檔，沒有開啟任何 Session。
2. 專案安裝程式在沒有 `workflows.yaml` 的 repo 執行後，該檔存在且內容與範例相同；再執行一次，使用者修改過的內容不變。
3. 某階段沒寫 `prompt` 的 workflow：`handoff-start` 與 `handoff-doctor` 都以同一則訊息拒絕，指出 workflow 與階段。
4. 階段的 `prompt` 寫 `Round {round} of {change}, record {record}` 時，審查者第 1 輪與第 2 輪收到的訊息都以這段文字開頭，輪次與交件單路徑是當輪的值。
5. 每則交給角色的訊息都含有 runtime 的 `handoff-write` 絕對路徑、`--change <id>` 與 `--role <階段>`。
6. runtime 的程式碼不含任何任務文字或 workflow 定義；`prompts.py` 的 `STAGE_PROMPTS` 與 `workflows.py` 的 `BUILTIN` 已刪除。
7. 用範例檔實際跑完一次 `coding-auto-flow`（第一輪審查退回）、一次 `design-review-flow` 與一次任務迴圈，各角色都使用了預期的 Skill 並寫出交件單。

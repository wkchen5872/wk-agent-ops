# Coverage: test.sh → Python

`testsh-baseline.txt` 是刪除前 `bash scripts/notify/telegram/test.sh </dev/null` 的完整輸出（Node v26.10.0，
支援 type stripping；224/224 通過，含 10 筆 `PI-EXT-*`）。下表依基準順序逐列對應：完整描述、方法 ID
（`模組.類別.方法`）、原本的 helper，以及非字面樣式與 jq filter 的改寫。

共用 helper 在 `scripts/notify/tests/shellcases.py`：

- `grep(text, pattern, fixed=, extended=, line=)`：逐行比對，回傳符合的列。預設是 BRE，以 `bre()` 翻譯：`\|`、`\(`、`\)`
  成為 `|`、`(`、`)`，`.`、`*`、`[...]`、開頭 `^`、結尾 `$` 保留語意，其餘字元（含 `+ ? { } | ( )`）跳脫成字面。
  `fixed` 對應 `-F`，`extended` 對應 `-E`，`line` 對應 `-x`。
- `assertGrep`／`assertNotGrep` 對應 `run_test`／`run_test_absent`；`run_test_empty` 寫成 `assertEqual("", output)`；
  `run_test_exact` 以 `dry_run=False` 執行後 `assertEqual`。
- `run_cmd`／`hook`：與 test.sh 相同，HOME 為共用的暫存 default-home，加上 `TELEGRAM_DRY_RUN=true`，丟棄 stderr，
  去掉 stdout 結尾換行；`clean=True` 對應 `env -i PATH=...`。環境另外去掉 `TELEGRAM_`、`NOTIFY_`、宿主等前綴的變數
  （沿用 `test_harness_cases.py` 的做法），不讀開發者的設定。
- `notify_setup`、`notify_registry`、`hook_layout`：同名搬過來，`notify_setup` 一樣把不建 venv 的假 `python3` 放在
  PATH 最前面。`notify_setup` 與 `notify_registry` 都以該類別的暫存 git repo 為工作目錄，repo 層級的設定
  （Copilot）只來自 fixture，不讀呼叫端的 checkout。
- `jq_empty`：jq `// empty` 丟棄的值，只有缺欄位、null 與 false；0、空字串與純空白字串保留。
- `jq_c`（`jq -c`）、`jq_r`（`jq -r`：字串原樣，null 為 `null`）、`jq_join`（`join` 的元素：null 為空字串）、
  `objects`（`.. | objects`）、`line`（`sed -n Np`）、`sized`（`[[ -s ]]`）、`has`（`grep -qF`）。

依步驟順序累積狀態的情境（註冊、生命週期、送出紀錄、argv、Pi 安裝），在類別的 `setUpClass` 依 test.sh 的順序執行
一次並記下每個斷言當時的值，各測試方法再各自斷言。

## 因果檢查

每個新測試檔各做一次：暫時改壞受測條件，確認對應測試失敗，再還原（`git diff` 為空）。

| 測試檔 | 暫時的改動 | 失敗的測試 |
|---|---|---|
| `test_template_cases.py` | `telegram/templates/completion.md`：'🤖 {tool}{model_suffix}' -> '🤖 {tool}' | `test_model_tpl_01` |
| `test_model_cases.py` | `notify_runtime/model.py`：'model)[:64]' -> 'model)[:63]' | `test_model_22` |
| `test_lifecycle_cases.py` | `notify_runtime/cli.py`：'print(f"授權延遲：{' -> 'print(f"授權延遲 {' | `test_life_status_03` |
| `test_hook_event_cases.py` | `telegram/events.tsv`：'stopped→tab→terminal step' -> 'stopped→tab→terminal stop' | `test_agy_reason_13` |
| `test_delivery_cases.py` | `notify_runtime/authwait.py`：'now - wait.notified >= rearm' -> 'now - wait.notified > rearm' | `test_rearm_01` |
| `test_argv_cases.py` | `notify_runtime/telegram.py`：'"parse_mode=Markdown"' -> '"parse_mode=MarkdownV2"' | `test_sec_argv_03` |
| `test_handoff_cases.py` | `telegram/templates/handoff-implement.md`：'**實作完成**' -> '**實作結束**' | `test_ho_sw_01`, `test_ho_sw_02`, `test_ho_sw_04`, `test_ho_tpl_01` |
| `test_registry_cases.py` | `notify_runtime/hosts.py`：'"Telegram 完成通知"' -> '"Telegram 完成"' | `test_reg_codex_name_01`, `test_reg_codex_name_05` |
| `test_pi_event_cases.py` | `telegram/events.tsv`：'pi-stop:completed→tab→completion→tab→completion' -> 'pi-stop:completed→tab→none→tab→-' | `test_pi_evt_01`, `test_pi_sw_07` |
| `test_pi_extension_cases.py` | `pi/ai-notify.ts`：'// managed by wk-agent-ops ai-notify' -> '// managed by someone' | `test_pi_reg_01`, `test_pi_reg_08`, `test_pi_reg_11`, `test_pi_status_01` |

<!-- rows -->

| # | 完整描述 | 方法 ID | 原 helper | 備註 |
|---|---|---|---|---|
| 1 | BUG-03: GEMINI_PROJECT_DIR is ignored | test_hook_event_cases.HookFallbackTests.test_bug_01 | run_test_absent |  |
| 2 | BUG-03: missing payload and Claude path falls back to PWD | test_hook_event_cases.HookFallbackTests.test_bug_02 | run_test | 樣式為 `basename "$PWD"`，Python 取 `PWD`（否則 cwd）的 basename |
| 3 | BUG-03: missing explicit tool name stays generic | test_hook_event_cases.HookFallbackTests.test_bug_03 | run_test |  |
| 4 | TPL-01: placeholder is replaced | test_template_cases.TemplateTests.test_tpl_01 | assert_equal |  |
| 5 | TPL-02: values are escaped for Telegram Markdown | test_template_cases.TemplateTests.test_tpl_02 | assert_equal |  |
| 6 | TPL-03: a line holding only empty placeholders is removed | test_template_cases.TemplateTests.test_tpl_03 | assert_equal |  |
| 7 | TPL-03: a line with text around an empty value is kept | test_template_cases.TemplateTests.test_tpl_04 | assert_equal |  |
| 8 | TPL-04: unknown placeholder is left unchanged | test_template_cases.TemplateTests.test_tpl_05 | assert_equal |  |
| 9 | TPL-04: a value is not substituted again | test_template_cases.TemplateTests.test_tpl_06 | assert_equal |  |
| 10 | TPL-05: shell syntax is delivered literally | test_template_cases.TemplateTests.test_tpl_07 | assert_equal |  |
| 11 | TPL-05: template content is never executed | test_template_cases.TemplateTests.test_tpl_08 | assert_equal |  |
| 12 | TPL-06: built-in template completion exists | test_template_cases.TemplateTests.test_tpl_09 | assert_equal |  |
| 13 | TPL-06: built-in template stopped exists | test_template_cases.TemplateTests.test_tpl_10 | assert_equal |  |
| 14 | TPL-06: built-in template question exists | test_template_cases.TemplateTests.test_tpl_11 | assert_equal |  |
| 15 | TPL-06: built-in template action-required exists | test_template_cases.TemplateTests.test_tpl_12 | assert_equal |  |
| 16 | TPL-06: built-in template generic exists | test_template_cases.TemplateTests.test_tpl_13 | assert_equal |  |
| 17 | TABLE-01: repository ships the event table | test_template_cases.EventTableTests.test_table_01 | assert_equal |  |
| 18 | TABLE-02: a known event resolves its template through the table | test_template_cases.EventTableTests.test_table_02 | run_test |  |
| 19 | TABLE-02: the table category drives the switch | test_template_cases.EventTableTests.test_table_03 | run_test_empty |  |
| 20 | TABLE-03: a new kind needs only a table row and a template | test_template_cases.EventTableTests.test_table_04 | run_test |  |
| 21 | TABLE-03: the new kind follows its category switch | test_template_cases.EventTableTests.test_table_05 | run_test_empty |  |
| 22 | TABLE-04: an event absent from the table keeps the generic message | test_template_cases.EventTableTests.test_table_06 | run_test |  |
| 23 | CLAUDE-TYPE-01: idle_prompt is sent at once as waiting for response | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_01 | run_test | BRE 為類型中每個 `_` 換成 `\\_`（Bash 3.2 展開 `${CLAUDE_TYPE//_/\\\\_}`，例如 `Claude says idle\\_prompt`）→ `bre()`：`\\` 是字面反斜線，對應輸出中 Markdown 跳脫的 `idle\_prompt` |
| 24 | CLAUDE-TYPE-01: idle_prompt follows the user-input switch | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_02 | run_test_empty |  |
| 25 | CLAUDE-TYPE-01: agent_needs_input is sent at once as waiting for response | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_03 | run_test | BRE 為類型中每個 `_` 換成 `\\_`（Bash 3.2 展開 `${CLAUDE_TYPE//_/\\\\_}`，例如 `Claude says idle\\_prompt`）→ `bre()`：`\\` 是字面反斜線，對應輸出中 Markdown 跳脫的 `idle\_prompt` |
| 26 | CLAUDE-TYPE-01: agent_needs_input follows the user-input switch | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_04 | run_test_empty |  |
| 27 | CLAUDE-TYPE-01: elicitation_dialog is sent at once as waiting for response | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_05 | run_test | BRE 為類型中每個 `_` 換成 `\\_`（Bash 3.2 展開 `${CLAUDE_TYPE//_/\\\\_}`，例如 `Claude says idle\\_prompt`）→ `bre()`：`\\` 是字面反斜線，對應輸出中 Markdown 跳脫的 `idle\_prompt` |
| 28 | CLAUDE-TYPE-01: elicitation_dialog follows the user-input switch | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_06 | run_test_empty |  |
| 29 | CLAUDE-TYPE-01: elicitation_url_dialog is sent at once as waiting for response | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_07 | run_test | BRE 為類型中每個 `_` 換成 `\\_`（Bash 3.2 展開 `${CLAUDE_TYPE//_/\\\\_}`，例如 `Claude says idle\\_prompt`）→ `bre()`：`\\` 是字面反斜線，對應輸出中 Markdown 跳脫的 `idle\_prompt` |
| 30 | CLAUDE-TYPE-01: elicitation_url_dialog follows the user-input switch | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_08 | run_test_empty |  |
| 31 | CLAUDE-TYPE-02: a notification without a type is waiting for response | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_09 | run_test |  |
| 32 | CLAUDE-TYPE-02: untyped notification with NOTIFY_ACTION_REQUIRED=true in the environment is still sent | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_10 | assert_equal | `grep -q 'Claude says untyped'` → `grep()` 字面 |
| 33 | CLAUDE-TYPE-03: informational auth_success is not sent | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_11 | run_test_empty |  |
| 34 | CLAUDE-TYPE-03: informational agent_completed is not sent | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_12 | run_test_empty |  |
| 35 | CLAUDE-TYPE-03: informational quota_auto_resume_scheduled is not sent | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_13 | run_test_empty |  |
| 36 | CLAUDE-TYPE-03: informational plugin_notification is not sent | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_14 | run_test_empty |  |
| 37 | CLAUDE-TYPE-04: permission_prompt follows the authorization switch | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_15 | run_test_empty |  |
| 38 | CLAUDE-TYPE-04: permission_prompt is an authorization notice | test_hook_event_cases.ClaudeNotificationTypeTests.test_claude_type_16 | run_test |  |
| 39 | AGY-REASON-01: NO_TOOL_CALL with fullyIdle is Task Complete | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_01 | run_test |  |
| 40 | AGY-REASON-01: no_tool_call with fullyIdle is Task Complete | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_02 | run_test |  |
| 41 | AGY-REASON-01: model_stop with fullyIdle is Task Complete | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_03 | run_test |  |
| 42 | AGY-REASON-01: MODEL_STOP with fullyIdle is Task Complete | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_04 | run_test |  |
| 43 | AGY-REASON-02: NO_TOOL_CALL while background work runs sends nothing | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_05 | run_test_empty |  |
| 44 | AGY-REASON-03: USER_CANCELED sends nothing | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_06 | run_test_empty |  |
| 45 | AGY-REASON-03: user_canceled sends nothing | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_07 | run_test_empty |  |
| 46 | AGY-REASON-03: a cancelled stop still lets Antigravity stop | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_08 | run_test_exact |  |
| 47 | AGY-REASON-04: ERROR is Task Stopped with its fixed label | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_09 | assert_equal | `grep -q` ×3 字面、`grep -qF "<label> #"` → `grep(fixed=True)` |
| 48 | AGY-REASON-04: MAX_INVOCATIONS is Task Stopped with its fixed label | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_10 | assert_equal | `grep -q` ×3 字面、`grep -qF "<label> #"` → `grep(fixed=True)` |
| 49 | AGY-REASON-04: MAX_TOKEN_BUDGET_EXCEEDED is Task Stopped with its fixed label | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_11 | assert_equal | `grep -q` ×3 字面、`grep -qF "<label> #"` → `grep(fixed=True)` |
| 50 | AGY-REASON-04: MAX_FORCED_INVOCATIONS is Task Stopped with its fixed label | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_12 | assert_equal | `grep -q` ×3 字面、`grep -qF "<label> #"` → `grep(fixed=True)` |
| 51 | AGY-REASON-04: TERMINAL_STEP_TYPE is Task Stopped with its fixed label | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_13 | assert_equal | `grep -q` ×3 字面、`grep -qF "<label> #"` → `grep(fixed=True)` |
| 52 | AGY-REASON-04: SOMETHING_NEW is Task Stopped with its fixed label | test_hook_event_cases.AntigravityReasonTests.test_agy_reason_14 | assert_equal | `grep -q` ×3 字面、`grep -qF "<label> #"` → `grep(fixed=True)` |
| 53 | REARM-01: a signal exactly at the interval begins a new wait | test_delivery_cases.RearmTests.test_rearm_01 | assert_equal |  |
| 54 | REARM-01: a signal one second short is merged | test_delivery_cases.RearmTests.test_rearm_02 | assert_equal |  |
| 55 | REARM-02: a wait not yet notified never re-arms | test_delivery_cases.RearmTests.test_rearm_03 | assert_equal |  |
| 56 | REG-CODEX-01: Stop registered once | test_registry_cases.CodexRegistryTests.test_reg_codex_01 | assert_equal | jq `[.. &#124; objects &#124; .command? // empty &#124; select(startswith($prefix))] &#124; length` → `objects()` 中 `jq_empty()` 不丟棄（只丟缺欄位、null、false；0、空字串、純空白保留）且以 prefix 開頭的筆數；非字串 command 與 jq 一樣出錯 |
| 57 | REG-CODEX-01: PermissionRequest registered once | test_registry_cases.CodexRegistryTests.test_reg_codex_02 | assert_equal | jq `[.. &#124; objects &#124; .command? // empty &#124; select(startswith($prefix))] &#124; length` → `objects()` 中 `jq_empty()` 不丟棄（只丟缺欄位、null、false；0、空字串、純空白保留）且以 prefix 開頭的筆數；非字串 command 與 jq 一樣出錯 |
| 58 | REG-CODEX-01: unrelated JSON preserved | test_registry_cases.CodexRegistryTests.test_reg_codex_03 | assert_equal | jq -r `.unrelated.keep` → `jq_r(data['unrelated']['keep'])` |
| 59 | REG-CODEX-01: owned hooks removed | test_registry_cases.CodexRegistryTests.test_reg_codex_04 | assert_equal | jq `[.. &#124; objects &#124; .command? // empty &#124; select(contains(hook))] &#124; length` → `jq_empty()` 不丟棄的 command 中以 Python `in` 計含 hook 的筆數。只處理字串 command（子字串比對，與 jq `contains` 相同）；數字與 true 時 `in` 出錯，與 jq 相同。command 為陣列或物件屬於損壞的設定檔，fixture 中不存在，依 Work Item D-008 不在範圍：此時 `in` 會改做元素或鍵的比對，而 jq 會出錯 |
| 60 | REG-CODEX-01: unrelated hook survives unregister | test_registry_cases.CodexRegistryTests.test_reg_codex_05 | assert_equal | jq -r `.hooks.Stop[0].hooks[0].command` |
| 61 | REG-CODEX-NAME: new Stop is named | test_registry_cases.CodexNameTests.test_reg_codex_name_01 | assert_equal | jq -r `[.hooks.E[]?.hooks[]? &#124; select(.command == $cmd) &#124; .statusMessage] &#124; join("&#124;")` → `name_of()`；null 以空字串加入（jq join） |
| 62 | REG-CODEX-NAME: new PermissionRequest is named | test_registry_cases.CodexNameTests.test_reg_codex_name_02 | assert_equal | jq -r `[.hooks.E[]?.hooks[]? &#124; select(.command == $cmd) &#124; .statusMessage] &#124; join("&#124;")` → `name_of()`；null 以空字串加入（jq join） |
| 63 | REG-CODEX-NAME: new question PreToolUse is named | test_registry_cases.CodexNameTests.test_reg_codex_name_03 | assert_equal | jq -r `[.hooks.E[]?.hooks[]? &#124; select(.command == $cmd) &#124; .statusMessage] &#124; join("&#124;")` → `name_of()`；null 以空字串加入（jq join） |
| 64 | REG-CODEX-NAME: new async PostToolUse is named | test_registry_cases.CodexNameTests.test_reg_codex_name_04 | assert_equal | jq -r `[.hooks.E[]?.hooks[]? &#124; select(.command == $cmd) &#124; .statusMessage] &#124; join("&#124;")` → `name_of()`；null 以空字串加入（jq join） |
| 65 | REG-CODEX-NAME: absent Stop name is filled | test_registry_cases.CodexNameTests.test_reg_codex_name_05 | assert_equal | jq -r `[.hooks.E[]?.hooks[]? &#124; select(.command == $cmd) &#124; .statusMessage] &#124; join("&#124;")` → `name_of()`；null 以空字串加入（jq join） |
| 66 | REG-CODEX-NAME: null PermissionRequest name is filled | test_registry_cases.CodexNameTests.test_reg_codex_name_06 | assert_equal | jq -r `[.hooks.E[]?.hooks[]? &#124; select(.command == $cmd) &#124; .statusMessage] &#124; join("&#124;")` → `name_of()`；null 以空字串加入（jq join） |
| 67 | REG-CODEX-NAME: empty PreToolUse name is filled | test_registry_cases.CodexNameTests.test_reg_codex_name_07 | assert_equal | jq -r `[.hooks.E[]?.hooks[]? &#124; select(.command == $cmd) &#124; .statusMessage] &#124; join("&#124;")` → `name_of()`；null 以空字串加入（jq join） |
| 68 | REG-CODEX-NAME: whitespace PostToolUse name is filled | test_registry_cases.CodexNameTests.test_reg_codex_name_08 | assert_equal | jq -r `[.hooks.E[]?.hooks[]? &#124; select(.command == $cmd) &#124; .statusMessage] &#124; join("&#124;")` → `name_of()`；null 以空字串加入（jq join） |
| 69 | REG-CODEX-NAME: each owned handler stays single | test_registry_cases.CodexNameTests.test_reg_codex_name_09 | assert_equal | jq `[... &#124; select(.command == $cmd)] &#124; length` → `count_of()` |
| 70 | REG-CODEX-NAME: third-party name in the same group is kept | test_registry_cases.CodexNameTests.test_reg_codex_name_10 | assert_equal | jq -r `[.hooks.E[]?.hooks[]? &#124; select(.command == $cmd) &#124; .statusMessage] &#124; join("&#124;")` → `name_of()`；null 以空字串加入（jq join） |
| 71 | REG-CODEX-NAME: only statusMessage changed | test_registry_cases.CodexNameTests.test_reg_codex_name_11 | assert_equal | jq -S `walk(... del(.statusMessage))` → `without_names()` 後以 sort_keys JSON 比較 |
| 72 | REG-CODEX-NAME: rerun leaves JSON unchanged | test_registry_cases.CodexNameTests.test_reg_codex_name_12 | assert_equal | jq -S `.` → `json.dumps(sort_keys=True)` |
| 73 | REG-CODEX-NAME: custom name survives repeated registration | test_registry_cases.CodexNameTests.test_reg_codex_name_13 | assert_equal | jq -r `[.hooks.E[]?.hooks[]? &#124; select(.command == $cmd) &#124; .statusMessage] &#124; join("&#124;")` → `name_of()`；null 以空字串加入（jq join） |
| 74 | REG-CODEX-NAME: custom-named handler is not duplicated | test_registry_cases.CodexNameTests.test_reg_codex_name_14 | assert_equal | jq `[... &#124; select(.command == $cmd)] &#124; length` → `count_of()` |
| 75 | REG-AGY-01: named Stop registered once | test_registry_cases.AntigravityRegistryTests.test_reg_agy_01 | assert_equal | jq `.["telegram-notify"].Stop &#124; length` |
| 76 | REG-AGY-01: unrelated named hook preserved | test_registry_cases.AntigravityRegistryTests.test_reg_agy_02 | assert_equal | jq -r `.["other-hook"].Stop[0].command` |
| 77 | REG-AGY-01: owned named hook removed | test_registry_cases.AntigravityRegistryTests.test_reg_agy_03 | assert_equal | jq `has(...)` → `in`，輸出 true/false |
| 78 | REG-AGY-01: unrelated named hook survives unregister | test_registry_cases.AntigravityRegistryTests.test_reg_agy_04 | assert_equal | jq `has(...)` → `in`，輸出 true/false |
| 79 | REG-AGY-02: existing status line remains unchanged | test_registry_cases.AntigravityRegistryTests.test_reg_agy_05 | assert_equal | jq -r `.statusLine.command` |
| 80 | REG-AGY-02: owned status line registered | test_registry_cases.AntigravityRegistryTests.test_reg_agy_06 | assert_equal | jq -r `.statusLine.command` |
| 81 | REG-AGY-02: owned status line removed | test_registry_cases.AntigravityRegistryTests.test_reg_agy_07 | assert_equal | jq `has("statusLine")` |
| 82 | REG-AGY-02: unrelated settings preserved | test_registry_cases.AntigravityRegistryTests.test_reg_agy_08 | assert_equal | jq -r `.theme` |
| 83 | LIFE-STATUS-01: provider coverage is reported | test_lifecycle_cases.StatusAndUninstallTests.test_life_status_01 | inline grep -q (if/else) | 三個 `grep -q` 字面樣式皆須符合 |
| 84 | LIFE-STATUS-01: status does not expose credentials | test_lifecycle_cases.StatusAndUninstallTests.test_life_status_02 | inline grep -q (if/else) |  |
| 85 | LIFE-UNINSTALL-01: owned Antigravity state removed | test_lifecycle_cases.StatusAndUninstallTests.test_life_uninstall_01 | assert_equal |  |
| 86 | LIFE-UNINSTALL-01: unrelated state preserved | test_lifecycle_cases.StatusAndUninstallTests.test_life_uninstall_02 | assert_equal |  |
| 87 | LIFE-UPDATE-02: fix-hooks preserves a conflicting status line | test_lifecycle_cases.FixHooksTests.test_life_update_01 | assert_equal | jq -r `.statusLine.command`（缺欄位為 `null`）→ `jq_r()` |
| 88 | LIFE-UPDATE-02: fix-hooks retries automatic approval observation | test_lifecycle_cases.FixHooksTests.test_life_update_02 | assert_equal | jq -r `.statusLine.command // empty` → `jq_empty()`（缺欄位、null、false）為空字串，其餘含 0、空字串、純空白以 `jq_r()` 輸出 |
| 89 | LIFE-UPDATE-03: fix-hooks restores the four default Codex names | test_lifecycle_cases.FixHooksTests.test_life_update_03 | assert_equal | jq -r 四個事件各 `[.[]?.hooks[]? &#124; select(.command &#124; startswith($p)) &#124; .statusMessage] &#124; join(",")`，再 `join("&#124;")` |
| 90 | LIFE-UPDATE-03: fix-hooks keeps third-party Codex hooks | test_lifecycle_cases.FixHooksTests.test_life_update_04 | assert_equal | jq -r `"\([.. &#124; objects &#124; select(.command? == "other-stop") &#124; .statusMessage] &#124; join(",")) \(.keep)"` |
| 91 | LIFE-UPDATE-03: fix-hooks leaves Codex trust state alone | test_lifecycle_cases.FixHooksTests.test_life_update_05 | assert_equal |  |
| 92 | LIFE-TPL-01: update deploys built-in templates, table, and renderer | test_lifecycle_cases.DeployedTemplateTests.test_life_tpl_01 | assert_equal |  |
| 93 | LIFE-TPL-01: update leaves user templates byte-identical | test_lifecycle_cases.DeployedTemplateTests.test_life_tpl_02 | assert_equal | `ls -lT` + `cat` 的 shasum → 每個項目的 (名稱, mode, nlink, uid, gid, size, mtime) 與三個檔案內容的 sha1 |
| 94 | LIFE-TPL-01: update deploys the delayed-authorization library | test_lifecycle_cases.DeployedTemplateTests.test_life_tpl_03 | assert_equal |  |
| 95 | LIFE-TPL-01: rerunning the update leaves exactly the built-in template set | test_lifecycle_cases.DeployedTemplateTests.test_life_tpl_04 | assert_equal | 兩邊 `ls` → `sorted(os.listdir())` |
| 96 | LIFE-STATUS-02: status shows the authorization delay | test_lifecycle_cases.DeployedTemplateTests.test_life_status_03 | assert_equal | `grep -q` 字面 |
| 97 | LIFE-STATUS-02: status lists only the user templates in use | test_lifecycle_cases.DeployedTemplateTests.test_life_status_04 | assert_equal | `grep '使用者範本：'` 印出的列 → `grep()` 結果以換行串接 |
| 98 | LIFE-STATUS-02: status does not print credentials | test_lifecycle_cases.DeployedTemplateTests.test_life_status_05 | assert_equal | BRE alternation `TELEGRAM_BOT_TOKEN\&#124;=\"t\"` → `bre()`：`TELEGRAM_BOT_TOKEN&#124;=\"t\"` |
| 99 | LIFE-TPL-02: a user template overrides the built-in one | test_lifecycle_cases.DeployedTemplateTests.test_life_tpl_05 | run_test |  |
| 100 | LIFE-TPL-03: an empty user template falls back to the built-in one | test_lifecycle_cases.DeployedTemplateTests.test_life_tpl_06 | run_test |  |
| 101 | LIFE-TPL-03: an unreadable user template falls back to the built-in one | test_lifecycle_cases.DeployedTemplateTests.test_life_tpl_07 | run_test |  |
| 102 | LIFE-TPL-04: uninstall leaves user templates byte-identical | test_lifecycle_cases.DeployedTemplateTests.test_life_tpl_08 | assert_equal | `ls -lT` + `cat` 的 shasum → 每個項目的 (名稱, mode, nlink, uid, gid, size, mtime) 與三個檔案內容的 sha1 |
| 103 | LIFE-TPL-04: uninstall removes the built-in templates and table | test_lifecycle_cases.DeployedTemplateTests.test_life_tpl_09 | assert_equal |  |
| 104 | LIFE-DETECT-01: Antigravity completion is registered | test_lifecycle_cases.DetectTests.test_life_detect_01 | assert_equal |  |
| 105 | LIFE-DETECT-01: Antigravity-only HOME does not create Gemini settings | test_lifecycle_cases.DetectTests.test_life_detect_02 | assert_equal |  |
| 106 | HO-TPL-01: implementation title carries the agent and the session label | test_handoff_cases.HandoffTests.test_ho_tpl_01 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 107 | HO-TPL-01: implementation shows change, round, short commit and the next step | test_handoff_cases.HandoffTests.test_ho_tpl_02 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 108 | HO-TPL-02: changes-required review is titled as a review asking for changes | test_handoff_cases.HandoffTests.test_ho_tpl_03 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 109 | HO-TPL-02: passing review is titled as a pass | test_handoff_cases.HandoffTests.test_ho_tpl_04 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 110 | HO-TPL-03: finish event is titled as finish completed | test_handoff_cases.HandoffTests.test_ho_tpl_05 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 111 | HO-TPL-04: attention event is titled as needing the user and shows the detail | test_handoff_cases.HandoffTests.test_ho_tpl_06 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 112 | HO-TPL-05: an unknown effort is left out of the agent label | test_handoff_cases.HandoffTests.test_ho_tpl_07 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 113 | HO-TPL-05: with no agent part known the label is Agent Handoff | test_handoff_cases.HandoffTests.test_ho_tpl_08 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 114 | HO-TPL-06: formatting characters in agent values are escaped | test_handoff_cases.HandoffTests.test_ho_tpl_09 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 115 | HO-TPL-07: implement does not use the waiting-for-response or generic template | test_handoff_cases.HandoffTests.test_ho_tpl_10 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 116 | HO-TPL-07: review does not use the waiting-for-response or generic template | test_handoff_cases.HandoffTests.test_ho_tpl_11 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 117 | HO-TPL-07: finish does not use the waiting-for-response or generic template | test_handoff_cases.HandoffTests.test_ho_tpl_12 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 118 | HO-TPL-07: attention does not use the waiting-for-response or generic template | test_handoff_cases.HandoffTests.test_ho_tpl_13 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 119 | HO-SW-01: with no handoff keys every progress kind is sent | test_handoff_cases.HandoffTests.test_ho_sw_01 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 120 | HO-SW-02: NOTIFY_HANDOFF_FINISH=false silences finish only | test_handoff_cases.HandoffTests.test_ho_sw_02 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 121 | HO-SW-03: NOTIFY_HANDOFF_IMPLEMENT=false silences implementation only | test_handoff_cases.HandoffTests.test_ho_sw_03 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 122 | HO-SW-04: NOTIFY_HANDOFF_REVIEW=false silences reviews only | test_handoff_cases.HandoffTests.test_ho_sw_04 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 123 | HO-SW-05: a switch in the config file is honored | test_handoff_cases.HandoffTests.test_ho_sw_05 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 124 | HO-SW-06: attention is sent with every switch and category off | test_handoff_cases.HandoffTests.test_ho_sw_06 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 125 | HO-SW-07: attention is delivered when Telegram is enabled | test_handoff_cases.HandoffTests.test_ho_sw_07 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 126 | HO-SW-07: attention is not delivered when Telegram is disabled | test_handoff_cases.HandoffTests.test_ho_sw_08 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 127 | HO-FB-01: attention without its row or template uses the built-in text with change, detail and next step | test_handoff_cases.HandoffTests.test_ho_fb_01 | assert_equal | `has` = `grep -qF` → `has()`；payload 由 `jq -nc` 改為 `jq_c()`（相同鍵序） |
| 128 | PI-EVT-01: completed is Task Complete for Pi with the session label | test_pi_event_cases.PiEventTests.test_pi_evt_01 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 129 | PI-EVT-02: error is Task Stopped with reason error and no private text | test_pi_event_cases.PiEventTests.test_pi_evt_02 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 130 | PI-EVT-03: aborted sends nothing | test_pi_event_cases.PiEventTests.test_pi_evt_03 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 131 | PI-EVT-03: an unknown stop reason sends nothing | test_pi_event_cases.PiEventTests.test_pi_evt_04 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 132 | PI-EVT-03: a missing stop reason sends nothing | test_pi_event_cases.PiEventTests.test_pi_evt_05 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 133 | PI-EVT-04: question is Waiting for Your Response for Pi with the session label | test_pi_event_cases.PiEventTests.test_pi_evt_06 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 134 | PI-EVT-05: completion carries no private text | test_pi_event_cases.PiEventTests.test_pi_evt_07 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 135 | PI-SW-01: NOTIFY_COMPLETION=false silences completed | test_pi_event_cases.PiEventTests.test_pi_sw_01 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 136 | PI-SW-02: NOTIFY_FAILURE=false silences error | test_pi_event_cases.PiEventTests.test_pi_sw_02 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 137 | PI-SW-03: NOTIFY_USER_INPUT=false silences question | test_pi_event_cases.PiEventTests.test_pi_sw_03 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 138 | PI-SW-04: attention_required silences completed | test_pi_event_cases.PiEventTests.test_pi_sw_04 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 139 | PI-SW-04: attention_required keeps error and question | test_pi_event_cases.PiEventTests.test_pi_sw_05 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 140 | PI-SW-05: TELEGRAM_ENABLED=false sends nothing for any Pi event | test_pi_event_cases.PiEventTests.test_pi_sw_06 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 141 | PI-SW-05: an enabled Telegram delivers a Pi completion | test_pi_event_cases.PiEventTests.test_pi_sw_07 | assert_equal | `has` = `grep -qF` → `has()`；`pi_payload` 由 `jq -nc` 改為 `jq_c()` |
| 142 | MODEL-01: Codex payload model is shown as is | test_model_cases.ModelLabelTests.test_model_01 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 143 | MODEL-02: Pi on a GPT model | test_model_cases.ModelLabelTests.test_model_02 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 144 | MODEL-02: Pi on a Claude model | test_model_cases.ModelLabelTests.test_model_03 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 145 | MODEL-02: Pi question carries the model too | test_model_cases.ModelLabelTests.test_model_04 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 146 | MODEL-03: Claude Code model comes from the session record | test_model_cases.ModelLabelTests.test_model_05 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 147 | MODEL-04: a synthetic newest entry is skipped | test_model_cases.ModelLabelTests.test_model_06 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 148 | MODEL-05: payload model wins over the session record | test_model_cases.ModelLabelTests.test_model_07 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 149 | MODEL-06: only Claude Code reads the session record | test_model_cases.ModelLabelTests.test_model_08 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 150 | MODEL-07: no model shows the tool name alone | test_model_cases.ModelLabelTests.test_model_09 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 151 | MODEL-07: an unreadable session record shows the tool name alone | test_model_cases.ModelLabelTests.test_model_10 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 152 | MODEL-07: a non-string model is ignored | test_model_cases.ModelLabelTests.test_model_11 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 153 | MODEL-08: context-size suffix is removed | test_model_cases.ModelLabelTests.test_model_12 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 154 | MODEL-08: backticks and spaces are dropped | test_model_cases.ModelLabelTests.test_model_13 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 155 | MODEL-08: a model made only of unsafe characters counts as none | test_model_cases.ModelLabelTests.test_model_14 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 156 | MODEL-09: claude-sonnet-4-5-20250929 is shown as Sonnet 4.5 | test_model_cases.ModelLabelTests.test_model_15 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 157 | MODEL-09: claude-opus-4-20250514 is shown as Opus 4 | test_model_cases.ModelLabelTests.test_model_16 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 158 | MODEL-09: claude-3-5-sonnet-20241022 is shown as Sonnet 3.5 | test_model_cases.ModelLabelTests.test_model_17 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 159 | MODEL-09: opus is shown as Opus | test_model_cases.ModelLabelTests.test_model_18 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 160 | MODEL-09: claude-haiku-4-5 is shown as Haiku 4.5 | test_model_cases.ModelLabelTests.test_model_19 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 161 | MODEL-09: gemini-3.1-pro is shown as gemini-3.1-pro | test_model_cases.ModelLabelTests.test_model_20 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 162 | MODEL-09: us.anthropic.claude-opus-5-5 is shown as us.anthropic.claude-opus-5-5 | test_model_cases.ModelLabelTests.test_model_21 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 163 | MODEL-10: a long model is cut to 64 characters | test_model_cases.ModelLabelTests.test_model_22 | assert_equal | `sed -n 3p` → `line(text, 3)`；payload 由 `jq -nc` 改為 `jq_c()` |
| 164 | MODEL-TPL-01: completion shows the model on the tool line | test_template_cases.ModelTemplateTests.test_model_tpl_01 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 165 | MODEL-TPL-01: completion without a model keeps the plain tool line | test_template_cases.ModelTemplateTests.test_model_tpl_02 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 166 | MODEL-TPL-01: question shows the model on the tool line | test_template_cases.ModelTemplateTests.test_model_tpl_03 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 167 | MODEL-TPL-01: question without a model keeps the plain tool line | test_template_cases.ModelTemplateTests.test_model_tpl_04 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 168 | MODEL-TPL-01: stopped shows the model on the tool line | test_template_cases.ModelTemplateTests.test_model_tpl_05 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 169 | MODEL-TPL-01: stopped without a model keeps the plain tool line | test_template_cases.ModelTemplateTests.test_model_tpl_06 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 170 | MODEL-TPL-01: action-required shows the model on the tool line | test_template_cases.ModelTemplateTests.test_model_tpl_07 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 171 | MODEL-TPL-01: action-required without a model keeps the plain tool line | test_template_cases.ModelTemplateTests.test_model_tpl_08 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 172 | MODEL-TPL-01: authorization shows the model on the tool line | test_template_cases.ModelTemplateTests.test_model_tpl_09 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 173 | MODEL-TPL-01: authorization without a model keeps the plain tool line | test_template_cases.ModelTemplateTests.test_model_tpl_10 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 174 | MODEL-TPL-01: authorization-unconfirmed shows the model on the tool line | test_template_cases.ModelTemplateTests.test_model_tpl_11 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 175 | MODEL-TPL-01: authorization-unconfirmed without a model keeps the plain tool line | test_template_cases.ModelTemplateTests.test_model_tpl_12 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 176 | MODEL-TPL-01: generic shows the model on the tool line | test_template_cases.ModelTemplateTests.test_model_tpl_13 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 177 | MODEL-TPL-01: generic without a model keeps the plain tool line | test_template_cases.ModelTemplateTests.test_model_tpl_14 | assert_equal | `$(cat template)` 去結尾換行後 render；`sed -n 3p` → `line(text, 3)` |
| 178 | MODEL-TPL-02: handoff templates do not show the tool model | test_template_cases.ModelTemplateTests.test_model_tpl_15 | assert_equal | `cat handoff-*.md &#124; grep -c 'model_'` → 串接 bytes 後計含 `model_` 的列 |
| 179 | MODEL-TPL-03: a user template can drop the version | test_template_cases.ModelTemplateTests.test_model_tpl_16 | assert_equal | `sed -n 3p` → `line(text, 3)` |
| 180 | MODEL-TPL-03: the family label of a GPT model is the model itself | test_template_cases.ModelTemplateTests.test_model_tpl_17 | assert_equal | `sed -n 3p` → `line(text, 3)` |
| 181 | PI-REG-00: the extension source starts with the ownership marker | test_pi_extension_cases.PiRegistryTests.test_pi_reg_01 | assert_equal |  |
| 182 | PI-REG-01: Pi agent directory alone triggers one installed copy identical to the source | test_pi_extension_cases.PiRegistryTests.test_pi_reg_02 | assert_equal | `ls dir &#124; grep -c ai-notify` → 名稱含 ai-notify 的項目數 |
| 183 | PI-STATUS-01: an installed extension is reported registered | test_pi_extension_cases.PiRegistryTests.test_pi_status_01 | assert_equal | `grep '^Pi:'` 印出的列 → `grep()`，BRE `^Pi:` |
| 184 | PI-REG-02: the pi command alone installs into the default directory | test_pi_extension_cases.PiRegistryTests.test_pi_reg_03 | assert_equal | 只在 PATH 上有 `pi` 時執行（與 test.sh 相同），否則 skip 並寫明原因 |
| 185 | PI-REG-03: without Pi no Pi directory or file is created | test_pi_extension_cases.PiRegistryTests.test_pi_reg_04 | assert_equal |  |
| 186 | PI-STATUS-02: status says Pi is not detected | test_pi_extension_cases.PiRegistryTests.test_pi_status_02 | assert_equal | `grep '^Pi:'` 印出的列 → `grep()`，BRE `^Pi:` |
| 187 | PI-REG-04: a same-named file without the marker is left unchanged | test_pi_extension_cases.PiRegistryTests.test_pi_reg_05 | assert_equal |  |
| 188 | PI-REG-04: the conflict is reported on stderr | test_pi_extension_cases.PiRegistryTests.test_pi_reg_06 | assert_equal | `grep -q 'Pi'` 與 `grep -q 'ai-notify.ts'` 只看 stderr |
| 189 | PI-REG-04: unregister keeps a file without the marker | test_pi_extension_cases.PiRegistryTests.test_pi_reg_07 | assert_equal |  |
| 190 | PI-STATUS-03: update status reports the conflict without credentials | test_pi_extension_cases.PiRegistryTests.test_pi_status_03 | assert_equal | `grep -q '^Pi: unavailable'` → BRE `^Pi: unavailable` |
| 191 | PI-REG-05: unregister removes the owned file and keeps other extensions | test_pi_extension_cases.PiRegistryTests.test_pi_reg_08 | assert_equal |  |
| 192 | PI-REG-06: PI_CODING_AGENT_DIR chooses the extension directory | test_pi_extension_cases.PiRegistryTests.test_pi_reg_09 | assert_equal |  |
| 193 | PI-REG-07: fix-hooks installs the extension | test_pi_extension_cases.PiRegistryTests.test_pi_reg_10 | assert_equal |  |
| 194 | PI-REG-07: setup tells open Pi sessions to /reload | test_pi_extension_cases.PiRegistryTests.test_pi_reg_11 | assert_equal |  |
| 195 | PI-REG-07: fix-hooks twice leaves one copy | test_pi_extension_cases.PiRegistryTests.test_pi_reg_12 | assert_equal | `ls dir &#124; grep -c ai-notify` → 名稱含 ai-notify 的項目數 |
| 196 | PI-REG-08: an owned file is updated to the source | test_pi_extension_cases.PiRegistryTests.test_pi_reg_13 | assert_equal |  |
| 197 | PI-REG-09: a broken link is reported and nothing is written through it | test_pi_extension_cases.PiRegistryTests.test_pi_reg_14 | assert_equal | `grep -q 'ai-notify.ts'` stderr、`readlink`、`[[ -e target ]]` |
| 198 | PI-STATUS-04: status reports a broken link as unavailable | test_pi_extension_cases.PiRegistryTests.test_pi_status_04 | assert_equal | `grep -q '^Pi: unavailable'` → BRE `^Pi: unavailable` |
| 199 | PI-REG-09: a link to a marker file is reported and its target is not overwritten | test_pi_extension_cases.PiRegistryTests.test_pi_reg_15 | assert_equal | `sed -n 2p target` → 第 2 列 |
| 200 | PI-STATUS-04: status reports a link to a marker file as unavailable | test_pi_extension_cases.PiRegistryTests.test_pi_status_05 | assert_equal | `grep -q '^Pi: unavailable'` → BRE `^Pi: unavailable` |
| 201 | PI-REG-09: unregister keeps the link and its target | test_pi_extension_cases.PiRegistryTests.test_pi_reg_16 | assert_equal |  |
| 202 | PI-EXT-01: a TUI turn sends one question and one completion with the model | test_pi_extension_cases.PiExtensionBehaviorTests.test_pi_ext_01 | assert_equal | `grep -c .` → BRE `.` 的列數；BRE `^pi-question Pi .*"hook_event_name":"UserInputWaiting"`、`^pi-stop Pi .*"stop_reason":"completed"`、`"model":"gpt-6.1-sol"` → `bre()`（`.`、`*`、`^` 保留語意） |
| 203 | PI-EXT-01: the prompt title and error text never reach the hook | test_pi_extension_cases.PiExtensionBehaviorTests.test_pi_ext_02 | assert_equal | Node 不能 type stripping 時以 `skipTest` 帶 test.sh 的原因 |
| 204 | PI-EXT-02: rpc mode sends nothing | test_pi_extension_cases.PiExtensionBehaviorTests.test_pi_ext_03 | assert_equal | Node 不能 type stripping 時以 `skipTest` 帶 test.sh 的原因 |
| 205 | PI-EXT-02: print mode sends nothing | test_pi_extension_cases.PiExtensionBehaviorTests.test_pi_ext_04 | assert_equal | Node 不能 type stripping 時以 `skipTest` 帶 test.sh 的原因 |
| 206 | PI-EXT-02: json mode sends nothing | test_pi_extension_cases.PiExtensionBehaviorTests.test_pi_ext_05 | assert_equal | Node 不能 type stripping 時以 `skipTest` 帶 test.sh 的原因 |
| 207 | PI-EXT-02: a subagent TUI sends nothing | test_pi_extension_cases.PiExtensionBehaviorTests.test_pi_ext_06 | assert_equal | Node 不能 type stripping 時以 `skipTest` 帶 test.sh 的原因 |
| 208 | PI-EXT-03: an error settles as stop_reason error | test_pi_extension_cases.PiExtensionBehaviorTests.test_pi_ext_07 | assert_equal | BRE `^pi-stop Pi .*"stop_reason":"error"` → `bre()` |
| 209 | PI-EXT-03: a retry that succeeds settles as completed only | test_pi_extension_cases.PiExtensionBehaviorTests.test_pi_ext_08 | assert_equal | `grep -c .`；`grep -q '"stop_reason":"completed"'` |
| 210 | PI-EXT-03: an abort settles as stop_reason aborted | test_pi_extension_cases.PiExtensionBehaviorTests.test_pi_ext_09 | assert_equal | Node 不能 type stripping 時以 `skipTest` 帶 test.sh 的原因 |
| 211 | PI-EXT-04: a prompt opened while idle sends nothing | test_pi_extension_cases.PiExtensionBehaviorTests.test_pi_ext_10 | assert_equal | Node 不能 type stripping 時以 `skipTest` 帶 test.sh 的原因 |
| 212 | SEC-ARGV-01: delivery keeps the token and chat ID off curl's arguments | test_argv_cases.ArgvTests.test_sec_argv_01 | assert_equal | `grep -q -e '123:abcDEF' -e '12345'` → 兩個 BRE 任一符合 |
| 213 | SEC-ARGV-01: curl reads the sendMessage URL and chat ID from stdin | test_argv_cases.ArgvTests.test_sec_argv_02 | assert_equal | `grep -E '^(url&#124;data) = ' &#124; paste -sd'&#124;'` → ERE 直接作 `re`，以 `&#124;` 串接 |
| 214 | SEC-ARGV-01: the rest of the request is unchanged | test_argv_cases.ArgvTests.test_sec_argv_03 | assert_equal | `grep -qx 'parse_mode=Markdown'`（BRE 整列）與 `grep -q '^text=.*Task Complete'` |
| 215 | SEC-ARGV-02: a token holding a quote is not sent and the hook still succeeds | test_argv_cases.ArgvTests.test_sec_argv_04 | assert_equal | `grep -q -e '123:abcDEF' -e '12345'` → 兩個 BRE 任一符合 |
| 216 | SEC-ARGV-03: the setup wizard keeps the token and chat ID off curl's arguments | test_argv_cases.ArgvTests.test_sec_argv_05 | assert_equal | `grep -q -e '123:abcDEF' -e '12345'` → 兩個 BRE 任一符合 |
| 217 | SEC-ARGV-03: the setup wizard still saves the token | test_argv_cases.ArgvTests.test_sec_argv_06 | assert_equal | 以 `bash -c 'source config'` 讀出，與原本相同 |
| 218 | DELIVERY-LOG-01: an accepted delivery adds one line with Telegram's answer | test_delivery_cases.DeliveryLogTests.test_delivery_log_01 | assert_equal | `wc -l`；BRE `event=stop template=completion ok=true message_id=42$` |
| 219 | DELIVERY-LOG-01: the line holds no message text, token or chat ID | test_delivery_cases.DeliveryLogTests.test_delivery_log_02 | assert_equal | `grep -q -F -e ... -e ... -e ...` → 三個字面任一 |
| 220 | DELIVERY-LOG-02: a rejected delivery is logged as ok=false | test_delivery_cases.DeliveryLogTests.test_delivery_log_03 | assert_equal | `tail -n 1` → `line_last()`：最末實體行，空白行照樣保留；其上 `grep -oE 'ok=[a-z]+ message_id=[0-9-]+'` → `re.findall`，以換行串接 |
| 221 | DELIVERY-LOG-02: a failed curl call is logged as ok=false | test_delivery_cases.DeliveryLogTests.test_delivery_log_04 | assert_equal | `wc -l` → 換行數；`tail -n 1` → `line_last()`（最末實體行，空白行保留）；`grep -oE 'ok=[a-z]+ message_id=[0-9-]+'` → `re.findall` |
| 222 | DELIVERY-LOG-03: no log without NOTIFY_DELIVERY_LOG | test_delivery_cases.DeliveryLogTests.test_delivery_log_05 | assert_equal |  |
| 223 | DELIVERY-LOG-03: no log in dry-run | test_delivery_cases.DeliveryLogTests.test_delivery_log_06 | assert_equal |  |
| 224 | DELIVERY-LOG-04: the log keeps its newest 500 lines | test_delivery_cases.DeliveryLogTests.test_delivery_log_07 | assert_equal | `wc -l` → 換行數；`head -n 1` → `line(text, 1)`；`tail -n 1` → `line_last()`（最末實體行，空白行保留）上的 BRE `message_id=43$` |

# Coverage: Bash → Python

`baseline.txt` 保存 16 個 Bash 區段的完整輸出。下表依原執行器的區段順序與各區段的案例順序排列。
序號用於識別描述相同的案例。方法 ID 格式為 `模組.類別.方法`。Pi 使用三位數方法序號，讓 120 個方法按名稱排序時與原順序相同。

「暫時刪除」列在方法 ID 欄填入該標記，備註格式為「原因：<刪除原因>。原 Bash：`tests/handoff/<區段>.sh:<行號>`」。另在 `tasks.md` 的驗證紀錄列出這些案例，待需求調整時補回。

## kv

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | reads a top-level value | test_kv_cases.KvCases.test_kv_01 |  |
| 02 | keeps colons inside a value | test_kv_cases.KvCases.test_kv_02 |  |
| 03 | reads a nested value | test_kv_cases.KvCases.test_kv_03 |  |
| 04 | keeps sections apart | test_kv_cases.KvCases.test_kv_04 |  |
| 05 | strips surrounding double quotes | test_kv_cases.KvCases.test_kv_05 |  |
| 06 | missing key fails | test_kv_cases.KvCases.test_kv_06 |  |
| 07 | missing nested key fails | test_kv_cases.KvCases.test_kv_07 |  |
| 08 | empty value reads as empty | test_kv_cases.KvCases.test_kv_08 |  |
| 09 | every key of the 7 fixtures reads the same value, or is absent, in kv_get and python | test_kv_cases.KvCases.test_kv_09 | Bash awk 的 [[:space:]]、index(s, ':') → Python isspace()、lstrip()、partition(':')，逐 key 比對 kv_get。 |
| 10 | python updates a key in place and leaves every other line where it was | test_kv_cases.KvCases.test_kv_10 | diff 的 ^[<>] 與 ^7c7$ → 同行數且只有第 7 行變更。 |
| 11 | python adds a key to its section and only adds that line | test_kv_cases.KvCases.test_kv_11 | grep -vxF → 逐行排除完全相同的新增行，並比對原始文字。 |
| 12 | python adds a missing section at the end of the file | test_kv_cases.KvCases.test_kv_12 |  |
| 13 | python writes backslashes as they are and kv_get reads them back | test_kv_cases.KvCases.test_kv_13 |  |

## write

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | writes the first record as 01-implement.yaml | test_write_cases.WriteCases.test_write_01 |  |
| 02 | records change, role, status, full head, round and note | test_write_cases.WriteCases.test_write_02 |  |
| 03 | implement record has no verdict | test_write_cases.WriteCases.test_write_03 |  |
| 04 | at is ISO 8601 with offset | test_write_cases.WriteCases.test_write_04 |  |
| 05 | record does not show in git status | test_write_cases.WriteCases.test_write_05 |  |
| 06 | review record is 02-review.yaml with verdict, report and round 1 | test_write_cases.WriteCases.test_write_06 |  |
| 07 | next implement record is 03 in round 2 and earlier files are unchanged | test_write_cases.WriteCases.test_write_07 |  |
| 08 | rejects an unknown verdict | test_write_cases.WriteCases.test_write_08 |  |
| 09 | rejects an unknown role | test_write_cases.WriteCases.test_write_09 |  |
| 10 | rejects an unknown status | test_write_cases.WriteCases.test_write_10 |  |
| 11 | rejects a head that is not a commit | test_write_cases.WriteCases.test_write_11 |  |
| 12 | rejects a review without a report | test_write_cases.WriteCases.test_write_12 |  |
| 13 | rejects a report that does not exist | test_write_cases.WriteCases.test_write_13 |  |
| 14 | rejects a verdict on an implement record | test_write_cases.WriteCases.test_write_14 |  |
| 15 | rejects a review without a verdict | test_write_cases.WriteCases.test_write_15 |  |
| 16 | rejects a change id that leaves .agent-handoff/ | test_write_cases.WriteCases.test_write_16 |  |
| 17 | sequence continues across the implementer and review worktrees | test_write_cases.WriteCases.test_write_17 |  |
| 18 | a worktree listed for several roles is counted once | test_write_cases.WriteCases.test_write_18 |  |

## skill

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | handoff-write is executable | test_skill_cases.SkillCases.test_skill_01 |  |

## install

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | adds /.agent-handoff/ to .gitignore exactly once | test_install_cases.InstallCases.test_install_01 | grep -cx '/.agent-handoff/' → len(grep(..., line=True))，保留 BRE 的 . grep 樣式 「/.agent-handoff/」→ grep(line=True) 沿用原樣式。 |
| 02 | keeps existing ignore rules | test_install_cases.InstallCases.test_install_02 |  |
| 03 | handoff files are ignored by effect | test_install_cases.InstallCases.test_install_03 |  |
| 04 | seeds roles.yaml from the example when missing | test_install_cases.InstallCases.test_install_04 |  |
| 05 | never overwrites an existing roles.yaml | test_install_cases.InstallCases.test_install_05 |  |
| 06 | installs handoff-write under .agents/ and .claude/ skills | test_install_cases.InstallCases.test_install_06 |  |
| 07 | reports a negation that un-ignores handoff files and leaves it unchanged | test_install_cases.InstallCases.test_install_07 |  |
| 08 | first install with an old runtime warns and exits 0 | test_install_cases.InstallCases.test_install_08 |  |
| 09 | reinstall with an old runtime warns and exits 0 | test_install_cases.InstallCases.test_install_09 |  |
| 10 | a current runtime and no loop give no warning | test_install_cases.InstallCases.test_install_10 |  |
| 11 | an installed handoff-author copy is not deleted | test_install_cases.InstallCases.test_install_11 |  |
| 12 | a runtime whose review message names change-review warns | test_install_cases.InstallCases.test_install_12 |  |
| 13 | a runtime whose review message names change-impl-review gives no warning | test_install_cases.InstallCases.test_install_13 |  |
| 14 | no installed runtime gives no runtime warning | test_install_cases.InstallCases.test_install_14 |  |
| 15 | a loop in the target warns and names its worktree | test_install_cases.InstallCases.test_install_15 |  |
| 16 | a loop only in a linked worktree warns from the main worktree and names it | test_install_cases.InstallCases.test_install_16 |  |
| 17 | a loop in a worktree whose path has a newline still warns and names the change | test_install_cases.InstallCases.test_install_17 |  |
| 18 | an older Git without worktree list -z still warns and states the scan limit | test_install_cases.InstallCases.test_install_18 |  |
| 19 | a failed worktree scan is reported and the install still completes | test_install_cases.InstallCases.test_install_19 |  |
| 20 | the NUL listing that is read is the one checked (a later listing failure cannot hide the loop) | test_install_cases.InstallCases.test_install_20 |  |
| 21 | on an older Git the line listing that is read is the one checked | test_install_cases.InstallCases.test_install_21 |  |
| 22 | a failed NUL listing is not trusted; the line listing is used instead | test_install_cases.InstallCases.test_install_22 |  |
| 23 | an unusable temporary directory reports the loop check as skipped and the install still completes | test_install_cases.InstallCases.test_install_23 |  |
| 24 | fixture: roles.yaml names github-pr update | test_install_cases.InstallCases.test_install_24 |  |
| 25 | roles.yaml naming github-pr warns with the new name, is left byte-identical, and the install exits 0 | test_install_cases.InstallCases.test_install_25 | 兩次 grep → 先用 fixed 篩選 roles.yaml 行，再用 fixed 查 repo-pr。shasum 比對改用直接位元組相等。 |
| 26 | roles.yaml with the new names gives no warning | test_install_cases.InstallCases.test_install_26 | shasum 比對改用直接位元組相等。 |
| 27 | no roles.yaml gives no warning | test_install_cases.InstallCases.test_install_27 |  |
| 28 | fixture: runtime names github-pr but not handoff-author | test_install_cases.InstallCases.test_install_28 |  |
| 29 | a runtime still naming github-pr warns and names the upgrade command | test_install_cases.InstallCases.test_install_29 |  |
| 30 | a current runtime gives no runtime warning | test_install_cases.InstallCases.test_install_30 |  |
| 31 | no installed runtime still gives no runtime warning | test_install_cases.InstallCases.test_install_31 |  |
| 32 | upgrading the runtime and then the skills gives no warning, renders the new prompt and installs the agents | test_install_cases.InstallCases.test_install_32 | grep -qE 'handoff runtime\|loop is in progress' → 逐項固定字串檢查皆不存在。 |
| 33 | example templates default to shared worktrees, ask and 3 rounds | test_install_cases.InstallCases.test_install_33 |  |
| 34 | every role template sets harness, model, effort, name and prompt | test_install_cases.InstallCases.test_install_34 |  |

## route

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | no record: nothing is sent | test_route_cases.RouteCases.test_route_01 |  |
| 02 | record without loop.yaml: nothing is sent | test_route_cases.RouteCases.test_route_02 |  |
| 03 | first implement handoff opens the reviewer in the shared worktree and records it | test_route_cases.RouteCases.test_route_03 | jq 比對 worktreePath、customName、agent.agentName 與 options.model、reasoning_effort → dict 欄位比對，保留 reviewer.session、reviewer.worktree 與建立數量。 |
| 04 | reviewer prompt names the handed-over commit and round | test_route_cases.RouteCases.test_route_04 | jq -r .goal → JSON goal 欄位。動態 BRE commit $X round 1 → 以原完整 SHA 插值後呼叫 grep()。 |
| 05 | reviewer prompt names its launch tool and template model, not handoff-author | test_route_cases.RouteCases.test_route_05 |  |
| 06 | the implement record keeps its fields | test_route_cases.RouteCases.test_route_06 | sed 與 tr → re.findall(r"^([a-z_]*):", ..., re.M)，依序比對七個原欄位。 |
| 07 | the routing log keeps its action, session and model fields | test_route_cases.RouteCases.test_route_07 | grep 樣式 「action=reviewer:opened:sess-1 session=[^ ]+ .*model=」→ grep(extended=True) 沿用原樣式。 |
| 08 | routing log records the action and the session's model | test_route_cases.RouteCases.test_route_08 | grep 樣式 「action=reviewer:opened:sess-1 .*model=」→ grep() 沿用原樣式。 |
| 09 | outside herdr the routing log names the Xirp session | test_route_cases.RouteCases.test_route_09 |  |
| 10 | the same record is routed only once | test_route_cases.RouteCases.test_route_10 |  |
| 11 | inside a herdr pane the routing log does not name an inherited Xirp session | test_route_cases.RouteCases.test_route_11 |  |
| 12 | changes-required asks the implementer with the absolute report path and no report content | test_route_cases.RouteCases.test_route_12 | 動態 BRE $A/report-r1.md、$X → 插入報告絕對路徑與 SHA 後呼叫 grep()，保留原 BRE 的點字元。 grep 樣式 「^impl-1&#92;t」→ grep() 沿用原樣式。 |
| 13 | later implement handoffs message the same reviewer | test_route_cases.RouteCases.test_route_13 | 動態 BRE ^sess-1<TAB>.*$Y → 以原 SHA 插值後呼叫 grep()。 |
| 14 | a loop.yaml without host fields is routed through Xirp | test_route_cases.RouteCases.test_route_14 | grep 樣式 「^sess-1&#92;t」→ grep() 沿用原樣式。 |
| 15 | a blocked review only notifies the user | test_route_cases.RouteCases.test_route_15 |  |
| 16 | handoff notices use the handoff event without an environment override | test_route_cases.RouteCases.test_route_16 | grep 樣式 「^event=handoff action_required=unset 」→ grep() 沿用原樣式。 |
| 17 | round limit stops automatic repair and notifies the user | test_route_cases.RouteCases.test_route_17 |  |
| 18 | pass with trigger ask only notifies the user | test_route_cases.RouteCases.test_route_18 |  |
| 19 | pass with trigger auto opens the finish session | test_route_cases.RouteCases.test_route_19 | jq 比對 customName、agent.options.model → JSON 欄位逐一比對，另檢查 finish.session 與建立數量。 |
| 20 | a finish record only notifies the user | test_route_cases.RouteCases.test_route_20 |  |
| 21 | a blocked finish notice in a clean worktree gives the reason and both next steps | test_route_cases.RouteCases.test_route_21 | jq 的 .kind、.detail contains 與 .next 四個 contains → dict 欄位與 Python 字串包含，適用第 21、22 列。 |
| 22 | a blocked finish notice in a dirty worktree gives the reason and both next steps | test_route_cases.RouteCases.test_route_22 |  |
| 23 | auto finish refuses a legacy delivery and records the stop while the hook exits 0 | test_route_cases.RouteCases.test_route_23 | jq 的 .kind 與 .detail contains($expected) → kind 相等且 detail 含對應舊欄位，適用第 23–25 列。 |
| 24 | auto finish refuses a legacy prompt and records the stop while the hook exits 0 | test_route_cases.RouteCases.test_route_24 |  |
| 25 | auto finish refuses a legacy delivery-with-missing-host and records the stop while the hook exits 0 | test_route_cases.RouteCases.test_route_25 |  |
| 26 | auto finish from a separate review worktree refuses the legacy key in the implementer loop without changing either copy | test_route_cases.RouteCases.test_route_26 | jq 的 .kind 與 .detail 的兩個 contains → kind 相等且 detail 含原 loop 路徑與 finish.delivery，兩份檔案仍須相同。 |
| 27 | auto finish refuses an unclean pass | test_route_cases.RouteCases.test_route_27 |  |
| 28 | uncommitted changes stop the handoff | test_route_cases.RouteCases.test_route_28 |  |
| 29 | a moved HEAD stops the handoff | test_route_cases.RouteCases.test_route_29 |  |
| 30 | without xirp the hook does nothing and exits 0 | test_route_cases.RouteCases.test_route_30 |  |
| 31 | new review worktree is created at the head and both loop copies list it | test_route_cases.RouteCases.test_route_31 | jq 的 .worktreePath==$w → JSON 的 worktreePath 與新 worktree 路徑比對。 |
| 32 | review in B is numbered 02 and the implementer gets B's absolute report path | test_route_cases.RouteCases.test_route_32 | 動態 BRE ^impl-1<TAB>.*$WB/reviews/r1.md → 插入完整路徑後呼叫 grep()。 |
| 33 | round 2 moves B to the new head before messaging the reviewer | test_route_cases.RouteCases.test_route_33 | 動態 BRE ^sess-1<TAB>.*$Y → 插入原 SHA 後呼叫 grep()。 |
| 34 | pass in B is numbered 04 and notifies the user | test_route_cases.RouteCases.test_route_34 |  |
| 35 | an unclean review worktree is not moved and the reviewer is not messaged | test_route_cases.RouteCases.test_route_35 |  |
| 36 | hook mode returns at once and routes in the background | test_route_cases.RouteCases.test_route_36 |  |
| 37 | with an empty payload the hook routes CLAUDE_PROJECT_DIR before the working directory | test_route_cases.RouteCases.test_route_37 |  |
| 38 | with an empty payload and no CLAUDE_PROJECT_DIR the hook routes the working directory | test_route_cases.RouteCases.test_route_38 |  |
| 39 | with not json { the hook routes CLAUDE_PROJECT_DIR before the working directory | test_route_cases.RouteCases.test_route_39 |  |
| 40 | with not json { and no CLAUDE_PROJECT_DIR the hook routes the working directory | test_route_cases.RouteCases.test_route_40 |  |
| 41 | with {"hook_event_name":"Stop"} the hook routes CLAUDE_PROJECT_DIR before the working directory | test_route_cases.RouteCases.test_route_41 |  |
| 42 | with {"hook_event_name":"Stop"} and no CLAUDE_PROJECT_DIR the hook routes the working directory | test_route_cases.RouteCases.test_route_42 |  |
| 43 | with {"cwd":""} the hook routes CLAUDE_PROJECT_DIR before the working directory | test_route_cases.RouteCases.test_route_43 |  |
| 44 | with {"cwd":""} and no CLAUDE_PROJECT_DIR the hook routes the working directory | test_route_cases.RouteCases.test_route_44 |  |
| 45 | with {"cwd":null} the hook routes CLAUDE_PROJECT_DIR before the working directory | test_route_cases.RouteCases.test_route_45 |  |
| 46 | with {"cwd":null} and no CLAUDE_PROJECT_DIR the hook routes the working directory | test_route_cases.RouteCases.test_route_46 |  |
| 47 | with {"cwd":false} the hook routes CLAUDE_PROJECT_DIR before the working directory | test_route_cases.RouteCases.test_route_47 |  |
| 48 | with {"cwd":false} and no CLAUDE_PROJECT_DIR the hook routes the working directory | test_route_cases.RouteCases.test_route_48 |  |
| 49 | a valid cwd in the payload is routed before CLAUDE_PROJECT_DIR and the working directory | test_route_cases.RouteCases.test_route_49 | JSON payload 的 cwd 與 session_id 由 json.dumps 產生，保留原值。 |
| 50 | with a slow git, a hook call that captures its output returns within 2 seconds | test_route_cases.RouteCases.test_route_50 |  |
| 51 | with a slow python3, a hook call that captures its output returns within 2 seconds | test_route_cases.RouteCases.test_route_51 |  |
| 52 | round 2 to the open reviewer names the report directory of round 1, the writer and the round 1 report's absolute path | test_route_cases.RouteCases.test_route_52 | jq -r .goal → JSON goal 欄位。固定字串斷言保留完整 SHA、報告目錄和路徑。 BRE「^sess-1&#92;t」→ grep() 依同一前綴篩選後取最後一則，再檢查原固定字串。 |
| 53 | the reviewer message copies no report content and does not mention a PR | test_route_cases.RouteCases.test_route_53 |  |
| 54 | the reviewer message names change-impl-review | test_route_cases.RouteCases.test_route_54 | grep 樣式 「(^&#124;[^-])change-review」→ grep(extended=True) 沿用原樣式。 |
| 55 | a reviewer replaced with another tool opens from the template with round 3, its commit and the round 2 report in another worktree | test_route_cases.RouteCases.test_route_55 | jq 比對 worktreePath 與 agent.agentName，另讀 .goal → JSON 欄位逐一比對，保留其餘訊息及可讀性斷言。 |
| 56 | when the previous report no longer exists the prompt says it is unavailable | test_route_cases.RouteCases.test_route_56 | jq -r .goal → JSON goal，保留三個固定字串斷言。 |
| 57 | the open reviewer gets a report path with literal placeholders verbatim | test_route_cases.RouteCases.test_route_57 | grep 樣式 「^sess-1&#92;t」→ grep() 沿用原樣式。 |
| 58 | a replaced reviewer gets the same path verbatim from the template | test_route_cases.RouteCases.test_route_58 | jq -r .goal → JSON goal，保留含字面 placeholder 路徑的固定比對。 |
| 59 | an unreadable previous report is named unreadable and the round is reviewed as a first round | test_route_cases.RouteCases.test_route_59 | grep 樣式 「^sess-1&#92;t」→ grep() 沿用原樣式。 |
| 60 | a replaced reviewer is told the previous report is unreadable | test_route_cases.RouteCases.test_route_60 | jq -r .goal → JSON goal，比對無法讀取。 |
| 61 | a review worktree copy keeps the 0600 mode when the reviewer cannot be opened, and the record stays unprocessed | test_route_cases.RouteCases.test_route_61 |  |
| 62 | the retry opens the reviewer and the copy is still 0600 | test_route_cases.RouteCases.test_route_62 |  |
| 63 | handoff-role rewrites both loop.yaml copies and both stay 0600 | test_route_cases.RouteCases.test_route_63 |  |
| 64 | max_rounds 3: round 2 goes back to the implementer | test_route_cases.RouteCases.test_route_64 |  |
| 65 | max_rounds 3: round 3 stops with no message to the implementer | test_route_cases.RouteCases.test_route_65 |  |
| 66 | max_rounds with two spaces before 2 stops at round 2 | test_route_cases.RouteCases.test_route_66 |  |
| 67 | max_rounds with two spaces before 2: round 1 goes back to the implementer | test_route_cases.RouteCases.test_route_67 |  |
| 68 | max_rounds 2 with a trailing space stops at round 2 | test_route_cases.RouteCases.test_route_68 |  |
| 69 | max_rounds 010 (octal 8): round 7 goes back to the implementer | test_route_cases.RouteCases.test_route_69 |  |
| 70 | max_rounds 010 (octal 8): round 8 stops with no message to the implementer | test_route_cases.RouteCases.test_route_70 |  |
| 71 | max_rounds 1+1 is reported invalid: no message to the implementer, the stop is recorded once | test_route_cases.RouteCases.test_route_71 | 動態 grep -qF max_rounds「$bad」 → 以原輸入插值做字串包含，適用第 71–73 列。 |
| 72 | max_rounds 2#10 is reported invalid: no message to the implementer, the stop is recorded once | test_route_cases.RouteCases.test_route_72 |  |
| 73 | max_rounds abc is reported invalid: no message to the implementer, the stop is recorded once | test_route_cases.RouteCases.test_route_73 |  |
| 74 | a review loop.yaml symlinked to the implementer's leaves it whole and 0600, opens no reviewer and leaves the record unprocessed | test_route_cases.RouteCases.test_route_74 |  |
| 75 | after the symlink is replaced with a file the rerun opens the reviewer | test_route_cases.RouteCases.test_route_75 |  |
| 76 | routing never calls gh | test_route_cases.RouteCases.test_route_76 |  |

## notify

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | notifies through the handoff event without an environment override | test_notify_cases.NotifyCases.test_notify_01 | grep 樣式 「^event=handoff action_required=unset 」→ grep() 沿用原樣式。 |
| 02 | implementation handover names change, round, 7-character commit and the reviewer step | test_notify_cases.NotifyCases.test_notify_02 | jq 的 kind、change、round、commit、cwd 相等與 .next\|test("審查者")、test("1") → notice 的欄位相等與 re.search，保留 7 字元 SHA。 |
| 03 | agent label comes from Xirp's tool, model and effort | test_notify_cases.NotifyCases.test_notify_03 | jq .agent=="Claude / fake-model / high" → notice 的 agent 字串相等。 |
| 04 | changes-required sends a review notice that the implementer was asked | test_notify_cases.NotifyCases.test_notify_04 | jq .kind、.verdict、.round 相等與 .next\|test("實作者") → notice 比對欄位與 re.search。 |
| 05 | a later handover names round 2 and its commit | test_notify_cases.NotifyCases.test_notify_05 | jq .kind、.round、.commit 相等與 .next\|test("第 2 輪") → notice 比對欄位與 re.search。 |
| 06 | a pass with trigger ask is an attention notice to run handoff-finish | test_notify_cases.NotifyCases.test_notify_06 | jq .kind=="attention" 與 .next\|test("handoff-finish add-export") → notice 比對欄位與 re.search。 |
| 07 | a finish record sends a finish notice | test_notify_cases.NotifyCases.test_notify_07 | jq .kind=="finish" → notice 的 kind 字串相等。 |
| 08 | notices follow the loop in order | test_notify_cases.NotifyCases.test_notify_08 | jq -r .kind 逐列與 paste → Sandbox.kinds() 逐筆載入 JSON 取 kind 並以空格連接，同樣用於後面的通知順序斷言。 |
| 09 | an agent stopping again sends nothing new | test_notify_cases.NotifyCases.test_notify_09 |  |
| 10 | a pass with trigger auto opens finish and sends a review notice | test_notify_cases.NotifyCases.test_notify_10 | jq .verdict=="pass" 與 .next\|test("收尾") → notice 比對欄位與 re.search，保留 session 建立數與通知 kind。 |
| 11 | an unknown effort is left out of the agent label | test_notify_cases.NotifyCases.test_notify_11 | jq -r .agent → 取最後一筆 JSON 的 agent 並比較完整字串，同樣用於第 12–14 列。JSON fixture 的 null 用 Python None 產生。 |
| 12 | Codex effort is read from reasoning_effort | test_notify_cases.NotifyCases.test_notify_12 |  |
| 13 | the agent label shows the model in use, not the one requested at launch | test_notify_cases.NotifyCases.test_notify_13 |  |
| 14 | agent values are passed as reported | test_notify_cases.NotifyCases.test_notify_14 |  |
| 15 | when Xirp cannot report the session the record is routed and notified without agent parts | test_notify_cases.NotifyCases.test_notify_15 | jq .kind=="implement" and .agent=="" → notice 兩欄比對，保留空字串。 |
| 16 | the notice carries the native session id from the hook input | test_notify_cases.NotifyCases.test_notify_16 | jq .session_id=="native-1" → notice 比對 session_id。 |
| 17 | a manual foreground run routes the record and leaves out the agent and session label | test_notify_cases.NotifyCases.test_notify_17 | jq .kind=="implement" and .agent=="" and .session_id=="" → notice 三欄比對，兩欄須是空字串。 |
| 18 | a failing notifier changes neither routing nor the exit status | test_notify_cases.NotifyCases.test_notify_18 |  |
| 19 | a blocked record is one attention notice with its note | test_notify_cases.NotifyCases.test_notify_19 | jq .kind=="attention"、.detail\|test($d)、.next\|test($n) → notice 比對 kind，並用原 detail 及 next_step 樣式做 re.search。第 20–26 列共用此轉換。 |
| 20 | the round limit is one attention notice and the implementer gets no message | test_notify_cases.NotifyCases.test_notify_20 |  |
| 21 | an unclean worktree is one attention notice | test_notify_cases.NotifyCases.test_notify_21 |  |
| 22 | a worktree at another head is one attention notice | test_notify_cases.NotifyCases.test_notify_22 |  |
| 23 | an unreadable record is one attention notice | test_notify_cases.NotifyCases.test_notify_23 |  |
| 24 | a stopped finish is one attention notice with the reason and the retry command | test_notify_cases.NotifyCases.test_notify_24 |  |
| 25 | a pass waiting for handoff-finish is notified once | test_notify_cases.NotifyCases.test_notify_25 | jq .next\|test("^請執行：handoff-finish add-export$") → 保留 ^ 與 $ 交由 re.search 比對原欄位。 |
| 26 | a refused automatic finish is one attention notice | test_notify_cases.NotifyCases.test_notify_26 |  |
| 27 | a message the reviewer did not get is one attention notice and stays unprocessed | test_notify_cases.NotifyCases.test_notify_27 | jq .kind=="attention"、.detail\|test($d)、.next\|test("handoff-route --foreground") → notice 比對 kind 及兩個正規表示式，同樣用於第 30、32、34、36 列。 |
| 28 | a retry that reaches the reviewer sends the message and the progress notice once | test_notify_cases.NotifyCases.test_notify_28 | 動態組合的 BRE ^sess-r<TAB> → 插入 session 後 len(grep(...)) 比對一次。第 31 列對 impl-1 採同一轉換。 |
| 29 | a retried record's notice leaves out the agent and session label of whoever triggered the retry | test_notify_cases.NotifyCases.test_notify_29 | 首筆 jq -r .agent → 第一筆 JSON 的 agent 比對完整字串。最後一筆 jq .agent=="" and .session_id=="" → notice 比對兩欄皆為空字串。 |
| 30 | a message the implementer did not get is one attention notice and stays unprocessed | test_notify_cases.NotifyCases.test_notify_30 |  |
| 31 | a retry that reaches the implementer sends the message and the review notice once | test_notify_cases.NotifyCases.test_notify_31 |  |
| 32 | a reviewer that cannot be opened is one attention notice and stays unprocessed | test_notify_cases.NotifyCases.test_notify_32 |  |
| 33 | a later run opens the reviewer and sends the progress notice | test_notify_cases.NotifyCases.test_notify_33 |  |
| 34 | a review worktree that cannot be created is one attention notice and stays unprocessed | test_notify_cases.NotifyCases.test_notify_34 |  |
| 35 | a later run creates the review worktree and opens the reviewer | test_notify_cases.NotifyCases.test_notify_35 |  |
| 36 | a review worktree that cannot be moved is one attention notice and stays unprocessed | test_notify_cases.NotifyCases.test_notify_36 |  |
| 37 | a finish session that cannot be opened leaves the prepared finish worktree and the record unprocessed | test_notify_cases.NotifyCases.test_notify_37 |  |
| 38 | a retry reuses that finish worktree, opens one finish session and sends one review notice | test_notify_cases.NotifyCases.test_notify_38 | jq .verdict=="pass" 與 create-1.json 的 .worktreePath==$w → notice 驗證 verdict，再讀 create-1.json 比對完整 worktree 路徑。 |
| 39 | an unclean finish worktree is not reused and its content is kept | test_notify_cases.NotifyCases.test_notify_39 |  |
| 40 | an unclean reused review worktree stops for the user without opening the reviewer | test_notify_cases.NotifyCases.test_notify_40 | jq .detail\|test("未提交") → notice 對 detail 執行 re.search，保留其他工作樹與路由斷言。 |
| 41 | that stop is not notified again | test_notify_cases.NotifyCases.test_notify_41 |  |
| 42 | without a notification hook nothing is sent, records are processed and the reviewer is opened | test_notify_cases.NotifyCases.test_notify_42 |  |

## mixed

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | both updated, notifier first: handoff events with their own titles | test_mixed_cases.MixedCases.test_mixed_01 | 動態 BRE needs-decision-$tag → 使用相同 tag 插值後以 grep() 比對。第 02、03 列共用此轉換。 |
| 02 | both updated, handoff side first: handoff events with their own titles | test_mixed_cases.MixedCases.test_mixed_02 |  |
| 03 | only telegram-notify.py installed: handoff events with their own titles | test_mixed_cases.MixedCases.test_mixed_03 |  |
| 04 | with dry-run off, a routed implement record reaches Telegram through telegram-notify.py | test_mixed_cases.MixedCases.test_mixed_04 | grep -c '^argv ' → len(grep(calls, '^argv '))。 grep 樣式 「^argv 」→ grep() 沿用原樣式。 |
| 05 | never installed notifier: nothing is sent and routing is unchanged | test_mixed_cases.MixedCases.test_mixed_05 |  |
| 06 | only a leftover unmarked telegram-notify.sh: the shell hook is not run, nothing is sent and routing is unchanged | test_mixed_cases.MixedCases.test_mixed_06 |  |
| 07 | only a leftover marked telegram-notify.sh: the shell hook is not run, nothing is sent and routing is unchanged | test_mixed_cases.MixedCases.test_mixed_07 |  |
| 08 | the registered hook command is unchanged for Claude Code and Codex | test_mixed_cases.MixedCases.test_mixed_08 | jq [.hooks.Stop[]?.hooks[]?.command \| select(test(\"handoff-route\"))] \| join(\"\|\") → 各檔篩選 command 後先以直線符號串接，再依 Claude Code、Codex 的順序拼接兩檔結果，保留空檔的分隔符。 |

## start

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | missing roles.yaml stops before opening anything | test_start_cases.StartCases.test_start_01 | grep 樣式 「roles.yaml」→ grep() 沿用原樣式。 |
| 02 | unknown change stops without a worktree or session | test_start_cases.StartCases.test_start_02 |  |
| 03 | missing feature branch stops | test_start_cases.StartCases.test_start_03 |  |
| 04 | a change committed only on its feature branch can be started | test_start_cases.StartCases.test_start_04 |  |
| 05 | a change missing from its feature branch is refused | test_start_cases.StartCases.test_start_05 |  |
| 06 | default opens the implementer in a new worktree and keeps the main worktree on main | test_start_cases.StartCases.test_start_06 |  |
| 07 | only the implementer is opened, with explicit model, effort and pinned name | test_start_cases.StartCases.test_start_07 | jq .worktreePath, .customName, .agent.agentName, .agent.options.model, .agent.options.effort → 讀取 create-1.json 並逐欄比對，保留建立數。 |
| 08 | implementer prompt is rendered from the template | test_start_cases.StartCases.test_start_08 | jq -r .goal → JSON goal 原文，使用原 BRE 比對兩段提示。 grep 樣式 「.agents/skills/agent-handoff/scripts/handoff-write」→ grep() 沿用原樣式。 |
| 09 | implementer prompt names its launch tool and template model and points to the skill's trailer rules | test_start_cases.StartCases.test_start_09 | jq -r .goal → JSON goal 原文，保留兩個固定比對與 ERE 的四項排除。 |
| 10 | loop.yaml records the implementer, limits, finish settings and templates | test_start_cases.StartCases.test_start_10 |  |
| 11 | a new loop has no finish.delivery key | test_start_cases.StartCases.test_start_11 |  |
| 12 | branch already in another worktree stops and names it | test_start_cases.StartCases.test_start_12 | 動態 BRE $WT → 傳入 worktree 路徑給 grep()。 |
| 13 | --worktree here uses the current checkout on the feature branch | test_start_cases.StartCases.test_start_13 |  |
| 14 | --worktree here refuses a checkout on another branch | test_start_cases.StartCases.test_start_14 |  |
| 15 | template without model is refused | test_start_cases.StartCases.test_start_15 | grep 樣式 「^  model: opus$」→ grep(invert=True) 沿用原樣式。 |
| 16 | unknown worktree mode is refused and allowed values named | test_start_cases.StartCases.test_start_16 |  |
| 17 | start refuses a legacy finish delivery before opening a session or worktree | test_start_cases.StartCases.test_start_17 | 動態 grep -qF $expected → 直接比對輸出是否包含舊欄位或 placeholder，同樣用於第 18–19 列。 |
| 18 | start refuses a legacy finish prompt before opening a session or worktree | test_start_cases.StartCases.test_start_18 |  |
| 19 | start refuses a legacy finish name before opening a session or worktree | test_start_cases.StartCases.test_start_19 |  |
| 20 | a profile on a Claude template is refused | test_start_cases.StartCases.test_start_20 |  |
| 21 | a finish profile is copied into loop.yaml | test_start_cases.StartCases.test_start_21 |  |
| 22 | per-loop overrides are recorded in loop.yaml and roles.yaml is unchanged | test_start_cases.StartCases.test_start_22 | jq .agent.agentName、.agent.options.model、.agent.options.reasoning_effort → JSON 欄位逐一比對；原 roles 與四項設定同步核對。 |
| 23 | an override that changes the tool rewrites the skill call and session name | test_start_cases.StartCases.test_start_23 | jq .customName 與 .goal\|startswith(...) → JSON 欄位相等及 str.startswith()。 |
| 24 | a Codex implement override opens with $git-commit-writer and the change's subject | test_start_cases.StartCases.test_start_24 | jq .goal 的兩項 contains 與一項排除 → goal 原文比對，保留空格與完整主旨。 |
| 25 | an override that keeps the tool keeps the prompt and session name | test_start_cases.StartCases.test_start_25 |  |
| 26 | an existing reviewer session is recorded and not reopened | test_start_cases.StartCases.test_start_26 |  |
| 27 | a reused reviewer's round 1 message names the loop round, the report directory and the handoff writer | test_start_cases.StartCases.test_start_27 | 動態 grep -qF $R-add-export/.../reviews/ → 插值後比對最後的 reviewer 訊息中含原絕對目錄。 grep 樣式 「^rev-9&#92;t」→ grep() 沿用原樣式。 |
| 28 | a Claude Code reviewer with the example prompt's $ changed to / opens with /change-impl-review, the report directory and --report | test_start_cases.StartCases.test_start_28 | jq -r .goal 與 .agent.agentName=="claude" → JSON 字串與欄位比對，保留提示前綴、目錄與 --report。 |
| 29 | the example review template opens round 1 with the report directory, writer, --report and the handed-over commit | test_start_cases.StartCases.test_start_29 | jq -r .goal → JSON goal 原文，比對原 SHA 與其餘四段固定字串。 |
| 30 | an unknown reviewer session is refused | test_start_cases.StartCases.test_start_30 |  |
| 31 | without a host in roles.yaml every role records host xirp | test_start_cases.StartCases.test_start_31 |  |
| 32 | a role that sets host: herdr records it, and the implementer still opens through Xirp | test_start_cases.StartCases.test_start_32 |  |
| 33 | outside herdr the herdr role uses herdr_session from roles.yaml | test_start_cases.StartCases.test_start_33 |  |
| 34 | inside a herdr pane the herdr role uses the pane's session | test_start_cases.StartCases.test_start_34 |  |
| 35 | without herdr_session the herdr role uses the default session | test_start_cases.StartCases.test_start_35 |  |
| 36 | an unknown host is refused, naming the role and the accepted hosts, and nothing opens | test_start_cases.StartCases.test_start_36 | grep 樣式 「status&#92;&#124;integration&#92;&#124;version」→ grep(invert=True) 沿用原樣式。 |

## finish

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | a current passing review opens one finish session | test_finish_cases.FinishCases.test_finish_01 | jq .worktreePath==$w and .customName==... → 讀 JSON 同時比對 worktreePath 與 customName；仍檢查建立數與 finish.session。 |
| 02 | a template without profile sends no Codex profile | test_finish_cases.FinishCases.test_finish_02 | jq .agent.options\|has("profile")\|not → options 缺欄或為 null 時視為無 profile，否則須為物件且無 profile 鍵。 |
| 03 | a Codex template profile is passed to the new session | test_finish_cases.FinishCases.test_finish_03 | jq .agent.options.profile == "handoff-net" → JSON options.profile 比對。 |
| 04 | a second handoff-finish reuses the open finish session | test_finish_cases.FinishCases.test_finish_04 | grep 樣式 「already open.*sess-1」→ grep() 沿用原樣式。 |
| 05 | a recorded finish session that is gone is replaced by a new one | test_finish_cases.FinishCases.test_finish_05 |  |
| 06 | refuses a changes-required review | test_finish_cases.FinishCases.test_finish_06 |  |
| 07 | refuses a blocked pass | test_finish_cases.FinishCases.test_finish_07 |  |
| 08 | refuses a pass after a new commit and names both commits | test_finish_cases.FinishCases.test_finish_08 | 動態 BRE $X4 → 插入通過審查時的完整 SHA 後以 grep() 比對。 |
| 09 | refuses a pass superseded by a new implement record | test_finish_cases.FinishCases.test_finish_09 |  |
| 10 | refuses when the worktree has uncommitted changes | test_finish_cases.FinishCases.test_finish_10 |  |
| 11 | refuses when the loop already finished | test_finish_cases.FinishCases.test_finish_11 |  |
| 12 | a blocked finish is retried by messaging the existing finish session | test_finish_cases.FinishCases.test_finish_12 | grep 樣式 「^fin-9」→ grep() 沿用原樣式。 |
| 13 | the finish retry message keeps tasks pending final acceptance unticked without asking | test_finish_cases.FinishCases.test_finish_13 |  |
| 14 | an unarchived blocked finish asks to run openspec-commit again | test_finish_cases.FinishCases.test_finish_14 | grep 樣式 「^fin-9」→ grep() 沿用原樣式。 |
| 15 | a blocked finish whose session is gone opens a new finish session | test_finish_cases.FinishCases.test_finish_15 |  |
| 16 | a clean archived finish worktree refuses retry and directs the user to manual completion | test_finish_cases.FinishCases.test_finish_16 |  |
| 17 | the archived replacement fixture has a clean separate finish worktree, open session and retry claim | test_finish_cases.FinishCases.test_finish_17 |  |
| 18 | an archived finish replacement refuses and directs the user to manual completion | test_finish_cases.FinishCases.test_finish_18 |  |
| 19 | an archived finish replacement leaves the fake host state unchanged | test_finish_cases.FinishCases.test_finish_19 | diff -qr → 以相對路徑對照目錄與檔案位元組，確認兩份假宿主狀態相同。 |
| 20 | an archived finish replacement leaves both loop copies unchanged | test_finish_cases.FinishCases.test_finish_20 | cmp -s → 讀取並比對兩份 loop.yaml 的位元組，也用於第 26 列。 |
| 21 | an archived finish replacement leaves the retry claim in place | test_finish_cases.FinishCases.test_finish_21 |  |
| 22 | an archived finish replacement leaves the worktrees in place | test_finish_cases.FinishCases.test_finish_22 | cmp -s → 比對 worktree list --porcelain 的內容。 |
| 23 | an archived finish with a recorded session gives manual guidance even without --replace | test_finish_cases.FinishCases.test_finish_23 |  |
| 24 | the archived fixture also supports a finish with no recorded session | test_finish_cases.FinishCases.test_finish_24 |  |
| 25 | an archived finish with no recorded session refuses a template change | test_finish_cases.FinishCases.test_finish_25 |  |
| 26 | an archived finish with no recorded session leaves both loop copies unchanged | test_finish_cases.FinishCases.test_finish_26 |  |
| 27 | first finish refuses legacy delivery before touching the session, loop or worktree | test_finish_cases.FinishCases.test_finish_27 | 動態 grep -qF $legacy_loop 與 $expected → 保留 loop 絕對路徑，以及對應舊欄位或 placeholder 的固定內容比對。第 28–30 列共用。 |
| 28 | first finish refuses legacy prompt before touching the session, loop or worktree | test_finish_cases.FinishCases.test_finish_28 |  |
| 29 | retry finish refuses legacy delivery before touching the session, loop or worktree | test_finish_cases.FinishCases.test_finish_29 |  |
| 30 | retry finish refuses legacy prompt before touching the session, loop or worktree | test_finish_cases.FinishCases.test_finish_30 |  |
| 31 | a blocked finish is not retried with uncommitted changes | test_finish_cases.FinishCases.test_finish_31 |  |
| 32 | a finished loop is not retried | test_finish_cases.FinishCases.test_finish_32 |  |
| 33 | a blocked finish is not retried when HEAD does not build on the passing review | test_finish_cases.FinishCases.test_finish_33 |  |
| 34 | finish replacement refuses legacy template without closing the old session or rewriting loop.yaml | test_finish_cases.FinishCases.test_finish_34 | 動態 grep -qF $expected → 比對對應舊欄位或 placeholder 的固定內容。第 35–36 列共用。 |
| 35 | finish replacement refuses legacy delivery without closing the old session or rewriting loop.yaml | test_finish_cases.FinishCases.test_finish_35 |  |
| 36 | finish replacement refuses legacy prompt without closing the old session or rewriting loop.yaml | test_finish_cases.FinishCases.test_finish_36 |  |
| 37 | a blocked finish whose role is replaced opens a new finish session with the finish prompt | test_finish_cases.FinishCases.test_finish_37 | jq .agent.agentName、.customName 與 .goal\|test("openspec-commit add-export") → 讀取 JSON 並比對兩欄，另對 goal 作正規表示式搜尋。 grep 樣式 「finish.yaml action=finish:opened:sess-1」→ grep() 沿用原樣式。 |
| 38 | a finish session opened for a passing review is replaced by a new one | test_finish_cases.FinishCases.test_finish_38 |  |
| 39 | a passing review whose finish has not opened only changes the finish role | test_finish_cases.FinishCases.test_finish_39 |  |
| 40 | a blocked shared finish moved to its own worktree resumes there on the feature branch (codex-role-review-r01/F-08) | test_finish_cases.FinishCases.test_finish_40 | jq .worktreePath==$w → 讀取 JSON 並比對目的 worktree 絕對路徑。 |
| 41 | a finish that cannot open after a replacement sends one attention notice | test_finish_cases.FinishCases.test_finish_41 | jq .kind=="attention" → 最後通知的 JSON kind 相等。 |
| 42 | a blocked finish is not moved onto a feature branch tip other than its commit (codex-role-review-r02/F-08) | test_finish_cases.FinishCases.test_finish_42 |  |
| 43 | a blocked finish is not moved from a worktree that no longer holds its commit (codex-role-review-r03/F-08) | test_finish_cases.FinishCases.test_finish_43 |  |
| 44 | a finish worktree that checked out another commit is not opened (codex-role-review-r03/F-08) | test_finish_cases.FinishCases.test_finish_44 |  |
| 45 | a pass in the separate review worktree lets A finish | test_finish_cases.FinishCases.test_finish_45 |  |
| 46 | finish worktree new detaches A at the head and opens the finish session on the branch | test_finish_cases.FinishCases.test_finish_46 | jq .worktreePath==$w → 讀取 JSON 並比對目的 worktree 絕對路徑。 |
| 47 | finish worktree new does nothing when A is unclean | test_finish_cases.FinishCases.test_finish_47 |  |

## doctor

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | a ready machine has only ok and warn lines, each with its area, and passes | test_doctor_cases.DoctorCases.test_doctor_01 | grep -qv '^\(ok&#92;&#124;warn\) \(base&#92;&#124;host&#92;&#124;harness&#92;&#124;role&#92;&#124;notify\) ' → grep(..., invert=True)，空結果才通過。 |
| 02 | a Claude model is ok and marked not verified | test_doctor_cases.DoctorCases.test_doctor_02 | grep 樣式 「^ok role implement: .*opus.*not verified」→ grep() 沿用原樣式。 |
| 03 | Codex hook trust is a warning that points to /hooks | test_doctor_cases.DoctorCases.test_doctor_03 | grep 樣式 「^warn harness .*codex.*/hooks」→ grep() 沿用原樣式。 |
| 04 | harness lines show the tool version and the host line names Xirp | test_doctor_cases.DoctorCases.test_doctor_04 | grep 樣式 「^ok harness .*codex-cli 0.130.0」→ grep() 沿用原樣式、「^ok host .*xirp」→ grep() 沿用原樣式。 |
| 05 | a missing codex is a failed harness check naming the review role | test_doctor_cases.DoctorCases.test_doctor_05 | grep 樣式 「^fail harness .*review.*codex」→ grep() 沿用原樣式。 |
| 06 | an unregistered Xirp project is a failed host check that shows how to register it | test_doctor_cases.DoctorCases.test_doctor_06 | grep 樣式 「^fail host .*xirp project add」→ grep() 沿用原樣式。 |
| 07 | a missing notifier is only a warning | test_doctor_cases.DoctorCases.test_doctor_07 | grep 樣式 「^warn notify 」→ grep() 沿用原樣式。 |
| 08 | with only telegram-notify.py installed, an ok notify line names it | test_doctor_cases.DoctorCases.test_doctor_08 | grep -qxF "ok notify notifier $NH/.config/ai-notify/hooks/telegram-notify.py" → 對同一個 HOME 路徑插值後，用 grep(..., fixed=True, line=True) 比對整行。 |
| 09 | with only a leftover telegram-notify.sh, the warn notify line says there is no notifier and doctor passes | test_doctor_cases.DoctorCases.test_doctor_09 | grep '^warn notify ' 後用 grep -qF 比對 no notifier at $NH/... → grep() 先取警告行後，對同一個 HOME 路徑插值做固定字串比對。 grep 樣式 「^warn notify 」→ grep() 沿用原樣式。 |
| 10 | a Claude Code Stop hook that is not registered is a failed harness check | test_doctor_cases.DoctorCases.test_doctor_10 | grep 樣式 「^fail harness .*claude.*settings.json」→ grep() 沿用原樣式。 |
| 11 | a missing template file fails the base check and nothing else is checked | test_doctor_cases.DoctorCases.test_doctor_11 | grep -q '^\(ok&#92;&#124;fail\) \(host&#92;&#124;harness&#92;&#124;role\)' → grep(..., 原 BRE) 必須空。 grep 樣式 「^fail base .*doc-none.yaml」→ grep() 沿用原樣式。 |
| 12 | an unknown host fails the role check | test_doctor_cases.DoctorCases.test_doctor_12 | awk 匹配 review: 並插入 host → 保留 review: 行，在它後面原樣插入 host: tmux。 grep 樣式 「^fail role review.*xirp, herdr, herdr-app」→ grep() 沿用原樣式。 |
| 13 | handoff-doctor passes all three roles from the example roles.yaml | test_doctor_cases.DoctorCases.test_doctor_13 | 三個 BRE ^ok role implement/review/finish → 逐一用同名角色組出原 BRE 後交給 grep。 |
| 14 | doctor fails the finish role with a legacy delivery | test_doctor_cases.DoctorCases.test_doctor_14 | grep '^fail role finish:' 後用 grep -qF "$expected" → grep 先取角色錯誤行，固定匹配 finish.delivery。 |
| 15 | doctor fails the finish role with a legacy prompt | test_doctor_cases.DoctorCases.test_doctor_15 | kv_get finish.prompt 附加 {delivery} → kvfile.load(...).value("finish.prompt") 後附加原字面字串；錯誤行固定匹配 {delivery}。 |
| 16 | handoff-doctor exits non-zero on a failed check | test_doctor_cases.DoctorCases.test_doctor_16 | grep 樣式 「^fail harness .*review.*codex」→ grep() 沿用原樣式。 |
| 17 | handoff-doctor <change> checks the roles recorded in that loop's loop.yaml | test_doctor_cases.DoctorCases.test_doctor_17 | awk 在 review_template: 後插入第一個 model → 以 str.replace 插入同樣文字及位置；BRE '^ok role review_template&#92;&#124;^ok role review: .*gpt-6.1-terra' 交給 grep。 |
| 18 | handoff-doctor changes no loop file or record and sends nothing to a session | test_doctor_cases.DoctorCases.test_doctor_18 | ls -la 與 cat ./* 快照 → 比對目錄列表與每份可見檔案的位元組；tail 過濾新增呼叫後交給原 BRE 'api send&#92;&#124;session message&#92;&#124;session delete'。 |
| 19 | handoff-start with a missing reviewer tool prints the failed check and opens nothing | test_doctor_cases.DoctorCases.test_doctor_19 | grep 樣式 「handoff-start: fail harness .*review.*codex」→ grep() 沿用原樣式。 |
| 20 | handoff-start prints warnings and still opens the implementer | test_doctor_cases.DoctorCases.test_doctor_20 |  |
| 21 | handoff-role refuses a role whose tool is missing and keeps loop.yaml | test_doctor_cases.DoctorCases.test_doctor_21 | grep 樣式 「handoff-role: fail harness .*review.*claude」→ grep() 沿用原樣式。 |
| 22 | handoff-finish with a missing finish tool prints the failed check and opens nothing | test_doctor_cases.DoctorCases.test_doctor_22 | grep 樣式 「handoff-finish: fail harness .*finish.*codex」→ grep() 沿用原樣式。 |
| 23 | handoff-doctor refuses an unknown change | test_doctor_cases.DoctorCases.test_doctor_23 |  |
| 24 | with Python 3.9 or later, an ok base line shows the Python version | test_doctor_cases.DoctorCases.test_doctor_24 | grep -c '^ok base python3 ' 與 grep -qxF "ok base python3 $pyver" → grep 計數及以同一個直譯器的 platform.python_version() 組出原整行字串。 grep 樣式 「^ok base python3 」→ grep() 沿用原樣式。 |
| 25 | handoff-doctor prints a fail base line naming Python 3.9 or later and with no python3 exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_25 | 第 25–28 列共用 BRE「^fail base .*Python 3&#92;.9 or later」→ 以 grep() 逐行匹配；3.8 另檢查 fail base 行含 3.8.18。 |
| 26 | handoff-doctor prints a fail base line naming Python 3.9 or later and with a python3 that exits non-zero exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_26 |  |
| 27 | handoff-doctor prints a fail base line naming Python 3.9 or later and with a python3 that prints no version exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_27 |  |
| 28 | handoff-doctor prints a fail base line naming Python 3.9 or later and with Python 3.8 exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_28 |  |
| 29 | handoff-pi-trust trusts the handoff worktree when Python is usable | test_doctor_cases.DoctorCases.test_doctor_29 | printf JSON 的 worktree key → json.dumps({str(repo): True})；保留原 repo 路徑作為信任鍵。 |
| 30 | handoff-pi-trust on a handoff worktree it would trust with no python3 exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_30 |  |
| 31 | handoff-pi-trust on a handoff worktree it would trust with a python3 that exits non-zero exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_31 |  |
| 32 | handoff-pi-trust on a handoff worktree it would trust with a python3 that prints no version exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_32 |  |
| 33 | handoff-pi-trust on a handoff worktree it would trust with Python 3.8 exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_33 |  |
| 34 | handoff-cleanup prints on stderr that it needs Python 3.9 or later and with no python3 exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_34 | 第 34–37 列共用 BRE「^handoff-cleanup: Python 3&#92;.9 or later is required」→ 以 grep() 逐行匹配。 |
| 35 | handoff-cleanup prints on stderr that it needs Python 3.9 or later and with a python3 that exits non-zero exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_35 |  |
| 36 | handoff-cleanup prints on stderr that it needs Python 3.9 or later and with a python3 that prints no version exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_36 |  |
| 37 | handoff-cleanup prints on stderr that it needs Python 3.9 or later and with Python 3.8 exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_37 |  |
| 38 | handoff-finish prints the fail base line naming Python 3.9 or later and with no python3 exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_38 | 第 38–41 列共用 BRE「^handoff-finish: fail base .*Python 3&#92;.9 or later」→ 以 grep() 逐行匹配。 |
| 39 | handoff-finish prints the fail base line naming Python 3.9 or later and with a python3 that exits non-zero exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_39 |  |
| 40 | handoff-finish prints the fail base line naming Python 3.9 or later and with a python3 that prints no version exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_40 |  |
| 41 | handoff-finish prints the fail base line naming Python 3.9 or later and with Python 3.8 exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_41 |  |
| 42 | handoff-start prints the fail base line naming Python 3.9 or later and with no python3 exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_42 | 第 42–45 列共用 BRE「^handoff-start: fail base .*Python 3&#92;.9 or later」→ 以 grep() 逐行匹配。 |
| 43 | handoff-start prints the fail base line naming Python 3.9 or later and with a python3 that exits non-zero exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_43 | find "$PS" -name loop.yaml 無結果 → pathlib.rglob("loop.yaml") 空列表。第 42–45 列共用。 |
| 44 | handoff-start prints the fail base line naming Python 3.9 or later and with a python3 that prints no version exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_44 |  |
| 45 | handoff-start prints the fail base line naming Python 3.9 or later and with Python 3.8 exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_45 |  |
| 46 | handoff-role prints the fail base line naming Python 3.9 or later and with no python3 exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_46 | 第 46–49 列共用 BRE「^handoff-role: fail base .*Python 3&#92;.9 or later」→ 以 grep() 逐行匹配。 |
| 47 | handoff-role prints the fail base line naming Python 3.9 or later and with a python3 that exits non-zero exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_47 |  |
| 48 | handoff-role prints the fail base line naming Python 3.9 or later and with a python3 that prints no version exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_48 |  |
| 49 | handoff-role prints the fail base line naming Python 3.9 or later and with Python 3.8 exits 1 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_49 |  |
| 50 | handoff-route --foreground writes nothing and with no python3 exits 0 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_50 |  |
| 51 | handoff-route --foreground writes nothing and with a python3 that exits non-zero exits 0 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_51 |  |
| 52 | handoff-route --foreground writes nothing and with a python3 that prints no version exits 0 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_52 |  |
| 53 | handoff-route --foreground writes nothing and with Python 3.8 exits 0 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_53 |  |
| 54 | handoff-route with HANDOFF_ROUTE_WAIT=1 writes nothing and with no python3 exits 0 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_54 |  |
| 55 | handoff-route with HANDOFF_ROUTE_WAIT=1 writes nothing and with a python3 that exits non-zero exits 0 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_55 |  |
| 56 | handoff-route with HANDOFF_ROUTE_WAIT=1 writes nothing and with a python3 that prints no version exits 0 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_56 |  |
| 57 | handoff-route with HANDOFF_ROUTE_WAIT=1 writes nothing and with Python 3.8 exits 0 without starting the runtime | test_doctor_cases.DoctorCases.test_doctor_57 |  |
| 58 | handoff-route (fg) exits 0 and writes nothing when Python answers its version but the runtime fails | test_doctor_cases.DoctorCases.test_doctor_58 | grep -c '^probe ' 與 '^run .* route' → len(grep(..., 原 BRE)) 均須是 1。第 59 列使用相同翻譯。 |
| 59 | handoff-route (wait) exits 0 and writes nothing when Python answers its version but the runtime fails | test_doctor_cases.DoctorCases.test_doctor_59 |  |
| 60 | handoff-route routes the same waiting record when Python is usable | test_doctor_cases.DoctorCases.test_doctor_60 |  |
| 61 | doctor refuses default Xirp for an Antigravity role | test_doctor_cases.DoctorCases.test_doctor_61 | grep 樣式 「^fail role implement:.*xirp.*herdr.*herdr-app」→ grep() 沿用原樣式。 |
| 62 | start refuses Antigravity on Xirp before opening anything | test_doctor_cases.DoctorCases.test_doctor_62 | grep 樣式 「xirp.*herdr.*herdr-app」→ grep() 沿用原樣式。 |
| 63 | doctor reports how to install the missing Antigravity Stop hook | test_doctor_cases.DoctorCases.test_doctor_63 | grep 樣式 「^fail harness implement:.*hooks.json.*scripts/handoff/install.sh」→ grep() 沿用原樣式。 |
| 64 | doctor sees the Antigravity version, renamed hook group and herdr integration | test_doctor_cases.DoctorCases.test_doctor_64 | printf Antigravity JSON → json.dumps 產生同一個 my-handoff Stop 命令結構。 grep 樣式 「^ok harness implement: agy 1.5.22」→ grep() 沿用原樣式、「^ok harness implement: Antigravity Stop hook registered」→ grep() 沿用原樣式、「^ok harness implement: herdr antigravity-cli integration installed」→ grep() 沿用原樣式。 |

## herdr

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | a herdr loop checks herdr and the server of herdr_session, and not Xirp | test_herdr_cases.HerdrCases.test_herdr_01 | grep 樣式 「^ok host .*herdr 0.9.5」→ grep() 沿用原樣式、「^ok host .*work」→ grep() 沿用原樣式、「^work&#92;tstatus server」→ grep() 沿用原樣式。 |
| 02 | inside a herdr pane the check uses the pane's session | test_herdr_cases.HerdrCases.test_herdr_02 | grep 樣式 「^dev&#92;tstatus server」→ grep() 沿用原樣式、「^work&#92;t」→ grep() 沿用原樣式。 |
| 03 | a herdr server that is not running fails the host check | test_herdr_cases.HerdrCases.test_herdr_03 | grep 樣式 「^fail host .*not running」→ grep() 沿用原樣式。 |
| 04 | handoff-start refuses when the herdr server is not running and opens nothing on any host | test_herdr_cases.HerdrCases.test_herdr_04 | grep 樣式 「handoff-start: fail host .*not running」→ grep() 沿用原樣式、「agent start&#92;&#124;workspace create&#92;&#124;worktree open」→ grep() 沿用原樣式。 |
| 05 | a missing herdr integration for a herdr role's tool is a warning | test_herdr_cases.HerdrCases.test_herdr_05 | grep 樣式 「^warn harness review, finish: .*herdr.*codex.*integration」→ grep() 沿用原樣式、「^warn harness implement: .*integration」→ grep() 沿用原樣式。 |
| 06 | a missing herdr command fails the host check | test_herdr_cases.HerdrCases.test_herdr_06 | grep 樣式 「^fail host .*herdr command was not found」→ grep() 沿用原樣式。 |
| 07 | a missing repository workspace is opened, then the loop's worktree workspace under it | test_herdr_cases.HerdrCases.test_herdr_07 | cut -f2 + awk 的前兩欄 → split("\t")[1].split()[:2]，接著用同一 BRE 排除 preflight。 grep 樣式 「^status server&#92;&#124;^integration status&#92;&#124;^--version」→ grep(invert=True) 沿用原樣式。 |
| 08 | the implementer's tab is named after the template | test_herdr_cases.HerdrCases.test_herdr_08 |  |
| 09 | Claude Code starts with the template's model, effort and name | test_herdr_cases.HerdrCases.test_herdr_09 | grep 樣式 「agent start impl-[a-z0-9]+ --kind claude --pane w2:p1 -- --model opus --effort high --name claude - impl - add-export$」→ grep(extended=True) 沿用原樣式。 |
| 10 | the implement prompt is sent separately and waits only until the agent starts working | test_herdr_cases.HerdrCases.test_herdr_10 | grep 樣式 「^w2:p1&#92;t.*openspec-apply-change add-export」→ grep() 沿用原樣式、「--wait --until working --until blocked --timeout [0-9]」→ grep() 沿用原樣式。 |
| 11 | every workspace and tab opens without focus | test_herdr_cases.HerdrCases.test_herdr_11 |  |
| 12 | loop.yaml records the pane, herdr session, native session ID, tab and the workspace the loop opened | test_herdr_cases.HerdrCases.test_herdr_12 |  |
| 13 | a shared herdr reviewer opens in a new tab of the loop's workspace with Codex's model and effort | test_herdr_cases.HerdrCases.test_herdr_13 | grep -c "worktree open --workspace w1 --path $QW --label add-export --no-focus" → len(grep(calls, f"...{self.shared}..."))，保留 BRE。 grep 樣式 「review-[a-z0-9]+ --kind codex --pane w2:p2 -- -m gpt-6.1-sol -c model_reasoning_effort=high$」→ grep(extended=True) 沿用原樣式、「^w2:p2&#92;t.*change-impl-review add-export」→ grep() 沿用原樣式。 |
| 14 | changes-required is sent to the implementer's pane | test_herdr_cases.HerdrCases.test_herdr_14 | grep 樣式 「^w2:p1&#92;t.*changes-required」→ grep() 沿用原樣式。 |
| 15 | the routing log shows a herdr role's model from its template, marked as such | test_herdr_cases.HerdrCases.test_herdr_15 | grep 樣式 「02-review.yaml action=implementer:messaged:w2:p1 .*model=gpt-6.1-sol(template)」→ grep() 沿用原樣式。 |
| 16 | a reviewer pane that now runs a shell gets no text and the record stays unprocessed | test_herdr_cases.HerdrCases.test_herdr_16 |  |
| 17 | a reviewer waiting on a dialog gets no text and no second notice | test_herdr_cases.HerdrCases.test_herdr_17 |  |
| 18 | a pane whose agent has another native session is treated as gone | test_herdr_cases.HerdrCases.test_herdr_18 |  |
| 19 | a retry sends the review message to the recorded pane once | test_herdr_cases.HerdrCases.test_herdr_19 | grep 樣式 「^w2:p2&#92;t.*第 2 輪」→ grep() 沿用原樣式。 |
| 20 | a reviewer stopped at a trust dialog keeps its pane, sends one notice naming its workspace and tab, and answers nothing | test_herdr_cases.HerdrCases.test_herdr_20 | jq .detail\|test("w2:t2")、test("codex - review - add-export")、test("w2[^:]")，以及 .next\|test("handoff-route --foreground") → 分欄逐項 re.search。 grep 樣式 「^w2:p2」→ grep() 沿用原樣式。 |
| 21 | the dialog is notified only once | test_herdr_cases.HerdrCases.test_herdr_21 |  |
| 22 | a foreground retry sends the review prompt to the same pane and marks the record processed | test_herdr_cases.HerdrCases.test_herdr_22 | grep 樣式 「^w2:p2&#92;t.*change-impl-review add-export」→ grep() 沿用原樣式。 |
| 23 | an implementer stopped at a dialog keeps its pane and handoff-start says to run it again | test_herdr_cases.HerdrCases.test_herdr_23 |  |
| 24 | running handoff-start again sends the implement prompt to the same pane | test_herdr_cases.HerdrCases.test_herdr_24 | grep 樣式 「^w2:p1&#92;t.*openspec-apply-change」→ grep() 沿用原樣式。 |
| 25 | with the implementer on Xirp and the reviewer on herdr, each message goes through its receiver's host | test_herdr_cases.HerdrCases.test_herdr_25 | grep 樣式 「^w1:p2&#92;t.*change-impl-review」→ grep() 沿用原樣式、「^impl-1&#92;t.*changes-required」→ grep() 沿用原樣式。 |
| 26 | a herdr loop is routed on a machine without xirp | test_herdr_cases.HerdrCases.test_herdr_26 | grep 樣式 「^w2:p2&#92;t.*change-impl-review」→ grep() 沿用原樣式。 |
| 27 | the cleanup preview lists the herdr workspace the loop opened and closes nothing | test_herdr_cases.HerdrCases.test_herdr_27 |  |
| 28 | cleanup closes the loop's herdr workspace once, before its worktree is removed, and keeps the repository workspace | test_herdr_cases.HerdrCases.test_herdr_28 |  |
| 29 | cleanup of a loop in the main worktree closes only the loop's tabs | test_herdr_cases.HerdrCases.test_herdr_29 |  |
| 30 | cleanup of a loop on both hosts deletes the Xirp session and closes the herdr tab | test_herdr_cases.HerdrCases.test_herdr_30 |  |
| 31 | cleanup keeps the worktrees and fails when herdr cannot close the loop's workspace (codex-herdr-r01/F-01) | test_herdr_cases.HerdrCases.test_herdr_31 |  |
| 32 | a rerun of cleanup treats a workspace herdr no longer has as closed | test_herdr_cases.HerdrCases.test_herdr_32 |  |
| 33 | cleanup closes the herdr workspace of a loop whose path has spaces | test_herdr_cases.HerdrCases.test_herdr_33 |  |
| 34 | a reused herdr reviewer's native session ID is recorded (codex-herdr-r01/F-02) | test_herdr_cases.HerdrCases.test_herdr_34 |  |
| 35 | a reused pane now running another session of the same tool gets no prompt | test_herdr_cases.HerdrCases.test_herdr_35 | grep 樣式 「^w9:p1」→ grep() 沿用原樣式。 |
| 36 | an unconfirmed submission is not resent: one notice, the message kept in a file, the record processed (codex-herdr-r01/F-03) | test_herdr_cases.HerdrCases.test_herdr_36 | jq .kind=="attention" and (.detail\|test("w2:p1")) → kind 等值與 detail 的 re.search。 |
| 37 | a stalled prompt gets one more Enter and counts as delivered once the agent starts working | test_herdr_cases.HerdrCases.test_herdr_37 | jq .kind=="review" → kind 等值。 |
| 38 | a prompt still not taken after the extra Enter is kept unconfirmed: one notice, never resent | test_herdr_cases.HerdrCases.test_herdr_38 | jq .kind=="attention" and (.detail\|test("w2:p1")) → kind 等值與 detail 的 re.search。 |
| 39 | an open reviewer waiting on a dialog gets one notice naming its workspace and tab (codex-herdr-r01/F-05) | test_herdr_cases.HerdrCases.test_herdr_39 | jq .kind=="attention" 與 .detail 對 workspace w2、w2:t2、codex - review - add-export 的三個 test → kind 等值與 detail 的三次 re.search。 |
| 40 | a pass waiting for handoff-finish is notified when the finish host is not installed (codex-herdr-r01/F-04) | test_herdr_cases.HerdrCases.test_herdr_40 | jq .kind=="attention" and (.next\|test("handoff-finish add-export")) → kind 等值與 next 的 re.search。 |
| 41 | a host that is not exactly xirp or herdr fails doctor and start, and nothing is created (codex-herdr-r01/F-06) | test_herdr_cases.HerdrCases.test_herdr_41 | grep 樣式 「^fail role implement」→ grep() 沿用原樣式。 |
| 42 | an unconfirmed automatic finish prompt is shown, kept and not taken as opened on the next hook (codex-herdr-r03, r01/F-03) | test_herdr_cases.HerdrCases.test_herdr_42 | jq .kind=="attention" and (.detail\|test("finish-unconfirmed.txt")) → kind 等值與 detail 的 re.search，保留點號模式。 |
| 43 | after the user removes the file, the finish counts as opened without sending the prompt again | test_herdr_cases.HerdrCases.test_herdr_43 |  |
| 44 | a finish retry whose prompt herdr did not confirm is not sent again by the next handoff-finish (codex-herdr-r03, r01/F-03) | test_herdr_cases.HerdrCases.test_herdr_44 |  |
| 45 | a reused reviewer waiting on a dialog gets one notice naming its actual workspace and tab (codex-herdr-r03, r01/F-05) | test_herdr_cases.HerdrCases.test_herdr_45 | jq .detail 對 workspace w9、tab w9:t4、my review 的三個 test → detail 的三次 re.search。 |
| 46 | cleanup never closes a reused reviewer's tab | test_herdr_cases.HerdrCases.test_herdr_46 |  |
| 47 | a herdr stop is logged with its herdr pane and native session, not the inherited Xirp ID (codex-herdr-r03/F-01) | test_herdr_cases.HerdrCases.test_herdr_47 | grep 樣式 「02-implement.yaml action=reviewer:messaged:w2:p2 session=herdr:w2:p1 native=native-w2:p1 model=opus(template)」→ grep() 沿用原樣式。 |
| 48 | after the user clears an unconfirmed finish retry, handoff-finish does not resend it for the same record (codex-herdr-r04, r01/F-03) | test_herdr_cases.HerdrCases.test_herdr_48 | grep 樣式 「already sent.*03-finish.yaml」→ grep() 沿用原樣式。 |
| 49 | a delivered finish retry is sent once per blocked record | test_herdr_cases.HerdrCases.test_herdr_49 |  |
| 50 | two overlapping handoff-finish runs submit the retry for one blocked record once (codex-herdr-r05, r01/F-03) | test_herdr_cases.HerdrCases.test_herdr_50 |  |
| 51 | a finish retry herdr did not send (a dialog) can be retried once the dialog is answered | test_herdr_cases.HerdrCases.test_herdr_51 |  |
| 52 | a manual run logs the stopping session as unknown and names who ran it separately (codex-herdr-r04, r03/F-01) | test_herdr_cases.HerdrCases.test_herdr_52 | grep 樣式 「02-implement.yaml action=reviewer:messaged:w2:p2 session=unknown trigger=herdr:w1:p9 model=opus(template)」→ grep() 沿用原樣式。 |
| 53 | an open repository workspace is reused, and a busy new pane is retried | test_herdr_cases.HerdrCases.test_herdr_53 | grep 樣式 「--kind codex --pane w1:p1 -- -m gpt-x -c model_reasoning_effort=low$」→ grep(extended=True) 沿用原樣式。 |
| 54 | an implementer in the main worktree opens a tab in the repository workspace | test_herdr_cases.HerdrCases.test_herdr_54 |  |
| 55 | replacing a herdr reviewer closes only its tab and clears its session | test_herdr_cases.HerdrCases.test_herdr_55 | grep 樣式 「^tab close w2:t2 」→ grep() 沿用原樣式、「^workspace close」→ grep() 沿用原樣式。 |
| 56 | a herdr reviewer pane that now runs another session is not closed (codex-role-review-r01/F-02) | test_herdr_cases.HerdrCases.test_herdr_56 |  |
| 57 | a herdr reviewer without a recorded tab is not closed (codex-role-review-r01/F-02) | test_herdr_cases.HerdrCases.test_herdr_57 |  |
| 58 | a replacement whose new prompt herdr did not confirm is not sent again (codex-role-review-r02/F-03) | test_herdr_cases.HerdrCases.test_herdr_58 | grep -c "^$np"$'\t' → len(grep(prompts, f"^{pane}\t"))，保留 BRE。 |
| 59 | replacing a finish role whose prompt herdr did not confirm opens the new one with one prompt (codex-role-review-r01/F-05) | test_herdr_cases.HerdrCases.test_herdr_59 | grep -c "^$np"$'\t' → len(grep(prompts, f"^{pane}\t"))，保留 BRE。 grep 樣式 「^tab close」→ grep() 沿用原樣式。 |
| 60 | a name with spaces reaches herdr as one argument (codex-extract-handoff-r01/F-02) | test_herdr_cases.HerdrCases.test_herdr_60 |  |
| 61 | an empty name reaches herdr as the empty value of --name (codex-extract-handoff-r02/F-01) | test_herdr_cases.HerdrCases.test_herdr_61 |  |

## happ

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | a herdr-app loop checks the Herdr app and herdr-core, shows the core version, and not Xirp or herdr | test_happ_cases.HappCases.test_happ_01 | grep 樣式 「^ok host implement, review, finish: .*Herdr app.*herdr-core 0.1.21」→ grep() 沿用原樣式、「xirp&#92;&#124;^ok host .*herdr 0.9」→ grep() 沿用原樣式。 |
| 02 | a closed Herdr app fails the host check and asks to open it | test_happ_cases.HappCases.test_happ_02 | grep 樣式 「^fail host .*Herdr app is not open.*open」→ grep() 沿用原樣式。 |
| 03 | handoff-start refuses while the Herdr app is closed and opens no session on any host | test_happ_cases.HappCases.test_happ_03 | happ_do 的 jq select(.[0]=="do" and .[1]==$c) → Sandbox.happ_do 逐列 json.loads、call[:2] 等值與 jq_c，確認沒有 space.new 或 tab.new。後續同名用法一致。 grep 樣式 「handoff-start: fail host .*Herdr app」→ grep() 沿用原樣式。 |
| 04 | herdr-core that is not running fails the host check | test_happ_cases.HappCases.test_happ_04 | grep 樣式 「^fail host .*herdr-core is not running」→ grep() 沿用原樣式。 |
| 05 | a Herdr app status that exits non-zero fails the host check even with JSON, and start opens nothing (codex-herdr-app-r01/F-03) | test_happ_cases.HappCases.test_happ_05 | happ_do 以 JSON 逐列篩選 do space.new / tab.new，維持兩類命令都沒有的斷言。 grep 樣式 「^fail host .*Herdr app is not open」→ grep() 沿用原樣式。 |
| 06 | a missing herdr-app command fails the host check and names it | test_happ_cases.HappCases.test_happ_06 | grep 樣式 「^fail host .*herdr-app command was not found」→ grep() 沿用原樣式。 |
| 07 | a missing hc command fails the host check and names it | test_happ_cases.HappCases.test_happ_07 | grep 樣式 「^fail host .*hc command .*not found」→ grep() 沿用原樣式。 |
| 08 | host: herdr-app is recorded for every role and no herdr TUI or Xirp command is used | test_happ_cases.HappCases.test_happ_08 |  |
| 09 | the implementer opens a space named after the change, with Claude's argv, the prompt as its task and no focus | test_happ_cases.HappCases.test_happ_09 | happ_opt 的 jq 索引篩選 $a[.]==$k 並取 $a[.+1]、第一項 // empty → Sandbox.happ_opt 在 JSON 陣列取第一個 "--"+option 的下一項、略過 None 和 False，jq_r 保留原字串或緊湊 JSON。此列取 name、folder、tab、focus、argv、task。 |
| 10 | loop.yaml records the terminal, space, tab and the space the loop opened | test_happ_cases.HappCases.test_happ_10 |  |
| 11 | a shared reviewer opens as a tab in the loop's space with Codex's argv | test_happ_cases.HappCases.test_happ_11 | happ_do 逐列讀取 JSON、比對 do/tab.new 或 do/space.new。happ_opt 讀 space、name、focus、argv、task 並保留緊湊 argv 文字。 |
| 12 | changes-required is sent to the implementer's idle terminal and the record is processed | test_happ_cases.HappCases.test_happ_12 | grep 樣式 「^t1&#92;t.*changes-required」→ grep() 沿用原樣式。 |
| 13 | without HC_TERMINAL_ID the routing log names the session as before, with the herdr-app role's template model | test_happ_cases.HappCases.test_happ_13 | grep 樣式 「02-review.yaml action=implementer:messaged:t1 session=chirp-1 model=gpt-6.1-sol(template)」→ grep() 沿用原樣式。 |
| 14 | with HC_TERMINAL_ID the routing log names herdr-app:<terminal>, never an inherited Xirp ID | test_happ_cases.HappCases.test_happ_14 | grep 樣式 「03-implement.yaml action=reviewer:messaged:t2 session=herdr-app:t1 native=native-1 model=opus(template)」→ grep() 沿用原樣式、「^t2&#92;t.*第 2 輪」→ grep() 沿用原樣式。 |
| 15 | a reviewer at a permission dialog gets no text, one notice naming its space and tab, and the record stays unprocessed | test_happ_cases.HappCases.test_happ_15 | jq .kind=="attention" 與 .detail 對 permission、add-export、codex - review - add-export 的三個 test → kind 等值與 detail 的三次 re.search。 |
| 16 | after the dialog is answered a foreground retry sends the round once | test_happ_cases.HappCases.test_happ_16 | grep 樣式 「^t2&#92;t.*第 3 輪」→ grep() 沿用原樣式。 |
| 17 | a reviewer terminal that has finished gets no text and the delivery fails | test_happ_cases.HappCases.test_happ_17 | grep 樣式 「05-implement.yaml action=reviewer:send-failed:t2」→ grep() 沿用原樣式。 |
| 18 | a reviewer terminal that now runs a shell gets no text, even with the agent's stale idle status (codex-herdr-app-r01/F-02) | test_happ_cases.HappCases.test_happ_18 |  |
| 19 | a reviewer that reports no status gets no text, since idle cannot be confirmed (codex-herdr-app-r01/F-02) | test_happ_cases.HappCases.test_happ_19 |  |
| 20 | a send that did not start a turn is kept in an unconfirmed file and not sent again | test_happ_cases.HappCases.test_happ_20 |  |
| 21 | a first prompt with no started turn is kept unconfirmed with one notice and not resent | test_happ_cases.HappCases.test_happ_21 | jq .kind=="attention" → kind 等值。happ_do 逐列讀取 do/tab.new 並以 splitlines 計數。 |
| 22 | an implementer first prompt handoff-start cannot confirm gets one attention notice and is not resent (codex-herdr-app-r01/F-04) | test_happ_cases.HappCases.test_happ_22 | jq .kind=="attention"、.detail 對 implementer/t1 的 test、.next 對 implementer-unconfirmed.txt 的 test → kind 等值及分欄 re.search；happ_do 篩選 do/space.new 後計數。 |
| 23 | a handoff-start retry after the dialog whose prompt is still not observed keeps the terminal and notifies once (codex-herdr-app-r02, r01/F-04) | test_happ_cases.HappCases.test_happ_23 | jq .kind=="attention" and (.next\|test("implementer-unconfirmed.txt")) → kind 等值及 next 的 re.search；逐列檢查 space.new 一筆且 tab.new 無。 |
| 24 | a reviewer whose first prompt waits on a dialog keeps its tab and gets one notice naming its space and tab | test_happ_cases.HappCases.test_happ_24 | jq .kind=="attention"、.detail 對 add-export 與 codex - review - add-export 的 test、.next 對 handoff-route --foreground 的 test → kind 等值及分欄 re.search。 |
| 25 | a waiting reviewer whose terminal hc cannot report on keeps its tab and no second one opens (codex-herdr-app-r01/F-05) | test_happ_cases.HappCases.test_happ_25 | happ_do 取 do/tab.new 的 JSONL 列數，保留原本只開一個 tab。 |
| 26 | after the dialog a retry takes the handed prompt as delivered without opening or sending again | test_happ_cases.HappCases.test_happ_26 | happ_do 取 do/tab.new 的 JSONL 列數，保留原本只開一個 tab。 |
| 27 | a reviewer with worktree new opens a space of its own | test_happ_cases.HappCases.test_happ_27 | happ_do 選 do/space.new 後取最後一列；happ_opt 取 name、folder、tab；另確認 do/tab.new 沒有列。 |
| 28 | with the implementer on Xirp and the reviewer on the Herdr app, each message goes through its receiver's CLI | test_happ_cases.HappCases.test_happ_28 | happ_do 選 do/space.new，happ_opt 取 --name 的下一項。 grep 樣式 「^impl-1&#92;t.*changes-required」→ grep() 沿用原樣式、「^t1&#92;t.*第 2 輪」→ grep() 沿用原樣式。 |
| 29 | the cleanup preview lists the Herdr app space the loop opened, once, and closes nothing | test_happ_cases.HappCases.test_happ_29 |  |
| 30 | cleanup with the Herdr app closed fails, asks to open it and removes no worktree | test_happ_cases.HappCases.test_happ_30 |  |
| 31 | cleanup closes the loop's space before removing the worktree, removes its terminals and keeps the branch | test_happ_cases.HappCases.test_happ_31 | happ_do 選 do/space.close 後用 jq_c 輸出 JSONL，保留對 '"--confirmed","true"' 的字面檢查。 |
| 32 | a role in a space the loop did not open has only its tab closed | test_happ_cases.HappCases.test_happ_32 | grep 樣式 「^spU&#92;t」→ grep() 沿用原樣式。 |
| 33 | cleanup after a reviewer was reopened closes the loop's space with the old tab and removes the old terminal (codex-herdr-app-r02/F-01) | test_happ_cases.HappCases.test_happ_33 |  |
| 34 | an old reviewer terminal the app no longer shows is still removed from herdr-core (codex-herdr-app-r02/F-01) | test_happ_cases.HappCases.test_happ_34 |  |
| 35 | with a user tab in the loop's space, the reopened reviewer's old tab is listed and closed too, and the user's tab stays (codex-herdr-app-r02/F-01) | test_happ_cases.HappCases.test_happ_35 | jq -r .state 讀 term-t4 → json.loads(...).get("state") 比對 live。 |
| 36 | an old reviewer tab in another space with a user tab is previewed and closed alone (codex-herdr-app-r03/F-01) | test_happ_cases.HappCases.test_happ_36 | jq -r .state 讀 term-t4 → JSON state 比對 live。預覽的 grep/sed/排序 → grep 後 re.sub 將類型轉成 .close，再排序列表。 grep 樣式 「^sp2&#92;t」→ grep() 沿用原樣式。 |
| 37 | an old reviewer space holding only loop resources is previewed and closed, leaving no space behind (codex-herdr-app-r03/F-01) | test_happ_cases.HappCases.test_happ_37 | 預覽的 grep/sed/排序 → grep 後 re.sub 將類型轉成 .close，再排序列表。 |
| 38 | a space holding a tab the user added keeps that tab: only the loop's tabs close (codex-herdr-app-r01/F-01) | test_happ_cases.HappCases.test_happ_38 | jq -r .state 讀 term-t3 → JSON state 比對 live。 grep 樣式 「^sp1&#92;t」→ grep() 沿用原樣式。 |
| 39 | a loop tab that also holds a terminal the loop did not open is not closed and the worktree is kept (codex-herdr-app-r01/F-01) | test_happ_cases.HappCases.test_happ_39 |  |
| 40 | an existing Herdr app terminal running the review harness can be reused as the reviewer | test_happ_cases.HappCases.test_happ_40 | jq -n 建立 t9 終端 JSON → Python dict 以 jq_c 序列化，保留 argv 陣列、turn 整數與 labels 欄位。 |
| 41 | cleanup never closes or removes a reused terminal | test_happ_cases.HappCases.test_happ_41 |  |
| 42 | a reviewer terminal that does not exist is refused | test_happ_cases.HappCases.test_happ_42 |  |
| 43 | Herdr app starts Antigravity with trust for this worktree only and -i for the appended task | test_happ_cases.HappCases.test_happ_43 | jq -nc --arg wt / tojson → 內層 jq_c({"trustedWorkspaces": [str(worktree)]}) 產生 settings 字串，外層 jq_c 產生 argv 緊湊 JSON；happ_opt 取實際 argv。 |
| 44 | Herdr app opens the Antigravity reviewer and passes its slash skill prompt | test_happ_cases.HappCases.test_happ_44 | happ_do 取 do/tab.new，happ_opt 讀 argv 與 task。argv 沿用 43 的雙層 JSON，task 保留 BRE 起首錨點。 grep 樣式 「^/change-impl-review add-export」→ grep() 沿用原樣式。 |
| 45 | the existing Antigravity reviewer passes the foreground check and receives the next round via hc send | test_happ_cases.HappCases.test_happ_45 | grep 樣式 「^t2&#92;t.*第 2 輪.*change-impl-review」→ grep() 沿用原樣式。 |

## hookinstall

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | installs the commands and the hook, without the bash libraries | test_hookinstall_cases.HookinstallCases.test_hookinstall_01 |  |
| 02 | installs the Python runtime package handoff_runtime/ beside the hook | test_hookinstall_cases.HookinstallCases.test_hookinstall_02 | diff -r → tree() 快照比對目錄、相對路徑與檔案位元組。 |
| 03 | upgrading from the bash runtime (lib/ and bash entries only) ends as a fresh install | test_hookinstall_cases.HookinstallCases.test_hookinstall_03 | jq '[.hooks.Stop[]?.hooks[]? \| select(.command \| test("handoff-route"))] \| length' → handoff_count() 遍歷 Stop 事件與 hooks，對原命令做同一個比對後計數。第 03–08 列共用；舊版安裝的 jq -n 固定結構改用 Python 字典，保留各自的 statusMessage。 |
| 04 | a half-installed runtime (handoff_runtime/ in place, old entries and lib/ still there) ends as a fresh install | test_hookinstall_cases.HookinstallCases.test_hookinstall_04 |  |
| 05 | an installed entry truncated by an interrupted install is replaced by a rerun | test_hookinstall_cases.HookinstallCases.test_hookinstall_05 |  |
| 06 | a truncated file in handoff_runtime/ is replaced by a rerun | test_hookinstall_cases.HookinstallCases.test_hookinstall_06 |  |
| 07 | files in the installed handoff_runtime/ that the source no longer has are removed by a rerun | test_hookinstall_cases.HookinstallCases.test_hookinstall_07 |  |
| 08 | registers exactly one Stop hook for Claude Code and Codex after two runs | test_hookinstall_cases.HookinstallCases.test_hookinstall_08 |  |
| 09 | creates the handoff-net Codex profile with network access | test_hookinstall_cases.HookinstallCases.test_hookinstall_09 |  |
| 10 | never overwrites an existing handoff-net profile | test_hookinstall_cases.HookinstallCases.test_hookinstall_10 |  |
| 11 | tells the user to trust the Codex hook and leaves Codex trust state alone | test_hookinstall_cases.HookinstallCases.test_hookinstall_11 |  |
| 12 | installed handoff-start runs with the installed library | test_hookinstall_cases.HookinstallCases.test_hookinstall_12 |  |
| 13 | names the new Codex Stop hook and leaves the Claude Code hook format alone | test_hookinstall_cases.HookinstallCases.test_hookinstall_13 | jq -r 選 command 後取 statusMessage \| join("\|") → name_of() 比對完整命令並將 None 視為空串後以直線連接。jq '[.. \| objects \| select(has("statusMessage"))] \| length' → names() 遞迴尋找含該欄的字典並要求空。第 14、16 列共用 name_of()。 |
| 14 | fills absent, null, empty and whitespace handoff names in place | test_hookinstall_cases.HookinstallCases.test_hookinstall_14 | jq -n + fromjson 產生 absent/null/empty/whitespace → Python 字典分別省略欄位或寫入 None、""、"   "。jq '[.hooks.Stop[]?.hooks[]?] \| length' → len(stop_hooks(...))。 |
| 15 | keeps a custom handoff name and a third-party Stop hook unchanged across two runs without touching trust | test_hookinstall_cases.HookinstallCases.test_hookinstall_15 | jq -n 複製固定 Stop 結構 → Python 建出含自訂名稱、第三方命令、額外欄位與信任設定的同一個 fixture。兩次 jq -S . 輸出比較 → 反序列化 JSON 字典後精確相等。 |
| 16 | naming an existing handoff hook changes only its statusMessage | test_hookinstall_cases.HookinstallCases.test_hookinstall_16 | jq -n 產生未命名與第三方並存的固定 Stop 結構 → Python 字典。jq -S 'walk(if type == "object" then del(.statusMessage) else . end)' → without_names() 遞迴移除所有 statusMessage，再和原字典精確相等。 |
| 17 | installer creates Antigravity hooks.json with the expanded route command | test_hookinstall_cases.HookinstallCases.test_hookinstall_17 | jq '[.[] \| .Stop[]? \| select(.command \| contains("handoff-route"))] \| length' → agy_count() 遍歷各群組 Stop，計數命令包含 handoff-route 的處理器。第 17–19、21–22、25–26 列共用。jq -e '.[ "agent-handoff" ].Stop == [...]' → Python 清單完整比較，保留命令和 10 秒定時。 |
| 18 | installer appends the Antigravity handler and preserves all existing groups, events and handlers | test_hookinstall_cases.HookinstallCases.test_hookinstall_18 | jq -S . → JSON 字典。jq -e 逐欄比對 herdr、telegram-notify、PreInvocation 及 Stop 追加項 → Python 保留同四項精確比較。 |
| 19 | reinstall leaves the registered Antigravity file byte-for-byte unchanged | test_hookinstall_cases.HookinstallCases.test_hookinstall_19 |  |
| 20 | the documented rollback preserves the preexisting Antigravity hooks | test_hookinstall_cases.HookinstallCases.test_hookinstall_20 | jq 依命令移除追加 Stop 處理器，且條件式刪除空 Stop 或空群組 → Python 執行同樣的刪除步驟。jq -S . 的比對改為結構精確相等。 |
| 21 | installer preserves 1 Antigravity registration(s) in custom groups across two runs | test_hookinstall_cases.HookinstallCases.test_hookinstall_21 | jq -n 'reduce range($n)...' → 字典推導建立含原名和原命令的自訂群組。第 22 列使用相同翻譯。 |
| 22 | installer preserves 2 Antigravity registration(s) in custom groups across two runs | test_hookinstall_cases.HookinstallCases.test_hookinstall_22 |  |
| 23 | installer rejects malformed Antigravity group or Stop list without modifying it | test_hookinstall_cases.HookinstallCases.test_hookinstall_23 |  |
| 24 | installer rejects malformed Antigravity group or Stop list without modifying it | test_hookinstall_cases.HookinstallCases.test_hookinstall_24 |  |
| 25 | installer keeps a relative Antigravity hooks symlink and appends only to the target | test_hookinstall_cases.HookinstallCases.test_hookinstall_25 | jq -S --arg c "$acmd" '.[ "agent-handoff" ].Stop += [...]' → 深複製舊 JSON，追加相同的 command、type、timeout；反序列化 symlink target 後精確比較。 |
| 26 | reinstall leaves the Antigravity symlink and its registered target unchanged | test_hookinstall_cases.HookinstallCases.test_hookinstall_26 |  |
| 27 | installer reports an unresolved Antigravity hook symlink and leaves it in place | test_hookinstall_cases.HookinstallCases.test_hookinstall_27 |  |

## cleanup

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | an unfinished loop is refused and the newest record named | test_cleanup_cases.CleanupCases.test_cleanup_01 |  |
| 02 | a worktree with uncommitted changes stops cleanup and is named | test_cleanup_cases.CleanupCases.test_cleanup_02 | 動態 BRE $B → 呼叫 grep() 時傳入 review worktree 的完整路徑。 |
| 03 | without --yes it lists the sessions and worktrees and changes nothing | test_cleanup_cases.CleanupCases.test_cleanup_03 | 動態 BRE $A、$B、$F → 分別以原路徑餵給 grep()，並保留三個 session 和 --yes。 |
| 04 | the preview names the Work Items it will archive | test_cleanup_cases.CleanupCases.test_cleanup_04 | 動態/路徑 BRE work-items/WI-20261119-x → 使用相同 Work Item 相對路徑匹配，另確認檔案存在。 |
| 05 | records and review reports are archived in the main worktree | test_cleanup_cases.CleanupCases.test_cleanup_05 |  |
| 06 | a Work Item in a removed worktree is archived with its files | test_cleanup_cases.CleanupCases.test_cleanup_06 |  |
| 07 | each loop session is deleted once | test_cleanup_cases.CleanupCases.test_cleanup_07 |  |
| 08 | loop worktrees are removed and the feature branch is kept | test_cleanup_cases.CleanupCases.test_cleanup_08 |  |
| 09 | the archive stays out of Git | test_cleanup_cases.CleanupCases.test_cleanup_09 | wc -l 的 0 → Git status 為空。 |
| 10 | an implementer in the main worktree keeps the main worktree | test_cleanup_cases.CleanupCases.test_cleanup_10 |  |
| 11 | a Work Item in the kept main worktree stays in place | test_cleanup_cases.CleanupCases.test_cleanup_11 |  |
| 12 | --abandon without --yes lists the plan for an unfinished loop and changes nothing | test_cleanup_cases.CleanupCases.test_cleanup_12 |  |
| 13 | --abandon still refuses a worktree with uncommitted changes | test_cleanup_cases.CleanupCases.test_cleanup_13 |  |
| 14 | --abandon --yes archives, deletes the sessions and worktrees, and keeps the branch | test_cleanup_cases.CleanupCases.test_cleanup_14 |  |
| 15 | rerun-records: a refused worktree removal fails cleanup and leaves the worktree and its symlink | test_cleanup_cases.CleanupCases.test_cleanup_15 |  |
| 16 | rerun-records: the rerun completes, removes the worktree and keeps the branch | test_cleanup_cases.CleanupCases.test_cleanup_16 |  |
| 17 | rerun-records: the symlink stays a symlink with its target in the archive | test_cleanup_cases.CleanupCases.test_cleanup_17 |  |
| 18 | rerun-work-item: a refused worktree removal fails cleanup and leaves the worktree and its symlink | test_cleanup_cases.CleanupCases.test_cleanup_18 |  |
| 19 | rerun-work-item: the rerun completes, removes the worktree and keeps the branch | test_cleanup_cases.CleanupCases.test_cleanup_19 |  |
| 20 | rerun-work-item: the symlink stays a symlink with its target in the archive | test_cleanup_cases.CleanupCases.test_cleanup_20 |  |
| 21 | relink-records: the failed run archived the file | test_cleanup_cases.CleanupCases.test_cleanup_21 |  |
| 22 | relink-records: the rerun completes, removes the worktree and keeps the branch | test_cleanup_cases.CleanupCases.test_cleanup_22 |  |
| 23 | relink-records: the archive holds the symlink with its target | test_cleanup_cases.CleanupCases.test_cleanup_23 |  |
| 24 | relink-work-item: the failed run archived the file | test_cleanup_cases.CleanupCases.test_cleanup_24 |  |
| 25 | relink-work-item: the rerun completes, removes the worktree and keeps the branch | test_cleanup_cases.CleanupCases.test_cleanup_25 |  |
| 26 | relink-work-item: the archive holds the symlink with its target | test_cleanup_cases.CleanupCases.test_cleanup_26 |  |
| 27 | unlink-records: the failed run archived the symlink | test_cleanup_cases.CleanupCases.test_cleanup_27 |  |
| 28 | unlink-records: the rerun completes, removes the worktree and keeps the branch | test_cleanup_cases.CleanupCases.test_cleanup_28 |  |
| 29 | unlink-records: the archive holds a regular file with the new content | test_cleanup_cases.CleanupCases.test_cleanup_29 |  |
| 30 | unlink-records: the former link target in the archive is untouched | test_cleanup_cases.CleanupCases.test_cleanup_30 |  |
| 31 | unlink-work-item: the failed run archived the symlink | test_cleanup_cases.CleanupCases.test_cleanup_31 |  |
| 32 | unlink-work-item: the rerun completes, removes the worktree and keeps the branch | test_cleanup_cases.CleanupCases.test_cleanup_32 |  |
| 33 | unlink-work-item: the archive holds a regular file with the new content | test_cleanup_cases.CleanupCases.test_cleanup_33 |  |
| 34 | unlink-work-item: the former link target in the archive is untouched | test_cleanup_cases.CleanupCases.test_cleanup_34 | cd、ls -l 與 cat → 分別擷取原目標相同工作目錄下的 ls -l 輸出及 a.txt 內容，於第 36、39、43 列逐一比對。 |
| 35 | dirlink-records: the failed run archived the directory and its symlink | test_cleanup_cases.CleanupCases.test_cleanup_35 |  |
| 36 | dirlink-records: the rerun is refused, naming the archive failure, and keeps the worktree and branch | test_cleanup_cases.CleanupCases.test_cleanup_36 |  |
| 37 | dirlink-records: the archive is unchanged and the link target was not written through | test_cleanup_cases.CleanupCases.test_cleanup_37 |  |
| 38 | dirlink-work-item: the failed run archived the directory and its symlink | test_cleanup_cases.CleanupCases.test_cleanup_38 |  |
| 39 | dirlink-work-item: the rerun is refused, naming the archive failure, and keeps the worktree and branch | test_cleanup_cases.CleanupCases.test_cleanup_39 |  |
| 40 | dirlink-work-item: the archive is unchanged and the link target was not written through | test_cleanup_cases.CleanupCases.test_cleanup_40 |  |
| 41 | rootlink: the failed run archived a symlink where the Work Item's archive will go | test_cleanup_cases.CleanupCases.test_cleanup_41 |  |
| 42 | rootlink: the rerun is refused and keeps the worktree | test_cleanup_cases.CleanupCases.test_cleanup_42 |  |
| 43 | rootlink: the archived directory the symlink points to is unchanged | test_cleanup_cases.CleanupCases.test_cleanup_43 |  |

## pi

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | a Pi template without billing is refused and names billing | test_pi_cases.PiCases.test_pi_001 |  |
| 02 | an unknown billing value is refused and names subscription and api | test_pi_cases.PiCases.test_pi_002 |  |
| 03 | an effort that is not a Pi thinking level is refused | test_pi_cases.PiCases.test_pi_003 |  |
| 04 | a Codex template that sets billing is refused | test_pi_cases.PiCases.test_pi_004 |  |
| 05 | a gemini harness is refused and names claude, codex, pi and agy | test_pi_cases.PiCases.test_pi_005 |  |
| 06 | a Pi model with a provider/ prefix is refused | test_pi_cases.PiCases.test_pi_006 |  |
| 07 | a listed handoff worktree of a trusted repository is trusted, from any subdirectory | test_pi_cases.PiCases.test_pi_007 | `jq --arg d ... '. + {($d): true}'` → `Fixture.pi_home` 以目錄為鍵產生 trust JSON，12、13 與後續專案共用同一轉換 |
| 08 | the main worktree is left to Pi | test_pi_cases.PiCases.test_pi_008 |  |
| 09 | a worktree without loop.yaml is left to Pi | test_pi_cases.PiCases.test_pi_009 |  |
| 10 | a tracked loop.yaml does not grant trust | test_pi_cases.PiCases.test_pi_010 |  |
| 11 | a loop.yaml that does not list this worktree does not grant trust | test_pi_cases.PiCases.test_pi_011 |  |
| 12 | an untrusted repository's worktree is left to Pi | test_pi_cases.PiCases.test_pi_012 |  |
| 13 | a trusted parent of the main worktree counts | test_pi_cases.PiCases.test_pi_013 |  |
| 14 | the nearest saved decision wins | test_pi_cases.PiCases.test_pi_014 | trust.json 的祖先 true、最近目錄 false 由 JSON 序列化保留 |
| 15 | the trust check never edits trust.json | test_pi_cases.PiCases.test_pi_015 |  |
| 16 | a finish role whose billing does not match stops before any worktree or session | test_pi_cases.PiCases.test_pi_016 |  |
| 17 | two Pi roles in the implementer worktree are refused, naming both | test_pi_cases.PiCases.test_pi_017 |  |
| 18 | the refusal tells the user to give the Pi role worktree: new | test_pi_cases.PiCases.test_pi_018 |  |
| 19 | a second Pi role with worktree: new starts | test_pi_cases.PiCases.test_pi_019 |  |
| 20 | a Pi role without the installed trigger is refused | test_pi_cases.PiCases.test_pi_020 | grep 樣式 「install.sh」→ grep() 沿用原樣式。 |
| 21 | a Pi role in an untrusted repository is refused with the /trust step | test_pi_cases.PiCases.test_pi_021 |  |
| 22 | a Pi implementer is opened through Xirp with model, provider and thinking | test_pi_cases.PiCases.test_pi_022 | `jq -e .agent.agentName=="pi" and .agent.options=={...}` → JSON 欄位與預期完整 options 字典相等 |
| 23 | the implementer worktree gets the Pi settings and stays clean | test_pi_cases.PiCases.test_pi_023 | `jq -c .` → `jq_c(json.loads(...))`，保留緊湊 JSON 的鍵序 |
| 24 | loop.yaml records the implement template's harness, provider, model, effort and billing | test_pi_cases.PiCases.test_pi_024 |  |
| 25 | a Pi role's prompt names Pi and its template model, not handoff-author | test_pi_cases.PiCases.test_pi_025 | `jq -r .goal` → 讀取 create JSON 的 goal，保留固定文字與 ERE 排除 |
| 26 | a branch that tracks .pi/settings.json is refused before a worktree is created | test_pi_cases.PiCases.test_pi_026 | grep 樣式 「settings.json」→ grep() 沿用原樣式。 |
| 27 | a matching Anthropic subscription starts with the warning on stderr | test_pi_cases.PiCases.test_pi_027 |  |
| 28 | handoff-start opens nothing when the credential check fails (codex-pi-handoff-r03/F-04) | test_pi_cases.PiCases.test_pi_028 |  |
| 29 | handoff-start opens nothing when the credential answer cannot be parsed (codex-pi-handoff-r04/F-02) | test_pi_cases.PiCases.test_pi_029 |  |
| 30 | a refused second start writes no Pi settings or exclude rule (codex-pi-handoff-r04/F-01) | test_pi_cases.PiCases.test_pi_030 |  |
| 31 | a Pi override without billing shows the expected form | test_pi_cases.PiCases.test_pi_031 |  |
| 32 | a Pi override is recorded in loop.yaml and roles.yaml is unchanged | test_pi_cases.PiCases.test_pi_032 |  |
| 33 | a Pi override renames the session and keeps a prompt that starts with no skill call | test_pi_cases.PiCases.test_pi_033 |  |
| 34 | a Codex override replaces a Pi template without its provider and billing | test_pi_cases.PiCases.test_pi_034 | `jq -e .agent.agentName=="codex" and (.agent.options\|has("provider")\|not)` → agentName 相等且 options 缺欄、為 null 或為無 provider 鍵的物件 |
| 35 | a Pi override is verified like a template | test_pi_cases.PiCases.test_pi_035 |  |
| 36 | a Pi model its provider does not list fails the role check, naming role, provider and model | test_pi_cases.PiCases.test_pi_036 | grep 樣式 「^fail role review」→ grep() 沿用原樣式。 |
| 37 | a ready Pi role passes with its verified model and Pi version | test_pi_cases.PiCases.test_pi_037 | grep 樣式 「^ok role review: .*openai-codex/gpt-6.2-sol」→ grep() 沿用原樣式、「^ok harness .*pi 0.80.0」→ grep() 沿用原樣式。 |
| 38 | a record written in Pi carries the session's agent identity | test_pi_cases.PiCases.test_pi_038 |  |
| 39 | a failed credential check writes billing unknown and still writes the record | test_pi_cases.PiCases.test_pi_039 |  |
| 40 | a failing credential check writes billing unknown even when it prints ready (codex-pi-handoff-r03/F-04) | test_pi_cases.PiCases.test_pi_040 |  |
| 41 | an unparsable credential answer writes billing unknown (codex-pi-handoff-r04/F-02) | test_pi_cases.PiCases.test_pi_041 |  |
| 42 | a record written outside Pi has no agent section | test_pi_cases.PiCases.test_pi_042 | grep 樣式 「^agent:」→ grep() 沿用原樣式。 |
| 43 | handoff-write takes no agent arguments | test_pi_cases.PiCases.test_pi_043 |  |
| 44 | a record on another provider stops with one notice and is processed | test_pi_cases.PiCases.test_pi_044 | `jt --arg p ... '.detail\|contains($p)'` → 對最後一則 JSON 的 detail 做字面子字串比對。同一轉換適用 45–50 |
| 45 | a record on another model stops with one notice naming the model | test_pi_cases.PiCases.test_pi_045 |  |
| 46 | a record at another effort stops with one notice naming the effort | test_pi_cases.PiCases.test_pi_046 |  |
| 47 | a record with another billing stops with one notice naming the billing | test_pi_cases.PiCases.test_pi_047 |  |
| 48 | a Pi role's record without an agent section stops with one notice | test_pi_cases.PiCases.test_pi_048 |  |
| 49 | a record with an unknown value stops with one notice showing unknown | test_pi_cases.PiCases.test_pi_049 |  |
| 50 | a record without a Pi session ID stops with one notice (codex-pi-handoff-r03/F-03) | test_pi_cases.PiCases.test_pi_050 |  |
| 51 | a matching Pi record is routed as usual | test_pi_cases.PiCases.test_pi_051 | `kinds` 的 `jq -r .kind` → `Sandbox.kinds` 依 JSONL 通知順序連接 kind，後續同 |
| 52 | the notice shows Pi's provider, model, effort and subscription from the record | test_pi_cases.PiCases.test_pi_052 | `jl \| tail -1 \| jq -r .agent` → 最後一則 JSON 的 agent 原字串。同一轉換適用 53–55 |
| 53 | an API record is labelled API | test_pi_cases.PiCases.test_pi_053 |  |
| 54 | the mismatch notice shows unknown billing | test_pi_cases.PiCases.test_pi_054 |  |
| 55 | a manual foreground retry still shows the Pi agent from the record | test_pi_cases.PiCases.test_pi_055 |  |
| 56 | the notifier's dry run titles a Pi handoff with provider and billing | test_pi_cases.PiCases.test_pi_056 |  |
| 57 | a Pi reviewer whose billing no longer matches is not opened, one notice names it, and the record waits | test_pi_cases.PiCases.test_pi_057 | `jt '.detail\|test("billing")'` → 最後一則通知的 detail 透過 `grep` 比對相同正規式 |
| 58 | after the fix the hook opens the Pi reviewer with its settings and sends no second attention | test_pi_cases.PiCases.test_pi_058 | `jq -e .agent.agentName=="pi" and .agent.options.provider=="openai-codex"` 與 `jq -r .defaultProvider` → JSON 欄位逐項比對 |
| 59 | a review worktree with other Pi settings is not opened and the file is kept | test_pi_cases.PiCases.test_pi_059 |  |
| 60 | handoff-finish refuses a Pi finish role that fails verification | test_pi_cases.PiCases.test_pi_060 |  |
| 61 | handoff-finish refuses a passing Pi review that differs from its template | test_pi_cases.PiCases.test_pi_061 |  |
| 62 | handoff-finish accepts a matching passing Pi review | test_pi_cases.PiCases.test_pi_062 |  |
| 63 | a finish retry ignores a passing Pi review that differs from its template | test_pi_cases.PiCases.test_pi_063 |  |
| 64 | a new finish worktree's loop.yaml lists it, so the Pi trigger trusts it | test_pi_cases.PiCases.test_pi_064 |  |
| 65 | reopening finish in the prepared worktree restores its loop.yaml entry | test_pi_cases.PiCases.test_pi_065 |  |
| 66 | a hand-made worktree with the finish worktree's name is left alone and nothing opens | test_pi_cases.PiCases.test_pi_066 |  |
| 67 | a Pi reviewer on herdr gets its settings file and runs Pi on the template's provider, model and thinking | test_pi_cases.PiCases.test_pi_067 | `jq -r .defaultModel` → 讀取 worktree 設定的同名 JSON 欄位 grep 樣式 「--kind pi --pane w2:p1 -- --provider openai-codex --model gpt-6.2-sol --thinking high$」→ grep(extended=True) 沿用原樣式。 |
| 68 | the cleanup preview names the Pi settings it will remove | test_pi_cases.PiCases.test_pi_068 |  |
| 69 | cleanup removes the Pi settings the loop wrote in the main worktree | test_pi_cases.PiCases.test_pi_069 |  |
| 70 | cleanup keeps Pi settings it did not write | test_pi_cases.PiCases.test_pi_070 |  |
| 71 | cleanup keeps identical Pi settings that existed before the loop (codex-pi-handoff-r03/F-01) | test_pi_cases.PiCases.test_pi_071 |  |
| 72 | cleanup of a loop without Pi roles leaves .pi alone | test_pi_cases.PiCases.test_pi_072 |  |
| 73 | the installer puts exactly one Pi trigger in Pi's extensions and installs the trust check | test_pi_cases.PiCases.test_pi_073 |  |
| 74 | the installer tells the user about /reload and /trust | test_pi_cases.PiCases.test_pi_074 |  |
| 75 | Claude Code and Codex keep one Stop hook each | test_pi_cases.PiCases.test_pi_075 | `jq '[.hooks.Stop[]?.hooks[]? \| select(.command \| test("handoff-route"))] \| length'` → 展開預設空的 Stop hook 陣列，依相同 command 搜尋並加總 |
| 76 | handoff-role changes a review role that has not opened, and roles.yaml is unchanged | test_pi_cases.PiCases.test_pi_076 |  |
| 77 | the hook opens the reviewer from the changed role | test_pi_cases.PiCases.test_pi_077 | `jq -e .agent.agentName=="pi" and .customName=="pi - review - add-export"` → JSON 欄位成對相等。診斷改為輸出整個 create 資料 |
| 78 | handoff-role refuses a role whose session is open and names it | test_pi_cases.PiCases.test_pi_078 | `grep "$(kv_get "$rl" reviewer.session)"` → 從同一 loop.yaml 取 reviewer.session 後以原 BRE 模式比對 |
| 79 | handoff-role refuses a Pi role that fails verification and keeps loop.yaml | test_pi_cases.PiCases.test_pi_079 |  |
| 80 | handoff-role refuses a malformed override and shows the form | test_pi_cases.PiCases.test_pi_080 |  |
| 81 | handoff-role changes a finish role that has not opened | test_pi_cases.PiCases.test_pi_081 |  |
| 82 | handoff-role refuses a second Pi role in the implementer worktree | test_pi_cases.PiCases.test_pi_082 |  |
| 83 | handoff-role refuses to change the implementer | test_pi_cases.PiCases.test_pi_083 |  |
| 84 | handoff-role refuses --worktree shared | test_pi_cases.PiCases.test_pi_084 |  |
| 85 | a replacement that fails its checks deletes nothing and keeps loop.yaml | test_pi_cases.PiCases.test_pi_085 |  |
| 86 | a replacement whose old session cannot be deleted keeps loop.yaml | test_pi_cases.PiCases.test_pi_086 |  |
| 87 | the README example replaces an open reviewer and hands the waiting round to the new Pi reviewer | test_pi_cases.PiCases.test_pi_087 | `jq -e --arg w ... '.agent.agentName=="pi" and .worktreePath==$w and (.goal\|test("add-export"))'` → JSON 欄位及相同 goal 樣式比對。保留 README 第一個命令與 delete/send 的相對順序 grep 樣式 「^ *handoff-role add-export review .*--replace」→ grep(extended=True) 沿用原樣式、「session delete sess-2&#92;&#124;api send」→ grep() 沿用原樣式、「implement.yaml action=reviewer:opened:sess-3」→ grep() 沿用原樣式。 |
| 88 | a hand-off that fails after a replacement leaves the record unprocessed with one attention notice | test_pi_cases.PiCases.test_pi_088 | `jt '.kind=="attention"'` → 最後一則 JSON 通知的 kind 相等 |
| 89 | a reviewer replaced while the implementer works is deleted and nothing opens | test_pi_cases.PiCases.test_pi_089 |  |
| 90 | a Pi reviewer next to a shared Pi finish role is refused without --worktree new | test_pi_cases.PiCases.test_pi_090 |  |
| 91 | with --worktree new the Pi reviewer passes the one-Pi-role check | test_pi_cases.PiCases.test_pi_091 |  |
| 92 | --worktree new alone changes only the role's worktree | test_pi_cases.PiCases.test_pi_092 |  |
| 93 | a replacement whose old session Xirp neither deletes nor confirms gone keeps loop.yaml (codex-role-review-r01/F-01) | test_pi_cases.PiCases.test_pi_093 |  |
| 94 | a failed Xirp lookup does not skip deleting the old session (codex-role-review-r01/F-01) | test_pi_cases.PiCases.test_pi_094 |  |
| 95 | a replacement goes ahead when Xirp no longer lists the old session (codex-role-review-r01/F-01) | test_pi_cases.PiCases.test_pi_095 |  |
| 96 | the hand-off routes the record's own worktree when CLAUDE_PROJECT_DIR names another (codex-role-review-r01/F-03) | test_pi_cases.PiCases.test_pi_096 |  |
| 97 | a record that never reached the old reviewer is not handed to the new one (codex-role-review-r01/F-03) | test_pi_cases.PiCases.test_pi_097 |  |
| 98 | a hand-off stopped by an unclean review worktree is retried after the worktree is cleaned (codex-role-review-r01/F-03) | test_pi_cases.PiCases.test_pi_098 |  |
| 99 | a loop.yaml write that fails after the deletion exits non-zero and names the rerun (codex-role-review-r01/F-04) | test_pi_cases.PiCases.test_pi_099 |  |
| 100 | rerunning the replacement after a failed write hands the round to the new reviewer (codex-role-review-r01/F-04) | test_pi_cases.PiCases.test_pi_100 |  |
| 101 | a failed write to another loop.yaml copy keeps the old session recorded for a rerun (codex-role-review-r01/F-04) | test_pi_cases.PiCases.test_pi_101 |  |
| 102 | a Pi reviewer replaced in the same worktree rewrites the settings the loop wrote (codex-role-review-r01/F-06) | test_pi_cases.PiCases.test_pi_102 | `jq -e '.defaultThinkingLevel=="medium"'` → JSON 讀取該欄位後比對 medium |
| 103 | Pi settings the loop did not write refuse the replacement before the old session is deleted (codex-role-review-r01/F-06) | test_pi_cases.PiCases.test_pi_103 |  |
| 104 | a Codex pass recorded before the reviewer became Pi still lets the loop finish (codex-role-review-r01/F-07) | test_pi_cases.PiCases.test_pi_104 |  |
| 105 | a blocked finish is retried after a further reviewer change (codex-role-review-r01/F-07) | test_pi_cases.PiCases.test_pi_105 | grep 樣式 「^sess-3」→ grep() 沿用原樣式。 |
| 106 | an unreadable Xirp session list does not prove the old session gone (codex-role-review-r02/F-01) | test_pi_cases.PiCases.test_pi_106 |  |
| 107 | Pi settings tracked in the commit a new worktree will check out refuse the replacement first (codex-role-review-r02/F-06) | test_pi_cases.PiCases.test_pi_107 |  |
| 108 | a Xirp list followed by unparsable output does not prove the old session gone (codex-role-review-r03/F-01) | test_pi_cases.PiCases.test_pi_108 |  |
| 109 | a hand-off whose result could not be logged is never sent again (codex-role-review-r03/F-03) | test_pi_cases.PiCases.test_pi_109 | grep 樣式 「^sess-3」→ grep() 沿用原樣式。 |
| 110 | Pi settings the shared worktree's index tracks, even when not checked out, refuse the replacement first (codex-role-review-r03/F-06) | test_pi_cases.PiCases.test_pi_110 |  |
| 111 | a blocked finish in its own worktree is checked at that worktree's commit, not the implementer's (codex-role-review-r03/F-06) | test_pi_cases.PiCases.test_pi_111 |  |
| 112 | with no round waiting, an earlier review's commit is not checked as the next checkout (codex-role-review-r03/F-06) | test_pi_cases.PiCases.test_pi_112 |  |
| 113 | a Pi implementer on the Herdr app starts with provider, model and thinking, and its worktree gets the Pi settings | test_pi_cases.PiCases.test_pi_113 | `happ_do space.new` 與 `happ_opt argv` → 共用 Sandbox 方法解析原 JSON calls。設定用 `jq_c(json.loads(...))` 保留 `jq -c .` 的緊湊鍵序 |
| 114 | a Pi design reviewer opens in the linked author checkout with its settings | test_pi_cases.PiCases.test_pi_114 | `jq -r .defaultModel` → 讀取設計 worktree 設定的同名 JSON 欄位。116 同 |
| 115 | design cleanup removes the Pi settings the loop wrote and keeps the checkout | test_pi_cases.PiCases.test_pi_115 |  |
| 116 | a second design loop with another Pi model opens with its own settings | test_pi_cases.PiCases.test_pi_116 | `jq -r .defaultModel` → JSON 讀取同一欄位並比對 gpt-6.1-terra |
| 117 | the second design cleanup removes its Pi settings too | test_pi_cases.PiCases.test_pi_117 |  |
| 118 | design cleanup keeps Pi settings the user changed | test_pi_cases.PiCases.test_pi_118 |  |
| 119 | Pi settings that existed before the loop are kept and the reviewer is not opened | test_pi_cases.PiCases.test_pi_119 |  |
| 120 | a Pi design reviewer whose model is not listed is refused naming the role, writing nothing | test_pi_cases.PiCases.test_pi_120 |  |

## design

| 序號 | 原描述 | 方法 ID | 備註 |
|---|---|---|---|
| 01 | design start records phase design, the adopted Claude author in its checkout, the design review template and no finish | test_design_cases.DesignCases.test_design_01 | grep 樣式 「^finish」→ grep() 沿用原樣式。 |
| 02 | 01-implement.yaml names HEAD and one reviewer opens in the author's checkout with a design review prompt | test_design_cases.DesignCases.test_design_02 | jq 讀 happ/calls 篩出 space.new/tab.new，再取 --folder/--task 的值 → Sandbox.happ_do() 讀 JSON 陣列、happ_opt() 取同一參數。命令中的 change-design-review add-export.*$head.*reviews/ 以 HEAD 插值至同一個 BRE。後續拒絕與清理案例仍以 happ_do() 核對呼叫記錄。 |
| 03 | design start outside every host refuses | test_design_cases.DesignCases.test_design_03 |  |
| 04 | design start refuses a Pi author and names it | test_design_cases.DesignCases.test_design_04 |  |
| 05 | design start on main names feature/add-export | test_design_cases.DesignCases.test_design_05 |  |
| 06 | design start with uncommitted artifacts asks to commit them | test_design_cases.DesignCases.test_design_06 |  |
| 07 | --design --worktree here is refused by name | test_design_cases.DesignCases.test_design_07 |  |
| 08 | --design --impl is refused by name | test_design_cases.DesignCases.test_design_08 |  |
| 09 | --design --finish is refused by name | test_design_cases.DesignCases.test_design_09 |  |
| 10 | design start without design_review names the section and the example | test_design_cases.DesignCases.test_design_10 | sed 依 design_review: 至空白行刪除段落 → re.sub 刪除同一區塊，保留其他範本欄位。第 51、55 列共用。 |
| 11 | a design_review with worktree: new is refused | test_design_cases.DesignCases.test_design_11 | sed 僅在 design_review 段內變更 worktree → re.sub 選同一段，將 worktree: shared 改為 worktree: new 後再還原。 |
| 12 | design start without the change at HEAD refuses | test_design_cases.DesignCases.test_design_12 |  |
| 13 | a failed handoff-write leaves no loop file and opens nothing | test_design_cases.DesignCases.test_design_13 |  |
| 14 | after the fix design start runs again from round 1 | test_design_cases.DesignCases.test_design_14 |  |
| 15 | a reviewer that cannot open keeps the loop and 01-implement.yaml unprocessed with one attention notice | test_design_cases.DesignCases.test_design_15 | kinds 的 jq -r .kind 與 paste → Sandbox.kinds() 逐筆解碼 JSON，取相同欄位後以空格連接，再以 grep 比對 attention。 |
| 16 | design start run again refuses, writes no record, and names the retry and --abandon | test_design_cases.DesignCases.test_design_16 |  |
| 17 | handoff-route --foreground opens exactly one reviewer for round 1 | test_design_cases.DesignCases.test_design_17 |  |
| 18 | a reused reviewer running Claude Code when the tool is Codex is refused naming claude | test_design_cases.DesignCases.test_design_18 |  |
| 19 | a reused reviewer whose agent is not reported is refused | test_design_cases.DesignCases.test_design_19 |  |
| 20 | the author's own Herdr app terminal is refused as reviewer | test_design_cases.DesignCases.test_design_20 |  |
| 21 | a reused reviewer in another worktree is refused naming both directories | test_design_cases.DesignCases.test_design_21 | 動態 BRE $tmp/elsewhere.*$V&#92;&#124;$V.*$tmp/elsewhere → 將同兩個路徑插值至同一個 BRE，允許原先的兩種順序。 |
| 22 | the author's own Xirp session is refused as reviewer | test_design_cases.DesignCases.test_design_22 | awk 插入 design_review 的 host → 以 str.replace 在原節點下一行插入。printf 產生 session JSON → json.dumps 產生 currentAgent、worktreePath 同樣的值。第 23 列共用 host 插入。 |
| 23 | a reused herdr reviewer whose directory herdr does not report is refused | test_design_cases.DesignCases.test_design_23 |  |
| 24 | a reused Codex reviewer in the author's checkout gets a round 1 design review message naming commit, reports and handoff-write | test_design_cases.DesignCases.test_design_24 | 動態 grep -q "$(git -C "$V" rev-parse HEAD)" → 用同一個 HEAD 當 BRE 尋找。hc_sends \| grep ^tR<TAB> → grep 比對原前綴；後續以相同方式篩 tA 和 t1。 |
| 25 | the reused reviewer's record in the author's checkout is routed to the author | test_design_cases.DesignCases.test_design_25 | grep 樣式 「^tA&#92;t.*changes-required」→ grep() 沿用原樣式。 |
| 26 | changes-required gives the author the report's absolute path and both handoff-write commands | test_design_cases.DesignCases.test_design_26 | grep -qF "$M/r.md"、grep -qF "$M/.../handoff-write" → 固定字串比對完整絕對路徑。第 27 列同樣用固定字串比對上一輪報告。 |
| 27 | the second design review names change-design-review, round 2 and the previous report | test_design_cases.DesignCases.test_design_27 |  |
| 28 | a design pass only notifies the user with the cleanup and --worktree here commands | test_design_cases.DesignCases.test_design_28 | sed 擷取 routing.log 的 action，再以 paste 接成一行、awk 取最後欄 → re.sub 逐行擷取同樣的 action，再用空格拼接和取得尾項。jt '.kind == "attention"' → 對尾筆 JSON 的 kind 做同一等值檢查。 |
| 29 | rounds without blocked: reviews of rounds 1, 2, 3, then the limit stops for the user | test_design_cases.DesignCases.test_design_29 | grep 樣式 「user:round-limit$」→ grep() 沿用原樣式。 |
| 30 | a blocked author notifies the user with the note and messages no reviewer | test_design_cases.DesignCases.test_design_30 |  |
| 31 | after blocked the author's next record is reviewed as round 3 | test_design_cases.DesignCases.test_design_31 |  |
| 32 | rounds with one blocked: two reviews, then the limit stops for the user | test_design_cases.DesignCases.test_design_32 | grep 樣式 「user:round-limit$」→ grep() 沿用原樣式。 |
| 33 | with max_rounds 4 the same sequence returns round 3 to the author | test_design_cases.DesignCases.test_design_33 |  |
| 34 | a blocked round 3 stops for the user | test_design_cases.DesignCases.test_design_34 | grep 樣式 「user:blocked$」→ grep() 沿用原樣式。 |
| 35 | after the user decides, round 4 is sent for a third review | test_design_cases.DesignCases.test_design_35 |  |
| 36 | a changes-required review of round 4 stops for the user and the author gets no message | test_design_cases.DesignCases.test_design_36 | grep 樣式 「user:round-limit$」→ grep() 沿用原樣式。 |
| 37 | cleanup refuses a design loop whose newest review is changes-required | test_design_cases.DesignCases.test_design_37 | grep 樣式 「02-review.yaml」→ grep() 沿用原樣式。 |
| 38 | cleanup refuses a design loop whose newest review is blocked with pass | test_design_cases.DesignCases.test_design_38 | grep 樣式 「03-review.yaml」→ grep() 沿用原樣式。 |
| 39 | cleanup refuses an unclean author checkout, archives nothing and closes nothing | test_design_cases.DesignCases.test_design_39 | 動態 grep -qF "$CW" → 以實際作者工作樹路徑當固定字串；第 40 列用同樣方式檢查 git worktree list。happ_do space.close/tab.close JSON 篩選同第 02 列。 |
| 40 | a passed design loop is cleaned up: author worktree and terminal kept, reviewer closed, records in design-01 | test_design_cases.DesignCases.test_design_40 |  |
| 41 | a second design loop archives to design-02 and leaves design-01 unchanged | test_design_cases.DesignCases.test_design_41 | diff -r 比對舊封存 → 遞迴比對相對路徑、目錄及檔案位元組。 |
| 42 | cleanup keeps a reused reviewer and the author | test_design_cases.DesignCases.test_design_42 |  |
| 43 | --abandon --yes closes only the reviewer the loop opened and keeps the checkout and branch | test_design_cases.DesignCases.test_design_43 |  |
| 44 | an implementation start during a design loop refuses and suggests handoff-cleanup | test_design_cases.DesignCases.test_design_44 | cksum → 比對完整 loop.yaml 位元組；原 wc -l < sends 缺檔時展開沒有數值，等同同一份空讀取的行數 0。第 45–48 列共用。 |
| 45 | handoff-finish refuses a design loop | test_design_cases.DesignCases.test_design_45 |  |
| 46 | handoff-role review codex:gpt-6.2-sol:high refuses a design loop | test_design_cases.DesignCases.test_design_46 |  |
| 47 | handoff-role review codex:gpt-6.2-sol:high --replace refuses a design loop | test_design_cases.DesignCases.test_design_47 |  |
| 48 | handoff-role finish codex:gpt-6.2-sol:high refuses a design loop | test_design_cases.DesignCases.test_design_48 |  |
| 49 | handoff-doctor checks design_review when roles.yaml has it | test_design_cases.DesignCases.test_design_49 | grep 樣式 「^ok role design_review」→ grep() 沿用原樣式。 |
| 50 | handoff-doctor <change> on a design loop checks only the review role | test_design_cases.DesignCases.test_design_50 | BRE finish&#92;&#124;implement → 保留原樣條件與兩者皆不得存在的檢查。 grep 樣式 「^ok role review」→ grep() 沿用原樣式。 |
| 51 | handoff-doctor without design_review prints what the three-role check prints | test_design_cases.DesignCases.test_design_51 |  |
| 52 | in a checkout with a space, the done command in the repair message writes the author's record (r01/F-01) | test_design_cases.DesignCases.test_design_52 | grep -o 提取回覆的單引號完整 writer 路徑與引數 → grep(..., only=True) 保留同一個 BRE，並在含空格的作者工作樹用 shell 原樣執行所得命令。 |
| 53 | the blocked command writes a record with the full note, and the report path is absolute (r01/F-01) | test_design_cases.DesignCases.test_design_53 | grep -o 提取 blocked 命令後 sed 換 note → grep(..., only=True) 使用相同 BRE，re.sub 寫入同一個帶空格決策。grep -qF "$SP/r.md" → 固定比對絕對路徑。 |
| 54 | design cleanup neither lists nor archives Work Items of the kept author checkout (r01/F-02) | test_design_cases.DesignCases.test_design_54 | find archive -path '*work-items*' 空結果 → 確認 archive 下不存在含 work-items 的路徑。保留對計畫文字和原始 Work Item 的斷言。 |
| 55 | without design_review, --review still names the section and the example (r01/F-03) | test_design_cases.DesignCases.test_design_55 |  |
| 56 | --review overrides design_review for this loop only, switching the skill call | test_design_cases.DesignCases.test_design_56 | cksum → 比對 roles.yaml 完整位元組，保留 review_template 的兩個欄位以及技能呼叫的匹配。 grep 樣式 「^/change-design-review」→ grep() 沿用原樣式。 |

## 因果檢查

| 區段 | 暫時改動 | 確認失敗的方法 |
|---|---|---|
| kv | 將暫存 sample.yaml 的 change 改為 other | test_kv_01 |
| write | 真實寫入成功後刪除暫存 repo 的 01-implement.yaml | test_write_01 |
| skill | 將測試指向沒有執行位元的 handoff-write 暫存副本 | test_skill_01 |
| install | 在暫存目標的 .gitignore 重複加入 /.agent-handoff/ | test_install_01 |
| mixed | 在暫存 HOME 的 Codex hooks.json 改掉 handoff-route 命令 | test_mixed_08 |
| route | 在暫存 create-1.json 的 goal 將交接 SHA 換成另一個值 | test_route_04 |
| notify | 在暫存 handoff.jsonl 的最後一則通知改掉 commit | test_notify_02 |
| start | 在暫存 create-1.json 改掉 implementer 的 customName | test_start_07 |
| finish | 在暫存 create-1.json 改掉 worktreePath | test_finish_01 |
| cleanup | 確認暫存 Work Item 存在後移除 drill.md | test_cleanup_04 |
| doctor | 將實際 preflight 輸出中的 not verified 替換為其他文字 | test_doctor_02 |
| hookinstall | 移除暫存安裝的 handoff-start 執行位元 | test_hookinstall_01 |
| herdr | PATH 前置暫存 herdr 副本並將版本由 0.9.5 改為 0.0.1 | test_herdr_01 |
| happ | PATH 前置暫存 hc 副本並將版本由 0.1.21 改為 0.0.1 | test_happ_01 |
| pi 前半 | 在暫存 create-1.json 將 agent.options.thinking 改為 off | test_pi_022 |
| pi 後半 | 在暫存 create-2.json 改掉 customName | test_pi_077 |
| design | 在暫存 loop.yaml 將 phase 從 design 改為 implement | test_design_01 |
| pi 權限複核 | 將暫存 handoff-pi-trust 權限設為 0645，保留其他人的執行位元但擁有者無法執行 | test_pi_073 |
| design 拒絕複核 | 在應該尚未寫入 loop 的暫存路徑放入一般檔案 | test_design_13 |
| mixed 複審 F-01 | 把 Codex 的 hook 搬到 Claude Code 設定，總數維持兩條 | test_mixed_08 |
| doctor 複審 F-02 | 將整行版本標記以 CRLF 輸出 | 原 grep -qxF 與 Python grep(fixed=True, line=True) 都拒絕 |
| finish、Pi 複審 F-03 | 以空陣列取代 options，另確認缺欄及 null 仍通過 | test_finish_02、test_pi_034 |
| notify 複審 F-04 | 真實路由結束後在暫存 handoff.jsonl 追加空列 | test_notify_11 |

`HANDOFF_TEST_JOBS=8 python3 -I -B tests/handoff/test_all.py start` 連跑 3 次，均通過。設計列出的 reused reviewer 第 1 輪訊息案例三次均未重現失敗。

複核時以 Bash 的 `tail -1 | jq -e` 與 `grep -qxF` 對照 Python 共用工具，確認判定空白末列、無效 JSON 和 CRLF 標記的結果一致。
另將暫存通知的 detail 改為陣列、將封存的 finish 紀錄改為隱藏檔，分別確認 `test_route_21` 與 `test_cleanup_05` 在預期斷言失敗。
cleanup 的 rootlink fixture 在第一次清理時沒有 Work Item，重試前才新增原案例指定的項目。

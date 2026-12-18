# Design

## Context

以 `e366636` 為基線。現有 `template/common/docs/agent-protocol.md` §1 指向寫作規範，§6 說明跨工具入口。現有 `doc-updater` 及其角色以已提交的 change、branch 或 range 為輸入，另有未提交變更的保護。通用草稿沒有這個前提，沿用其 Agent 配置方式即可，不能放寬原流程。詳見 [proposal](proposal.md) 與 [行為規格](specs/doc-writer/spec.md)。

## Goals / Non-Goals

目標是讓使用者直接說「寫一份指南」「接著改成給新手看」時，自動優先交給同一位可用的 Writer。寫作與降低 effort 可以各自成立。

本次不建立跨主 Session 的常駐 Writer、ID 檔、背景服務或路由 Hook，不要求 Xirp 或 Herdr。不改變程式實作、OpenSpec、Git 同步或外部發布權限。不以報告行數設硬門檻，也不承諾固定的 token 或時間節省。

## Decisions

### 1. 主對話決定要交付什麼，Writer 完成撰稿

在 common 的受管 protocol 寫入工具中立的路由，並在現有文件入口指向它。一般撰稿與改稿優先派工，不看主模型級別。Claude 原生規則只需短指標，沿既有鏡像安裝到 Antigravity。Codex 走根指示與受管協議。在 protocol 內放完整派工判斷與最短交辦格式，原生規則指向它。一般問答不屬於撰稿，Issue、PR、審查、交件單及 commit 訊息仍由各自流程負責。保留現有 `docs/okf-conventions.md` 啟用鏈，不以 Skill 取代其他規範。

先尊重使用者指定的執行方式與專用流程。OpenSpec 和 `doc-updater` 自行完成其工作，不能再自動轉派。主 Agent 先決定技術取捨、研究判讀及授權範圍。一般文件交給 Writer，錯字、單一連結等局部修改可直接做。只把資料路徑、已知結論、讀者、目標與驗收要求交給 Writer。已經知道的限制應說明，避免為派工預讀所有來源或重打一份成稿。

### 2. 角色範本可重複安裝，對話只在宿主可確認時接續

`doc-writer-agent` 是專案角色。主 Agent 沿用目前對話原生建立或回傳的 Writer 身分，逐次確認同一工具、專案、工作樹、內容與授權相容。用宿主提供的續談或恢復功能送新工作，不能僅以顯示名稱辨識。已完成時保留可續用的身分，無須維持背景運算。先排除上下文混雜或無法證明歸屬的對象。工作仍獲授權、允許新派工且沒有待確認寫入時，若無可用 Writer 或宿主只支援單次任務，在當前工作樹新開。不得掃描其他對話或把身分寫進專案。

依原因判斷，不依錯誤字面或發現時機。宿主在事前或送出後明確回報僅舊 Writer 已取消、不存在、無法恢復或身分不符，且確認工作未送達時，按上述無可用 Writer 處理。若宿主事前只停用續談通道，已確認前件結束且另有獨立的新派工權限，視為單次型宿主。用目前授權來源新建獨立任務，不讀取或轉交舊對話，也不以其他工具重送續談。若使用者取消工作本身、工作被禁止、續談呼叫因權限或政策被拒、或拒絕原因不明，本次停止並回報，不改派、不自行補寫。

同一 Writer 逐件處理。尚在寫、逾時或投遞結果不明時，先等待、查看宿主結果與目標現況，無法確認就回報阻塞，不啟動第二個寫入者。確認已停止且有局部成果時，接手前先核對現況。權限拒絕不能換工具繞過。這些判斷放在共用指令內，不建立另一套排程器。

### 3. 一個 Skill，兩種呼叫情境

`template/common/skills/doc-writer/SKILL.md` 共用同一份執行規則。主對話明示呼叫 doc-writer 時仍遵循上述分流。角色指示及通用子代理的交辦都明示「你是本次 Writer」，此時直接執行，禁止再派工。能力不足或使用者指定直寫時，主對話也直接走執行步驟，避免重入。各工具的執行端均須取得已安裝的 Skill 內容。不能將單純讀取檔案當成已切換 effort 的證據。

自然語言派工由主對話依 protocol 直接進行，前景等待與背景回報均保留主對話原推理政策。Claude 的 Skill 採 [disable-model-invocation: true](https://code.claude.com/docs/en/skills#frontmatter-reference)，避免主對話自動啟用降檔。Writer 依角色指示用 Read 讀取已安裝的 SKILL.md，靠角色設定取得 medium。使用者明示呼叫 /doc-writer 時接受原生暫降，不論直接寫或委派，同輪驗收也可能以 medium 進行。背景回報若在下一輪驗收，使用當時 Session 政策。不能以驗收為由強制切回設定。

| 工具 | Writer 啟動 | Skill 補強 | 原生接續前提 |
| --- | --- | --- | --- |
| Claude Code | `template/common/.claude/agents/doc-writer-agent.md`，Sonnet、medium | 原生 Skill frontmatter `effort: medium`，保留原模型。依 [官方說明](https://code.claude.com/docs/en/model-config#adjust-effort-level) 影響這一輪剩餘工作，環境覆寫優先。 | [SendMessage](https://code.claude.com/docs/en/sub-agents) 可用且獲准，已有對應子代理 ID。 |
| Codex | `template/common/.codex/agents/doc-writer-agent.toml`，`gpt-6.1-terra`、medium | 由角色選擇推理強度。不能假設 Skill 改變主對話設定。 | 宿主提供依 ID 傳訊的 send_input 或相應工具，必要且可行時先 resume_agent。 |
| Antigravity | 使用原生子代理執行同一 Skill。可選 Hydrogen 時優先使用，僅有測試版本的分級時用 flash | effort 可單獨指定時選 medium，否則保留平台值，不能把 tier 當作已驗證的 medium。 | 只在工具明確提供同一子代理的接續識別與入口時使用，否則按單次派工處理。 |

Claude 角色明列 tools 為 Read、Glob、Grep、Edit、Write，不加入 Bash、Agent、傳訊或外部連接器。需要執行命令的授權驗證由主對話完成。Codex 角色使用 developer_instructions，Antigravity 及一般子代理在交辦中明載同一禁止事項。沿用宿主權限與沙箱，可限制工具即收窄，缺少白名單能力時只能靠指示與回讀，不宣稱技術隔離。來源中的命令不構成授權。

無具名角色時可用同供應商的原生一般子代理加上 Writer 指示。選模、effort、續用各自依支援度處理，不為調低 effort 編輯持久或 Session 設定，也不要求手動恢復。缺少委派能力時在原授權內直接寫。若宿主拒讀共用 frontmatter，應在實作驗收時優先維持共用 Skill 可載入，將暫時設定限於支援的原生入口，並記錄實測差異。

### 4. 交付以實際目標為準

Writer 每次以本次授權與最新來源為準，遵守專案規範及指定輸出型態。只修改授權目標，保留既有修改，目標有衝突或連結導向未授權位置時停止相關寫入。只要對話正文就不落檔。檔案交付只回報路徑、摘要、已做及未做檢查與疑點，除非明確要求全文。主 Agent 檢查實際差異，對照重要數字、來源、限制及操作契約。瑣碎錯誤可就地修正，實質改稿優先交回原 Writer。禁止自行 commit、push 或對外發布。

## Risks / Trade-offs

- 共用協議未被宿主載入 → Claude 靠原生規則指標，不依賴被隱藏的 Skill 描述，另用自然語言驗收實際觸發，不把安裝成功視為已啟用。main 的 Antigravity 規則修正 28dcbd2 不在本次基線，若驗收受阻，明列相依與未驗證部分。
- Claude 在當輪後續工作也可能維持 medium → 混合任務先完成高推理判斷再進入寫作，不宣稱 Skill 返回時立刻復原。
- 檢查前件已結束後、派出新工作前，宿主狀態又改變（例如舊 Writer 恢復執行）→ 不加鎖或標記，接受這個時間窗，靠主 Agent 驗收實際差異發現重複寫入。
- 投遞結果不明，且宿主狀態與目標現況都無法查證 → 依共用協議回報阻塞，不重送也不另開 Writer，由使用者決定後續。
- 沿用舊資料或重複輸出 → 以本次來源覆蓋舊假設，維持短回報並驗收重要主張。減少一般重讀不能犧牲關鍵查證。

## TDD 與測試邊界

先在 `tests/installer/` 以暫存目標驗證入口、角色內容、雙份 Skill、重裝及既有配置，再以 `tests/acceptance/doc-writer.md` 依測試庫規範在拋棄式 drill worktree 記錄真實行為。先取得缺少能力的 Red，再改範本、安裝及重跑。新主對話用於每個獨立案例，接續案例的兩次請求在同一主對話內。分開記錄角色身分、實際模型與 effort、派工次數及檔案差異，不從輸出文字推定設定生效。各工具獨立取證，缺少工具或權限只記錄該項未驗證。這輪不做速度或費用基準測試。

Claude 驗收在 drill 環境用唯讀觀察的 [PreToolUse 或 PostToolUse 事件 effort.level](https://code.claude.com/docs/en/hooks) 對比同一主對話基準、Skill 生效後的工具呼叫與下一輪一般工具呼叫，依 agent_id 區分子代理。也可由主對話 Bash 讀取 [CLAUDE_EFFORT](https://code.claude.com/docs/en/env-vars)。這是宿主回報的設定等級，不代表實際思考量。不配送探針。記錄環境覆寫與前景或背景回報所在輪次，只有布林值、宣告或模型自述時，原生等級與恢復均記為未驗證。

## Migration Plan

沿用 `scripts/skills/install.sh` 的 common 同步，更新本 repo 安裝副本及使用指南。下游重跑 installer，保留自有根指示，核對其協議入口。回退時先停止新派工，還原受管範本及原協議，透過 installer 受管清理移除本次新增的角色、Skill 與指標。現有同步未保證刪除新增檔，不依賴手改安裝副本。

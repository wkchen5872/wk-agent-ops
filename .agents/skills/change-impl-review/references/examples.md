# change-impl-review 報告範例

以下是完整的實作審查報告。案例中的 repo、PR 編號、SHA 與 URL 都是虛構的。報告的版面與 `repo-pr` 的
審查回覆相同，結尾是審查者的 trailer；發布到指定的 PR、存到指定的目錄，或只在回覆中交付，內容都一樣。
發布到 PR 時一律以 `repo-pr reply` 新增留言並回讀，不修改 PR 正文。

## 乾淨 commit 首審，在對話交付

指令「實作審查 add-export 的 commit `a3f1c2e`，報告只在對話回覆」。

```markdown
## Review

add-export 已封存。受審 checkout 在指定 commit 且工作區乾淨。

- reviewed-head: a3f1c2e
- review-id: rev-s01-r01
- phase: implementation
- result: pass

### 尚待最後驗收

無。

## Verification

- 完成度檢查對照同一 commit 的封存規格、任務、匯出程式與測試。
- 必要測試 `pytest tests/test_export.py` 通過。
- 實跑匯出指令得到規格要求的 CSV。測試空資料時只有表頭。
- 故障注入確認寫入失敗會保留原檔。
- 在暫存副本改回舊程式，新測試失敗並指出缺少表頭。
- CLI 與排程兩個呼叫端均可處理空資料。選用品質 Skill 未執行。

## Next actions

實作審查通過。封存後的交付由使用者決定。報告在本對話交付。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: GPT-6.2 Sol
```

## 交接迴圈輪次 pass：列出尚待最後驗收的 task

指令：交接迴圈第 2 輪，受審 commit `c4d5e6f`，報告存到 `.agent-handoff/add-export/reviews/`，上一輪報告
`/work/app/.agent-handoff/add-export/reviews/codex-add-export-r01.md`。報告存檔後以 `handoff-write` 寫
review 紀錄：報告仍標 `result: pass`，交件單用 `--status done`、`--report` 指向該報告並以 `--note` 一句話說明結論；不讀取、不發布到 PR，也不傳訊給任何人。

```markdown
## Review

- reviewed-head: c4d5e6f
- review-id: rev-s01-r02
- phase: implementation
- result: pass

交接迴圈第 2 輪。沒有使用任何 PR。

### rev-s01-r01/F-01

狀態為 Resolved：重試用完後排程狀態為 failed，新增的 `test_final_failure_marks_job_failed` 通過；
把 `jobs/export_orders.py` 改回 `a3f1c2e` 後這個測試失敗。

### 尚待最後驗收

- 7.3 在正式環境執行一次月底匯出並確認通知送達 — 需要真實環境；tasks 與 design 沒有寫明後面的 task
  依賴它；程式部分已完成。由使用者進行驗收。

## Verification

- 完成度檢查：openspec-verify-change — Completeness 16/17 tasks（7.3 未勾，分級 CRITICAL，照錄）；
  Correctness 4/4 reqs。7.3 依最後驗收處理。
- 必要測試證據：A 為 `a3f1c2e`，B 為 `c4d5e6f`。重試程式與測試有變動，在 B 跑 `pytest`，48 passed。
- 實跑受影響的指令：強制逾時執行排程一次，狀態 failed、通知送出。
- 反例與邊界輸入：第 3 次重試在第 59 秒與第 61 秒結束各一次，結果正確。
- 故障注入：通知服務在送出前逾時，排程仍標為 failed。
- 把產品改回舊版：新測試在 `a3f1c2e` 失敗，有涵蓋變更。
- 追修改介面的呼叫端：`mark_job_status` 的兩個呼叫端都處理新的 failed 狀態。
- 選用品質 skill：未執行。

## Next actions

程式部分驗收通過。使用者執行 7.3 的最後驗收；封存、merge 與部署另依授權處理，這個結論不涵蓋它們。新版本需要對應的複審。

Co-Authored-By: Codex <noreply@openai.com>
AI-Assisted-By: GPT-6.2 Sol
```

## PR changes-required 回覆：標示設計缺口

請求：「實作審查 add-export，審 PR #21，報告回覆到 PR」。報告以 `repo-pr reply` 發布並回讀。

```markdown
## Review

- reviewed-head: a3f1c2e
- review-id: rev-s01-r01
- phase: implementation
- result: changes-required

### rev-s01-r01/F-01（設計缺口）

重新產生的下載連結永不過期。實作完全照 design D3 的規則：「只在建立連結時設定到期時間」；規則本身沒有
涵蓋重新產生與分享兩條路徑，所以這是設計缺口。屬於細節修正或需要改方向，由使用者決定。

受影響位置：

- `exports/links.py` 的 `reissue_link` — 沒有 `expires_at`
- `exports/links.py` 的 `share_link` — 沿用原連結但不檢查到期
- `design.md` D3 — 只寫建立時的到期時間

證據：在 `a3f1c2e` 呼叫 `reissue_link` 後把時鐘調到 25 小時後，下載仍成功。

完成條件：

- [ ] 使用者決定 D3 的修訂方式，並更新 design 與對應的 spec 情境
- [ ] `reissue_link` 與 `share_link` 都有到期時間
- [ ] 兩條路徑各有一個 24 小時後失效的測試，在改回舊版時失敗

## Verification

- 完成度檢查：openspec-verify-change 沒有 CRITICAL；17/17 tasks。
- 完整測試：`pytest` 45 passed。
- 實跑受影響的指令、反例與邊界輸入：見 F-01。故障注入、把產品改回舊版、追修改介面的呼叫端：執行，
  沒有其他 Finding。

## Next actions

使用者決定設計缺口的處理方式；實作者依決定修正並 push 後，逐項回覆修正 commit 與測試結果，再要求一輪
複審。

Co-Authored-By: Claude Code <noreply@anthropic.com>
AI-Assisted-By: Claude Opus 5.5
```

回傳給使用者的可轉交訊息：

```text
PR: https://github.com/acme/widgets/pull/21
Report: https://github.com/acme/widgets/pull/21#issuecomment-901
Reviewed head: a3f1c2e
Findings: rev-s01-r01/F-01（設計缺口）
Next: 使用者決定 D3 的修訂方式，之後由實作者修正
Delivery: 未送達，需由使用者轉交
```

## 必要測試無法執行：blocked

必要的整合測試缺少資料庫，這不是最後驗收的 task，結論為 `blocked`，五種手法本輪未執行。

```markdown
## Review

- reviewed-head: a3f1c2e
- review-id: rev-s01-r03
- phase: implementation
- result: blocked

必要的整合測試 `tests/integration/test_export_job.py` 需要資料庫，這台機器沒有，無法確認重試與通知在
真實匯出流程中的行為。

## Verification

- 完成度檢查：openspec-verify-change 沒有 CRITICAL。
- 必要測試證據：單元測試 6 passed；整合測試未執行（缺少資料庫）。
- 五種手法：未執行，必要測試未完成時本輪提早結束。

## Next actions

在有資料庫的環境執行整合測試，或提供 CI 在 `a3f1c2e` 的整合測試結果，再要求複審。

Co-Authored-By: Claude Code <noreply@anthropic.com>
AI-Assisted-By: Claude Opus 5.5
```

## 封存後的完成度與複審證據

- **首審缺實作。** 受審 head 為 `c4d5e6f`。完成度查到
  `openspec/changes/archive/2026-12-02-add-export/` 的 delta spec 要求 `scripts/export`，
  但該版本沒有這個指令。即使 tasks 全勾，結果仍是 `changes-required`。必要測試及五種手法未執行。
- **複審遇到純搬移。** A 為 `a3f1c2e`，B 為 `c4d5e6f`。在 B 由 archive 核對實作和驗收。
  A 的 `pytest tests/test_export.py` 已通過。比較確認測試、匯出程式、測試設定及鎖檔內容一致，
  測試也沒讀取 Change 路徑，因此沿用 A 的結果。逐版要求的 `git diff --check HEAD^ HEAD`
  在 B 執行並以 0 結束。
- **複審遇到 Skill 規則變動。** A 為 `a3f1c2e`，B 為 `b2c3d4e`。B 在覆寫匯出檔前新增確認要求。
  使用裝有 B 規則的新 Agent session，請它匯出到既有路徑。Session 紀錄顯示先請求確認，沒有執行
  匯出命令。這是 B 對該情境的新證據。既有匯出單元測試與其輸入相同，可沿用 A 的結果。

## 完整審查基線（選用）

發布到 PR 的審查使用 `repo-pr` 的審查回覆，**不需要**每次貼出本節的完整表格。本節用於
使用者要求完整交接證據，或寫入本機 Work Item 的完整報告時，不規定本機協作紀錄的格式。
Finding 狀態的意思見 `SKILL.md` 的審查識別區塊。

```markdown
# Review：<Change／phase／round>

## Scope and Baseline
- Reviewer：<工具；已知的 Reviewer model>
- AI-Assisted-By：<寫入審查報告的 Agent 當下已知的 model；未知時省略並說明>
- 審查時間：<含時區>
- Repository／PR／Issue：<已核對的目標與關聯>
- OpenSpec Change／Phase／Review-ID：<本輪目標>
- 審查範圍：<artifacts／程式／測試，以及必要對照檔案>
- Git branches：<PR base branch／head branch；實際 checkout 的 branch 或 detached>
- PR base SHA：<取得 PR 時的 base 分支版本；未取得則 null>
- 版本依據：<比較 base SHA → reviewed head SHA，或實際審查的文件快照；未版本化則 null>
- Checkout HEAD：<實際執行檢查的版本；沒有 checkout 則 null>
- 未提交內容：<staged／unstaged／untracked 的包含或排除範圍>
- 文件快照：<未版本化內容的 repo-relative 清單、指紋與算法；不適用則說明>
- 發布版本：<已核對的 remote head｜local-only｜未查證>
- 獨立性：<首輪或複審；是否讀過前輪報告或他人未確認的分析>
- 實際執行的檢查與結果：<命令、環境、結果；未執行的明列>

## Findings
### <origin-review-id>/F-NN：<問題標題>
- 嚴重程度與影響：
- 位置：
- 證據／重現方式：
- 建議處理：
- 狀態：Open / Accepted / Rejected / Resolved
- 正式追蹤／修正／驗證依據：

## Summary and Limitations
- Verdict：<pass｜changes-required｜blocked>
- <未覆蓋範圍、未執行的檢查、交接狀態與下一步>
```

Scope and Baseline 的填寫規則：

- 不記錄 Session ID、本機別名或機器代號；Review-ID 與受審版本已足以識別這一輪。舊報告中的
  這些欄位照原樣保留，不改寫。
- Git 欄位記錄「這一輪實際審查了什麼」，不能只寫目前的 branch 或短 SHA。比較用的 base
  可能不同於 PR base 分支的快照，須說明實際依據。沒有 commit 時寫 `null`／尚未版本化，
  不捏造 SHA，也不為了留下基準而初始化或提交。
- `Checkout HEAD` 與 reviewed head 不同，或包含未提交內容時，本地檢查只能說明它實際
  跑過的內容，**不能宣稱是已發布版本的驗收**；這時 verdict 為 `blocked`，或在 reviewed
  head 的乾淨 checkout 重跑後再判定。只審查 PR 上的文件、沒有 checkout 時如實寫明。
- 本地報告與發布到 GitHub 的內容不必包含相同的敏感資訊；公開前只保留已知且允許發布的值，不發布本機絕對路徑、hostname 或 credential。

# change-design-review 報告範例

以下是一份完整的設計審查報告。案例中的 repo、Change、SHA 都是虛構的。報告的版面與 `repo-pr` 的審查
回覆相同，結尾是審查者的 trailer；不論發布到指定的 PR、寫入指定的路徑，或只在回覆中交付，內容都一樣。

## 設計審查 changes-required：一類問題列出所有位置

請求：「設計審查 add-export，報告寫到 `work-items/WI-20261201-add-export/reviews/`」。規劃文件尚未
commit，所以受審版本是基準 commit 加上文件快照。

以下署名由寫入報告的 Agent 以自己的工具與 model 執行 `repo-pr` 的 `scripts/trailer` 產生。

```markdown
## Review

- reviewed-head: 本機 `b7e21a0`，另含未 commit 的 `openspec/changes/add-export/`（快照 digest sha256:4be1…）
- review-id: rev-s01-r01
- phase: design
- result: changes-required

Change `add-export`（請求中指定）。輸入確認：proposal、design、specs、tasks 齊全；
`openspec validate add-export --strict` 通過；tasks 0/7。

### rev-s01-r01/F-01

匯出連結的有效期限只在「建立連結」寫了 24 小時，三個讀取或延長連結的地方沒有同一個前提，實作會出現
永不過期的連結。

受影響位置：

- `specs/export/spec.md`「Requirement: Download link expires」— 只規定建立時的期限
- `specs/export/spec.md`「Scenario: Reissue a link」— 重新產生連結時沒有期限
- `specs/export/spec.md`「Scenario: Share with a teammate」— 分享出去的連結沒有期限
- `design.md` D3 的資料表欄位 — 沒有 `expires_at`，讀取端無從判斷

證據：在暫存副本執行 `openspec archive add-export --yes` 後，合併規格中「Reissue a link」與既有的
「Requirement: Links are permanent for admins」並列，管理員重新產生的連結依舊條文永不過期。

完成條件：

- [ ] 「Reissue a link」寫明新連結從重新產生起算 24 小時失效
- [ ] 「Share with a teammate」寫明分享的連結沿用原連結的到期時間
- [ ] 「Links are permanent for admins」被修改或移除，與新規則不再矛盾
- [ ] design D3 有到期欄位，並說明讀取端以它判斷
- [ ] tasks 中有對應三個情境的 Red

修訂建議：讓所有產生或分享連結的路徑都有同一個到期規則，並讓舊的管理員例外與它一致。

## Verification

- 合併規格比對：執行；發現 F-01 的矛盾。
- 呼叫端與讀取端一致：執行；建立、重新產生、分享、下載四處，三處缺前提（F-01）。
- 失敗路徑走查：執行；匯出寫入失敗後重跑不會產生第二個連結，沒有 Finding。
- 相鄰反例：執行；23:59:59 與 24:00:01 兩側都檢查，問題已併入 F-01。
- task Red 有效性：執行；task 2.1 的 Red 會因功能尚未存在而失敗，有效。
- 外部工具事實：執行；物件儲存的簽章 URL 最長 7 天（版本 3.2 文件），24 小時可行。
- 選用品質 skill：未執行，不適用於規劃文件。

## Next actions

撰寫方依完成條件修訂規劃文件後，再啟動一輪設計審查。設計審查通過後，實作仍需使用者指示。

Co-Authored-By: Claude Code <noreply@anthropic.com>
AI-Assisted-By: Claude Opus 5.5
```

## 判定例

以下各列可用於檢查 Finding 的門檻。表中的 `pass` 情境假設其他檢查均通過。

| 設計位置與證據 | 具體後果 | 判定與完成條件 |
| --- | --- | --- |
| `design.md` 維運決策記錄了客戶同意承擔更新、備份和復原，預算涵蓋所選方案 | 採用所需的責任已有歸屬 | `pass`。單一方案已足以涵蓋限制 |
| 同一節將客戶的維運責任列為待定，採用仍以客戶能維運為前提 | 更新、備份和復原沒有確認的負責方，方案可行性未定 | `changes-required`。請負責方確認並記錄這些責任的歸屬，以及所選方案如何滿足採用條件 |
| `design.md` 存取規則允許任何登入者，規格只允許專案成員 | 已登入的非成員可讀取專案報告 | `changes-required`。成員可讀，已登入的非成員與未登入者無法取得內容 |
| `design.md` 交付分支在發送失敗時用 `blocked` 覆蓋技術 verdict，報告契約要求保留原結論 | 技術審查已通過時，呼叫者無法讀回 `pass` | `changes-required`。重播技術通過、發送失敗的案例，讀回 `pass` 與交付失敗兩項結果 |
| `design.md` 用同一個類別協調檢查與交付，Reviewer 希望拆類別 | 沒有找到既有契約或已知變更受影響 | 選用建議，無必修完成條件，維持技術結論 |
| 缺少 schema 所需的 `tasks.md` | 無法確認規劃輸入齊全 | `blocked`。列出缺少的 artifact，在六種手法開始前停止 |

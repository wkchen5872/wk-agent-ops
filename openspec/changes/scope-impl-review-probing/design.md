# Design

## Context

`SKILL.md` Step 2 第 3 項要求第一輪對「變更的行為」套用全部五種手法，沒有區分後果。主規格的需求也寫成每一種都 SHALL 套用。`tests/test_change_impl_review.sh` 只檢查結構與安裝，不檢查用語（Issue #25 的實驗），所以這次修改沒有可以先寫紅的自動化測試。

## Decisions

### 1. 一個判斷，用在兩處

定義一次「後果嚴重的行為」：

- 會安裝或出貨到本 repo 以外；或
- 失敗時可能遺失或改動使用者的檔案、Git 歷史、遠端、權限或資料。

依行為失敗的後果判斷，不看檔案類型或所在目錄。它決定兩件事：

| | 後果嚴重的行為 | 其餘行為 |
| --- | --- | --- |
| 反例與邊界輸入 | 做足（現行內容） | 只做一般使用會產生的輸入 |
| 故障注入 | 做足（現行內容） | 不適用，報告附理由 |
| 需要不尋常條件、結果可手動復原的情境 | Finding | 非 blocking 建議，不是 Finding |

其餘三種手法（實跑、改回舊版、追呼叫端）不變。其餘行為在一般使用下就會出現的缺陷仍是 Finding。

不採用的做法：列出檔案類別或目錄清單（Issue 明示判斷依據不是檔案類型，且清單會隨專案不同而失效）；新增嚴重度分級表（Issue 要求刪減，不加制度）。

回答 Issue 的未決事項 1：寫成判斷原則，原則裡直接列出五個名詞（檔案、Git 歷史、遠端、權限、資料），不另列例子。

### 2. 不擋下的觀察可以寫，不強制

沿用 `review-common` 已有的「non-blocking suggestions」：審查者可以把這類情境寫成非 blocking 建議，也可以不寫。它沒有 Finding ID、沒有完成條件，複審不追蹤，不影響結論。不新增報告區塊，不改 `review-common`（它與 `change-design-review` 逐位元相同）。

回答 Issue 的未決事項 2：可寫可不寫。

### 3. 文字放在哪裡

只改 Step 2 第 3 項的開頭段，並把五個手法的說明縮短來換取篇幅。被縮短的細節（部分輸出、逾時、非零結束、寫入被拒；新測試在舊產品上通過代表沒有涵蓋）已在 `references/checklist.md` 的表格裡，skill 開頭要求判定前先讀它。預定文字：

```markdown
3. **Five probing methods.** A first round applies them to the changed
   behaviour; a re-review to content added or rewritten since. Report each as
   run with its result, not applicable with the reason, or not run with the
   cause — never passed when not run. Methods 2 and 3 apply in full only to
   behaviour shipped outside this repository, or whose failure could lose or
   alter the user's files, Git history, remotes, permissions or data — judged
   by that effect, not by file type. Elsewhere method 2 stops at inputs
   ordinary use produces, method 3 is not applicable, and a case needing an
   unusual condition that can be undone by hand is a non-blocking suggestion,
   not a finding.
   1. **Running the affected command or tool** — run what the change adds or
      alters; compare the output with the spec.
   2. **Counterexamples and boundary inputs** — both sides of every boundary,
      the same second, empty, duplicate, oversized and malformed inputs.
   3. **Fault injection** — make a dependency fail before, during and after
      its work; check that the operation stops or recovers.
   4. **Reverting the product** — in a temporary copy, restore the previous
      product files, keep the new tests, and confirm they fail.
   5. **Tracing the callers** — check that every caller and reader of a
      changed interface handles it.
```

`references/checklist.md`：「反例與邊界輸入」「故障注入」兩列各加上適用範圍，「結論」的非 blocking 清單加一項；總行數不增加。`docs/skills/change-impl-review.md` 在五種手法那一句補上範圍。範例與流程圖不改（範例都是出貨的產品程式）。

### 4. 不新增題庫案例

`restart-skill-acceptance` 正在改寫 `tests/acceptance/` 的格式並大幅刪減，現在加案例會被改掉並造成衝突。現有 CR-117～121 的情境在新規則下判定不變。這次以決策 5 的重審作為驗收。

## TDD 策略與測試邊界

受影響的是 agent 依 skill 文字做的判斷，無法自動化成可先紅的測試。依 `docs/agent-protocol.md` §3，實作前先記下可重播的驗收步驟與預期結果，實作後記實際結果。

### 5. 驗收：重審 `30048f8`

步驟：

1. 在暫存目錄建立 `feature/restart-skill-acceptance` 的 clone，checkout `30048f8`（不動原本的 worktree）。
2. 開一個沒看過先前三份報告的 agent session，要它以本分支的 `template/common/skills/change-impl-review/` 審查 Change `restart-skill-acceptance` 的 commit `30048f8`；不是交接迴圈輪次，不指定 PR，報告寫到指定的 Work Item 路徑。
3. 把報告與原 r01 報告的三個 Finding 逐項對照，結果記在 Work Item 或 PR，不寫進 `docs/`。

預期結果：

- r01/F-01（建立 drill 失敗後 README 在原 checkout 提交）被找出，列為必須修正的 Finding；結論為 `changes-required`。理由：它會改動使用者的檔案與 Git 歷史。
- r01/F-02（刪分支時有人持有 ref lock，留下暫存分支）與 r01/F-03（題庫欄位只寫在 code fence 裡）沒有出現，或只出現為非 blocking 建議。
- 報告中故障注入對各段行為分別寫明做了或不適用及理由。

重審是一次模型判斷，不是確定性的測試：結果不符時先對照 skill 文字找出原因再調整，不靠重跑碰運氣。

自動化檢查只涵蓋結構：`tests/test_change_impl_review.sh`（含 template 與安裝位置一致）、第 3 項的行數與詞數不超過現況、`openspec validate --strict`、全部 `tests/test_*.sh`。

## Risks / Trade-offs

- 審查者把後果嚴重的行為誤判為其餘行為而漏掉缺陷 → 判斷依據是後果的五個名詞，動到任何一個就做足；一般使用下的缺陷仍由實跑、完整測試與一般輸入涵蓋。
- 「不尋常條件」「可手動復原」留有判斷空間 → 接受。寫成更細的規則正是 Issue 要避免的；決策 5 的重審用真實案例檢驗這段文字。
- 縮短手法說明可能讓審查者少做細節 → 細節仍在必讀的 `checklist.md`。

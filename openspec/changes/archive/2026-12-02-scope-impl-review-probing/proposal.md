# Proposal

## Why

`change-impl-review` 對每個受審版本都用同樣的力道做反例與故障注入。`restart-skill-acceptance` 的三輪審查（Issue #28）共 5 個 Finding，只有 1 個會傷到使用者的工作；其餘 4 個是開發期輔助腳本與題庫格式檢查的罕見情境，最壞結果是留下一個暫存分支或空目錄，卻都列為 P2 擋下整輪，一個修正再引出下一個，三輪加回約 450 行。

## What Changes

這是縮小探查範圍，不新增分級制度。只用一個判斷：**這段行為失敗時的後果**。

- 反例與故障注入只對兩類行為做足：會安裝或出貨到本 repo 以外的行為；失敗時可能遺失或改動使用者的檔案、Git 歷史、遠端、權限或資料的行為。依後果判斷，不依檔案類型或路徑。
- 其餘行為：反例只做到一般使用會產生的輸入；故障注入回報為不適用並附理由。
- 其餘行為中，需要不尋常條件才會發生、且結果可以手動復原的情境，不列為 Finding；審查者可以寫成非 blocking 的建議，不影響結論。
- 一般使用就會遇到的缺陷，以及會動到使用者檔案、Git 歷史、遠端、權限或資料的缺陷，不論出現在哪一類程式碼，仍是必須修正的 Finding。
- `SKILL.md` 的五種手法說明改寫後不比現在長（現為 20 行、219 個英文詞）；被縮短的手法細節原本就列在 `references/checklist.md`。

不在範圍內：報告格式、Finding 編號與交接方式、`change-design-review`、與設計審查共用的 `review-common` 區塊、題庫 `tests/acceptance/`（`restart-skill-acceptance` 正在改寫它）。

驗收條件（對應 Issue #28）：

- `SKILL.md` 寫明哪些受審行為要做足反例與故障注入，判斷依據是後果。
- 開發期行為中罕見且可手動復原的情境不擋下該輪。
- 會動到使用者檔案、Git 歷史或遠端的缺陷仍列為必須修正。
- 五種手法的說明行數與詞數都不超過現況。
- 以修改後的 skill 重審 `restart-skill-acceptance` 第 1 輪的版本 `30048f8`：r01/F-01 被找出並列為必須修正；r01/F-02、F-03 不是必須修正的 Finding。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `change-impl-review`：五種手法的適用範圍依行為失敗的後果決定；新增罕見且可手動復原的情境不擋下結論的規則。

## Impact

- `template/common/skills/change-impl-review/SKILL.md`（Step 2 第 3 項、version）與 `references/checklist.md`，經 `scripts/skills/install.sh` 安裝到 `.claude/`、`.agents/`。
- `docs/skills/change-impl-review.md` 的一句說明。
- `openspec/specs/change-impl-review/spec.md`（封存時同步）。
- 不改腳本、hook、installer 與其他 skill。Refs #28。

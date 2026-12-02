# Tasks

所有 skill 修改都在 `template/common/`，改完以 `bash scripts/skills/install.sh` 安裝，不直接編輯 `.claude/`、`.agents/`。本 Change 不改 `review-common` 區塊、`change-design-review`、`references/examples.md`、流程圖與 `tests/acceptance/`。

## 1. 縮小探查範圍

- [x] 1.1 實作前，把 design 決策 5 的重審步驟與預期結果記到本 Change 的 Work Item（依 `work-items/AGENTS.md`），並記下現況基準：`sed -n '/^3\. \*\*Five probing methods/,/^## Step 3/p' template/common/skills/change-impl-review/SKILL.md | sed '$d' | wc -lw`（預期 21 行含結尾空行、219 詞）與 `wc -l references/checklist.md`。測試要求：Work Item 內有步驟、三個 Finding 各自的預期結果與基準數字；此時尚未修改 skill。
- [x] 1.2 依 design 決策 3 改寫 `template/common/skills/change-impl-review/SKILL.md` Step 2 第 3 項，`metadata.version` 改為 `"1.1"`；更新 `references/checklist.md`「反例與邊界輸入」「故障注入」兩列與「結論」的非 blocking 清單；更新 `docs/skills/change-impl-review.md` 描述五種手法的那一句。測試要求：重跑 1.1 的兩個指令，第 3 項的行數與詞數、`checklist.md` 的行數都不超過基準；`git diff main -- template/common/skills/change-impl-review/SKILL.md` 只動到 frontmatter 的 version 與 Step 2 第 3 項；`bash tests/test_documentation_authoring.sh` 通過。
- [x] 1.3 執行 `bash scripts/skills/install.sh`。測試要求：`bash tests/test_change_impl_review.sh` 通過（含 `review-common` 與 `change-design-review` 相同、template 與 `.claude/`、`.agents/` 一致）。

## 2. 驗收

- [x] 2.1 依 design 決策 5 重審 `30048f8`：暫存 clone、沒看過先前報告的 agent session、使用本分支的 skill 來源。把報告與 r01 三個 Finding 的逐項對照記到 Work Item。測試要求：r01/F-01 被找出並列為必須修正、結論 `changes-required`；r01/F-02、F-03 不是 Finding（沒有出現或僅為非 blocking 建議）；報告對故障注入寫明做了或不適用及理由。結果不符時，對照 skill 文字找出原因、修改後回到 1.2，並記錄每次的結果；`feature/restart-skill-acceptance` 的 worktree 與分支在前後不變（`git -C <worktree> status --short` 與 `git rev-parse` 相同）。
- [x] 2.2 整體檢查。測試要求：`for t in tests/test_*.sh; do bash "$t" >/dev/null 2>&1 || echo "FAIL $t"; done` 沒有 FAIL；`openspec validate scope-impl-review-probing --strict` 的 exit code 為 0；`git status --short` 只有本 Change 範圍內的檔案。

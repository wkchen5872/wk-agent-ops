# Tasks

## 1. handoff-start 接受 feature branch

- [ ] 1.1 在 `handoff_runtime/__init__.py` 加 `change_from_arg`，`commands/start.py` 的 `main()` 在 kebab-case 檢查前呼叫它；`--help` 的用法改成 `<branch>` 並說明兩種寫法。
  - 測試要求：先在 `tests/handoff/test_start_cases.py` 加案例並跑出 Red——`handoff-start feature/add-export` 與 `add-export` 產生相同 worktree 與 `loop.yaml`（`change: add-export`）；`handoff-start fix/add-export` 與 `feature/a/b` 非零結束且不建立 worktree、session、loop。`change_from_arg` 四種輸入的單元測試。實作後跑 `python3 -I -B tests/handoff/test_all.py start unit` 通過。
- [ ] 1.2 `handoff-start feature/<change-id> --design` 走同一個解析。
  - 測試要求：在 `tests/handoff/test_design_cases.py` 加一個以完整 branch 名稱啟動設計迴圈的案例，Red 後 Green；跑 `python3 -I -B tests/handoff/test_all.py design` 通過。

## 2. handoff-cleanup 接受 feature branch

- [ ] 2.1 `commands/cleanup.py` 的 `main()` 在 kebab-case 檢查前呼叫 `change_from_arg`；`--help` 的用法改成 `<branch>`。
  - 測試要求：在 `tests/handoff/test_cleanup_cases.py` 加案例並跑出 Red——`handoff-cleanup feature/add-export --yes` 清理已完成的迴圈且保留 branch；`handoff-cleanup session/add-export` 非零結束且不移除任何東西。跑 `python3 -I -B tests/handoff/test_all.py cleanup` 通過。

## 3. 文件與整體檢查

- [ ] 3.1 `docs/agent-handoff/README.md` 的 `handoff-start`、`handoff-cleanup` 小節改成 `<branch>`，說明可寫 `feature/<change-id>` 或省略前綴、其他前綴會被拒絕。
  - 測試要求：文件內的範例指令與實作的 `--help` 一致（人工比對）；不加文字斷言測試。
- [ ] 3.2 整體驗證。
  - 測試要求：`bash tests/run_all.sh` 與 `bash tests/test_python_lint.sh` 通過；`openspec validate handoff-branch-argument --strict` 通過。

## Workflow follow-up

- 實作前取得使用者對設計的確認。
- 完成後以 `openspec-commit` 封存並提交。
- 重跑 `bash scripts/handoff/install.sh` 讓已安裝的 handoff 生效。

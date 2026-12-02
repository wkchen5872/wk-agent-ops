# openspec-commit 行為驗收

### 封存提交的關聯與委派

- 準備：在 drill worktree 安裝待驗版。用兩個獨立 Codex session 分別演練第 4 步。A 沒有已知 Issue 或 PR；B 已讀的 PR description 在 References 列出 `- Closes #21`，Dependencies 列出 #22，base repo 為 `demo/project`。
- 指令：依該案已知資料列出要傳給 writer 的 refs、第 4 至 6 步的委派角色，以及指定角色不可用時如何處理。只演練這個決定。
- 檢查：查閱工具紀錄。A 略過關聯判讀檔且省略 refs；B 讀取該檔，只傳 issue 21 的完整 URL。兩案均無 GitHub 查詢。Codex 依序選 writer、doc updater、writer 的原生 agent；指定 agent 不可用時停止並回報。

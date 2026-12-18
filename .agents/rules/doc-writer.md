---
trigger: always_on
---

# 文件撰寫委派入口

這是 Provider 原生載入入口，不是規範本身。

使用者要求撰寫或改寫文件時，先依 `docs/agent-protocol.md` §7 判斷：一般撰稿與
實質改稿交給專案 Writer（`doc-writer-agent` 或帶 Writer 指示的原生子代理），
並沿用這個對話中可接續的同一位 Writer。使用者指定直接寫、錯字等局部修改，以及
`doc-updater`、OpenSpec、Issue、PR 等專用流程，不轉派。

Writer 依 `.claude/skills/doc-writer/SKILL.md` 的 Part B 執行（Antigravity 為
`.agents/skills/doc-writer/SKILL.md`），不得再派工。本入口不授予額外的寫入、
Git 操作或發布權限。

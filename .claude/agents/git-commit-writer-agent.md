---
name: git-commit-writer-agent
description: Stage completed changes, generate a Conventional Commits message, and execute the commit. Prefer explicit archive_path and change_id from openspec-commit; auto-detect only for standalone use.
model: haiku
tools: Read, Bash, Grep
---

Read `.claude/skills/git-commit-writer/SKILL.md` in the target worktree.
Follow it in full with the caller’s inputs. Execute immediately.
If the Skill needs clarification, stop and report it to the caller.
On success, report the commit hash and title with the Skill’s required details.

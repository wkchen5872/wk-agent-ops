# repo-pr — Closing an Issue on merge

Read this file only when `create` or `update` evaluates or re-checks a `- Closes #N`
line, or when a ready-to-merge or post-merge Closure reports on linked Issues.
Ordinary progress or Changes replies do not need this file. Target resolution,
tool order, write checks, Steps 1–4, the shared post frame, attribution trailers,
and reporting live in [SKILL.md](../SKILL.md). Commands or MCP calls live in the
selected tool reference ([tool-gh.md](tool-gh.md) or [tool-github-mcp.md](tool-github-mcp.md)).

## Closing an Issue on merge

Only a pull request description may carry a closing keyword, and only in one
form: the References line `- Closes #N`. `create` and `update` decide between
`- Closes #N` and `- Refs` with the same eligibility below; every reply, every
commit — the one `create` makes included — and every Issue post uses `Refs`.

### Closing eligibility

For a confirmed Issue this PR directly addresses, write `- Closes #N` only when
all seven hold; otherwise write `- Refs` and report why:

| # | Condition | When it does not hold |
|---|---|---|
| 1 | The Issue is in the PR's base repository | `- Refs <full URL>` |
| 2 | The PR's base is that repository's default branch | `- Refs #N`; the platform does not close from this base |
| 3 | The tool does not show the repository's closing of linked Issues on merge as disabled | `- Refs #N`; the setting is disabled |
| 4 | The user did not ask to keep the Issue open | `- Refs #N` |
| 5 | The published work includes implementation, not only design | `- Refs #N` |
| 6 | Evidence shows this PR completes the Issue's whole scope: (a) every acceptance criterion of the Issue matches a published change and its verification result, or (b) the user explicitly confirms that this PR completes the whole Issue | `- Refs #N`; name the missing evidence |
| 7 | The Issue needs no acceptance that can happen only after merge (real data, a check after deployment) | `- Refs #N` |

- Item 6 needs positive evidence. That the material mentions no remaining work
  is not evidence: an Issue with no checkable acceptance criteria and no
  confirmation from the user stays `Refs`, reported with what is missing.
- Asking for the closing form and confirming that the work is done are two
  things. "Make #19 close on merge" meets item 4, not item 6. Item 6 (b) needs the
  user to say that the work completes the whole Issue; when only the form was
  asked for and (a) does not hold, ask whether the user confirms that, and do not
  write `Closes` meanwhile.
- One Issue gets one form. When more than ten Issues qualify, ask before
  writing: the platform links at most ten.
- A setting (item 3) the tool cannot read does not block; the report says that
  whether the Issue closes depends on the repository setting.
- Inputs: the Issue's text, acceptance criteria, and state from `issue.read`;
  the base, the default branch, and the published head and changes from
  `pr.read` and `compare.read`; verification from the description's Verification
  and this round's material.

**The basis line.** Writing `- Closes #N` also writes one line under
Verification that names the basis and the published head it applies to:

```markdown
- #19：全部驗收條件已涵蓋（head <完整 SHA>）
- #19：使用者確認此 PR 完成全部範圍（head <完整 SHA>；Issue 正文 sha256:<指紋>）
```

The fingerprint is the SHA-256 of the Issue body exactly as the tool returned it
when the user confirmed, and the head is the full SHA of the published head.

**Checking again.** When `update` describes a newer published head, and before a
ready-to-merge Closure, every `- Closes #N` line is checked against all seven
items again:

- Basis (a): compare the Issue's current text and criteria with the PR's current
  published head and verification, item by item.
- Basis (b): the confirmation holds only while the current published head equals
  the recorded SHA and the SHA-256 of the current Issue body equals the recorded
  fingerprint. When either differs, the line records only one of them, or the
  Issue body cannot be read, the confirmation no longer holds: ask the user to
  confirm again, or show (a). Never judge by the Issue's last edit time — time
  cannot tell an edit before the confirmation from one after it, and the
  description's own edit time is not when the basis was written.
- A `- Closes #N` with no basis line for that Issue (one added by hand, say) has
  no basis: it does not qualify until one is established.

**Expected, not done.** A written `Closes` line is reported as "merging is
expected to close #N", together with every Issue written as `Refs` and why.
After a merge, report in three layers:

1. Whether the PR is merged and whether the Issue is closed — each read on its own.
2. That this PR closed the Issue, only when `issue.closer` returns the closing event behind the Issue's current closed state and it names this PR.
   Merged plus closed is not enough: the Issue may have been closed by hand before
   the merge, or by another PR.
3. When the closing event cannot be read or names another source, the two states,
   with the source given as unknown or as read.

For the Issue's state in that report,
take the state, close reason, and close time from the read `issue.closer` decided on
when they differ from the earlier `issue.read`: all three come from that one read, never from two
different closes, and an earlier close reason is kept only when `closedAt` is the same. When it
returns the Issue open, report the PR as merged and the Issue as open, with no source. When
`issue.closer` failed or the tool lacks it, keep the `issue.read` state and give the source as unknown.

A merged PR whose Issue is still open is reported so; closing that Issue needs
`repo-issue close` and its own authorization. The skill governs only the line it
writes: the platform can close Issues in other ways (links added by hand,
closing keywords in commit messages), so a `Refs` line does not promise the
Issue stays open, and changing a line back to `Refs` only removes the skill's own
keyword. When `pr.read` shows closing links the skill did not write, report them.

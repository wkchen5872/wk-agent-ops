# repo-pr — Update a PR description (`update`)

Read this file when the operation is `update`. Target resolution, tool order,
write checks, Steps 1–4, the shared post frame, attribution trailers, and
reporting live in [SKILL.md](../SKILL.md). Commands or MCP calls live in the
selected tool reference ([tool-gh.md](tool-gh.md) or [tool-github-mcp.md](tool-github-mcp.md)).
Read [closing-eligibility.md](closing-eligibility.md) when evaluating a
`- Closes #N` request or re-checking existing `- Closes #N` lines on a newer
published head.

## Operation: update

1. Confirm the PR (Step 4) and that the tool can edit it. Read the latest
   description from the structured response (`--json body`), not `--jq .body`,
   which appends a newline every round trip.
2. Change only what was authorized: associations confirmed since (a Change or
   an Issue as a References line, a dependency with its release condition), the
   work sections, Verification, and Next actions — all for the same currently
   published head. Changes, Verification, and Next actions must all describe the
   same published version. Unrelated human text, approval evidence, and every
   comment stay as they are. First classify the description; the first match wins:

   | Class | How to recognize it | What update does |
   |---|---|---|
   | Earlier format | A `## Handoff` heading, an `## Author` heading, or the legacy `<!-- wk-agent-ops:handoff:start -->` and `<!-- wk-agent-ops:handoff:end -->` markers — any one | Edit the authorized work sections where they are (inside the markers when there are markers); add a newly confirmed association as a References line; the Handoff block, the Author block, human notes, and approval evidence stay byte-identical; append no trailer |
   | Current format | None of those, and the body ends with an attribution trailer | Edit the authorized sections and References lines; replace the trailing trailer with this updating session's |
   | Plain | None of those, and no trailing trailer (for example a description a human wrote) | Edit the authorized sections; add a newly confirmed association as a References line; append no trailer |

   In short, update only ever replaces an existing trailing trailer, never adds one,
   and never touches an earlier block. A description with only the markers and
   neither heading is Earlier format. Its `openspec-change:` and `repository:`
   keys stay readable evidence and need no migration.

   **Where a new References section goes.** The editable region is the text
   inside the markers when they exist, otherwise the whole body. An existing
   `## References` in the region is extended; never add a second one. Otherwise
   add the section immediately before whichever comes first in the region:
   a `## Next actions` heading, an `## Author` heading, or the trailing trailer;
   with none of them, at the end of the region. So a marker-only body gets
   References inside the markers at their end and nothing outside them, and a
   handwritten body with only a Goal gets it at the end, with no trailer.

   Broken or duplicate markers, repeated headings, or an Author block with no
   clear end: ask — never replace the whole body to "move it to the new format".
3. **Closing lines.** The References line of each Issue follows
   "Closing eligibility" ([closing-eligibility.md](closing-eligibility.md)), and only these changes are made to it:
   - **To `Closes`** — only when the user explicitly asks, and only when all seven
     items hold. The request itself meets item 4 only; item 6 still needs (a) or
     the user's confirmation that the work is complete (b). Otherwise the line
     stays `- Refs` and the report says why, asking for (b) when that is what is
     missing. A line changed to `Closes` gets its basis line.
   - **To `Refs`** — when the user asks. And when this update describes a newer
     published head, every existing `- Closes #N` line is checked again; one that
     no longer qualifies (scope removed, a post-merge acceptance added, a basis
     that lapsed) becomes `- Refs` in this authorized update, and the report says
     why. Update never changes a line to `Closes` on its own: the automatic
     correction only goes toward `Refs`.
   - Otherwise both kinds of line stay as they are. Only that References line
     changes; everything else follows the rules above.
4. If another writer is known to be updating the same description, stop and ask
   the user to name one writer; you may suggest a reply for your content, but post
   one only if the user asks.
5. Write back and verify:

   Run `pr.edit-body`, then `pr.read`.

   Take the exact body from the structured response before editing: a
   text-output read such as `--jq .body` adds a trailing newline every round
   trip, and shell `$(…)` strips one. Confirm the unauthorized parts are
   byte-identical to before. A failed readback is reported as updated but
   unconfirmed; a timeout is reconciled by reading the body again before any
   retry. Reading before writing does not remove a race, and this skill offers
   no lock or atomic merge.

This is for PR descriptions only: an Issue body is never rewritten, and
Issue updates are new comments through `repo-issue update`.
`update` never stages, commits, pushes, merges, changes the base, closes,
switches Draft/Ready, or replaces labels or assignees wholesale; each of those
needs its own authorization.

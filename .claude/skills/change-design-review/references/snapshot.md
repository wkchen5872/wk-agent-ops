# Review uncommitted content

Before checks, record the comparison baseline (`HEAD` or the base of the
work), and list staged, unstaged, and untracked paths from
`git status --porcelain=v1 --untracked-files=all`. Limit the included paths
to the Change and explicitly list exclusions. Record a fingerprint of each
included working-tree file the checks read, with its algorithm. For example,
use SHA-256 per file and hash the sorted list of `path NUL sha256 LF` records
for an aggregate digest.

Before finalizing the report, recompute the fingerprints. Identify any content
that moved and the snapshot actually checked. Exclude moved content from a
passing verdict. A clean checkout is identified by its commit alone.

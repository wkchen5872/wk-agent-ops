#!/usr/bin/env bash
# Verifies the acceptance bank format and keeps development cases out of shipped skills.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMMON="$ROOT/template/common"
BANK="$ROOT/tests/acceptance"
SKILLS="openspec-commit repo-pr repo-issue git-commit-writer change-design-review change-impl-review doc-updater"
# Skills whose retired acceptance-cases.md this step still handles. The earlier github-pr and
# github-issue directories are judged as a whole by the rename retirement step (neutralize-repo-skills D8).
RETIRED_SKILLS="openspec-commit git-commit-writer"
fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }

check_case_format() {
  awk -v file="$1" '
    function check_case() {
      if (title == "") return
      for (i = 1; i <= 3; i++) {
        if (!(i in seen)) { printf "    %s: %s lacks %s\n", file, title, label[i]; fail = 1 }
      }
    }
    BEGIN { label[1]="準備"; label[2]="指令"; label[3]="檢查" }
    # shortcut: Same-line code spans only, use a Markdown parser if cases adopt multiline spans.
    function code_span_end(text, delimiter,  offset) {
      while (match(text, /`+/)) {
        offset += RSTART + RLENGTH - 1
        if (substr(text, RSTART, RLENGTH) == delimiter) return offset
        text = substr(text, RSTART + RLENGTH)
      }
      return 0
    }
    function visible_text(text,  visible, close_at, token, span_end) {
      if (!in_comment && !index(text, "<!--")) return text
      while (1) {
        if (in_comment) {
          close_at = index(text, "-->")
          if (!close_at) return visible
          if (inline_literal != "") {
            visible = inline_prefix
            inline_literal = inline_prefix = ""
          }
          text = substr(text, close_at + 3)
          in_comment = 0
        }
        # Consume escape pairs before interpreting comment or inline code delimiters.
        if (!match(text, /\\[\\<`]|<!--|`+/)) return visible text
        visible = visible substr(text, 1, RSTART - 1)
        token = substr(text, RSTART, RLENGTH)
        text = substr(text, RSTART + RLENGTH)
        if (token == "<!--") {
          in_comment = 1
          if (visible !~ /^ ? ? ?$/ && !index(text, "-->")) {
            inline_prefix = visible
            inline_literal = visible token text
            return ""
          }
        } else {
          span_end = token ~ /^`/ ? code_span_end(text, token) : 0
          visible = visible token substr(text, 1, span_end)
          text = substr(text, span_end + 1)
        }
      }
    }
    function record_case_line(line,  field, prefix) {
      if (line ~ /^### [^[:space:]]/) {
        check_case(); title = substr(line, 5); cases++; delete seen
      } else if (line ~ /^## /) {
        check_case(); title = ""
      } else if (title != "") {
        for (field = 1; field <= 3; field++) {
          prefix = "- " label[field] "："
          if (index(line, prefix) == 1 && substr(line, length(prefix) + 1) ~ /[^[:space:]]/) seen[field] = 1
        }
      }
    }
    function flush_unclosed_inline() {
      if (inline_literal == "") return
      record_case_line(inline_literal)
      inline_literal = inline_prefix = ""
      in_comment = 0
    }
    # shortcut: Top-level case structure only, use a Markdown parser if cases adopt nested blocks.
    {
      line = $0
      sub(/^ ? ? ?/, "", line)
      # A sibling block prevents an unfinished inline opener from becoming a comment.
      if (inline_literal != "" &&
          ($0 ~ /^(#+[[:blank:]]|[-+*][[:blank:]]|>)/ ||
           line ~ /^(<!--|```|~~~)/ || line ~ /^[[:blank:]]*$/)) flush_unclosed_inline()
      if (!in_comment && match(line, /^(```+|~~~+)/)) {
        marker = substr(line, 1, RLENGTH)
        suffix = substr(line, RLENGTH + 1)
        if (fence != "") {
          if (index(marker, fence) == 1 && suffix ~ /^[ \t]*\r?$/) fence = ""
        } else if (marker ~ /^~/ || !index(suffix, "`")) {
          fence = marker
        }
        next
      }
    }
    fence == "" { record_case_line(visible_text($0)) }
    END {
      flush_unclosed_inline()
      if (title != "") check_case()
      if (!cases) { printf "    %s: no case headings\n", file; fail = 1 }
      exit fail
    }'
}

echo "1 case files"
[[ -f "$BANK/README.md" ]] && ok "tests/acceptance/README.md exists" || bad "tests/acceptance/README.md exists"
case_files=0
for file in "$BANK"/*.md; do
  [[ -f "$file" && "${file##*/}" != README.md ]] || continue
  case_files=$((case_files + 1))
  name="${file##*/}"
  [[ -f "$COMMON/skills/${name%.md}/SKILL.md" ]] || bad "$name does not name a shipped skill"
  if check_case_format "tests/acceptance/$name" < "$file"; then
    ok "$name cases state 準備, 指令, 檢查"
  else
    bad "$name case format"
  fi
  found="$(find "$COMMON/skills" -name "$name")"
  [[ -z "$found" ]] || bad "$name is shipped: ${found//$ROOT\//}"
done
[[ "$case_files" -gt 0 ]] || bad "the bank holds no case files"

TMPROOT="$(mktemp -d)" || exit 1
trap 'rm -rf "$TMPROOT"' EXIT
# Fenced examples may contain text that resembles case structure.
if check_case_format fixture.md > "$TMPROOT/missing-check.log" <<'MD'
### Missing check

- 準備：setup
- 指令：instruction

   ````text
```
- 檢查：after a shorter marker
~~~~
- 檢查：after a different marker
```` trailing text
- 檢查：after a marker with trailing text
````
MD
then
  bad "a fenced check does not satisfy a case (unexpected success)"
elif [[ $? -eq 1 && $(cat "$TMPROOT/missing-check.log") == *'fixture.md: Missing check lacks 檢查'* ]]; then
  ok "a fenced check does not satisfy a case"
else
  bad "a fenced check reports the missing field ($(cat "$TMPROOT/missing-check.log"))"
fi

if check_case_format fixture.md <<'MD'
### First case

- 準備：setup
- 指令：instruction

~~~text
````
## Example section
### Example heading
- 檢查：example only
  ~~~~

```text with a `backtick
- 檢查：check

### Second case

- 準備：setup
- 指令：instruction
- 檢查：check

```
### Another example heading
````
MD
then
  ok "case headings and fields outside fences are checked"
else
  bad "case headings and fields outside fences are checked"
fi

if check_case_format fixture.md > "$TMPROOT/commented-check.log" <<'MD'
### Multiline comment
- 準備：setup
- 指令：instruction
<!--
- 檢查：hidden field
-->
### Inline comment
- 準備：setup
- 指令：instruction
- 檢查：<!-- hidden value -->
### Comment after an escaped backslash \\<!-- - 檢查：hidden field -->
- 準備：setup
- 指令：instruction
### Comment within one list item
- 準備：setup
- 指令：instruction
- 檢查：<!-- hidden
  still hidden -->
MD
then
  bad "commented checks do not satisfy cases (unexpected success)"
elif [[ $? -eq 1 ]] &&
  grep -Fxq '    fixture.md: Multiline comment lacks 檢查' "$TMPROOT/commented-check.log" &&
  grep -Fxq '    fixture.md: Inline comment lacks 檢查' "$TMPROOT/commented-check.log" &&
  grep -Fxq '    fixture.md: Comment after an escaped backslash \\ lacks 檢查' "$TMPROOT/commented-check.log" &&
  grep -Fxq '    fixture.md: Comment within one list item lacks 檢查' "$TMPROOT/commented-check.log"; then
  ok "commented checks do not satisfy cases"
else
  bad "commented checks report all missing fields ($(cat "$TMPROOT/commented-check.log"))"
fi

if check_case_format fixture.md <<'MD'
### Visible case
- 準備：setup
- 指令：<!-- first comment --><!-- second comment -->visible instruction
<!--
### Hidden case
~~~
-->- 檢查：visible check
<!-- ### Another hidden case -->
MD
then
  ok "hidden headings and fence markers are ignored and text after comments is checked"
else
  bad "hidden headings and fence markers are ignored and text after comments is checked"
fi

if check_case_format fixture.md <<'MD'
### Case with examples
- 準備：setup
- 指令：instruction
```html
<!--
### Example heading
```
- 檢查：``literal ` and <!-- inside code``
### Case after examples
- 準備：setup
- 指令：instruction
- 檢查：check
MD
then
  ok "comment markers in fenced examples and inline code stay literal"
else
  bad "comment markers in fenced examples and inline code stay literal"
fi

if check_case_format fixture.md <<'MD'
### Escaped literal opener
- 準備：setup
- 指令：match the literal \<!-- token
- 檢查：check
### Case after escaped literal
- 準備：setup
- 指令：match the literal \\\<!-- token after a backslash
- 檢查：check
MD
then
  ok "escaped comment openers stay visible and do not hide later cases"
else
  bad "escaped comment openers stay visible and do not hide later cases"
fi

if check_case_format fixture.md <<'MD'
### Comment after an escaped backslash
- 準備：setup
- 指令：instruction \\<!--
- 檢查：hidden field
-->
### Unclosed inline opener is literal
- 準備：setup
- 指令：instruction
- 檢查：<!--
MD
then
  ok "unclosed inline comments cannot hide sibling fields or consume literal text"
else
  bad "unclosed inline comments cannot hide sibling fields or consume literal text"
fi

echo "2 shipped skills"
found="$(find "$COMMON/skills" -name 'acceptance-cases.md' 2>/dev/null)"
[[ -z "$found" ]] && ok "no shipped skill contains acceptance-cases.md" || bad "no shipped skill contains acceptance-cases.md: ${found//$ROOT\//}"
mentions="$(grep -rlE 'acceptance-cases|tests/acceptance/' "$COMMON/skills" 2>/dev/null)"
[[ -z "$mentions" ]] && ok "no shipped skill references the acceptance bank" || bad "shipped skill references the acceptance bank: ${mentions//$ROOT\//}"
for s in $SKILLS; do
  dir="$COMMON/skills/$s"
  [[ -d "$dir/references" ]] || continue
  for ref in "$dir"/references/*; do
    [[ -f "$ref" ]] || continue
    name="references/$(basename "$ref")"
    # The SKILL.md line naming the reference must also state when to read it.
    if grep -F -- "$name" "$dir/SKILL.md" 2>/dev/null | grep -qiE '\b(read|open)\b.*\b(when|before|if|for)\b|\b(when|before|if)\b.*\b(read|open)\b'; then
      ok "$s names $name with a reading condition"
    else
      bad "$s names $name with a reading condition"
    fi
  done
done

# ── 3 Installer retires shipped bank copies, and only those ──────────────────
echo "3 installer retirement"
new_target() { local d; d="$(mktemp -d "$TMPROOT/t.XXXXXX")"; mkdir -p "$d/repo"; git init -q -b main "$d/repo"; printf '%s\n' "$d/repo"; }
run_install() { bash "$ROOT/scripts/skills/install.sh" --target "$1" > "$1/../install.log" 2>&1; }
log_of() { cat "$1/../install.log" 2>/dev/null; }
OLD_PATH() { printf 'template/common/skills/%s/references/acceptance-cases.md' "$1"; }
# The newest and the oldest shipped version of a skill's bank, from Git history.
# Only commits in which the old path still exists count: once the move is
# committed, the newest commit touching the path is the one that removed it
# (codex-implementation-r01/F-02).
shipped() {                        # $1 skill, $2 newest|oldest → file content on stdout
  local path rev order=()
  path="$(OLD_PATH "$1")"
  [[ "$2" == oldest ]] && order=(--reverse)
  for rev in $(git -C "$ROOT" log ${order[@]+"${order[@]}"} --format=%H -- "$path" 2>/dev/null); do
    if git -C "$ROOT" cat-file -e "$rev:$path" 2>/dev/null; then
      git -C "$ROOT" show "$rev:$path"
      return
    fi
  done
  return 1
}
step_skills="$(awk -F'"' '/^RETIRED_CASE_SKILLS=/{print $2}' "$ROOT/scripts/skills/install.sh")"
[[ "$step_skills" == "$RETIRED_SKILLS" ]] && ok "the bank retirement step lists only openspec-commit and git-commit-writer" \
  || bad "the bank retirement step lists only openspec-commit and git-commit-writer ($step_skills)"
RETIRED_LIST="$(awk '/^RETIRED_CASE_BLOBS=\(/{f=1;next} f&&/^\)/{exit} f{print $1}' "$ROOT/scripts/skills/install.sh")"
for s in $RETIRED_SKILLS; do
  for v in newest oldest; do
    if shipped "$s" "$v" > "$TMPROOT/$s.$v" && [[ -s "$TMPROOT/$s.$v" ]]; then
      blob="$(git hash-object --no-filters -- "$TMPROOT/$s.$v")"
      grep -qx -- "$blob" <<<"$RETIRED_LIST" && ok "$s $v shipped version extracted and listed for retirement" \
        || bad "$s $v shipped version is on the installer's retirement list ($blob)"
    else
      bad "$s $v shipped version extracted from Git history"
    fi
  done
done

T="$(new_target)"; run_install "$T"
left=0; for r in .claude/skills .agents/skills; do for s in $RETIRED_SKILLS; do
  [[ -e "$T/$r/$s/references/acceptance-cases.md" ]] && left=$((left+1)); done; done
[[ "$left" == 0 ]] && ok "fresh install ships no bank copy in either skills directory" || bad "fresh install ships no bank copy ($left found)"

T="$(new_target)"; run_install "$T"
for r in .claude/skills .agents/skills; do for s in $RETIRED_SKILLS; do
  mkdir -p "$T/$r/$s/references"; cp "$TMPROOT/$s.newest" "$T/$r/$s/references/acceptance-cases.md"; done; done
cp "$TMPROOT/openspec-commit.oldest" "$T/.claude/skills/openspec-commit/references/acceptance-cases.md"
cp "$TMPROOT/git-commit-writer.oldest" "$T/.agents/skills/git-commit-writer/references/acceptance-cases.md"
printf 'local\n' > "$T/.claude/skills/openspec-commit/references/notes.md"
mkdir -p "$T/.claude/skills/third-party/references"; printf 'third\n' > "$T/.claude/skills/third-party/references/acceptance-cases.md"
run_install "$T"
left=0; for r in .claude/skills .agents/skills; do for s in $RETIRED_SKILLS; do
  [[ -e "$T/$r/$s/references/acceptance-cases.md" ]] && left=$((left+1)); done; done
[[ "$left" == 0 ]] && ok "reinstall removes every unmodified shipped copy, newest and oldest" || bad "reinstall removes every unmodified shipped copy ($left left)"
log_of "$T" | grep -qF 'removed retired .claude/skills/openspec-commit/references/acceptance-cases.md' \
  && ok "the removal is reported" || bad "the removal is reported"
[[ "$(cat "$T/.claude/skills/openspec-commit/references/notes.md" 2>/dev/null)" == local ]] \
  && ok "other files beside a retired copy are untouched" || bad "other files beside a retired copy are untouched"
[[ -d "$T/.claude/skills/openspec-commit/references" ]] && ok "a references directory with other files stays" || bad "a references directory with other files stays"
[[ ! -e "$T/.claude/skills/git-commit-writer/references" ]] \
  && ok "a references directory left empty is removed" || bad "a references directory left empty is removed"
[[ "$(cat "$T/.claude/skills/third-party/references/acceptance-cases.md" 2>/dev/null)" == third ]] \
  && ok "a same-named file in an unlisted skill is untouched" || bad "a same-named file in an unlisted skill is untouched"
run_install "$T"
log_of "$T" | grep -qF 'removed retired' && bad "a second run removes nothing more" || ok "a second run removes nothing more"

T="$(new_target)"; run_install "$T"
mkdir -p "$T/.claude/skills/openspec-commit/references"
{ cat "$TMPROOT/openspec-commit.newest"; printf '\n### OC-99 本地補充\n'; } > "$T/.claude/skills/openspec-commit/references/acceptance-cases.md"
printf 'outside\n' > "$TMPROOT/outside.md"
mkdir -p "$T/.agents/skills/git-commit-writer/references"; ln -s "$TMPROOT/outside.md" "$T/.agents/skills/git-commit-writer/references/acceptance-cases.md"
run_install "$T"
grep -qF 'OC-99' "$T/.claude/skills/openspec-commit/references/acceptance-cases.md" 2>/dev/null \
  && ok "a modified copy is kept" || bad "a modified copy is kept"
log_of "$T" | grep -qF 'left .claude/skills/openspec-commit/references/acceptance-cases.md in place' \
  && ok "a kept modified copy is reported" || bad "a kept modified copy is reported"
[[ -L "$T/.agents/skills/git-commit-writer/references/acceptance-cases.md" ]] && ok "a symlink is kept" || bad "a symlink is kept"
log_of "$T" | grep -qF 'left .agents/skills/git-commit-writer/references/acceptance-cases.md in place' \
  && ok "a kept symlink is reported" || bad "a kept symlink is reported"
[[ "$(cat "$TMPROOT/outside.md")" == outside ]] && ok "a symlink target is untouched" || bad "a symlink target is untouched"

# codex-implementation-r01/F-01: a symlinked ancestor must not let the step reach
# files outside the project. Both the references directory and the skills root.
T="$(new_target)"; run_install "$T"
OUT1="$TMPROOT/outside-refs"; mkdir -p "$OUT1"; cp "$TMPROOT/git-commit-writer.newest" "$OUT1/acceptance-cases.md"
rm -rf "$T/.claude/skills/git-commit-writer/references"; ln -s "$OUT1" "$T/.claude/skills/git-commit-writer/references"
OUT2="$TMPROOT/outside-skills"; mkdir -p "$OUT2/git-commit-writer/references"
cp "$TMPROOT/git-commit-writer.newest" "$OUT2/git-commit-writer/references/acceptance-cases.md"
rm -rf "$T/.agents/skills"; ln -s "$OUT2" "$T/.agents/skills"
sum_before1="$(shasum "$OUT1/acceptance-cases.md" | awk '{print $1}')"; sum_before2="$(shasum "$OUT2/git-commit-writer/references/acceptance-cases.md" | awk '{print $1}')"
run_install "$T"; install_rc=$?
[[ "$install_rc" == 0 ]] && ok "installer completes with symlinked ancestors" || bad "installer completes with symlinked ancestors ($install_rc)"
[[ -f "$OUT1/acceptance-cases.md" && "$(shasum "$OUT1/acceptance-cases.md" | awk '{print $1}')" == "$sum_before1" ]] \
  && ok "a file behind a symlinked references directory is untouched" || bad "a file behind a symlinked references directory is untouched"
[[ -L "$T/.claude/skills/git-commit-writer/references" ]] && ok "the symlinked references directory is kept" || bad "the symlinked references directory is kept"
log_of "$T" | grep -qF 'left .claude/skills/git-commit-writer/references/acceptance-cases.md in place' \
  && ok "a symlinked references directory is reported" || bad "a symlinked references directory is reported"
[[ -f "$OUT2/git-commit-writer/references/acceptance-cases.md" && "$(shasum "$OUT2/git-commit-writer/references/acceptance-cases.md" | awk '{print $1}')" == "$sum_before2" ]] \
  && ok "a file behind a symlinked skills root is untouched" || bad "a file behind a symlinked skills root is untouched"
[[ -L "$T/.agents/skills" ]] && ok "the symlinked skills root is kept" || bad "the symlinked skills root is kept"
log_of "$T" | grep -qF 'left .agents/skills/git-commit-writer/references/acceptance-cases.md in place' \
  && ok "a symlinked skills root is reported" || bad "a symlinked skills root is reported"

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }

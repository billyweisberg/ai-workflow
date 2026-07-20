#!/usr/bin/env bash
# setup-project.sh — bootstrap the Architect/Builder/Researcher operating model into a target repo.
#
#   usage: setup-project.sh <target-repo> [options]
#
#   options:
#     --name "Project Name"      display name (default: target dir basename)
#     --test-cmd "npm test"      the build/test command that defines "green"
#     --invariants "a; b"        load-bearing invariants, semicolon-separated
#     --force                    overwrite files that already exist
#     --dry-run                  print what would be written/skipped; write nothing
#     -h, --help                 this help
#
# Idempotent by default: existing files are left alone (use --force to overwrite), and the
# CLAUDE.md section is appended only once (guarded by an HTML marker).

set -euo pipefail

SRC_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC_URL="https://github.com/billyweisberg/ai-workflow/blob/main"

die() { echo "error: $*" >&2; exit 1; }

usage() { sed -n '2,15p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0; }

TARGET=""
PROJECT_NAME=""
TEST_CMD=""
INVARIANTS_RAW=""
FORCE=0
DRY_RUN=0

while [ "$#" -gt 0 ]; do
    case "$1" in
        -h|--help) usage ;;
        --name) PROJECT_NAME="${2:?--name needs a value}"; shift 2 ;;
        --test-cmd) TEST_CMD="${2:?--test-cmd needs a value}"; shift 2 ;;
        --invariants) INVARIANTS_RAW="${2:?--invariants needs a value}"; shift 2 ;;
        --force) FORCE=1; shift ;;
        --dry-run) DRY_RUN=1; shift ;;
        -*) die "unknown option: $1" ;;
        *) [ -z "$TARGET" ] || die "unexpected argument: $1"; TARGET="$1"; shift ;;
    esac
done

[ -n "$TARGET" ] || die "missing <target-repo>. Try --help"
[ -d "$TARGET" ] || die "not a directory: $TARGET"
TARGET="$(cd "$TARGET" && pwd)"
git -C "$TARGET" rev-parse --git-dir >/dev/null 2>&1 || die "not a git repo: $TARGET"
command -v perl >/dev/null 2>&1 || die "perl is required for template rendering"

[ -n "$PROJECT_NAME" ] || PROJECT_NAME="$(basename "$TARGET")"
[ -n "$TEST_CMD" ] || TEST_CMD="<your test command>"

# Render "a; b" into a markdown bullet list; default to a placeholder.
if [ -n "$INVARIANTS_RAW" ]; then
    INVARIANTS="$(printf '%s' "$INVARIANTS_RAW" | perl -pe 's/\s*;\s*/\n- /g; s/^/- /')"
else
    INVARIANTS="- {{define your load-bearing invariants — the things that must never silently break}}"
fi

STATE_DOC="docs/PROJECT-STATE.md"
TRACKER_DOC="docs/TRACKER.md"
export PROJECT_NAME TEST_CMD INVARIANTS STATE_DOC TRACKER_DOC

# Substitute {{VAR}} from the environment; leave unknown placeholders intact for the human to fill.
render() { perl -pe 's/\{\{(\w+)\}\}/exists $ENV{$1} ? $ENV{$1} : "{{$1}}"/ge' "$1"; }

# place <src> <dst-relative> [rendered]
# Writes $TARGET/<dst-relative> from <src> (copy, or "render" to substitute {{VAR}}s).
# Skips if the destination already exists and --force wasn't given. Under --dry-run, writes nothing but
# reports what would happen. Returns 0 if a write happened (or would happen under --dry-run), 1 if skipped —
# callers use the return value to decide whether follow-on post-processing (e.g. link rewriting) should run.
place() {
    local src="$1" rel="$2" mode="${3:-copy}" dst="$TARGET/$2"
    if [ -e "$dst" ] && [ "$FORCE" -eq 0 ]; then
        echo "  skip (exists): $rel"
        return 1
    fi
    if [ "$DRY_RUN" -eq 1 ]; then
        echo "  would write: $rel"
        return 0
    fi
    mkdir -p "$(dirname "$dst")"
    if [ "$mode" = "render" ]; then render "$src" > "$dst"; else cp "$src" "$dst"; fi
    echo "  wrote: $rel"
    return 0
}

# rewrite_links <installed-doc-relative>
# Post-process a doc just installed into $TARGET/docs/ so its links resolve from there:
#   - prompts/*      are installed at target repo-root prompts/, one level up from docs/
#   - scripts/scope-check.sh is installed at target repo-root scripts/, one level up from docs/
#   - templates/* and scripts/setup-project.sh are NOT installed into the target at all (they're
#     source-repo-only artifacts); point those at the canonical source repo on GitHub instead of leaving a
#     dangling local link.
rewrite_links() {
    local rel="$1" dst="$TARGET/$1"
    if [ "$DRY_RUN" -eq 1 ]; then
        echo "  would rewrite links in: $rel"
        return
    fi
    perl -0pi \
        -e "s{\]\(templates/([^)]+)\)}{](${SRC_URL}/templates/\$1)}g;" \
        -e "s{\]\(scripts/setup-project\.sh\)}{](${SRC_URL}/scripts/setup-project.sh)}g;" \
        -e 's{\]\(scripts/scope-check\.sh}{](../scripts/scope-check.sh}g;' \
        -e 's{\]\(prompts/}{](../prompts/}g;' \
        "$dst"
    echo "  rewrote links: $rel"
}

echo "Bootstrapping operating model into: $TARGET"
echo "  name=$PROJECT_NAME  test-cmd=$TEST_CMD"
[ "$DRY_RUN" -eq 1 ] && echo "  (dry run — nothing will be written)"
echo

if place "$SRC_ROOT/OPERATING-MODEL.md" "docs/OPERATING-MODEL.md"; then
    rewrite_links "docs/OPERATING-MODEL.md"
fi
if place "$SRC_ROOT/REVIEW-CHECKLIST.md" "docs/REVIEW-CHECKLIST.md"; then
    rewrite_links "docs/REVIEW-CHECKLIST.md"
fi
place "$SRC_ROOT/templates/PROJECT-STATE.md" "$STATE_DOC"   render
place "$SRC_ROOT/templates/TRACKER.md"       "$TRACKER_DOC" render
place "$SRC_ROOT/scripts/scope-check.sh"     "scripts/scope-check.sh"
[ "$DRY_RUN" -eq 1 ] || chmod +x "$TARGET/scripts/scope-check.sh" 2>/dev/null || true

# Prompts — install every prompts/*.md at target repo-root prompts/ (not under docs/), so the paste-able
# prompt files sit alongside the project the same way they do in this source repo.
for p in "$SRC_ROOT"/prompts/*.md; do
    place "$p" "prompts/$(basename "$p")"
done

# CLAUDE.md — append once, guarded by the marker.
CLAUDE="$TARGET/CLAUDE.md"
MARKER="<!-- ai-workflow:operating-model -->"
if [ -f "$CLAUDE" ] && grep -qF "$MARKER" "$CLAUDE"; then
    echo "  skip (already present): CLAUDE.md operating-model section"
elif [ "$DRY_RUN" -eq 1 ]; then
    echo "  would append: CLAUDE.md operating-model section"
else
    [ -f "$CLAUDE" ] || printf '# %s\n' "$PROJECT_NAME" > "$CLAUDE"
    printf '\n' >> "$CLAUDE"
    render "$SRC_ROOT/templates/CLAUDE.md.snippet" >> "$CLAUDE"
    echo "  appended: CLAUDE.md operating-model section"
fi

if [ "$DRY_RUN" -eq 1 ]; then
    echo
    echo "Dry run complete. Nothing was written."
    exit 0
fi

cat <<EOF

Done. Next steps:

  1. Fill in the invariants + first phase:
       $TARGET/CLAUDE.md            (load-bearing invariants)
       $TARGET/$STATE_DOC           (CURRENT STATUS banner + NEXT ACTION)
       $TARGET/$TRACKER_DOC         (phase 0 + its gate)

  2. Start the first Architect — fill the placeholders in and paste into a fresh session:
       $TARGET/prompts/architect-initial.md

  3. The Architect writes the first Builder handoff (template):
       $TARGET/prompts/builder-handoff.md

Remember: name the invariants BEFORE the first Builder. The gate is only as good as what it protects.
EOF

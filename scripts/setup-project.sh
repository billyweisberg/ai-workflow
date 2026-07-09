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
#     -h, --help                 this help
#
# Idempotent by default: existing files are left alone (use --force to overwrite), and the
# CLAUDE.md section is appended only once (guarded by an HTML marker).

set -euo pipefail

SRC_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

die() { echo "error: $*" >&2; exit 1; }

usage() { sed -n '2,16p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0; }

TARGET=""
PROJECT_NAME=""
TEST_CMD=""
INVARIANTS_RAW=""
FORCE=0

while [ "$#" -gt 0 ]; do
    case "$1" in
        -h|--help) usage ;;
        --name) PROJECT_NAME="${2:?--name needs a value}"; shift 2 ;;
        --test-cmd) TEST_CMD="${2:?--test-cmd needs a value}"; shift 2 ;;
        --invariants) INVARIANTS_RAW="${2:?--invariants needs a value}"; shift 2 ;;
        --force) FORCE=1; shift ;;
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

place() { # place <src> <dst-relative> [rendered]
    local src="$1" rel="$2" mode="${3:-copy}" dst="$TARGET/$2"
    if [ -e "$dst" ] && [ "$FORCE" -eq 0 ]; then
        echo "  skip (exists): $rel"
        return
    fi
    mkdir -p "$(dirname "$dst")"
    if [ "$mode" = "render" ]; then render "$src" > "$dst"; else cp "$src" "$dst"; fi
    echo "  wrote: $rel"
}

echo "Bootstrapping operating model into: $TARGET"
echo "  name=$PROJECT_NAME  test-cmd=$TEST_CMD"
echo

place "$SRC_ROOT/OPERATING-MODEL.md"        "docs/OPERATING-MODEL.md"
place "$SRC_ROOT/REVIEW-CHECKLIST.md"       "docs/REVIEW-CHECKLIST.md"
place "$SRC_ROOT/templates/PROJECT-STATE.md" "$STATE_DOC"   render
place "$SRC_ROOT/templates/TRACKER.md"       "$TRACKER_DOC" render
place "$SRC_ROOT/scripts/scope-check.sh"     "scripts/scope-check.sh"
chmod +x "$TARGET/scripts/scope-check.sh" 2>/dev/null || true

# CLAUDE.md — append once, guarded by the marker.
CLAUDE="$TARGET/CLAUDE.md"
MARKER="<!-- ai-workflow:operating-model -->"
if [ -f "$CLAUDE" ] && grep -qF "$MARKER" "$CLAUDE"; then
    echo "  skip (already present): CLAUDE.md operating-model section"
else
    [ -f "$CLAUDE" ] || printf '# %s\n' "$PROJECT_NAME" > "$CLAUDE"
    printf '\n' >> "$CLAUDE"
    render "$SRC_ROOT/templates/CLAUDE.md.snippet" >> "$CLAUDE"
    echo "  appended: CLAUDE.md operating-model section"
fi

cat <<EOF

Done. Next steps:

  1. Fill in the invariants + first phase:
       $TARGET/CLAUDE.md            (load-bearing invariants)
       $TARGET/$STATE_DOC           (CURRENT STATUS banner + NEXT ACTION)
       $TARGET/$TRACKER_DOC         (phase 0 + its gate)

  2. Start the first Architect — fill the placeholders in and paste into a fresh session:
       $SRC_ROOT/prompts/architect-initial.md

  3. The Architect writes the first Builder handoff (template):
       $SRC_ROOT/prompts/builder-handoff.md

Remember: name the invariants BEFORE the first Builder. The gate is only as good as what it protects.
EOF

#!/usr/bin/env bash
# scope-check.sh — assert that paths which MUST NOT change are diff-empty.
#
# The "scope fence" gate: a Builder handoff names the paths that must stay untouched;
# the Architect verifies it mechanically instead of eyeballing a PR summary.
#
#   usage: scope-check.sh <base-ref> <path> [<path> ...]
#   e.g.:  ./scripts/scope-check.sh main src/core src/schema
#
# Exit 0 = all clean. Exit 1 = at least one path changed. Exit 2 = bad usage.

set -euo pipefail

if [ "$#" -lt 2 ]; then
    echo "usage: $(basename "$0") <base-ref> <path> [<path> ...]" >&2
    exit 2
fi

base="$1"
shift

if ! git rev-parse --verify --quiet "$base" >/dev/null; then
    echo "error: '$base' is not a valid git ref" >&2
    exit 2
fi

fail=0
for path in "$@"; do
    changed="$(git diff --stat "$base" -- "$path")"
    if [ -n "$changed" ]; then
        printf '✗ SCOPE VIOLATION — %s changed:\n%s\n\n' "$path" "$changed"
        fail=1
    else
        printf '✓ clean: %s\n' "$path"
    fi
done

if [ "$fail" -eq 0 ]; then
    echo "scope fence OK"
else
    echo "scope fence FAILED" >&2
fi
exit "$fail"

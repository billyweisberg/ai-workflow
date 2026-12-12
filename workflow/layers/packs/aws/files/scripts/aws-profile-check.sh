#!/bin/bash
# aws-profile-check.sh: check that the AWS profiles this project uses work, one sts get-caller-identity each.
#
#   bash scripts/aws-profile-check.sh                 profiles from the Profile column of CLAUDE.md's accounts table
#   bash scripts/aws-profile-check.sh p1 p2 ...       these profiles instead
#   bash scripts/aws-profile-check.sh --list          every profile in ~/.aws/config with its account ID and role
#                                                     (reads the file only; no AWS call)
#
# For each profile it prints the account ID it reached, or the error. When the accounts table has an ID for that
# profile, the two must match. Exit 0 = every profile worked (and matched); 1 = at least one didn't; 2 = bad usage.
# Region: AWS_REGION, else us-east-1 (STS answers in any region). The inherited environment is kept on purpose:
# granted's credential process needs HOME and PATH. Bash 3.2 compatible. Installed by the ai-workflow aws pack.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_MD="${CLAUDE_MD:-$HERE/../CLAUDE.md}"
CONFIG="${AWS_CONFIG_FILE:-$HOME/.aws/config}"
REGION="${AWS_REGION:-us-east-1}"

# Print "profile<TAB>id" for each profile in the "## Accounts & access" table (columns: Account | ID | Role | Profile).
# A Profile cell may list several profiles separated by commas ("`mgmt-admin`, `mgmt-readonly`"); each gets the
# row's ID.
table_rows() {
    awk -F'|' '
        /^## / { in_section = ($0 ~ /^## Accounts & access/) ; next }
        in_section && /^\|/ {
            id = $3; prof = $5
            gsub(/[ `]/, "", id); gsub(/[ `]/, "", prof)
            if (prof == "" || prof == "Profile" || prof ~ /^-+$/ || prof ~ /FILL/) next
            if (id !~ /^[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]$/) id = ""
            n = split(prof, names, ",")
            for (i = 1; i <= n; i++) if (names[i] != "") print names[i] "\t" id
        }' "$CLAUDE_MD"
}

if [ "${1:-}" = "--list" ]; then
    [ -f "$CONFIG" ] || { echo "no AWS config at $CONFIG" >&2; exit 2; }
    awk '
        /^\[profile / { if (p != "") print p "\t" a "\t" r; p = $2; sub(/\]$/, "", p); a = "-"; r = "-"; next }
        /^\[/ { if (p != "") print p "\t" a "\t" r; p = ""; next }
        /^[ \t]*granted_sso_account_id/ { a = $NF }
        /^[ \t]*granted_sso_role_name/ { r = $NF }
        END { if (p != "") print p "\t" a "\t" r }' "$CONFIG" | sort | awk -F'\t' '{ printf "%-45s %-14s %s\n", $1, $2, $3 }'
    exit 0
fi
case "${1:-}" in -h|--help) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;; -*) echo "unknown option: $1" >&2; exit 2 ;; esac

rows=""
if [ "$#" -gt 0 ]; then
    for p in "$@"; do rows="$rows$p
"; done
else
    [ -f "$CLAUDE_MD" ] || { echo "no CLAUDE.md at $CLAUDE_MD; pass profile names instead" >&2; exit 2; }
    rows="$(table_rows)"
    [ -n "$rows" ] || { echo "no profiles in CLAUDE.md's accounts table yet (fill in its Profile column, or pass names)" >&2; exit 2; }
fi

fail=0
while IFS="$(printf '\t')" read -r profile want; do
    [ -n "$profile" ] || continue
    out="$(AWS_PROFILE="$profile" aws sts get-caller-identity --query Account --output text --region "$REGION" 2>&1)"
    rc=$?
    got="$(printf '%s' "$out" | tail -n 1 | tr -d '[:space:]')"
    if [ "$rc" -ne 0 ]; then
        printf 'FAIL      %-40s %s\n' "$profile" "$(printf '%s' "$out" | tr '\n' ' ' | cut -c1-160)"
        fail=1
    elif [ -n "${want:-}" ] && [ "$got" != "$want" ]; then
        printf 'MISMATCH  %-40s reached %s, the table says %s\n' "$profile" "$got" "$want"
        fail=1
    else
        printf 'OK        %-40s %s\n' "$profile" "$got"
    fi
done <<EOF
$rows
EOF
exit "$fail"

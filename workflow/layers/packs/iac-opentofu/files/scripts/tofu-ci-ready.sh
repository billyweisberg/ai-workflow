#!/bin/bash
# tofu-ci-ready.sh: is this repo set up enough for the OpenTofu Plan / Apply workflows to run?
#
# Used by the `setup` job of tofu-plan.yml and tofu-apply.yml. Until the repository variables and the stack directory
# exist, those workflows skip their plan/apply job (shown as skipped, not failed) and the run summary says what is
# missing. It never decides anything about safety: once set up, the apply job still waits for the `apply`
# environment's approval and runs check-apply-gate.py before any cloud login.
#
# Environment: WORKFLOW (Plan or Apply), ROLE_VAR (the variable's name, for the message), ROLE_ARN, AWS_REGION,
# STACK_DIR. Writes `ready=true|false` to $GITHUB_OUTPUT and a note to $GITHUB_STEP_SUMMARY (both default to
# /dev/null outside Actions). Always exits 0 unless misused (2). Bash 3.2 compatible. Installed by the ai-workflow
# iac-opentofu pack.
set -uo pipefail

# Checked explicitly: a `${VAR:?}` expansion would abort a non-interactive shell with exit 1 before `|| exit 2` ran.
if [ -z "${WORKFLOW:-}" ] || [ -z "${ROLE_VAR:-}" ]; then
    echo "tofu-ci-ready.sh: set WORKFLOW (Plan or Apply) and ROLE_VAR (the role variable's name)" >&2
    exit 2
fi
OUT="${GITHUB_OUTPUT:-/dev/null}"
SUMMARY="${GITHUB_STEP_SUMMARY:-/dev/null}"

missing=""
[ -n "${ROLE_ARN:-}" ] || missing="${missing}- repository variable \`${ROLE_VAR}\` is not set
"
[ -n "${AWS_REGION:-}" ] || missing="${missing}- repository variable \`AWS_REGION\` is not set
"
if [ -z "${STACK_DIR:-}" ] || [ ! -d "${STACK_DIR}" ]; then
    missing="${missing}- stack directory \`${STACK_DIR:-<unset>}\` does not exist (set \`TOFU_STACK_DIR\`, default \`stacks/main\`)
"
fi

if [ -z "$missing" ]; then
    echo "ready=true" >> "$OUT"
    echo "${WORKFLOW}: set up (${ROLE_VAR}, AWS_REGION and ${STACK_DIR} present)."
    exit 0
fi

echo "ready=false" >> "$OUT"
{
    echo "## ${WORKFLOW} skipped: OpenTofu CI is not set up yet"
    echo
    printf '%s' "$missing"
    echo
    echo "Nothing was planned or applied. Setup steps: \`docs/4_build/02-ci-plan-and-apply.md\`."
} >> "$SUMMARY"
one_line="$(printf '%s' "$missing" | sed 's/^- //' | tr '\n' ';' | sed 's/;$//')"
echo "::notice title=${WORKFLOW} skipped::OpenTofu CI is not set up yet: ${one_line}. See docs/4_build/02-ci-plan-and-apply.md."
exit 0

---
name: plan-review
description: Review an OpenTofu or Terraform plan and prove its shape (moves-only refactor, tags-only change) from the plan's JSON, and tell real changes from the known false alarms (git-sha phantom diffs, known-after-apply policies, write-only attributes, set blocks, list index shifts). Use when reviewing a Builder's PR, a CI plan, or any plan before merge or apply.
---

# Plan review

Review **against the plan**, never a summary of it. This skill turns "the plan looks fine" into a check that exits 0
or 1, and lists the patterns that look alarming but usually aren't, and the real changes that hide in plain sight.

Script: `.claude/skills/plan-review/scripts/plan_shape.py <plan.json> --mode moves|tags|report [--allow-resource REGEX]`.
It labels every changed attribute `TAG`, `WRITE-ONLY`, `RECOMPUTED` or `OTHER`. Tests: `test_plan_shape.py` (CI runs it).

**Last verified:** {{DATE}}, installed from ai-workflow: the offline tests pass, on two real OpenTofu 1.12.6 plans (a
moves-only refactor and an in-place change) and two hand-made ones. **Not yet run against this project's own plans**:
re-verify on the first real plan and update this line.

## Rules

- A plan is evidence for a review, not permission to apply. Applies happen in CI on merge, behind the approval
  environment (`docs/4_build/02-ci-plan-and-apply.md`), or with {{OWNER}}'s go-ahead naming the account.
- Plans need the real commit: `TF_VAR_git_sha=$(git rev-parse HEAD)`. Without it the default shows a phantom change.
- The plan JSON can hold sensitive values in clear text. Keep it in a scratch directory; never commit or upload it.

## Getting plan JSON (read-only)

```bash
cd <stack dir>
TF_VAR_git_sha=$(git rev-parse HEAD) tofu plan -lock=false -input=false -out=/tmp/p.tfplan   # with --profile-scoped credentials
tofu show -json /tmp/p.tfplan > /tmp/p.json
python3 .claude/skills/plan-review/scripts/plan_shape.py /tmp/p.json --mode moves
```

## Which mode

| change | mode | passes when |
|---|---|---|
| refactor with `moved` blocks | `moves` | only MOVEs (and WRITE-ONLY noise); exempt a known resource with `--allow-resource`, and say why |
| tags only (org tags, renamed tag values) | `tags` | every update is TAG / WRITE-ONLY / RECOMPUTED |
| anything else | `report` | never fails; read every OTHER |

Then say in the review **what** the non-tag changes are and **why** each is expected.

## Known false alarms

- **A tag carrying the git SHA changes on every code PR.** The live tag is from the last apply; docs-only merges don't
  apply, so it lags `main`. With no `TF_VAR_git_sha`, the default (`"unknown"`) shows a change on every plan. Use
  `--mode tags` to prove it's only that.
- **`(known after apply)` on a policy** (`data … will be read during apply`): the policy document reads another
  resource's ARN that has a pending change. The plan can't prove it's a no-op, but the apply can: its "N changed"
  count comes out lower than the plan's.
- **`~ <name>_wo = (write-only attribute)`**: display-only. Null in the JSON on both sides.
- **A set-typed block** (many AWS nested blocks) shows the whole block removed and re-added for a one-field change.
  Read the JSON paths, not the text diff.
- **"Changes outside of OpenTofu/Terraform" preamble**: drift the config ignores (`ignore_changes`) is listed there
  but isn't in the plan's actions.

## Real changes that hide in plain sight

- **Inserting a statement mid-list in a policy** shows every later statement as changed (the array index shifts).
  Append instead.
- **A plan that can't read something invents a create.** If the plan role lacks a read permission, the plan may
  propose creating a resource that exists. If a plan surprises you, re-run it with full read credentials, and give
  the plan role read access to everything the apply role creates.
- **Someone else's hand-made drift** in a shared stack: a full apply reverts it. Apply with `-target` only when
  {{OWNER}} agrees, and say so in the PR.
- **`tofu validate` is not a plan.** It doesn't evaluate provider-side constraints; only a real plan does.

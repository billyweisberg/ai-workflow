# CI plan and apply (OpenTofu)

**Status:** draft. [FILL: "set up and verified <date>" once the first plan and apply have run.]
**Date:** {{DATE}}

How infrastructure changes reach the cloud: **plan on every PR, apply on merge to `main` after a person approves the
run.** Nobody applies this repo from a workstation. Installed by the ai-workflow `iac-opentofu` pack.

## The flow

1. A PR touching `stacks/**` or `modules/**` runs [`tofu-plan.yml`](../../.github/workflows/tofu-plan.yml): fmt, init,
   validate, plan, with the plan in the run summary. The plan role is read-only (its only write is the state lock).
2. The reviewer reads the plan, and proves its shape where it should be narrow (`plan-review` skill).
3. Merging to `main` runs [`tofu-apply.yml`](../../.github/workflows/tofu-apply.yml). The job waits in the `apply`
   environment until someone approves it. Before any cloud login, `scripts/check-apply-gate.py` stops the run unless
   the environment still requires a reviewer and only allows `main`. Then it plans again and applies that saved plan.

## One-time setup

| Step | Where | Check |
|---|---|---|
| State backend (bucket with versioning and encryption, locking) | [FILL: account] | [FILL] |
| Plan role and apply role, trusted by GitHub OIDC (below) | [FILL: account; who applies it] | `aws iam get-role --role-name <name> --profile <p>` |
| `apply` environment: required reviewers, deployment branches = only `main` | GitHub → Settings → Environments | `GH_TOKEN=$(gh auth token) python3 scripts/check-apply-gate.py --repo {{REPO_SLUG}}` |
| Repository variables `TOFU_PLAN_ROLE_ARN`, `TOFU_APPLY_ROLE_ARN`, `AWS_REGION` (and `TOFU_STACK_DIR`, `TOFU_VERSION`) | GitHub → Settings → Variables | `gh variable list --repo {{REPO_SLUG}}` |
| `main` protected; the Checks and Plan jobs required | GitHub → Settings → Branches | `gh api repos/{{REPO_SLUG}}/branches/main/protection` |

## The OIDC roles

Two roles, so a PR can never apply:

- **Plan role**: read-only plus the state lock. It must be able to **read everything the apply role creates**; a plan
  that can't read a resource may propose creating it again, and the plan fails or lies. When you add a resource type,
  grant the read to the plan role in the same change.
- **Apply role**: what the stack manages, and no more. No `PowerUserAccess`, no `iam:PassRole` on `*`; scope role
  creation and `PassRole` to a name prefix.

**Subject claims.** Find this repo's exact subject prefix; don't write it from the repo's name:

```bash
gh api repos/{{REPO_SLUG}}/actions/oidc/customization/sub
```

Repos created after 2026-07-15 emit **immutable** subjects with numeric IDs, `repo:<org>@<owner_id>/<repo>@<repo_id>:…`.
A trust policy written with the plain `<org>/<repo>` slug matches nothing and fails as an opaque `AccessDenied`. The
suffix depends on how the job runs:

| Job | Subject suffix |
|---|---|
| A pull request (`tofu-plan.yml`) | `:pull_request` |
| A run from `main` with no environment (`workflow_dispatch` of the plan) | `:ref:refs/heads/main` |
| A job with `environment: apply` (`tofu-apply.yml`) | `:environment:apply` |

Trust policy shape (fill in from the command above; `token.actions.githubusercontent.com` is the OIDC provider):

```json
{
  "Effect": "Allow",
  "Principal": { "Federated": "arn:aws:iam::<account-id>:oidc-provider/token.actions.githubusercontent.com" },
  "Action": "sts:AssumeRoleWithWebIdentity",
  "Condition": {
    "StringEquals": {
      "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
      "token.actions.githubusercontent.com:sub": "repo:<org>@<owner_id>/<repo>@<repo_id>:environment:apply"
    }
  }
}
```

The plan role trusts `…:pull_request` (and `…:ref:refs/heads/main` if you want to run the plan by hand from `main`).

## The git-SHA traceability tag

Tag what you build with the commit that built it. OpenTofu can't read git, so CI passes the SHA:

```hcl
variable "git_sha" {
  type        = string
  description = "Commit that produced this plan or apply. CI sets TF_VAR_git_sha; the default is an obvious placeholder."
  default     = "unknown"
}
```

**Local plans need `TF_VAR_git_sha=$(git rev-parse HEAD)`.** Without it the default shows a phantom change on every
plan, and a plan that always shows a fake diff trains people to skim plans.

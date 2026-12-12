## OpenTofu

- **Plan on PR, apply on merge.** No applies of this repo from a workstation: merges apply in CI, behind the `apply`
  environment's approval ([`docs/4_build/02-ci-plan-and-apply.md`](docs/4_build/02-ci-plan-and-apply.md)).
- `tofu fmt -check -recursive` and `tofu validate` pass before every PR.
- **Local plans need `TF_VAR_git_sha=$(git rev-parse HEAD)`**, or the default shows a phantom change.
- **Modules are the unit of reuse**; stacks wire them together. No resource defined twice.
- **No hardcoded infrastructure IDs.** Look up VPCs, subnets, security groups and keys by tag or name, or take them as
  documented inputs.
- **Least privilege for CI roles**: the plan role reads everything the apply role creates; the apply role has no
  `PowerUserAccess` and no `iam:PassRole` on `*`. OIDC trust uses this repo's exact subject (immutable IDs for repos
  created after 2026-07-15).
- **Review plans from their JSON** with the `plan-review` skill (`plan_shape.py --mode moves|tags`), and know its false alarms.

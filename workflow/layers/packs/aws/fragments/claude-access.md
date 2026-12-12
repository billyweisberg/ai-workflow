## Accounts & access

| Account | ID | Role here | Profile |
|---|---|---|---|
| [FILL: name] | [FILL: 12-digit ID] | [FILL: deploy target / consumer / read-only] | [FILL: profile name] |

- **Region:** [FILL]. Do not assume another one; pass `--region` on every command.
- **Profiles come from AWS SSO through `granted`.** Each profile in `~/.aws/config` runs
  `credential_process = granted credential-process --profile <name>`. Interactively, `assume <profile>`; in commands
  and scripts, **`AWS_PROFILE=<profile> aws … --region <region>`** per command, or `export AWS_PROFILE=<profile>` per
  loop iteration inside a bash script. `--profile <profile>` is equivalent (same credential process).
  Setup, the account list and re-auth: [`docs/4_build/01-local-tooling.md`](docs/4_build/01-local-tooling.md).
- **Check the accounts table works:** `bash scripts/aws-profile-check.sh` (one `sts get-caller-identity` per profile).
- **No mutations in any account without {{OWNER}}'s go-ahead naming the account**, every time, except what
  [`docs/7_operate/standing-approvals.md`](docs/7_operate/standing-approvals.md) lists as active. Plan first. A PR approval
  is not an apply authorisation.
- **`AccessDenied` can mean the role doesn't exist**, not that it is denied. Check with `aws iam get-role` from that
  account's own profile before concluding a path is closed.
- **Scripts that call `aws` in a subprocess keep the inherited environment** (`HOME`, `PATH`): the credential process
  needs them, and a stripped environment fails with "$HOME is not defined".
- **Loops over accounts go in a bash script file** (zsh doesn't word-split; see Shell below).
- The AWS CLI prints times with your local offset; compare times in UTC, in code, and write them as UTC.

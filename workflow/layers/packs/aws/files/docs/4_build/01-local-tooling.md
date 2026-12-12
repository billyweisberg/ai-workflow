# Local tooling

**Status:** draft
**Date:** {{DATE}}

What a workstation needs to work on {{PROJECT_NAME}}, and how to check it.

## Tools

| Tool | Version | Why this version | Check |
|---|---|---|---|
| AWS CLI | [FILL] | | `aws --version` |
| granted | [FILL] | profiles and SSO sign-in | `granted --version` |
| Python | 3.x (standard library only for repo scripts) | | `python3 --version` |
| [FILL] | [FILL] | [FILL] | [FILL] |

## AWS access: how profiles work

- **Profiles come from AWS SSO (IAM Identity Center) through [granted](https://docs.commonfate.io/granted/introduction).**
  `granted sso populate` wrote them into `~/.aws/config`. Each one looks like:

  ```ini
  [profile <account>-<role>]
  granted_sso_start_url      = <the SSO portal URL>
  granted_sso_region         = <the SSO region>
  granted_sso_account_id     = <12-digit account ID>
  granted_sso_role_name      = <permission set, e.g. admin, readonly, PowerUser>
  credential_process         = granted credential-process --profile <account>-<role>
  ```

- **Using a profile** (all three use the same credential process, so they are equivalent):

  | Where | How |
  |---|---|
  | An interactive shell | `assume <profile>` (granted's shell alias, `. assume`) |
  | One command | `AWS_PROFILE=<profile> aws <service> <command> --region <region>` |
  | A bash script looping over accounts | `export AWS_PROFILE="$p"` at the top of each iteration |
  | Anywhere | `aws … --profile <profile>` |

- **Signing in again** when the SSO session has expired: `granted sso login --sso-start-url <portal URL> --sso-region <region>`.
- **Who am I:** `AWS_PROFILE=<profile> aws sts get-caller-identity`.

## The account list

- **Every profile, with its account ID and role, without calling AWS:** `bash scripts/aws-profile-check.sh --list`
  (reads `~/.aws/config`). Or `grep '^\[profile' ~/.aws/config`.
- **Check the profiles this project uses actually work:** `bash scripts/aws-profile-check.sh`. It reads the Profile
  column of `CLAUDE.md`'s accounts table, calls `sts get-caller-identity` once per profile, and compares the account
  with the table's ID column. Pass profile names as arguments to check others.
- **Name an account from its ID:** `aws organizations describe-account --account-id <id>` with a profile in the
  organization's management account (or an account delegated to read it).

## Traps

- **`AccessDenied` from STS can mean the role doesn't exist.** Check `aws iam get-role --role-name <name>` with that
  account's own profile before concluding a path is closed.
- **A subprocess with a stripped environment can't get credentials.** The credential process needs `HOME` and `PATH`;
  without them it fails with "$HOME is not defined". Scripts pass the inherited environment through.
- **zsh doesn't word-split**, so `for p in $profiles` passes one argument. Loops over accounts go in a bash script file.
- **Never run `granted sso populate` over the real `~/.aws/config`.** It rewrites the whole file, and other sessions
  depend on it. Point it at a scratch copy with `AWS_CONFIG_FILE=<scratch file>`.
- **Keep granted's auto-reassume off** (`GRANTED_ENABLE_AUTO_REASSUME=false` in `~/.zshrc`) if it misbehaves: its
  expiry check can corrupt exported credentials (`InvalidToken: malformed`).
- **The CLI prints times in local time.** Convert to UTC in code before comparing, and write times as UTC.

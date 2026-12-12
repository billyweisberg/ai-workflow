## ExampleCo: AWS and GitHub

- **Sign-in portal:** `https://exampleco.awsapps.com/start`, region `us-east-1`. Sign in again when the session has
  expired (with `granted`: `granted sso login --sso-start-url https://exampleco.awsapps.com/start --sso-region
  us-east-1`).
- **Profile names** follow `<account>-<role>` (`tools-admin`, `qa-readonly`). List them with
  `bash scripts/aws-profile-check.sh --list`; don't guess a profile name.
- **Leave other sessions' profiles in `~/.aws/config` alone.**
- **The AWS Organizations management account** holds no workloads. Don't add resources there.
- **GitHub OIDC:** some organisations emit **immutable** subject claims,
  `repo:<org>@<org-id>:<repo>@<repo-id>:<ref>`. A trust policy written with the plain `owner/repo` slug then matches
  nothing and fails as an opaque `AccessDenied`. A job with a GitHub `environment:` gets a different subject
  (`…:environment:<name>`), so the trust must name it.
- **Tags on new resources:** `team=exampleco-platform`, `application=exampleco-app`.
- Account IDs and the admin role names per account: keep them in a private reference file outside the repo, and say
  where it is here.

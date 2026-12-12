#!/usr/bin/env python3
"""check-apply-gate.py: fail unless the apply's GitHub environment still gates the apply.

tofu-apply.yml runs in a GitHub environment (default `apply`), and the cloud apply role
trusts that environment's OIDC subject. That is only safe while the environment makes a
person approve the run and only lets `main` use it. This reads the environment's settings
and passes only if both still hold:

  - a required-reviewers rule with at least one reviewer (a person or a team), and
  - deployment branches limited to a custom policy with exactly one rule: the branch `main`.

Anything else, or any failure to read the settings (HTTP 403/404, no token, no network),
prints one plain line saying what is missing and exits 1: it fails closed.

The token comes from GH_TOKEN and needs to read the environment: in a workflow that is
`actions: read` on the job's own token. The repo comes from --repo, else GITHUB_REPOSITORY.

  GH_TOKEN=$(gh auth token) python3 scripts/check-apply-gate.py --repo owner/name \
      [--environment apply]
  python3 scripts/check-apply-gate.py --self-test     # offline

Installed by the ai-workflow `iac-opentofu` pack (generalised from an earlier project's).
Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
import urllib.error
import urllib.request

ENVIRONMENT = "apply"  # set with --environment
BRANCH = "main"


def make_fetch(repo: str, token: str):
    """A fetch returns (HTTP status, parsed JSON body or None); status 0 means the request
    itself failed."""

    def fetch(path: str) -> tuple[int, object]:
        request = urllib.request.Request(
            f"https://api.github.com/repos/{repo}/{path}",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "check-apply-gate",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as exc:
            return exc.code, None
        except (urllib.error.URLError, OSError, ValueError):
            return 0, None

    return fetch


def problems(fetch) -> list[str]:
    """What is wrong with the environment's protection; empty means protected."""
    env_path = f"environments/{ENVIRONMENT}"
    status, env = fetch(env_path)
    if status != 200 or not isinstance(env, dict):
        return [f"cannot read the `{ENVIRONMENT}` environment (HTTP {status or 'no response'})"]
    status, policies = fetch(f"{env_path}/deployment-branch-policies")
    if status != 200 or not isinstance(policies, dict):
        return [f"cannot read the `{ENVIRONMENT}` deployment branch policies "
                f"(HTTP {status or 'no response'})"]

    found: list[str] = []

    rules = [r for r in env.get("protection_rules") or [] if isinstance(r, dict)]
    reviewer_rules = [r for r in rules if r.get("type") == "required_reviewers"]
    if not any(r.get("reviewers") for r in reviewer_rules):
        found.append("no required reviewer is set")

    mode = env.get("deployment_branch_policy")
    listed = policies.get("branch_policies")
    if (
        not isinstance(mode, dict)
        or not mode.get("custom_branch_policies")
        or mode.get("protected_branches")
    ):
        found.append("deployment branches are not limited to a custom list")
    elif not isinstance(listed, list) or len(listed) != 1 or policies.get("total_count") != 1:
        count = len(listed) if isinstance(listed, list) else "unknown"
        found.append(f"deployment branch rules number {count}, not exactly one ({BRANCH})")
    else:
        rule = listed[0] if isinstance(listed[0], dict) else {}
        if rule.get("name") != BRANCH or rule.get("type") != "branch":
            found.append(f"the one deployment branch rule is `{rule.get('name')}`, "
                         f"not the branch `{BRANCH}`")

    return found


def check(fetch) -> int:
    found = problems(fetch)
    if found:
        print(f"check-apply-gate.py: FAILED, the `{ENVIRONMENT}` environment is not protected: "
              + "; ".join(found) + ".")
        return 1
    print(f"check-apply-gate.py: OK, `{ENVIRONMENT}` needs a reviewer's approval and only "
          f"`{BRANCH}` can deploy to it.")
    return 0


# ---------------------------------------------------------------------------
# Self-test: fake GitHub replies, no network.
# ---------------------------------------------------------------------------

_USER = {"type": "User", "reviewer": {"login": "someone", "id": 1, "type": "User"}}
_TEAM = {"type": "Team", "reviewer": {"slug": "platform-team", "id": 1001, "type": "organization"}}


def _env(reviewers=None, custom=True, protected=False, with_policy_rule=True):
    rules = []
    if with_policy_rule:
        rules.append({"id": 1, "type": "branch_policy"})
    if reviewers is not None:
        rules.append({"id": 2, "type": "required_reviewers", "prevent_self_review": False,
                      "reviewers": reviewers})
    mode = None
    if custom or protected:
        mode = {"protected_branches": protected, "custom_branch_policies": custom}
    return {"name": ENVIRONMENT, "protection_rules": rules, "deployment_branch_policy": mode}


def _policies(*names, kind="branch"):
    listed = [{"id": i, "name": n, "type": kind} for i, n in enumerate(names)]
    return {"total_count": len(names), "branch_policies": listed}


def _e(*args, **kwargs):
    """An environment that reads back with HTTP 200."""
    return 200, _env(*args, **kwargs)


def _p(*names, **kwargs):
    """Branch policies that read back with HTTP 200."""
    return 200, _policies(*names, **kwargs)


def _fake(env, policies):
    """env and policies are (status, body); returns a fetch that serves them."""
    def fetch(path: str):
        return env if path == f"environments/{ENVIRONMENT}" else policies
    return fetch


def self_test() -> int:
    bad = None
    none = {"custom": False, "with_policy_rule": False}
    main_only = _p("main")
    cases = [
        # (name, fetch, expected exit code, text the output must contain)
        ("protected, person reviewer", _fake(_e([_USER]), main_only), 0, "OK"),
        ("protected, team reviewer", _fake(_e([_TEAM]), main_only), 0, "OK"),
        ("protected, person and team reviewers", _fake(_e([_USER, _TEAM]), main_only), 0, "OK"),
        ("no protection rules at all", _fake(_e(None, **none), _p()), 1, "no required reviewer"),
        ("reviewers rule with nobody in it", _fake(_e([]), main_only), 1, "no required reviewer"),
        ("reviewers but no branch policy", _fake(_e([_TEAM], **none), _p()), 1,
         "not limited to a custom list"),
        ("branch policy: protected branches only",
         _fake(_e([_TEAM], custom=False, protected=True), _p()), 1, "not limited to a custom list"),
        ("custom policy with the pattern `*`", _fake(_e([_TEAM]), _p("*")), 1, "`*`"),
        ("custom policy with `main*`", _fake(_e([_TEAM]), _p("main*")), 1, "`main*`"),
        ("custom policy for the tag `main`", _fake(_e([_TEAM]), _p("main", kind="tag")), 1,
         "not the branch"),
        ("main plus an extra branch", _fake(_e([_TEAM]), _p("main", "release/*")), 1,
         "not exactly one"),
        ("custom policy with no rules", _fake(_e([_TEAM]), _p()), 1, "not exactly one"),
        ("both missing", _fake(_e(None, **none), main_only), 1, "is set; deployment branches"),
        ("environment unreadable, HTTP 403", _fake((403, bad), main_only), 1, "HTTP 403"),
        ("environment missing, HTTP 404", _fake((404, bad), (404, bad)), 1, "HTTP 404"),
        ("branch policies unreadable, HTTP 403", _fake(_e([_TEAM]), (403, bad)), 1, "HTTP 403"),
        ("no reply at all", _fake((0, bad), (0, bad)), 1, "no response"),
        ("environment reply is not an object", _fake((200, ["x"]), main_only), 1, "cannot read"),
    ]
    failures = []
    for name, fetch, want_code, want_text in cases:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = check(fetch)
        output = buffer.getvalue()
        if code != want_code or want_text not in output:
            failures.append(f"{name}: exit {code} (want {want_code}), output {output.strip()!r} "
                            f"(want it to contain {want_text!r})")
    # No token: main() must fail closed without trying the network.
    saved = os.environ.pop("GH_TOKEN", None)
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = main(["--repo", "example-org/example-repo"])
        if code != 1:
            failures.append(f"no GH_TOKEN: exit {code} (want 1)")
    finally:
        if saved is not None:
            os.environ["GH_TOKEN"] = saved
    if failures:
        print("check-apply-gate.py self-test FAILED:", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return 1
    print(f"check-apply-gate.py self-test: OK ({len(cases) + 1} cases: passes only when a "
          f"reviewer, person or team, is required and `{BRANCH}` is the one deployment branch; "
          "every other shape, and every unreadable reply, exits 1).")
    return 0


def main(argv: list[str]) -> int:
    global ENVIRONMENT
    parser = argparse.ArgumentParser(
        prog="check-apply-gate.py",
        description=f"Fail unless the `{ENVIRONMENT}` environment requires a reviewer and only "
                    f"lets `{BRANCH}` deploy.",
    )
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"),
                        help="owner/name (default: GITHUB_REPOSITORY)")
    parser.add_argument("--environment", default=ENVIRONMENT,
                        help="the GitHub environment the apply job uses")
    parser.add_argument("--self-test", action="store_true",
                        help="Run offline cases against fake replies.")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.repo:
        print("check-apply-gate.py: FAILED, no --repo and no GITHUB_REPOSITORY.")
        return 1
    ENVIRONMENT = args.environment

    token = os.environ.get("GH_TOKEN", "").strip()
    if not token:
        print("check-apply-gate.py: FAILED, GH_TOKEN is not set so the environment's protection "
              "cannot be checked.")
        return 1
    return check(make_fetch(args.repo, token))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

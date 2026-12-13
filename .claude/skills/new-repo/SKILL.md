---
name: new-repo
description: Create and configure a new repo with ai-workflow, end to end - ask for name, layers and GitHub owner; dry run; create the local repo with new_repo.py (git init, configure, gates, commit on setup/workflow); check it; and, only with the owner's go-ahead, create the GitHub repo, push, open the setup PR and set the repo's protections; then hand off to the new repo's first Architect session. Use when asked to create, set up, start, bootstrap or configure a new repo or project.
---

# New repo

The full procedure, with every command, is [`workflow/NEW_REPO.md`](../../../workflow/NEW_REPO.md). Follow it in order;
this page is the checklist and the rules.

**Last verified:** 2026-12-12, on macOS with workflow 0.13.0: every step, on a real private repo under a personal
GitHub account, with `linear`, `aws` and `iac-opentofu` (58 files, 5 gates passed). Step 5 created the repo, pushed
both branches and opened the setup PR; its checks passed and the OpenTofu plan was skipped, as expected. After the
owner merged it, step 6 protected `main` with the three `Checks` jobs required. **Not done there:** the `apply`
environment, because GitHub Free allows environments only on public repos (GitHub's docs, 2026-12-12); a private
repo needs GitHub Pro or an organisation on GitHub Team. Also on top of `TestNewRepo`.

## Rules

- **Local steps (1–4) need no go-ahead. GitHub steps (5–6) do, every time, for that repo**: creating a repo, pushing,
  opening a PR and changing branch protection are outward-facing. Quote the owner's words when you report doing them.
- **Never overwrite a folder that exists.** Stop and ask.
- If a gate fails, the fix goes in this repo's template (with a test and a CHANGELOG line), not by hand in the new repo.
- The new repo's work belongs to its own Architect session. Stop after the hand-off.

## Checklist

1. Ask: name, purpose, layers (suggest them), GitHub owner and visibility.
2. `configure.py list`; check the folder doesn't exist.
3. `new_repo.py … --dry-run`, then for real.
4. Check it yourself: `git log --all`, clean status, links and scanner pass, count the `[FILL]` markers.
5. Report to the owner; ask "Create `<owner>/<name>` on GitHub as <visibility> and push?"
6. On yes: `gh repo create`, remote, push `main` and `setup/workflow`, PR with a scanned plain-language body.
7. On a second yes: protect `main`, required checks, the `apply` environment (row 0.7 of its TRACKER).
8. Hand off: the owner opens a session in the new repo and pastes `docs/_templates/architect-kickoff.md`.

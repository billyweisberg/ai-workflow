# New repo: the procedure

**Wrapped by:** the `new-repo` skill (`.claude/skills/new-repo/SKILL.md`)

What a session in this repo does when the owner says "create and configure a new repo called X". Steps 1–4 are local
and need no go-ahead. **Steps 5–6 are outward-facing** (they create things on GitHub that other people can see): do
them only after the owner says yes to that repo, in this session, and quote their words in the report.

In the commands below, `<ai-workflow>` is the path to this repo's checkout (for example `~/src/ai-workflow`).

## 0. Ask, before anything else (one message)

- **Name and one-line purpose.** The folder for it (for example `~/src/<name>`), unless the owner says otherwise.
- **Layers.** Suggest from the purpose; the owner confirms:

  | If the repo… | Add |
  |---|---|
  | touches AWS at all | `aws` (and your organisation's overlay, if you have one; `exampleco` shows the shape) |
  | is OpenTofu infrastructure applied by CI | `iac-opentofu` (pulls in `aws`) |
  | reports weekly in a project tracker | `jira`, `linear` or `plane` (each pulls in `status`, the Friday routine) |
  | reports weekly, in a tracker without its own pack | `status` |
  | needs synthetic test campaigns | `tester` |

- **GitHub:** will it live on GitHub, under which owner, and with what visibility? Ask; don't assume. The owner/name
  goes into `--repo` now, even though nothing is created yet.

## 1. Look before writing

```bash
ls -d <folder> 2>/dev/null && echo "EXISTS: stop and ask"
python3 <ai-workflow>/workflow/configure.py list
```

If the folder exists, stop: it's someone's work. For a repo that already exists (a clone), use `configure.py new`
on it directly; `new_repo.py` is only for new folders.

## 2. Dry run, then create (local)

```bash
python3 <ai-workflow>/workflow/new_repo.py <folder> --name "<Display Name>" --owner <owner's name> \
  --repo <owner>/<name> --packs <packs> [--overlay <your overlay>] --dry-run
python3 <ai-workflow>/workflow/new_repo.py <folder> --name "<Display Name>" --owner <owner's name> \
  --repo <owner>/<name> --packs <packs> [--overlay <your overlay>]
```

It creates the folder, runs `git init -b main`, makes an empty initial commit on `main`, branches `setup/workflow`, runs
`configure.py new`, runs every gate the layers installed, and commits on `setup/workflow` only if all of them pass. It
never adds a remote or pushes. Exit 1 means a gate failed: read the output, fix the template here (with a test),
delete the half-made folder only after showing the owner what's in it, and run again.

## 3. Check it yourself (don't trust the script's summary)

```bash
cd <folder>
git log --oneline --all            # Initial commit on main; the configure commit on setup/workflow
git status --porcelain             # empty
python3 scripts/check-links.py && python3 scripts/plain_language_scan.py --self-test
grep -rn '\[FILL' CLAUDE.md docs | wc -l   # the new repo's first session's to-do list
cat .ai-workflow.json | head -20   # version, ai-workflow commit, layers
```

## 4. Report to the owner (no GitHub yet)

The path, the layers, the commit, the number of `[FILL]` markers, and the question for steps 5–6: "Create
`<owner>/<name>` on GitHub as <visibility> and push?"

## 5. GitHub (only after the owner's yes for this repo)

Check first that the GitHub account `gh` is using can create repos under that owner. If `gh` refuses, tell the owner
and stop; don't switch accounts on your own.

```bash
cd <folder>
gh repo create <owner>/<name> --<private|internal|public> --description "<one line>"
git remote add origin https://github.com/<owner>/<name>.git
git push -u origin main
git push -u origin setup/workflow
gh pr create --base main --head setup/workflow --title "Set up the workflow" --body-file <file>
```

Write the PR body in plain language and scan it first (`python3 scripts/plain_language_scan.py --text <file>`). With
`iac-opentofu`, the Plan run on this PR is **skipped** ("not set up yet"), not failed. That's expected.

## 6. GitHub settings (the owner's go-ahead again: they change who can merge)

Protect `main`, require the Checks jobs, and (with `iac-opentofu`) create the `apply` environment with required
reviewers and only `main` allowed. Check with the `gh api` commands in the new repo's `docs/TRACKER.md` row 0.7.

## 7. Hand off

The new repo's own sessions do everything else. Tell the owner: open a Claude Code session in the new
folder and paste the prompt in `docs/_templates/architect-kickoff.md`, with "Today: fill in the [FILL] markers and
write the vision". If you keep a list of configured repos, add this one.

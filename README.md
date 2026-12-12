# ai-workflow

A way of working with Claude Code, packaged so a new repo has it on day one.

One lead session plans the work, reviews it and merges it. Other sessions each take one small piece of work: building,
research or testing. Each works on its own branch and worktree, then stops for review. Written briefs, a pull-request
gate and a state file let a new session pick up the work.

`workflow/configure.py` writes that setup into a repo from layers of templates, and keeps it current later.

Python 3 standard library only. Nothing here talks to a cloud or to GitHub.

## Set up a repo

In the commands below, `<ai-workflow>` is the path to your checkout of this repo.

```bash
# A brand-new repo, end to end (folder, git, configure, gates, local commit; no GitHub):
python3 <ai-workflow>/workflow/new_repo.py ~/src/new-thing --name "New Thing" --owner Alex \
  --repo your-org/new-thing --packs aws,jira        # add --dry-run first

# Or step by step, on a repo that already exists (a git repo with no uncommitted changes):
python3 <ai-workflow>/workflow/configure.py new ~/src/new-thing --name "New Thing" --owner Alex \
  --repo your-org/new-thing --packs aws,jira --dry-run
python3 <ai-workflow>/workflow/configure.py new ~/src/new-thing --name "New Thing" --owner Alex \
  --repo your-org/new-thing --packs aws,jira
```

Then review with `git status`, branch, commit and open a PR. Start the new repo's first lead session on
`docs/PROJECT_STATE.md`; its first job is the `[FILL]` markers the script lists. The full procedure, including the
GitHub steps, is [`workflow/NEW_REPO.md`](workflow/NEW_REPO.md) (the `new-repo` skill runs it).

**Add a pack to a repo that already exists** (configured by this tool or not), for example the Friday status routine with Linear:

```bash
python3 <ai-workflow>/workflow/configure.py add ~/src/some-repo --packs linear \
  --name "Some Repo" --owner Alex --dry-run      # then without --dry-run; --name/--owner only if it has no .ai-workflow.json
```

It writes only files that are missing, prints the text to paste into that repo's `CLAUDE.md`, docs index and TRACKER,
and makes no git changes. For a repo on an older workflow, `--core docs/7_operate/people.md,scripts/check-links.py`
(any core files) writes those too, and `--claude-rules` prints the core `CLAUDE.md` rules to paste, between the
markers `sync` keeps current.

**Bring a configured repo up to the current version** (any repo with `.ai-workflow.json`, from `new` or `add`):

```bash
python3 <ai-workflow>/workflow/configure.py sync ~/src/some-repo --dry-run --diff   # then without --dry-run
```

It replaces managed files the repo hasn't edited, merges the template's changes into ones it has (keeping its edits;
a clash is left alone and shown), does the same for the managed block in `CLAUDE.md`, adds new files, and lists seeded
files whose template moved on, never touching them. A repo set up with `add` gets only the files it took. No git
changes: review with `git diff`, run the gates, commit.

`python3 <ai-workflow>/workflow/configure.py list` shows the packs and overlays.

- **What the template sets up**, element by element: [`workflow/FEATURES.md`](workflow/FEATURES.md)
- **Defaults chosen while building it** (each one changeable): [`DEFAULTS.md`](DEFAULTS.md)
- **What changed, by version**: [`CHANGELOG.md`](CHANGELOG.md)

## Layout

```
workflow/
  configure.py              renders the layers into a target repo: new, add, sync, list
  new_repo.py               a new local repo end to end: git init, configure, gates, commit (no GitHub)
  NEW_REPO.md               the full new-repo procedure, including the GitHub steps that need the owner's go-ahead
  layers/core/              always installed: layer.json + files/ (mirrors the target repo)
  layers/packs/<name>/      optional: aws, iac-opentofu, status (with jira, linear or plane), tester
  layers/overlays/<name>/   organisation-specific settings; exampleco is a made-up one showing the shape
  tests/test_configure.py   run before committing any change here
```

A layer is `layer.json` (description, `seeded` files, `slots`, `requires`) plus `files/` and `fragments/`. Files
render `{{NAME}}` placeholders (`PROJECT_NAME`, `REPO_SLUG`, `OWNER`, `DATE`); a line holding only `{{SLOT_X}}` takes
every chosen layer's fragment for that slot, or disappears when none has one. **Managed** files are the workflow's and
`sync` updates them; **seeded** files belong to the project after the first write.

**Your organisation's layer.** Things only your organisation has (its cloud sign-in, account naming, tags, Jira site,
where notes go) go in `layers/overlays/<your-org>/`, never in core or a pack. Copy `exampleco` and change it. Keep
account IDs and anything private out of a public copy.

## Working on this repo

Open a Claude Code session here for two jobs: changing the template, its scripts and tests; and setting up new repos
(the `new-repo` skill). Sessions in other repos don't change this one; they send what they learn here.

The rules for working here, and the health check to run before any change, are in [`CLAUDE.md`](CLAUDE.md).

## Set up a laptop

What this repo needs. Checked on macOS on 2026-12-12; the versions in the last column are the ones checked.

| Tool | What needs it | Checked with |
|---|---|---|
| Python 3.9 or later | `configure.py`, `new_repo.py` and the tests (standard library only). Run the tests with macOS's `/usr/bin/python3` too: it is the oldest Python they support. | Homebrew Python 3.13 and 3.12, macOS Python 3.9.6 |
| git | `configure.py` reads this repo's own history; `new_repo.py` makes local commits | version 2.50 |
| ruff (optional) | the lint test for the scripts the layers ship; it skips without ruff | version 0.15 |
| PyYAML (optional) | the full YAML check of the `iac-opentofu` workflows; it skips without PyYAML | version 6.0 |
| GitHub CLI, `gh` | only the GitHub steps in [`workflow/NEW_REPO.md`](workflow/NEW_REPO.md), each on the owner's go-ahead | version 2.78 |

Then:

- **ruff:** install it as its own tool (`uv tool install ruff` or `brew install ruff`), so the tests find it on PATH.
  Or point `AI_WORKFLOW_RUFF` at a ruff binary.
- **GitHub:** sign `gh` in to the account that will own new repos. `gh auth status` shows which account is active.
- **Commit identity:** this repo is public, so commit with your GitHub noreply address. Set it for this repo only
  with `git config user.email <id>+<login>@users.noreply.github.com`. `gh api user --jq .id` prints the ID.

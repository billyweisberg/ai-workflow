# ai-workflow

A way of working with Claude Code on a real project, packaged so a new repo gets it on day one: an **Architect**
session plans, reviews and merges; **Builders, Researchers and Testers** each take one scoped unit on their own branch
and worktree; handoffs, a PR gate and a state file let a fresh session start cold.

`workflow/configure.py` writes that setup into a repo from layers of templates, and keeps it current later. The tool
calls itself **ai-tools** (in the files it installs, its markers and `.ai-workflow.json`); this repo is where it lives.

Python 3 standard library only. Nothing here talks to a cloud or to GitHub.

## Set up a repo

In the commands below, `<ai-tools>` is the path to your checkout of this repo.

```bash
# A brand-new repo, end to end (folder, git, configure, gates, local commit; no GitHub):
python3 <ai-tools>/workflow/new_repo.py ~/src/new-thing --name "New Thing" --owner Alex \
  --repo your-org/new-thing --packs aws,jira-status        # add --dry-run first

# Or step by step, on a repo that already exists (a git repo with no uncommitted changes):
python3 <ai-tools>/workflow/configure.py new ~/src/new-thing --name "New Thing" --owner Alex \
  --repo your-org/new-thing --packs aws,jira-status --dry-run
python3 <ai-tools>/workflow/configure.py new ~/src/new-thing --name "New Thing" --owner Alex \
  --repo your-org/new-thing --packs aws,jira-status
```

Then review with `git status`, branch, commit and open a PR. Start the first Architect session in the new repo on
`docs/PROJECT_STATE.md`; its first job is the `[FILL]` markers the script lists. The full procedure, including the
GitHub steps, is [`workflow/NEW_REPO.md`](workflow/NEW_REPO.md) (the `new-repo` skill runs it).

**Add a pack to a repo that already exists** (configured by this tool or not), for example the Friday status routine:

```bash
python3 <ai-tools>/workflow/configure.py add ~/src/some-repo --packs jira-status \
  --name "Some Repo" --owner Alex --dry-run      # then without --dry-run; --name/--owner only if it has no .ai-workflow.json
```

It writes only files that are missing, prints the text to paste into that repo's `CLAUDE.md`, docs index and TRACKER,
and makes no git changes. For a repo on an older workflow, `--core docs/7_operate/people.md,scripts/check-links.py`
(any core files) writes those too, and `--claude-rules` prints the core `CLAUDE.md` rules to paste, between the
markers `sync` keeps current.

**Bring a configured repo up to the current version** (any repo with `.ai-workflow.json`, from `new` or `add`):

```bash
python3 <ai-tools>/workflow/configure.py sync ~/src/some-repo --dry-run --diff   # then without --dry-run
```

It replaces managed files the repo hasn't edited, merges the template's changes into ones it has (keeping its edits;
a clash is left alone and shown), does the same for the managed block in `CLAUDE.md`, adds new files, and lists seeded
files whose template moved on, never touching them. A repo set up with `add` gets only the files it took. No git
changes: review with `git diff`, run the gates, commit.

`python3 <ai-tools>/workflow/configure.py list` shows the packs and overlays.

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
  layers/packs/<name>/      optional: aws, jira-status, tester, iac-opentofu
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

Open a Claude Code session here. It does two jobs: it maintains the template, its scripts and tests, and it creates
and configures new repos (the `new-repo` skill). Other repos' sessions don't change this one; they send what they learn
here.

**Before any change, check it's healthy:**

```bash
git status --porcelain                              # expect empty
python3 workflow/tests/test_configure.py            # all pass; 1 skipped without ruff
/usr/bin/python3 workflow/tests/test_configure.py   # macOS python3 (no PyYAML): 2 skipped
AI_TOOLS_RUFF=$(which ruff) python3 workflow/tests/test_configure.py   # with ruff: 0 skipped
```

The lint test for the shipped scripts needs ruff (`AI_TOOLS_RUFF`, or `ruff` on PATH). Without PyYAML, the full YAML
parse of the `iac-opentofu` workflows is skipped; that pack's safety checks are plain text and run either way. If the
tests fail before you've touched anything, stop: don't build on a red base.

**Changing the template:**

1. **Edit the layer, never a configured repo.** `workflow/layers/core/` (always installed), `packs/<name>/`,
   `overlays/<name>/`.
2. **Generic stays generic.** Nothing organisation-specific (account IDs, sign-in URLs, people, team tags, internal
   repos) goes in core or a pack: it goes in an overlay. A test enforces this, keyed on the `exampleco` overlay's text.
3. **Add or change a test** in `workflow/tests/test_configure.py` for the behaviour, and run both Pythons.
4. **Bump `VERSION`** in `workflow/configure.py`: patch for a fix, minor for a new element or pack. Configured repos
   record it in `.ai-workflow.json`.
5. **Write it down:** a CHANGELOG entry (what and why); a row in `workflow/FEATURES.md` for a new element; a
   `DEFAULTS.md` row for any choice the owner didn't make (never present a default as the owner's decision).
6. Configured repos take the change with `configure.py sync`, run by their own session.

**Template mechanics worth knowing (each one cost a bug):**

- Placeholders are `{{UPPER_SNAKE}}` only; an unknown one fails the render. `${{ github.x }}` and `{{ lowercase }}`
  pass through, so GitHub workflows are safe.
- Fill-at-use markers inside templates are `<…>`; fill-at-setup markers are `[FILL: …]` (never `<FILL>`: Markdown
  renderers hide it as an HTML tag). `configure.py` counts the `[FILL` markers left.
- A line holding only `{{SLOT_X}}` disappears when no layer fills it; `*_ROWS` slots join without blank lines.
- A `|` inside a code span still splits a Markdown table cell: write "modes `a`, `b`", not `a|b`, in tables.
- Bash scripts here are bash 3.2: no `declare -A`, no `mapfile`. `${VAR:?}` aborts with exit 1 before `|| exit 2` runs;
  test `[ -z "${VAR:-}" ]` instead.
- Tool caches (`.ruff_cache`, `__pycache__` and the like) and files git ignores are never templates, so a lint run
  inside a layer folder can't ship its cache.
- `configure.py` never touches git in the target; `new_repo.py` does, but only locally (no remote, no push).

**Working rules** (the same ones every configured repo gets): verify by reading or running, never by trusting a
summary; no change to a live system without the owner's go-ahead naming it; the owner sends every note to other
people; plain language in anything read outside the repo; report faithfully, including what wasn't checked.

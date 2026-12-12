# ai-workflow: working on this repo

This repo holds ai-workflow: a way of working with Claude Code, and `workflow/configure.py`, which writes it into other
repos and keeps it current. [`README.md`](README.md) says what it does and how to use it. This file is the rules for
working on it.

A session here does two jobs: it changes the template, its scripts and tests; and it sets up new repos with the
[`new-repo` skill](.claude/skills/new-repo/SKILL.md), following [`workflow/NEW_REPO.md`](workflow/NEW_REPO.md).
Sessions in other repos don't change this one. They send what they learn here, and it comes in as a normal change.

## Ground rules

- **This repo is public.** Keep every organisation's names, accounts, people and internal details out of it: out of
  the layers, the docs, commit messages and PR bodies. An organisation's own settings go in an overlay kept outside
  this public repo. `exampleco` is made up, to show the shape.
- **Use the owner's personal GitHub account and commit identity.** This repo's git config sets the commit email to
  the owner's GitHub noreply address; don't change it. Check `gh auth status` before any GitHub step, and never switch
  `gh` accounts on your own.
- **Ask before anything outward-facing, every time:** pushing, opening a PR, creating a repo, changing repo settings.
  One yes covers that one action. Work on a branch; the owner reviews and merges PRs.
- **Verify by reading or running, never by trusting a summary**, including your own earlier one.
- **Report faithfully:** what you checked, how, and what you didn't.
- **Don't install tools on this machine.** Say what's missing; [`README.md`](README.md#set-up-a-laptop) lists what
  the repo needs.
- **Plain language in anything other people read:** PR bodies, `README.md`, `workflow/NEW_REPO.md`, CHANGELOG entries.
  Check each with `python3 workflow/layers/core/files/scripts/plain_language_scan.py --text <file>`; it must find
  nothing to fix. `DEFAULTS.md` and `workflow/FEATURES.md` cite their own row and item numbers, so the scanner flags
  them by design.
- **The shell is zsh**, which doesn't split unquoted variables: put loops in a bash script file in the scratchpad.

## Before any change, check it's healthy

```bash
git status --porcelain                              # expect empty
python3 workflow/tests/test_configure.py            # all pass
/usr/bin/python3 workflow/tests/test_configure.py   # macOS Python 3.9, the oldest the tests support
```

Two tests skip when a tool is missing: the lint test without ruff (set `AI_WORKFLOW_RUFF`, or put `ruff` on PATH),
and the full YAML check of the `iac-opentofu` workflows without PyYAML. That pack's safety checks are plain text and
run either way. How many skip depends on the machine; say which ones did. If the tests fail before you've touched
anything, stop: don't build on a red base.

CI ([`.github/workflows/tests.yml`](.github/workflows/tests.yml)) runs the same on every PR: the tests on Python 3.9
and on Python 3.12 with ruff and PyYAML (where nothing may skip), the link check, and the plain-language scan of `README.md`,
this file and `workflow/NEW_REPO.md`. It doesn't replace running them here first.

## Changing the template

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

## Template mechanics worth knowing (each one cost a bug)

- Placeholders are `{{UPPER_SNAKE}}` only; an unknown one fails the render. `${{ github.x }}` and `{{ lowercase }}`
  pass through, so GitHub workflows are safe.
- Fill-at-use markers inside templates are `<…>`; fill-at-setup markers are `[FILL: …]` (never `<FILL>`: Markdown
  renderers hide it as an HTML tag). `configure.py` counts the `[FILL` markers left.
- A line holding only `{{SLOT_X}}` disappears when no layer fills it; `*_ROWS` slots join without blank lines.
- A `|` inside a code span still splits a Markdown table cell: write "modes `a`, `b`", not `a|b`, in tables.
- Bash scripts must run on the bash version macOS ships (3.2): no `declare -A`, no `mapfile`. `${VAR:?}` aborts with
  exit 1 before `|| exit 2` runs; test `[ -z "${VAR:-}" ]` instead.
- Tool caches (`.ruff_cache`, `__pycache__` and the like) and files git ignores are never templates, so a lint run
  inside a layer folder can't ship its cache.
- `configure.py` never touches git in the target; `new_repo.py` does, but only locally (no remote, no push).
- `sync` rebuilds old templates by loading `configure.py` from the commit a repo's record names, so keep old
  commits loadable: don't rewrite this repo's history.

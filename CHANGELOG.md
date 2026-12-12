# Changelog

Newest first. Every change to a template, pack, overlay or script gets a line here, so a configured repo's
`.ai-workflow.json` (`version`, `workflow_commit`) can be compared against what changed since.

## workflow 0.12.0 (2026-12-12)

**The tool is now called ai-workflow, like this repo** (DEFAULTS D55). It used to call itself ai-tools, kept only to
make copying changes in from the earlier copy easy, and that won't happen again. Renamed:

- the `CLAUDE.md` markers: `<!-- ai-workflow:managed:begin -->` and `<!-- ai-workflow:managed:end -->`
- in `.ai-workflow.json`: `"tool": "ai-workflow"`, and `ai_tools_commit` is now `workflow_commit`
- the ruff setting for the tests: `AI_WORKFLOW_RUFF`
- "installed by ai-tools" in every installed file, the commit message `new_repo.py` writes, and the docs

No repo had been set up with the old name, so nothing outside this repo changes. `sync` doesn't support a repo set up
before 0.12.0. The "old commit loads" test now checks an old commit's output against that commit's own marker pattern.

## workflow 0.11.1 (2026-12-12)

This repo's first version was a set of prompts, templates and a setup script (`setup-project.sh`). Since then the
workflow was rebuilt and run on real projects; this release brings that version here, with everything specific to
one organisation taken out.

**What replaces the old files**

- `workflow/configure.py`: writes the workflow into a repo from layers of templates. `new` sets up a repo, `add` adds
  packs or core files to a repo that already exists, `sync` brings a configured repo up to the current templates
  (merging into files the repo has edited), and `list` shows the layers. Python 3 standard library only.
- `workflow/new_repo.py` and the `new-repo` skill: a new local repo end to end (folder, git, configure, gates, commit),
  with the GitHub steps left to the owner's go-ahead (`workflow/NEW_REPO.md`).
- The **core layer**: `CLAUDE.md` with the working rules (including writing plainly for other people), the operating
  model, the review checklist, PROJECT_STATE and TRACKER, a numbered docs tree, templates for every handoff, proposal,
  notice and plan, a people page and a standing-approvals register, and the gate scripts (`check-links.py`,
  `plain_language_scan.py`, `scope-check.sh`) with CI.
- **Packs**: `aws` (accounts and profiles, with a profile check), `jira-status` (a Jira map and a Friday status
  routine with a note-shape check, including notes that cover more than one Jira tree), `tester` (synthetic test
  campaigns) and `iac-opentofu` (plan on PR, apply on merge behind an approval environment, with checks).
- **Overlays**: `exampleco`, a made-up organisation showing where an organisation's own sign-in, tags, Jira site and
  note channel go. Real organisations keep theirs out of a public copy.
- `workflow/tests/test_configure.py`: 52 tests (all layers, sync merges, the scripts' self-tests, lint).
- `workflow/FEATURES.md` lists every element and where it came from; `DEFAULTS.md` lists every choice made while
  building it that the owner didn't make.

**Removed:** `prompts/`, `templates/`, `scripts/setup-project.sh`, `OPERATING-MODEL.md` and `REVIEW-CHECKLIST.md`,
replaced by the core layer above.

The version number carries on from the private copy this was built in, so configured repos' records line up with it.

Two test changes from the private copy: the "old commit loads" test uses the oldest commit here that has
`configure.py` (DEFAULTS D56), and the new-repo test turns off git's automatic background maintenance, which on newer
git (2.54) repacked the test repo while the test was deleting it.

# Changelog

Newest first. Every change to a template, pack, overlay or script gets a line here, so a configured repo's
`.ai-workflow.json` (`version`, `workflow_commit`) can be compared against what changed since.

## workflow 0.14.0 (2026-12-24)

**What one lead session leaves for the next is now a set of checks, not a judgement.** A lead session holds things no
file does: review notes marked "minor", design questions in pull requests, decisions said in chat. One project called
its notes ready while all of that lived only in the session. Two fresh reads then found 38 gaps.

- **New `architect-handoff` skill, in every repo** (the owner's decision, DEFAULTS D63). It has seven steps. Each has
  a "Done when" that someone checks by running or reading. A fresh reviewer reads the notes until the verdict is
  "ready".
- **Its script** reads GitHub and writes nothing. It lists the pull requests since the last time and collects the
  findings in them. It fails while any finding isn't in a list. It also lists open pull requests and unfinished runs,
  including those waiting for approval.
- **Three lists in every new repo** (the owner's decision, D64), in `docs/8_issues/`: the design queue, follow-ups and
  not-ours. A settings page in `docs/7_operate/` says where they are and which repos to check.
- **Three new rules in `CLAUDE.md`:** write review findings down when they arrive. Update the state at every merge.
  End a lead session only through the skill. The template it fills in has four new sections.
- **A pull request template** with the headings the script reads. The templates for new work now tell people to use
  it. The review checklist says to post the review on the pull request before the merge.

**`configure.py sync` fix:** when a repo took a pack with `add` after its setup, `sync` could leave the `CLAUDE.md`
rules at the old version. It now finds the text the setup wrote and updates it (D70). This only affected a repo whose
`CLAUDE.md` was edited before its first commit.

Configured repos get all of this with `sync`. It never replaces a list or a pull request template a repo already has.

## workflow 0.13.0 (2026-12-12)

**The Friday status routine now works with Jira, Linear or Plane** (DEFAULTS D57). The Jira-only `jira-status` pack
is now two parts:

- **`status`:** the routine for any project tracker. It has the status page (`docs/7_operate/status/README.md`), the
  `friday-status` skill, the note checker and the recording plan template (`docs/_templates/status-recording-plan.md`).
  The Settings row "Epic" is now "Top item": an epic, a project or a parent item.
- **`jira`, `linear` and `plane`:** each adds the tracker's own page next to the status page. It covers how Claude
  connects (the one `claude mcp add` command), the tracker's terms and states, its link format, its own weekly update
  if it has one, and plan limits worth knowing. Each adds a "Tracker" row to Settings and a setup row to TRACKER, and pulls
  in `status`.

Use `--packs jira` where you used `--packs jira-status`. No repo had been set up with `jira-status`, so it is gone
with no alias. The example overlay's Jira text now lands on the Jira page, and only with the `jira` pack.

**The note checker** now matches the note's last link against the link written in Settings, when there is one
(D58). So a Linear project or a Plane module, whose links carry no key, can be the top item. A Settings row with only
a key works as before. The checker's messages no longer say "Jira". It has 23 tests, up from 19.

**`configure.py add`** no longer prints text to paste when a file it wrote in the same run already holds it.

## workflow 0.12.1 (2026-12-12)

This repo is now the tool's permanent home. Wording that only made sense during the port is gone.

- **New `CLAUDE.md`** with the rules for working on this repo. They were in the README's "Working on this repo"
  section, which now points to it. It adds the ground rules: this repo is public, use the owner's personal account and
  commit identity, ask before anything outward-facing, and don't install tools on the machine.
- **README:** a plain-language opening, and a "Set up a laptop" section listing what the repo needs and the versions
  checked. The health check no longer promises how many tests skip; that depends on the machine.
- **Files new repos get:** the scripts and the `friday-status` skill no longer say which earlier project they came
  from.
- **FEATURES:** the "Source" column, which traced each element back to the projects it was copied from, is gone.
- **DEFAULTS:** rows no longer refer to the earlier copy, an earlier project or a pilot repo; the facts and the owner's
  decisions stay.
- **`workflow/NEW_REPO.md`** passes the plain-language scanner.
- The `new-repo` skill's Last verified line is dated, from a run on this machine with every layer.
- **This repo's own CI** (`.github/workflows/tests.yml`): the tests on Python 3.9 and on 3.12 with ruff and PyYAML,
  where nothing may skip; the link check; and the plain-language scan of `README.md`, `CLAUDE.md` and
  `workflow/NEW_REPO.md`. It doesn't change what configured repos get.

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

The version number carries on from the copy it was built in. The new-repo test turns off git's automatic background
maintenance, which on newer git repacked the test repo while the test was deleting it.

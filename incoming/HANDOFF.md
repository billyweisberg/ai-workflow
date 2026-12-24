# Handoff: an Architect handoff skill, a PR template, and a sync fix

**Written:** 2026-12-24 · **For:** a session in this repo · **Delete this folder before the PR merges.**

Two improvements and one bug fix were built in the private copy this repo was ported from, after the port. They are
generic and worth having here. This branch carries them ready to apply: the new files are already at their final
paths, with the tool's name changed to ai-workflow, and the edits to files this repo already has are three patches in
this folder. Nothing on this branch is specific to any organisation.

**Checked before this branch was pushed:** on a scratch copy of this repo's `main` (`ef414a0`), with the new files
and all three patches applied, the tests passed: 60 run, on Python 3.14 (1 skipped, no ruff), on macOS's Python 3.9
(2 skipped, no ruff and no PyYAML), and with ruff (none skipped).

## What it adds, and why

1. **An `architect-handoff` skill, in core.** An Architect session holds things no file does: review findings marked
   "minor", design questions in PR bodies, decisions said in chat. A project that used this workflow called a
   handoff ready while all of that lived only in the session; two fresh reads found 38 gaps. The skill makes "ready"
   a set of checks: seven steps, each with a **Done when** checked by running or reading, ending with a fresh
   reviewer reading the handoff cold until its verdict is "ready". Start it at about two-thirds of the context.
   - `scripts/handoff_gather.py` (standard library, `--self-test`, 6 offline tests): `since` lists PRs merged or
     opened since the last handoff, in every repo the settings name; `extract` collects the items under seven
     headings in PR bodies and review comments; `diff` exits 1 while any item isn't in the design queue, the
     follow-ups list or the not-ours list; `inflight` lists runs, open PRs and worktrees. It reads GitHub with `gh`,
     read-only.
   - New seeded files: a settings page (`docs/7_operate/architect-handoff.md`: which repos, where the lists are, the
     headings, the unit status and decision log) and three lists (`docs/8_issues/design-queue.md`, `follow-ups.md`,
     `not-ours.md`). A repo that already has a file at one of those paths keeps its own.
   - Three rules in the managed `CLAUDE.md` block, under How work moves: review findings are written down when they
     arrive; the state is updated at every merge, not at handoff; an Architect hands off only through the skill.
   - The Architect handoff template gains "Due by rule", "Procedures for live steps", "What worked and traps" and
     "How this handoff was prepared", and each next move names its handoff file, what it needs first and whose word
     it waits for. The operating model points at the skill.
2. **A PR template, and the templates that tell people to use it.** The script only sees items under its seven
   headings, and nothing told Builders or reviewers to use them, so most findings were invisible to it.
   - New seeded `.github/pull_request_template.md`: What changes and why, Evidence, then the seven headings, each with
     a one-line hint in brackets and `- None`, so a blank heading means checked. A repo with its own keeps it.
   - The Builder handoff: write the PR body from the template (`gh pr create --body-file` skips GitHub's own filling
     in), every heading filled or `- None`. The Tester handoff: the findings report uses the same headings. The
     review checklist gains a "Post the review" step: the review goes on the PR before the merge, a verdict, then
     **Unfixed notes** and **Design questions**.
   - The skill's step 2 says to read by hand any PR with none of the headings, and the script lists those PRs.
   - A test keeps three lists the same: the template's headings, the settings page's "PR headings" row and the
     script's own defaults.
3. **A sync fix.** When a repo set up with `new` later takes a pack with `add`, the record's layer list includes the
   added pack, so `sync` rebuilt the original `CLAUDE.md` with that pack's text in it, never matched the recorded
   hash, and left the managed block alone. It now also tries the layers without the packs `add` brought in (the hash
   still decides). On a real repo this was the difference between the three new rules arriving or not.

## Steps

1. **Health first**, on `main`: the tests as `CLAUDE.md` says. If they fail before you change anything, stop.
2. **Check out this branch and apply the patches** from the repo's top folder:

   ```bash
   git apply incoming/configure.patch    # CORE_COMPANIONS, and the sync fix in file_origin and layer_sets
   git apply incoming/templates.patch    # CLAUDE.md rules, operating model, review checklist, templates, layer.json
   git apply incoming/tests.patch        # 7 new tests
   ```

   They were made against `main` at `ef414a0` and apply exactly there. If `main` has moved, use `git apply --3way`.
   `configure.patch` leaves `VERSION` alone.
3. **Read each change against this repo as it is now.** It was written before this repo's 0.12.0 to 0.13.0, so check
   especially:
   - the sync fix's test uses `--packs jira` (it was `jira-status` there); any pack that adds text to `CLAUDE.md`
     works;
   - the PR headings don't involve the `status` pack, but the review checklist and Builder template now name
     `.github/pull_request_template.md`: if you'd rather the status pack or CI mention it too, say so;
   - the status block is still called "CURRENT STATUS" in every template; keep that unless you have a reason;
   - the reviewer's guidance went into `REVIEW_CHECKLIST.md`, not a separate template: one file fewer to keep in step.
4. **Version and docs.** A minor version (new elements): 0.14.0, unless you pick otherwise. Write the CHANGELOG entry
   from "What it adds" above. FEATURES: the skill, the gatherer, the settings page, the three lists, the PR template
   and "Posting the review" as new elements; the Builder, Tester, handoff template, skills-convention and How-work-moves
   rows updated. DEFAULTS: the drafts below, numbered from D60.
5. **Run the tests** on both Pythons and with ruff, and this repo's CI checks. **Delete `incoming/`.** Show the owner
   the diff; push and open the PR only on their yes. They approve it.

## DEFAULTS drafts (choices the owner didn't make; renumber as you add them)

- **The state file's top section is called "CURRENT STATUS"**, as every template already says; a project may rename
  its own (the state file is seeded).
- **When `diff` counts an item as logged:** a list line (a table row, or a bullet with its continuation) names the PR
  and shares at least two of the item's longer words (5+ letters, not common words), or says "all items" beside the
  PR. A PR is named as "PR #12", "#12", its link, or "<label> #12" for another repo; a plain "#12" means the first
  repo in the settings. Items come from headings, bold lead-ins or "Heading:" lines, up to the next heading, a rule
  or a footer line; "None" and a note only in brackets are skipped. Strict on purpose: a miss shows as missing. The
  last handoff's date comes from its "Written:" or "Date:" line, then its file name, then its last commit.
- **The handoff settings' defaults:** this repo only; the three seeded lists; headings Design questions, Marginal,
  Not done, Known limit, Follow-up, Could not check and Unfixed notes; unit status and decision log in
  `docs/TRACKER.md` (the decision log also the ADRs); nothing due by rule. A Markdown table, so a person reads the
  same page the script does.
- **The skill is in core, and the three lists are seeded** (in the private copy these were the owner's choices; here,
  confirm with the owner and record them as decisions if they agree).
- **Rebuilding a file `new` wrote, after a pack was added with `add`:** also try the record's layers without the
  packs `add` brought in; the hash check decides.
- **The reviewer's guidance** goes in `REVIEW_CHECKLIST.md` and one line of the operating model, not a template.
- **The PR template's wording:** headings in the order a writer needs them; hints in one bracket pair, so the script
  skips them.
- **PRs with none of the headings:** `extract` and `diff` list the first 20 and how many more; they don't change the
  exit code. No CI check fails a PR missing a heading; wait to see whether the templates are enough.

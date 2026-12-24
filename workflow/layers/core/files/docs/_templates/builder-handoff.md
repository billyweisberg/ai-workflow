# Builder handoff: <unit id> <short title>

> Copy into `docs/_handoffs/<unit-id>-<slug>.md`, fill in, then give it to a Builder (a background agent in its own
> worktree, or a fresh session). Delete this blockquote.

**Unit:** <e.g. 2.3> · **Repo:** `<this repo, or another one: say which, they may have different tooling>`
**Branch:** `git checkout -b <type>/<unit-id>-<slug>` in **your own worktree**
**Model:** the faster tier (see `docs/OPERATING_MODEL.md`)

## CONTEXT

<One paragraph: what's already built, why this unit exists, what it must not touch.>

## READ FIRST

- `docs/PROJECT_STATE.md`
- `docs/1_vision/01-vision-and-requirements.md`, specifically <the FR/NFR IDs this satisfies>
- <exact files to read: paths, not descriptions>
- If porting from an authority: name the exact source file and the contract to honor word for word.

## DO THIS ONLY, THEN STOP

<One deliverable. Precise enough that there is no room to under-build. Name the requirement IDs. If you are writing three
bullets that could each be a PR, this is three handoffs. Where a design choice exists, state the recommended option and
whether to ship it or ask first.>

## EVIDENCE

<Paste the commands and their output that this unit depends on. Not a prose summary of a measurement.>

## GATE: run these, do not trust summaries

```bash
<the exact commands>
```

- [ ] <specific assertion that must hold>
- [ ] Invariants hold: <e.g. golden or parity suite N/N exact; the default path byte-identical>
- [ ] No external ground truth? An independent cross-check: expected values hand-derived or produced by a reference,
  never read off the code under test.
- [ ] `python3 scripts/check-links.py` clean
- [ ] No secret material added to git

## SCOPE FENCE: these must be diff-empty

- <paths that must not change> (`scripts/scope-check.sh main <path>...`)

## DISCIPLINE

- Commit as you go; tick nothing in `TRACKER.md` (the Architect does that on merge).
- **Write the PR body from `.github/pull_request_template.md`** (`gh pr create --body-file` skips GitHub's own
  filling-in): fill every heading, and leave `- None` where nothing applies, so a blank heading means checked, not
  forgotten. Put your decisions under "What changes and why" or "Design questions". The Architect's handoff check
  reads those headings; a finding under any other heading is never seen.
- **Ask, don't silently simplify.** If the spec seems over-built, flag it; don't quietly drop it.
- Flag any design decision for sign-off rather than choosing.
- Report faithfully: if the gate fails, say so with the output; if something is marginal, weak or unverified, say that
  too.
- **No changes to live systems** unless this handoff explicitly authorises them and names the account or system.
- **If this unit writes in another team's repo, or anything people outside the project will read:** follow the
  plain-language rule in `CLAUDE.md`. Gate item: `python3 scripts/plain_language_scan.py --pr <N> --repo <owner/repo>`
  exits 0, or every hit is a quote of old text, explained in the PR.
- **Sub-split permission:** if this bloats, land <the mechanical core> first and stop.

Open a PR when green. We review before the next step.

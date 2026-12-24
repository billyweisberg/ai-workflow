# Architect handoff: settings

**Set up:** {{DATE}} · **Used by:** the [`architect-handoff` skill](../../.claude/skills/architect-handoff/SKILL.md) and
its script, `handoff_gather.py`

Where this project keeps what a handoff checks. Change a row when the project keeps something elsewhere; the script
reads the first five rows, and the skill reads them all. A path may be a pattern (`docs/8_issues/follow-ups*.md`).

| setting | value |
|---|---|
| Repos to check | `{{REPO_SLUG}}` |
| Design queue | `docs/8_issues/design-queue.md` |
| Follow-ups | `docs/8_issues/follow-ups.md` |
| Not ours | `docs/8_issues/not-ours.md` |
| PR headings | Design questions, Marginal, Not done, Known limit, Follow-up, Could not check, Unfixed notes |
| Unit status | `docs/TRACKER.md` (the phase checklists) |
| Decision log | `docs/TRACKER.md`, § Decision log, and the ADRs in `docs/2_design/adr/` |
| Standing approvals | `docs/7_operate/standing-approvals.md` |
| Due by rule | none yet (list anything a rule makes due on a schedule, such as a designer pass after each wave) |

**Repos to check:** this repo, then any other repo the Architect merges in, each as a code span of the owner and
name with a label in brackets after it (for example `your-org/kit (kit)`). The label is how the lists cite that
repo's PRs ("kit #17"); a plain "#17" or "PR #17" means this repo's.

**PR headings** are the headings (or bold lead-ins) in PR bodies and review comments whose items must end up in a
list. Builders use them in their PR bodies; reviewers use "Unfixed notes" for what they accepted without a fix.

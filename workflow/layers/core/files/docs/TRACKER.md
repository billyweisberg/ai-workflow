# TRACKER: {{PROJECT_NAME}}

> The Architect ticks boxes **on merge** and appends to the decision log; Builders record their decisions in the PR.
> Keep units small: if a unit has three deliverables, it is three units. Unit IDs (`0.1`, `1.2a`) are cited across docs.

**Status:** ⬜ not started · 🟡 in progress · ✅ done

## Finish line

[FILL: what "done" means for this project, measurably, and the date it is aimed at. Anything not on it waits in the
[ideas backlog](3_plan/01-ideas-backlog.md).]

## Phase 0: Foundations

- [x] 0.1 Repo configured with the ai-tools workflow ({{DATE}})
- [ ] 0.2 Every `[FILL]` in `CLAUDE.md` and `docs/` filled in or deleted
- [ ] 0.3 Vision and requirements written (`1_vision/01-vision-and-requirements.md`), each requirement citing its evidence
- [ ] 0.4 Current state researched (`0_research/`)
- [ ] 0.5 Phase 1 planned below, with a gate per unit
- [ ] 0.6 `docs/7_operate/people.md` filled in (owners, reviewers, who gets told) and `standing-approvals.md` checked
- [ ] 0.7 GitHub (if the repo has a remote): protect `main`, require the `Checks` jobs, and create an environment that
      needs an approval and only allows `main` for anything that applies to a live system. Check with
      `gh api repos/{{REPO_SLUG}}/branches/main/protection` and `gh api repos/{{REPO_SLUG}}/environments`
{{SLOT_TRACKER_ROWS}}

## Phase 1: [FILL: name]

**Goal:** [FILL: one line.]

- [ ] 1.1 [FILL: unit] · **Gate:** [FILL: the commands and assertions that prove it] · handoff: [FILL: link once written]

## Last phase: Done and handover

- [ ] Done plan agreed with {{OWNER}} (`3_plan/NN-done-plan.md` from `_templates/done-plan.md`) and linked from the Finish line
- [ ] Steady-state page written and decided (`3_plan/NN-steady-state-owner.md` from `_templates/steady-state.md`)
- [ ] Every done-plan criterion met, each with its evidence
- [ ] Handover to the steady-state owner done

## Decision log *(append-only, newest last)*

- **{{DATE}}: repo configured.** The ai-tools workflow was installed (version recorded in `.ai-workflow.json`).

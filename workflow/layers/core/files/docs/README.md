# Docs

Organised by stage. Numbered folders are the **artifacts**; underscore folders are the **machinery**.

| Path | Holds | Read when |
|---|---|---|
| [`PROJECT_STATE.md`](PROJECT_STATE.md) | **Cold-start banner.** Current status, next action, blockers | **First, always** |
| [`TRACKER.md`](TRACKER.md) | Checkbox plan state and the append-only decision log | Picking up work |
| [`OPERATING_MODEL.md`](OPERATING_MODEL.md) | How Architect / Builder / Researcher / Tester sessions work | Before spawning or becoming one |
| [`REVIEW_CHECKLIST.md`](REVIEW_CHECKLIST.md) | The Architect's per-PR checklist | Reviewing a PR |
| [`0_research/`](0_research/) | What is true today: assessments, inventories, spikes | Before designing anything |
| [`1_vision/`](1_vision/) | Why we're doing this: vision, requirements, open questions | Before planning |
| [`2_design/`](2_design/) | How it will be built: architecture, interfaces | Before building |
| [`2_design/adr/`](2_design/adr/) | Decision records, one per decision | When a decision feels contested |
| [`3_plan/`](3_plan/) | Phases, sequencing, risks, the [ideas backlog](3_plan/01-ideas-backlog.md) | Scheduling work |
| [`4_build/`](4_build/) | Implementation notes, local tooling, runbooks for the build itself | While building |
| [`5_test/`](5_test/) | Test plans and verification reports | Before declaring done |
| [`6_deploy/`](6_deploy/) | Change and rollout plans (from `_templates/change-plan.md`) | Before a rollout |
| [`7_operate/`](7_operate/) | Day-2 runbooks for the people who operate it, status routines, `notices/` | Operating it |
| [`7_operate/people.md`](7_operate/people.md) | Who owns what, who reviews where, who gets told about what | Before a review request, a note or a change on someone's system |
| [`7_operate/standing-approvals.md`](7_operate/standing-approvals.md) | The only exceptions to "go-ahead naming the account, every time" | Before any live change |
| [`7_operate/architect-handoff.md`](7_operate/architect-handoff.md) | Where the lists, unit status and decision log are, for the `architect-handoff` skill | Handing off; changing where a list lives |
| [`8_issues/`](8_issues/) | The [findings register](8_issues/01-findings-register.md) (known issues and debt), the [design queue](8_issues/design-queue.md), [follow-ups](8_issues/follow-ups.md) (review notes not fixed in their PR) and [not ours](8_issues/not-ours.md) (risks in other teams' systems) | At every review and merge; handing off |
| [`_handoffs/`](_handoffs/) | One file per unit of work, kept after merge | Starting or reviewing a unit |
| [`_templates/`](_templates/) | Handoff, ADR, proposal, notice, change-plan, done-plan, steady-state templates and the Architect kickoff prompt | Writing any of them; starting an Architect session |
| [`../.claude/skills/`](../.claude/skills/) | Tested procedures with scripts | Running a procedure |
| [`../scripts/`](../scripts/) | The workflow's gate scripts and this project's own scripts and operator tools ([what lives there, and the rules](../scripts/README.md)) | Adding or running a script |
{{SLOT_DOCS_INDEX_ROWS}}

## Conventions

- **Numbered files within a folder**: `01-`, `02-` … so ordering is explicit.
- **Every design, plan and research doc starts with** `Status:` and `Date:`. (The running records, `PROJECT_STATE`,
  `TRACKER` and `OPERATING_MODEL`, carry dates inline instead.)
- **Things that get cited have IDs**: findings `F1`, requirements `FR-1` / `NFR-1`, open questions `OQ-1`, decisions
  `ADR-001`, units `1.2a`. Inside this repo only; outside it, follow the plain-language rule in `CLAUDE.md`.
- **Claims cite evidence**: a file path, a commit SHA, or the API call that produced them. "Probably" and "should be"
  are flags to go and check.
- **People who operate the system can find everything here.** Every operator command gets a runbook entry in
  `7_operate/` in the same unit that adds it. Nothing a person needs lives only in a skill or in Claude's memory.
- **Operator controls are GitHub buttons** (`workflow_dispatch` behind an approval environment), not laptop scripts.
- **Notices** to other owners are kept in `7_operate/notices/YYYY-MM-DD-<slug>.md`.
- **A plain-language explainer for other teams** (what this is, who owns it, how to work with it) goes at
  `docs/how-<thing>-works.md` once others need to know. Link that, not internal docs, from other teams' repos.

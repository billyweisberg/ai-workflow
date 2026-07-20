# Operating model — Architect / Builder / Researcher / Tester

A portable workflow for building software with an LLM across long efforts without drowning in context.

## Why it works (the three ideas)

1. **Role separation across sessions** — Architect / Builder / Researcher / Tester, each in its *own* session.
   This is the core context-management move: no single session carries everything.
2. **Small–verifiable–reviewed rhythm** — every unit of work is small, has a hard gate (tests + a specific
   acceptance criterion), is reviewed *against the code*, and merges before the next.
3. **State-as-handoff** — a persistent project-state doc so any fresh session continues cold. Sessions are
   disposable; state lives in the repo.

## The four roles

- **Architect** (long-lived but replaceable cold): reviews PRs, runs the gates independently, reads the diff,
  merges clean ones, writes the next handoff, maintains the tracker + project-state doc. **Never writes feature
  code.**
- **Builder** (one per sub-phase, disposable): does *one* small scoped task, then **stops for review**. Writes
  feature code + its tests. Flags design decisions for sign-off instead of silently choosing.
- **Researcher** (bounded, read-heavy): a specific investigation (audit a corpus, map a subsystem, answer one
  question). Reads + synthesizes; **writes no code**; returns a structured answer.
- **Tester** (per test-campaign): builds **synthetic scenarios + simulation/integration harnesses**, runs them,
  and reports the *actual* behavior vs. expected — surfacing failures and coverage gaps honestly. Writes
  **test/simulation code, not product feature code**; reports product bugs for the Architect to assign (rather
  than fixing them). Its **independence is the value** — it comes at the system adversarially, unlike a Builder
  testing what they just built. It's how synthetic testing *substitutes for a human in the loop*.

Each role gets its own session. That isolation is what keeps context small and reviews sharp.

## Model tiering (cost control)

By default: the **Architect runs on Opus 4.8** (`claude-opus-4-8`); **Builder / Researcher / Tester run on
Sonnet 5** (`claude-sonnet-5`), spawned by the Architect as subagents (in Claude Code, the `Agent` tool with
`model: "sonnet"`). Rationale: Opus turns are expensive — keep Opus small (review, merge, handoff) and push the
heavy lifting (writing code, investigating, testing) onto Sonnet. This is the default convention; a project can
override it.

## The rhythm (per unit of work)

Architect writes a **handoff** → human pastes it into a fresh **Builder** session → Builder does it, stops →
Architect **reviews against the code** (checkout, run gates, read the diff for watch-items) → merge + delete
branch → update tracker + project-state doc → write the next handoff.

## Git discipline

- Branch per sub-phase off `main`; one PR per unit.
- Architect review = **checkout the branch, RUN the gates yourself, READ the diff** — never trust the PR summary.
- Merge `--delete-branch`; pull `main`; update the tracker checkbox + decision log + the project-state doc.

## The handoff-prompt shape (what makes Builders reliable)

See [`prompts/builder-handoff.md`](prompts/builder-handoff.md). The skeleton:

```
You are the BUILDER for <phase>. Repo / branch / build-command.
READ FIRST: <the tracker doc + the exact files to read>.
BRANCH: git checkout -b <name>
DO <this one thing> ONLY, then STOP for review.
  <faithful requirements — precise, no room to under-build>
GATE (RUN them, don't trust summaries): <the specific tests + invariants that must hold>.
DISCIPLINE: commit; tick the tracker; ASK don't silently simplify; flag design decisions for sign-off.
Open a PR when green. We review before the next step.
```

## The review checklist (every PR)

Full version: [`REVIEW-CHECKLIST.md`](REVIEW-CHECKLIST.md). In short:

- **Scope fence** — the areas that must not change are **diff-empty**
  (`./scripts/scope-check.sh main <path>...`).
- **The gate** — run the *specific* test project for the definitive count; run the full suite for green; check
  the load-bearing invariants.
- **Watch-items** — the recurring invariants for this project, checked *by reading the code*, not the summary.
- **Oracle-light gate** — when there's no external ground truth, require an **independent cross-check**
  (hand-derived expected values, never read off the code under test).

## Principles that keep it honest

- **Verify by reading/running, not trusting summaries.** The single highest-value habit.
- **Report faithfully** — findings, not cheerleading. If it fails, say so with the output.
- **ASK, don't simplify below spec** — Builders propose + flag; the Architect signs off. A spec's forward-looking
  richness usually encodes intent the Builder can't reconstruct.
- **Faithful ports** — quote the authority; distinguish *specified / aspirational / absent*. Never manufacture
  coherence that isn't in the source.
- **Flag deviations** — a conscious, reviewed deviation (behind a seam, with the default unchanged) beats a
  silent fork.
- **Sub-split when a task bloats** — land the mechanical/testable core first, the judgment-heavy part second.
- **No silent caps** — if a review or search bounded its coverage, say what was skipped.

## Two patterns worth stealing

**Default-byte-identical seams.** When adding a strategy/alternative (a new algorithm, a new estimator), put it
behind an interface with the *existing* behavior as the default, and gate on "the default path is byte-identical."
You get experimentation without a fork, and the regression suite proves it.

**Oracle-light gates.** Most phases have external ground truth (a golden file, a parity suite, a reference
implementation). Some don't — e.g. a new metric. There, "the tests pass" proves plumbing, not correctness.
Require an *independent* cross-check: expected values hand-derived (or produced by the reference), **never**
read off the code under test. Otherwise the test checks the code against itself.

## Bootstrapping on a new project

Run [`scripts/setup-project.sh`](scripts/setup-project.sh), or do it by hand:

1. **`CLAUDE.md`** — append [`templates/CLAUDE.md.snippet`](templates/CLAUDE.md.snippet): the roles, the gate
   conventions, the invariants, and where state lives.
2. **Two docs** —
   - **project-state doc** ([`templates/PROJECT-STATE.md`](templates/PROJECT-STATE.md)): a "CURRENT STATUS (read
     first)" banner + a durable "review + assign process" section. *This is the cold-handoff mechanism.* Update
     it every merge.
   - **tracker** ([`templates/TRACKER.md`](templates/TRACKER.md)): phased plan with checkboxes + an append-only
     decision log.
3. **Start the Architect** — paste [`prompts/architect-initial.md`](prompts/architect-initial.md).
4. **Name the invariants first.** The gate is only as good as what it protects.

Keep sub-phases *small*. If a Builder handoff feels like it has three deliverables, it's three handoffs.

## Handing off to a fresh Architect (when context fills)

The project-state doc **is** the handoff. Update it, start a new session, paste
[`prompts/architect-handoff.md`](prompts/architect-handoff.md) with the current NEXT ACTION. Nothing is lost —
that's the point of the design.

---

**The one habit that matters most:** the Architect **independently runs the gates and reads the diff every
time.** Everything else is scaffolding around that.

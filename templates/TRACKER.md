# {{PROJECT_NAME}} — phased plan & tracker

> The Builder ticks boxes and appends to the decision log; the **Architect verifies** against the code.
> Keep phases **small**. If a phase has three deliverables, it's three phases.

**Status:** ⬜ not started · 🟡 in progress · ✅ done
**Branches:** one per sub-phase off `main`. **Build/test:** `{{TEST_CMD}}`

---

## Invariants (never silently break)

- {{invariant 1}}
- {{invariant 2}}

---

## Phases

### Phase 0 — {{name}}
**Goal:** {{what this phase must achieve, in one line.}}
**Build:** {{what gets built.}}
**Gate:** {{the specific tests + invariants that must hold.}}
**Done when:** {{the observable acceptance criterion.}}
**Status:** ⬜

### Phase 1 — {{name}}
**Goal:**
**Build:**
**Gate:**
**Done when:**
**Status:** ⬜

---

## Design decisions to resolve (flag to the human; don't silently guess)

1. {{open question}} — {{why it matters, what decides it.}}
2. {{open question}}

---

## Decision log (append-only; newest last)

- **{{date}} — Phase {{n}} built ({{name}}).** Decisions:
  - **{{decision}}** — {{what was chosen and *why*; any deviation from spec, flagged.}}
  - **Gate result:** {{what was run, what passed, the definitive counts.}}
  - **ASK (for review):** {{anything the Architect/human must sign off on.}}

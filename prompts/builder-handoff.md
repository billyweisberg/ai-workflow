# Template — Builder handoff

The Architect writes one of these per sub-phase; the human pastes it into a **fresh Builder session**.

A good handoff is *precise about the one thing*, *explicit about the gate*, and *hostile to silent
simplification*. If it has three deliverables, it's three handoffs.

---

```
You are the BUILDER for {{PHASE}}. Repo: {{REPO_PATH}}, branch main (HEAD {{SHA}}).
{{ONE_PARAGRAPH_CONTEXT — what's already built, why this phase exists, what it must NOT touch.}}
STOP for review when done.

SCOPE FENCE (do not cross): changes live in {{ALLOWED_PATHS}} ONLY. {{PATHS_THAT_MUST_STAY_EMPTY}} — ALL
UNTOUCHED.

READ FIRST:
  1. {{TRACKER_DOC}} — this phase's spec + the decision log.
  2. {{FILE_A}} — {{why}}
  3. {{FILE_B}} — {{why}}
  {{If porting from an authority: name the exact source file + the contract to honor verbatim.}}

BRANCH: git checkout main && git pull && git checkout -b {{BRANCH_NAME}}

DO {{THIS ONE THING}} ONLY:
  - {{faithful requirement 1 — precise, no room to under-build}}
  - {{faithful requirement 2}}
  - {{Where a design choice exists: state the RECOMMENDED policy AND whether to ship it or ASK first.}}

GATE (RUN them, don't trust summaries):
  - {{TEST_CMD}} → full suite green; {{SPECIFIC_TEST_PROJECT}} run directly for the definitive count.
  - INVARIANTS: {{e.g. golden/parity suite N/N exact; the default path is byte-identical; substrate diff-empty}}.
  - SCOPE: git diff main --stat -- {{PATHS_THAT_MUST_STAY_EMPTY}} must be EMPTY.
  - {{If there's no external ground truth for this deliverable: require an INDEPENDENT cross-check — expected
     values hand-derived or reference-produced, NEVER read off the code under test.}}

DISCIPLINE:
  - Commit on the branch. Tick the tracker box + append the decision log (what you chose and why).
  - ASK Billy rather than simplify below spec. Flag design decisions for sign-off; don't silently pick.
  - Report honestly: if something is marginal, weak, or unverified, SAY SO — don't smooth it over.
  - SUB-SPLIT PERMISSION: if this bloats, land {{mechanical/testable core}} first, then {{judgment-heavy part}}.
  - Open a PR when green ("{{PR_TITLE}}"). We review before {{next phase}}.
```

---

## What makes these work

- **One thing, then stop.** The "stop for review" is what keeps the rhythm.
- **The GATE is specific.** Not "tests pass" — *which* tests, *what* count, *which* invariants.
- **"Run them, don't trust summaries."** Both the Builder and the Architect run them.
- **Scope fence as a command.** `git diff main --stat -- <path>` empty is checkable, not aspirational.
- **ASK-don't-simplify.** Specs often encode intent a Builder can't reconstruct; under-building is the most
  common failure and it's silent.
- **Sub-split permission.** Pre-authorizing the split prevents an oversized, unreviewable PR.

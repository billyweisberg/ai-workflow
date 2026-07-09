# {{PROJECT_NAME}} — project state

> **This file is the cold-handoff mechanism.** A fresh Architect session reads the banner below and continues
> with zero loss. **Update it on every merge.** Keep the banner current; let the log below grow.

---

## ⭐ CURRENT STATUS — read this first

**Where we are:** {{one paragraph: what's built and merged, the current HEAD sha, what's proven.}}

**Load-bearing invariants (must never silently break):**
- {{invariant 1 — e.g. golden suite N/N exact}}
- {{invariant 2 — e.g. the substrate stays dependency-free}}
- {{invariant 3 — e.g. the default path is byte-identical}}

**▶ NEXT ACTION:** {{the single next thing — e.g. "review the <X> builder PR per the process below, then write
the <Y> handoff."}}

**Open decisions / flagged items:** {{anything awaiting a human sign-off, or a known caveat.}}

---

## ⚙️ The Architect review + assign process (durable — a fresh session continues cold)

Builders run in separate sessions, one per sub-phase. This role reviews, merges, and hands off the next.

**Per Builder PR:**
1. `git fetch && gh pr list` → check out the branch, `git pull --ff-only`.
2. **Run the gates yourself:** `{{TEST_CMD}}` green; run the **specific** test project directly for the
   definitive count (a full-suite roll-up can hide a number); verify each invariant above.
3. **Read the actual diff** for the watch-items (below) — not the PR text.
4. If clean → `gh pr merge <branch> --merge --delete-branch`; `git checkout main && git pull`.
5. Update the tracker (tick the box + append the decision log) and this file's banner.
6. Write the next handoff as a **paste-able Builder prompt** (READ-FIRST → branch → DO one thing, then stop →
   faithful requirements → the GATE → discipline → PR when green).

If not clean → **report the findings plainly, with the output. Do not merge.**

**Watch-items — check these every review:**
- {{scope fence: which paths must be diff-empty}}
- {{reuse-not-reimplement: proven code is called, ideally with an equality test}}
- {{determinism / replay, if applicable}}
- {{the project's own recurring invariant}}
- Deviations are **flagged**, not silent; nothing is simplified below spec.

**Docs to keep updated:** `{{TRACKER_DOC}}` (Builders tick; the Architect verifies) and this file's banner.

---

## Log (append; newest last)

- {{date}} — {{what merged, sha, what it proved, what's next}}

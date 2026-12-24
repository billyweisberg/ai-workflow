# Architect review checklist (every Builder PR)

Keep this open while reviewing. **Run and read — never trust the PR summary.** Managed by ai-workflow; the
project's own watch-items go in [`PROJECT_STATE.md`](PROJECT_STATE.md) and the unit's handoff.

## 0. Orient
- [ ] `git fetch && gh pr list` → check out the branch in a worktree, `git pull --ff-only`.
- [ ] `git diff main --stat` — get the shape of the change before reading the text.

## 1. Scope fence
- [ ] The areas that **must not change** are diff-empty:
      `./scripts/scope-check.sh main <path> [<path>...]`
- [ ] Nothing outside the handoff's stated surface was touched.
- [ ] No secret material added to git.

## 2. Run the gate yourself
- [ ] Run the **specific** test project for the definitive count (a full-suite summary can hide a count).
- [ ] Run the **full suite** — must be green, 0 failed.
- [ ] Check each **load-bearing invariant** named in `CLAUDE.md` (e.g. golden/parity suite exact; default path
      byte-identical; substrate dependency-free).

## 3. Read the code (not the summary)
- [ ] Read the actual diff for the **watch-items** this project cares about.
- [ ] **Reuse, not reimplement** — proven code is *called*, ideally with a test asserting equality to the source.
- [ ] **Determinism** (if it matters): no wall-clock / RNG / unordered concurrency in the deterministic path; a
      replay or golden test is the gate.
- [ ] **Tests actually test the thing** — assertions are meaningful, not tautological.

## 4. Oracle-light check (when there's no external ground truth)
- [ ] Expected values are **hand-derived or reference-produced**, never read off the code under test.
- [ ] If a claim can't be independently checked, it's labeled **unverified** — not quietly asserted.

## 5. Honesty & design
- [ ] Deviations from spec are **flagged**, not silent. Design decisions are proposed for sign-off.
- [ ] Anything bounded (top-N, sampling, skipped cases) is stated, not silently truncated.
- [ ] Findings the Builder surfaced are real and recorded — not smoothed over.

## 6. Writing for other people
- [ ] If the unit writes in another team's repo, or the PR body will be read outside this project: it follows the
      plain-language rule in `CLAUDE.md`, and `python3 scripts/plain_language_scan.py --pr <N> --repo <owner/repo>` is clean
      (or every hit is explained).

## 7. Land it
- [ ] Every check finished and green (not just the ones listed straight after a push).
- [ ] Merge authority: results-only bookkeeping, merge it yourself; a new decision, code, or a change to live systems goes
      to the owner (see `OPERATING_MODEL.md`).
- [ ] `gh pr merge <N> --merge --delete-branch`, then `git checkout main && git pull`.
- [ ] Tick [`TRACKER.md`](TRACKER.md) and append the decision log.
- [ ] Update [`PROJECT_STATE.md`](PROJECT_STATE.md) (status, what's next). *This is the cold-handoff guarantee.*
- [ ] Write the next handoff into `_handoffs/`.

---

## Reviewing a Tester PR (the oracle-light gate applies hardest here)
A Tester produces the *checks*, so "the tests pass" proves nothing on its own. Verify:
- [ ] **Expected values are independently grounded** — hand-derived, spec-derived, or reference-produced —
      **never** read off the code under test. (A test that asserts current output is a change-detector, not a
      correctness test.)
- [ ] Each test is **labeled**: correctness-test vs. regression-pin. Pins are fine; they must not masquerade as
      correctness proofs.
- [ ] The harness **actually exercises the system** (drives real entry points / real assembled components), not
      mocks all the way down.
- [ ] **Synthetic data is deterministic** (seeded); assertions don't depend on timing or ordering.
- [ ] The **findings report is honest** — real numbers, failures and marginal/flaky results included, not
      smoothed to green. A failing test that exposes a real bug is a *success*.
- [ ] Any **test seam** added to the product is minimal and flagged; a larger seam is a Builder task, not the
      Tester's.
- [ ] **Product bugs are reported, not fixed** — the Tester surfaces them; the Architect assigns a Builder.

---

## Post the review (before the merge)
The review reaches the Architect as a message and is saved nowhere else, so it goes on the PR as a comment, in this
shape, before anything merges:
- [ ] **Verdict** first: approve, approve with notes, or changes needed.
- [ ] **Unfixed notes** as a heading: every note accepted without a fix (minor, nit, accepted, before prod), one
      bullet each, or `- None`.
- [ ] **Design questions** as a heading: every design matter, one bullet each, or `- None`.
- [ ] The Architect logs each unfixed note in the follow-ups list and each design question in the design queue, with
      the PR number (`CLAUDE.md`, How work moves). Those headings are what the handoff check reads.

---

## If it's not clean
Report the findings plainly — what failed, with the output. Don't merge and don't paper over it. A rejected PR
with a precise finding is a better outcome than a merged one with a hidden defect.

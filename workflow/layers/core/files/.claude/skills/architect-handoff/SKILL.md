---
name: architect-handoff
description: Prepare an Architect session's handoff so the next session needs nothing from this one - check nothing runs unseen, every review finding and design question from this session's PRs is in a file, every decision is written down, the state is current and verified live, the handoff says how to work, and a fresh reviewer reads it cold until it is ready; then one docs PR and the kickoff prompt. Use when an Architect session ends, the owner asks for a handoff, work pauses, or the context passes about two-thirds full.
---

# Architect handoff

**Last verified:** not yet run in this repo (installed by ai-workflow {{DATE}}). The script's offline tests pass
(`scripts/test_handoff_gather.py`). The checklist comes from a project whose first handoff was called ready too early:
two cold reads found 38 gaps. Update this line after the first real run here: the date, and what was and wasn't
exercised.

An Architect session's context holds things no file does: review findings marked "minor", design questions in PR
bodies, decisions said in chat, what a run showed. A handoff is ready only when **everything the next session needs
is in the repo**. "Ready" means every **Done when** below holds, checked by running or reading, never remembered.

Where this project keeps its lists (design queue, follow-ups, not ours), its unit status, decision log and standing
approvals, and which repos to check: [`docs/7_operate/architect-handoff.md`](../../../docs/7_operate/architect-handoff.md).
Where that page and this one differ, the page wins.

## Rules

- **Start at about two-thirds of the context window**, not when it's full: the cold read and its fixes need room.
- **Read-only until step 6.** Steps 1–5 change only docs on a branch. The docs PR is the only thing that merges.
- **Nothing from chat is a decision until it's in the decision log, in the decider's words.** Your own reading goes
  beside it, labelled as yours.
- **The cold read is never this session.** A fresh reviewer (a new session or a background agent with no history)
  reads the package; you fix what it finds.
- If `CLAUDE.md`'s "How work moves" rules were followed at every review and merge (findings written down on arrival,
  state updated at each merge), steps 2 and 4 are checks, not gathering.

## Steps

The script: `python3 .claude/skills/architect-handoff/scripts/handoff_gather.py <command> --last-handoff <file>`,
where `<file>` is the previous `docs/_handoffs/architect-*.md` (or its date).

1. **Nothing runs unseen.** Run `handoff_gather.py inflight`: workflow runs not finished (running, queued or waiting
   for someone's approval), open PRs and worktrees, in the handoff's shape. Remove each worktree no one needs; name each kept one and why. Name every background agent still
   running, with what it's doing and where its result goes, or say none.
   **Done when:** the handoff's "In flight" section matches `inflight`'s output and the agents you know of.

2. **Every finding is in a file.** Run `handoff_gather.py extract`, then `diff`. Log each item `diff` reports:
   - design questions go to the design queue, each marked **text** (the design only needs to catch up) or
     **decision** (the designer must choose), and whether it blocks;
   - unfixed review notes (minor, note, nit, accepted, before prod, known limit) go to the follow-ups list;
   - risks in something another team owns go to the not-ours list.
   Cite the PR in each line ("PR #12", or "<label> #12" for another repo). Review reports that reached you only as
   messages count too: if one isn't posted on its PR, post it, then log its notes. **The script only sees items under
   the headings it knows:** for each PR it lists as having none of them, read its body and review comments by hand.
   It reads PR bodies, comments and reviews, but **not line comments on the diff**: read those by hand too.
   **Done when:** `handoff_gather.py diff` exits 0.

3. **Every decision is written down.** Each decision said this session goes in the decision log in the decider's
   words, with the date; your own reading of it goes beside it, marked as yours. Anything granted goes in standing
   approvals; answered questions are marked answered where they were asked.
   **Done when:** every quote from {{OWNER}} (or whoever decides) this session is in the decision log, and nothing in
   the handoff presents your reading as theirs.

4. **The state is current and verified live.** In `docs/PROJECT_STATE.md`'s CURRENT STATUS block: each claim about a
   live system says how and when it was checked (re-read it now); what's applied versus merged only; what waits on
   whom. The unit status shows every unit merged this session, with its merge date. The next delivery gate and what
   it needs, with its date. Anything a rule makes due (a designer pass after each wave, a weekly status) is listed as
   due, with its input, even while work is paused.
   **Done when:** each live claim names its check and time, and no unit merged this session is still shown as not
   started.

5. **The handoff says how to work, not only what to do.** Write it from
   [`docs/_templates/architect-session-handoff.md`](../../../docs/_templates/architect-session-handoff.md) into
   `docs/_handoffs/`. Each next move names its handoff file (or says one must be written), its prerequisites and
   whose word it waits for; check each is possible as written. Live steps carry exact commands and the expected plan
   counts. Fill "What worked and traps" and "Waiting on people" (every open question).
   **Done when:** a reader who wasn't in this session could start each next move from the files alone.

6. **Cold read until ready.** Give a fresh reviewer the handoff, the CURRENT STATUS block and the files they point to.
   Ask it to list every question it would have to ask before each next move, every contradiction and every stale
   claim, and to end with a verdict: "ready" or "not ready". Fix each item, then have it read again. Record each
   round's items and fixes in the handoff's "How this handoff was prepared".
   **Done when:** the verdict is "ready"; then one docs PR, the gates green, merged.

7. **Give the kickoff prompt.** From
   [`docs/_templates/architect-kickoff.md`](../../../docs/_templates/architect-kickoff.md), with the handoff's path
   and a line for today's task.
   **Done when:** {{OWNER}} has the prompt, ready to paste.

## What it produces

A handoff file in `docs/_handoffs/`, an updated `docs/PROJECT_STATE.md` and lists, one merged docs PR, and the
kickoff prompt. Nothing changes on any live system.

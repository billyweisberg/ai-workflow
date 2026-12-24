# Architect handoff: <what this session leaves, in a few words>

> Copy into `docs/_handoffs/architect-YYYY-MM-DD-<slug>.md` when an Architect session ends, through the
> [`architect-handoff` skill](../../.claude/skills/architect-handoff/SKILL.md): its steps fill each section below and
> say when it's done. Link it from `PROJECT_STATE.md`'s CURRENT STATUS block, and mark the previous one as history.
> Delete this blockquote.

**Written:** <YYYY-MM-DD ~HH:MM UTC> by the Architect · **For:** the next Architect session
**Read first:** `CLAUDE.md`; [`PROJECT_STATE.md`](../PROJECT_STATE.md), the CURRENT STATUS block; this file. The
previous handoff, `<link>`, is history.

Verify against the live systems and GitHub, not against this file. If something no longer matches, tell the owner before acting.

## Where things stand

| area | state | evidence |
|---|---|---|
| <area> | <state, with dates and versions> | <TRACKER unit, PR, command> |

## In flight

- <the output of `handoff_gather.py inflight`: workflow runs, open PRs, worktrees kept and why; plus every background
  agent still running, with what it's doing and where its result goes, or "none">

## Waiting on people

1. **<person>: <what>.** <the exact question or note, if one was drafted; scanned with `plain_language_scan.py`>

## Next moves, ranked

1. **<the next action>.** Handoff: `<docs/_handoffs/… file>`, or "to write" and who writes it. Needs first:
   <prerequisites, or "nothing">. Waits for: <whose word, or "no one">.
2. <…>

## Due by rule

- <anything a rule makes due on a schedule (a designer pass after each wave, a weekly status), with its input file and
  date, even while work is paused; or "none">

## Procedures for live steps

- <for each next move that changes a live system: the exact commands in order, the expected plan counts (add, change,
  destroy), what to check after, and whose go-ahead it needs>

## Decisions made this session

- <decision, in the decider's words> (<who>, <date>), recorded in <the decision log or ADR>. <Your own reading, if
  any, labelled as yours.>

## What worked and traps

- <review practices that found real defects; traps hit this session and how to avoid them>

## How this handoff was prepared

| step | result |
|---|---|
| 1. Nothing runs unseen | <`inflight` matched "In flight"> |
| 2. Every finding is in a file | <`handoff_gather.py diff` exit 0: N items from M PRs> |
| 3. Every decision is written down | <quotes logged, where> |
| 4. State current and verified live | <claims re-checked, when> |
| 5. Says how to work | <done> |
| 6. Cold read | <round 1: N items, all fixed; round 2: "ready"> |

## Anything generic to back-port to ai-workflow?

- <a lesson every project should get, or "none">

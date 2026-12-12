# PROJECT STATE: {{PROJECT_NAME}}

> ## CURRENT STATUS: {{DATE}} (read this block first; history is in [PROJECT_STATE-history.md](PROJECT_STATE-history.md))
>
> **Keep this block to about 40 lines.** When it grows past that, move the older paragraphs verbatim into the history file.
>
> **Where we are:** the repo was configured with the ai-tools workflow on {{DATE}}. Nothing is built yet.
>
> **Session handoff:** none yet. When an Architect session ends, it writes `_handoffs/architect-YYYY-MM-DD-<slug>.md`
> from [the template](_templates/architect-session-handoff.md) and links it here.
>
> **Next step:** fill in every `[FILL]` in `CLAUDE.md` and `docs/`, then write the vision
> ([`1_vision/01-vision-and-requirements.md`](1_vision/01-vision-and-requirements.md)) and Phase 0 in
> [`TRACKER.md`](TRACKER.md).
>
> ### What's live
>
> Nothing yet. [FILL: a short table of what exists, where, and its state, once something does.]
>
> ### Waiting on people
>
> - None.
>
> ### Open, ours
>
> - None.

## How to work here

- [`../CLAUDE.md`](../CLAUDE.md): rules, accounts, tooling. [`OPERATING_MODEL.md`](OPERATING_MODEL.md): how roles and units work.
- Background agents get **their own worktree** (operating model rule 0).
- [FILL: the commands that build and test this repo, and anything a local run needs.]

## Watch-items for every review

The recurring things a reviewer checks by reading the code, not the summary.

- [FILL: e.g. "paths X and Y stay diff-empty", "the default path is byte-identical".]

## Decisions that will surprise you (read the ADR before changing any of these)

| Thing | Why it is the way it is |
|---|---|
| [FILL: as decisions land] | [link the ADR] |

Ideas recorded but **not** decided: [`3_plan/01-ideas-backlog.md`](3_plan/01-ideas-backlog.md).
Full index: [`README.md`](README.md) · findings: [`8_issues/01-findings-register.md`](8_issues/01-findings-register.md) ·
plan and decision log: [`TRACKER.md`](TRACKER.md)

## The things that cost the most to learn

Project-specific lessons, numbered, newest last. (Generic ones go back to ai-tools' operating model.)

1. [FILL: as they happen.]

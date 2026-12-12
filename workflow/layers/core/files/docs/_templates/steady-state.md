# Running it after the project: the owner's job

> Written before the done plan's last criterion is met. Copy into `docs/3_plan/NN-steady-state-owner.md`. It answers
> "once the project is done, what does a person still have to do, and who?". Delete this blockquote.

**Status:** draft | decided (<owner>, <YYYY-MM-DD>)
**Date:** <YYYY-MM-DD>

## 1. What runs by itself

| What | When | What it does on success / failure | Who hears about a failure |
|---|---|---|---|
| <scheduled job, check, bot> | <cadence> | <…> | <person, list, channel> |

## 2. What a person does

| Task | Cadence | Roughly how long | Runbook |
|---|---|---|---|
| <e.g. approve and watch a rollout> | <every two weeks, or sooner for a security fix> | <…> | `docs/7_operate/<runbook>.md` |

## 3. What's monitored, and what triggers work

- <alarm or check> → <what the owner does when it fires>
- <external trigger, e.g. a new upstream release> → <…>

## 4. Who owns it

| Role | Person | From | Handover done |
|---|---|---|---|
| Primary owner | <name> | <date> | <date, how> |
| Backup / rota | <names, and how turns work> | | |

## 5. Decisions for the owner

1. <e.g. cadence, automation that would make the job smaller, what to retire>

## 6. What doesn't change

- <things people might expect to change, and why they don't>

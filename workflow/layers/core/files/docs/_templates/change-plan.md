# Change plan: <the change, in a few words>

> For a change to live systems that goes out in steps (a rollout, an upgrade, a migration). Copy into
> `docs/6_deploy/NN-<slug>.md`. A plan changes nothing by itself: every step that touches a live system waits for the
> owner's go-ahead naming the account or system. Delete this blockquote.

**Status:** plan only. Nothing has changed yet.
**Date:** <YYYY-MM-DD>
**Owner's decisions needed:** see § 7

## 1. What runs today

<The current state, read live, with the commands. Which accounts, systems and versions; who owns each
(`docs/7_operate/people.md`).>

## 2. Target

<What it will be afterwards, and why that version or setting. Link the evidence (release notes, ADR).>

## 3. Baseline (before step 1)

<The measurements you will compare against after each step, and how you take them. Metrics over inventory: a host
appearing in a list is not the same as it working.>

```bash
<baseline commands>
```

## 4. Steps

| # | Where (account / system) | What | Go-ahead needed from | Notice first? | Soak before next |
|---|---|---|---|---|---|
| 1 | <the least risky place> | <what> | <owner> | <yes: notice to … / no> | <how long, and why> |
| 2 | <…> | | | | |

## 5. Checks after each step

- [ ] <metric or query, and the value that means "fine", compared with the baseline>
- [ ] <the owners' own signal, e.g. their alerts quiet, their jobs finishing>
- [ ] Nothing changed that this step didn't intend (diff of the baseline)

## 6. Stop-gap and rollback

- **If the problem shows up before the fix lands:** <the quick mitigation, and who may apply it.>
- **To stop mid-rollout:** <how, and what state it leaves.>
- **To roll back a step:** <exact steps; what can't be undone.>

## 7. Decisions for the owner

1. <decision, with the options and a recommendation>

## How this was read

<The read-only commands and sources behind §1–3, with dates.>

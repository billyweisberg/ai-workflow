# Recording plan (<YYYY-MM-DD>): DRAFT

> How this project's work gets recorded in the project tracker (Jira, Linear, Plane or another), written once at the
> start (or when the tracker and the repo have drifted apart). Copy into
> `docs/7_operate/status/YYYY-MM-DD-recording-plan.md` and fill it in. The owner reviews it; applying it is a tracker
> change, so it happens only on the owner's yes. After applying, change the title to **APPLIED <date>**, list the keys
> the tracker gave each item, fill in the map in `docs/7_operate/status/README.md`, and leave the plan as the record.
> Everything here is read outside the repo: plain language, no internal codes except next to a link. Delete this
> blockquote.

**Top item:** <the epic, project or parent item, with its key or name, or "new: <title>" (creating one is the owner's
call)> · **Above it:** <the initiative or larger goal it sits under, if any> · **Assigned to:** <name> · **Repo:**
<link>

**How it's framed:** <what the reader should take this work to be, e.g. "proposals for the teams to decide on", not
"the official plan", if that matters. The titles follow it.>

## 1. Existing items

What is already in the tracker for this work, and what happens to each. Close superseded work with a comment that says
why and points to where the work continues: use the tracker's cancelled state or "won't do" resolution (the tracker's
page says which); with neither, close it as done with "closed as superseded (won't do)".

| key | summary | → | one-line comment |
|---|---|---|---|
| <key> | <summary> | <done / superseded / keep> | <the comment> |

## 2. New items

One item per milestone a manager would want to see, in order. No per-PR items: TRACKER holds the detail.

### S1: <title>: <not started / in progress / done>

> **What it delivers.** <two or three sentences, in the reader's terms.>
>
> **Acceptance criteria:** ☐ <checkable result> ☐ <checkable result>
>
> **Dates:** <start – end, or target>. **Evidence:** <links: PRs, docs, dashboards>

**Closing comment** (if already done): "<Done <date>. <the result in one or two sentences>.>"

**Sub-items** (only for milestones under this item that a manager would track): <title: status>

## 3. The weekly status

Which items get the Friday comment (each one in progress: done since last week, next, blockers), who the note goes to,
and who reads it. These go in the Settings table of `docs/7_operate/status/README.md`.

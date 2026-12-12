# Jira recording plan (<YYYY-MM-DD>): DRAFT

> How this project's work gets recorded in Jira, written once at the start (or when Jira and the repo have drifted
> apart). Copy into `docs/7_operate/jira/YYYY-MM-DD-jira-recording-plan.md` and fill it in. The owner reviews it;
> applying it is a Jira change, so it happens only on the owner's yes. After applying, change the title to
> **APPLIED <date>**, list the keys Jira gave each story, fill in the map in `docs/7_operate/jira/README.md`, and leave
> the plan as the record. Everything here is read outside the repo: plain language, no internal codes except next to a
> link. Delete this blockquote.

**Epic:** <key and title, or "new: <title>" (creating an epic is the owner's call)> · **Parent:** <the initiative
the epic sits under, if any> · **Assigned to:** <name> · **Repo:** <link>

**How it's framed:** <what the reader should take this work to be, e.g. "proposals for the teams to decide on", not
"the official plan", if that matters. The epic and story titles follow it.>

## 1. Existing issues

What is already in Jira for this work, and what happens to each. Close superseded work with a comment that says why and
points to where the work continues; if the workflow has no "Won't Do", close it as Done with "closed as superseded
(won't do)".

| key | summary | → | one-line comment |
|---|---|---|---|
| <key> | <summary> | <Done / superseded / keep> | <the comment> |

## 2. New stories

One story per milestone a manager would want to see, in order. No per-PR tickets: TRACKER holds the detail.

### S1: <title>: <To Do / In Progress / Done>

> **What it delivers.** <two or three sentences, in the reader's terms.>
>
> **Acceptance criteria:** ☐ <checkable result> ☐ <checkable result>
>
> **Dates:** <start – end, or target>. **Evidence:** <links: PRs, docs, dashboards>

**Closing comment** (if already done): "<Done <date>. <the result in one or two sentences>.>"

**Sub-tasks** (only for milestones under this story that a manager would track): <title: status>

## 3. The weekly status

Which stories get the Friday comment (each In Progress one: done since last week, next, blockers), who the note goes to,
and who reads it. These go in the Settings table of `docs/7_operate/jira/README.md`.

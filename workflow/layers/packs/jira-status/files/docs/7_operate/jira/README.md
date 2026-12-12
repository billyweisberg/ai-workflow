# Jira: where this project is recorded, and the Friday status routine

Set up {{DATE}}. TRACKER stays the detailed record; Jira holds **milestones only**, no per-PR tickets. The routine below is
run with the [`friday-status` skill](../../../.claude/skills/friday-status/SKILL.md); this page is its settings and map,
and the same routine for a person. Where this page and the skill differ, this page wins: it is tuned to this project.

## Settings

| setting | value |
|---|---|
| Status day | Friday |
| Epic (the note's one link) | [FILL: key, title and link] |
| Jira project and its workflow states | [FILL: e.g. "ABC: Backlog, In Progress, Done (no Won't Do)"] |
| Assigned to | [FILL] |
| Note goes to (this note only) | [FILL: Slack channel or person; {{OWNER}} posts it. An organisation block below may name the usual place] |
| Who reads it, and how | [FILL: e.g. "my manager, who matches bullets to Jira by key alone"; an organisation block below may say] |
| Note title | {{PROJECT_NAME}}: weekly status (date) |

If the note covers more than one Jira tree (say this epic and an initiative with epics of its own), add a row after
the Epic row for each other tree: `| Tree (another link in the note) | [KEY "title"](link) |`. The note then ends with
one link per tree, in this order, and keys under any of the trees go on the map. With no Tree row, the note has one
link: the epic.

## The map: Jira key ↔ this repo

| key | story | status ({{DATE}}) | where the detail lives |
|---|---|---|---|
| [FILL] | [FILL] | [FILL] | [FILL: TRACKER units, decision records, docs] |

Sub-tasks go on their own rows, marked `↳`. **When a new TRACKER unit starts, add its Jira key here.** Create a sub-task
only for a milestone a manager would want to see. Never invent a key: work with no key gets one only if {{OWNER}} says
to create it (a new issue is a Jira change). The first stories come from a recording plan
(`docs/_templates/jira-recording-plan.md`), applied once and kept next to this page.

## Friday status routine

1. **Check first, read-only.** Find the last watermark in `docs/PROJECT_STATE.md` ("Friday status <date>"). Read
   everything since then in `PROJECT_STATE.md` and TRACKER's decision log. Confirm any live claim against the system
   itself, not our notes. If weeks were missed, cover the whole stretch and say so in the Jira comments.
2. **Draft the Jira changes**, on the map's keys only (this epic's, and any other tree's in Settings):
   - a story or sub-task whose acceptance criteria are all met → **Done**, with a one-line closing comment (date and
     result);
   - each **In Progress** story → one short comment: done since last week, next, blockers;
   - tick the acceptance-criteria checkboxes in the description that became true;
   - dropped work → Done with "closed as superseded (won't do)" and why, if the workflow has no "Won't Do".
3. **Apply them on {{OWNER}}'s yes.** Jira comments are notes {{OWNER}} sends (`CLAUDE.md`), so show the list first and
   apply it only after {{OWNER}} says yes for this run, or as an active entry in
   `docs/7_operate/standing-approvals.md` allows. Creating, reassigning or moving issues needs its own yes.
4. **Draft the status note** in this shape:
   - a title line, then three sections in this order: **Done this week**, **Next week**, **Waiting on** (a bullet
     "None" when a section is empty);
   - **every bullet starts with its Jira key(s) and a colon** (`ABC-12: …`, `ABC-12, ABC-13: …`). The reader matches
     bullets to tickets by key alone, so never leave a bullet without one, and never invent one;
   - **exactly one link**, to the epic, on the last line (one link per tree, in Settings order, if Settings lists
     more than one: each on its own line, as the last lines);
   - results and what people will notice, not the story of how we got there; no internal codes; in {{OWNER}}'s voice
     ("I", not "we").
5. **Check it.** Save the draft to a file outside the repo, then run both:
   `python3 .claude/skills/friday-status/scripts/check_status_note.py <file>` (the shape) and
   `python3 scripts/plain_language_scan.py --text <file>` (plain language: nothing to fix).
6. **{{OWNER}} posts it.** Never send it yourself.
7. **Watermark** in a docs PR: one line in `PROJECT_STATE.md`, "**Friday status YYYY-MM-DD:** <keys closed, keys
   commented>; note drafted for {{OWNER}} to post. Next Friday: <date>." Update the map's status column and its date.

{{SLOT_JIRA_ORG}}
### Example (the shape, with made-up keys)

```
*{{PROJECT_NAME}}: weekly status (Jan 9)*

*Done this week*
• ABC-12: first two services moved to the new platform; both checked, users saw no change
• ABC-13, ABC-14: rollback plan written and rehearsed on a test copy

*Next week*
• ABC-15: move the remaining three services, one a day, each checked before the next

*Waiting on*
• ABC-15: a maintenance window from the payments team

Jira: https://example.atlassian.net/browse/ABC-1
```

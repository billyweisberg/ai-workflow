# Status: where this project is recorded, and the Friday status routine

Set up {{DATE}}. TRACKER stays the detailed record; the project tracker (Jira, Linear, Plane or another) holds
**milestones only**, no per-PR items. The routine below is run with the
[`friday-status` skill](../../../.claude/skills/friday-status/SKILL.md); this page is its settings and map, and the same
routine for a person. Where this page and the skill differ, this page wins: it is tuned to this project.

The tracker's own page, next to this one, says how Claude reads and changes it, what its states are called, and what a
link to one item looks like. The Settings table below links to it. With no such page, add a short section here that
says the same.

## Settings

| setting | value |
|---|---|
| Status day | Friday |
{{SLOT_STATUS_TRACKER_ROWS}}
| Top item (the note's one link) | [FILL: the epic, project or parent item the work sits under: its key or name, and its full link] |
| Where the items live | [FILL: e.g. "ABC project: Backlog, In Progress, Done" or "Platform team, Website relaunch project"] |
| Assigned to | [FILL] |
| Note goes to (this note only) | [FILL: Slack channel, person, or the tracker's own status update; {{OWNER}} posts it. An organisation block may name the usual place] |
| Who reads it, and how | [FILL: e.g. "my manager, who matches bullets to the tracker by key alone"; an organisation block may say] |
| Note title | {{PROJECT_NAME}}: weekly status (date) |

The note's last line is the top item's link, exactly as written in the row above. If the note covers more than one
tree of work (say this epic and an initiative with epics of its own), add a row after the top item for each other tree:
`| Tree (another link in the note) | [KEY "title"](link) |`. The note then ends with one link per tree, in this order,
and keys under any of the trees go on the map. With no Tree row, the note has one link: the top item.

## The map: tracker key ↔ this repo

| key | item | status ({{DATE}}) | where the detail lives |
|---|---|---|---|
| [FILL] | [FILL] | [FILL] | [FILL: TRACKER units, decision records, docs] |

Sub-items go on their own rows, marked `↳`. **When a new TRACKER unit starts, add its tracker key here.** Create a
sub-item only for a milestone a manager would want to see. Never invent a key: work with no key gets one only if
{{OWNER}} says to create it (a new item is a tracker change). The first items come from a recording plan
(`docs/_templates/status-recording-plan.md`), applied once and kept next to this page.

## Friday status routine

1. **Check first, read-only.** Find the last watermark in `docs/PROJECT_STATE.md` ("Friday status <date>"). Read
   everything since then in `PROJECT_STATE.md` and TRACKER's decision log. Confirm any live claim against the system
   itself, not our notes. If weeks were missed, cover the whole stretch and say so in the tracker comments.
2. **Draft the tracker changes**, on the map's keys only (the top item's, and any other tree's in Settings):
   - an item whose acceptance criteria are all met → its **done** state, with a one-line closing comment (date and
     result);
   - each item **in progress** → one short comment: done since last week, next, blockers;
   - tick the acceptance-criteria checkboxes in the description that became true;
   - dropped work → the tracker's **cancelled** state or "won't do" resolution, with a comment saying why. The
     tracker's page says which one; if it has neither, close it as done with "closed as superseded (won't do)".
3. **Apply them on {{OWNER}}'s yes.** Tracker comments are notes {{OWNER}} sends (`CLAUDE.md`), so show the list first
   and apply it only after {{OWNER}} says yes for this run, or as an active entry in
   `docs/7_operate/standing-approvals.md` allows. Creating, reassigning or moving items needs its own yes.
4. **Draft the status note** in this shape:
   - a title line, then three sections in this order: **Done this week**, **Next week**, **Waiting on** (a bullet
     "None" when a section is empty);
   - **every bullet starts with its tracker key(s) and a colon** (`ABC-12: …`, `ABC-12, ABC-13: …`). The reader matches
     bullets to items by key alone, so never leave a bullet without one, and never invent one;
   - **exactly one link**, the top item's, on the last line (one link per tree, in Settings order, if Settings lists
     more than one: each on its own line, as the last lines);
   - results and what people will notice, not the story of how we got there; no internal codes; in {{OWNER}}'s voice
     ("I", not "we").
5. **Check it.** Save the draft to a file outside the repo, then run both:
   `python3 .claude/skills/friday-status/scripts/check_status_note.py <file>` (the shape) and
   `python3 scripts/plain_language_scan.py --text <file>` (plain language: nothing to fix).
6. **{{OWNER}} posts it.** Never send it yourself. If the tracker has its own weekly update (the tracker's page says),
   the note can be posted there too, by {{OWNER}}.
7. **Watermark** in a docs PR: one line in `PROJECT_STATE.md`, "**Friday status YYYY-MM-DD:** <keys closed, keys
   commented>; note drafted for {{OWNER}} to post. Next Friday: <date>." Update the map's status column and its date.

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

Tracker: https://tracker.example.com/browse/ABC-1
```

---
name: friday-status
description: Run the Friday status routine - read what moved since the last watermark, draft the tracker updates (Jira, Linear, Plane or another) for the map's keys (apply them only on the owner's yes), draft the weekly status note in its fixed shape (three sections, a tracker key on every bullet, the top item's link last, or one link per tree if Settings lists more), check its shape and scan it, and watermark PROJECT_STATE. Use when asked for the Friday status, the weekly status, a status note, or a Jira, Linear or Plane update for this project.
---

# Friday status

**Last verified:** not yet run in this repo (installed by ai-workflow {{DATE}}). The checker's offline tests pass
(`scripts/test_check_status_note.py`).
Update this line after the first real run here: the date, and what was and wasn't exercised (tracker writes, the note).

The settings, the map and the routine for a person are in
[`docs/7_operate/status/README.md`](../../../docs/7_operate/status/README.md). Where that page differs from this one, the
page wins: it is tuned to this project. The tracker's own page next to it (linked from Settings) says how to read and
change the tracker, its states, and its link format.

## Rules

- **{{OWNER}} posts the note.** Never send it, in Slack, in the tracker's own updates, or anywhere else.
- **Tracker changes are notes {{OWNER}} sends.** Show the list of changes first; apply it only on {{OWNER}}'s yes for
  this run, or as an active entry in `docs/7_operate/standing-approvals.md` allows. Only the map's keys (the top
  item's, and any other tree's in Settings). Creating, reassigning or moving an item needs its own yes.
- **Never invent a key.** A bullet with no key means the map is missing one: ask.
- **Read-only until the yes.** Steps 1–2 and 4–5 change nothing outside a scratch file. Where the tracker offers a
  read-only connection, use it for those steps.

## Steps

1. **Settings.** Read the Settings table and the map in `docs/7_operate/status/README.md`, and the tracker's page it
   links to. Anything still to fill (top item, where the items live, who gets the note, who reads it): ask {{OWNER}},
   and fill it in with the watermark PR. If the session has no tools for the tracker, say so and stop: the tracker's
   page says how to connect.
2. **What moved.** Find the last "Friday status <date>" watermark in `docs/PROJECT_STATE.md`. Read the CURRENT STATUS
   block and TRACKER's decision log since then; read the items on the map with the session's tracker tools (status,
   description checkboxes, last comment). Confirm any live claim against the system itself. If weeks were missed,
   cover the whole stretch and say so.
3. **Tracker changes**, as a list for {{OWNER}}: each key, the change (done with a one-line closing comment; a comment
   on each item in progress: done since last week, next, blockers; which acceptance-criteria boxes to tick; dropped
   work moved to the tracker's cancelled state or "won't do" resolution, with why), and the exact comment text. Apply
   on the yes, then re-read each item to confirm it landed.
4. **The note.** Write it to a file in the scratchpad (never in the repo), in the page's shape: a title line, then
   **Done this week**, **Next week**, **Waiting on** in that order; every bullet starts with its key(s) and a colon; a
   bullet "None" for an empty section; exactly one link, the top item's link as Settings writes it, on the last line
   (if Settings has Tree rows, one link per tree, in Settings order, each on its own line, as the last lines); results
   only, in {{OWNER}}'s voice.
5. **Check it.** Both must pass; fix the draft, not the check:

   ```bash
   python3 .claude/skills/friday-status/scripts/check_status_note.py <file>
   python3 scripts/plain_language_scan.py --text <file>
   ```

   The checker reads the top item, any Tree rows, their links and the allowed keys from the page (`--map`, `--epic
   KEY,KEY` and `--keys` override it, for a repo laid out differently). It checks the shape only; read the note as its
   reader would.
6. **Hand it over.** Show {{OWNER}} the note as it will be posted, the tracker changes applied (or waiting for the
   yes), and anything unconfirmed.
7. **Watermark** in a docs PR: "**Friday status YYYY-MM-DD:** <keys closed, keys commented>; note drafted for
   {{OWNER}} to post. Next Friday: <date>." in `docs/PROJECT_STATE.md`; the map's status column and its date; any
   Settings filled in.

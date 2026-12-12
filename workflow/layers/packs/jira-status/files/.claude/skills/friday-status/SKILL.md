---
name: friday-status
description: Run the Friday status routine - read what moved since the last watermark, draft the Jira updates for the epic's keys (apply them only on the owner's yes), draft the weekly status note in its fixed shape (three sections, a Jira key on every bullet, one link to the epic, or one per Jira tree if Settings lists more), check its shape and scan it, and watermark PROJECT_STATE. Use when asked for the Friday status, the weekly status, a status note or a Jira update for this project.
---

# Friday status

**Last verified:** not yet run in this repo (installed by ai-tools {{DATE}}). The checker's offline tests pass
(`scripts/test_check_status_note.py`). The routine is generalised from one a project has run every Friday since 2026-10-02.
Update this line after the first real run here: the date, and what was and wasn't exercised (Jira writes, the note).

The settings, the Jira map and the routine for a person are in
[`docs/7_operate/jira/README.md`](../../../docs/7_operate/jira/README.md). Where that page differs from this one, the
page wins: it is tuned to this project.

## Rules

- **{{OWNER}} posts the note.** Never send it, in Slack or anywhere else.
- **Jira changes are notes {{OWNER}} sends.** Show the list of changes first; apply it only on {{OWNER}}'s yes for this
  run, or as an active entry in `docs/7_operate/standing-approvals.md` allows. Only the map's keys (the epic's, and
  any other tree's in Settings). Creating, reassigning or moving an issue needs its own yes.
- **Never invent a Jira key.** A bullet with no key means the map is missing one: ask.
- **Read-only until the yes.** Steps 1–2 and 4–5 change nothing outside a scratch file.

## Steps

1. **Settings.** Read the Settings table and the map in `docs/7_operate/jira/README.md`. Anything still to fill (epic,
   project, who gets the note, who reads it): ask {{OWNER}}, and fill it in with the watermark PR. If the page has no
   Settings table (installed before ai-tools workflow 0.7.0), ask for the same values and add the table.
2. **What moved.** Find the last "Friday status <date>" watermark in `docs/PROJECT_STATE.md`. Read the CURRENT STATUS
   block and TRACKER's decision log since then; read the Jira issues on the map with the session's Jira tools (status,
   description checkboxes, last comment). Confirm any live claim against the system itself. If weeks were missed,
   cover the whole stretch and say so.
3. **Jira changes**, as a list for {{OWNER}}: each key, the change (Done with a one-line closing comment; a comment on
   each In Progress story: done since last week, next, blockers; which acceptance-criteria boxes to tick; dropped work
   closed as "superseded (won't do)" with why, if the workflow has no Won't Do), and the exact comment text. Apply on
   the yes, then re-read each issue to confirm it landed.
4. **The note.** Write it to a file in the scratchpad (never in the repo), in the README's shape: a title line, then
   **Done this week**, **Next week**, **Waiting on** in that order; every bullet starts with its key(s) and a colon; a
   bullet "None" for an empty section; exactly one link, to the epic, on the last line (if Settings has Tree rows, one
   link per tree, in Settings order, each on its own line, as the last lines); results only, in {{OWNER}}'s voice.
5. **Check it.** Both must pass; fix the draft, not the check:

   ```bash
   python3 .claude/skills/friday-status/scripts/check_status_note.py <file>
   python3 scripts/plain_language_scan.py --text <file>
   ```

   The checker reads the epic, any Tree rows and the allowed keys from the README (`--epic KEY,KEY` and `--keys`
   override it, for a repo laid out differently). It checks the shape only; read the note as its reader would.
6. **Hand it over.** Show {{OWNER}} the note as it will be posted, the Jira changes applied (or waiting for the yes),
   and anything unconfirmed.
7. **Watermark** in a docs PR: "**Friday status YYYY-MM-DD:** <keys closed, keys commented>; note drafted for
   {{OWNER}} to post. Next Friday: <date>." in `docs/PROJECT_STATE.md`; the map's status column and its date; any
   Settings filled in.

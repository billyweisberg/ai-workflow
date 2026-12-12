# People: who owns what, who reviews, who hears about what

**Status:** running record
**Date:** {{DATE}}

The process facts about people that a session or a teammate needs. Keep it here, not in Claude's memory, so anyone can
find it. Record each fact with the date and who said it; when it changes, edit the row and say so in the TRACKER
decision log. Personal context that isn't a process rule can stay in memory.

## Owners of systems this project touches

| System | Owner (person / team) | How to reach them | Said by, date | Notes |
|---|---|---|---|---|
| [FILL] | [FILL] | [FILL: channel, handle] | [FILL] | [FILL: e.g. "on leave until …", "hung jobs: check before any change"] |

## Reviewers per repo

| Repo | Request review from | Fallback when busy | Never request | Said by, date |
|---|---|---|---|---|
| this repo | {{OWNER}} | | | |
| [FILL: other repo] | [FILL] | [FILL] | [FILL] | [FILL] |

Before pushing to a PR someone has already approved, tell {{OWNER}}.

## Who gets told about what

| Change | Tell | When | How | Said by, date |
|---|---|---|---|---|
| [FILL: e.g. a change on a shared cluster] | [FILL] | [FILL: e.g. before the change, qa and prod only] | [FILL: a notice from `_templates/notice.md`] | [FILL] |

{{OWNER}} sends every note (see `CLAUDE.md`); this page says who it goes to.

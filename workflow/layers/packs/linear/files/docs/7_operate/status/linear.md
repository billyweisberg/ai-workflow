# Linear: how this project's tracker works

Set up {{DATE}}. The [status page](README.md) holds the settings, the map and the Friday routine; this page is what is
particular to Linear. The facts below come from Linear's own pages as of 2026-12-12. Plans and tools change, so
recheck any you rely on and correct this page.

## Connecting Claude

- **Linear's MCP server**, listed in Claude's connector directory as "Linear":
  `claude mcp add --transport http linear-server https://mcp.linear.app/mcp`, then `/mcp` in a session to sign in. It
  acts as the person who signs in.
- **A read-only server** is at `https://mcp.linear.app/mcp/readonly`. It is enough for routine steps 1, 2, 4 and 5.
  A team that wants Claude never to write can connect only this one and make the step 3 changes by hand.
- Sign-ins must be renewed within 25 days, and each workspace signs in on its own.
- **Without the MCP server:** the GraphQL API at `https://api.linear.app/graphql`, with a personal API key. A key can be
  limited to reading, or to creating comments, and to chosen teams. Never put a key in the repo.

## Linear's terms

| On the status page | In Linear |
|---|---|
| Top item | a project (or a parent issue). A project's link has no issue key: write its full link in Settings, and the note must end with that same link |
| Items on the map | the issues in the project; sub-issues marked `↳` |
| Key | the issue ID, `ENG-123`: the team's identifier and a number. Moving an issue to another team gives it a new ID (the old link redirects); update the map |
| Done | a state of the Completed type (by default "Done") |
| Cancelled | a state of the Canceled type (by default "Canceled") |
| Link to one item | `https://linear.app/<workspace>/issue/ENG-123/<title>`; a project's link is the address of its page |

## Reading and changing it

- The MCP server's tools include listing and reading issues, projects and cycles, updating an issue (its state, among
  other fields), and adding comments. The exact list changes; ask the session what tools it has.
- Linear's own weekly project updates have no MCP tool as of 2026-12-12: post those in Linear.

## Linear's own weekly update

A Linear project has updates: a health flag (On track, At risk, Off track) and a short text, with reminders on a weekly
schedule, gathered in a weekly digest called Pulse. If the team reads those, {{OWNER}} can post the Friday note as the
project's update, with its health: say so in the status page's "Note goes to" row.

## Plan limits worth knowing

The Free plan has unlimited members, 2 teams and 250 issues in all; past that, no new issues can be made until the
plan changes. A workspace's data region (US or EU) is chosen when it is created.

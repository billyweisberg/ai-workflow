# Jira: how this project's tracker works

Set up {{DATE}}. The [status page](README.md) holds the settings, the map and the Friday routine; this page is what is
particular to Jira. The facts below come from Atlassian's own pages as of 2026-12-12. Plans and tools change, so
recheck any you rely on and correct this page.

## Connecting Claude

- **Atlassian's MCP server**, listed in Claude's connector directory as "Atlassian":
  `claude mcp add --transport http atlassian https://mcp.atlassian.com/v2/mcp`, then `/mcp` in a session to sign in.
  It acts as the person who signs in, with their Jira permissions.
- **A Jira site admin controls it** under Admin → Connectors: reading, writing and search can each be turned on or off.
  Reading is enough for routine steps 1, 2, 4 and 5; writing is only for step 3, on {{OWNER}}'s yes.
- **Which plans have it:** Atlassian's pricing page lists the MCP server on paid plans, while other Atlassian pages
  say every Cloud plan. Check this site's.
- **Without the MCP server:** the REST API at `https://<site>.atlassian.net/rest/api/3/`, signed in with an email and
  an API token. Tokens expire (after a year by default). Never put a token in the repo.

## Jira's terms

| On the status page | In Jira |
|---|---|
| Top item | an epic. The default levels are epic, then story, task or bug, then sub-task |
| Items on the map | the stories and tasks under the epic; sub-tasks marked `↳` |
| Key | the work item key, `ABC-123`: the space's key and a number. Moving an item to another space gives it a new key (the old link redirects); update the map |
| Done | a status in the Done category, usually with the resolution "Done" |
| Cancelled | the resolution "Won't do", if the workflow offers it; if not, close it as Done with "closed as superseded (won't do)" |
| Link to one item | `https://<site>.atlassian.net/browse/ABC-123`. Write the top item's link in Settings exactly like this |

Atlassian now calls projects "spaces" and issues "work items"; the older names still appear in menus and the API.

## Reading and changing it

- Find items with a JQL search, for example `parent = ABC-1` for the epic's children.
- Status moves by a transition (the MCP tool `transitionJiraIssue`). Comments use `addOrEditJiraIssueComment`, and
  other fields `editJiraIssue`.
- Descriptions and comments are rich text. Tick acceptance-criteria boxes by editing the description, then read the
  item back to check it landed.

## Jira's own weekly update

Atlassian's Projects app (in Atlassian Home) asks a project's owner for an update every Friday and sends followers a
digest on Monday. If the team uses it, {{OWNER}} can post the Friday note there too: say so in the status page's "Note
goes to" row.

## Plan limits worth knowing

The Free plan has up to 10 users, 2 GB of storage, and no user roles or permissions. Levels above the epic (such as
initiatives) need Premium.

{{SLOT_JIRA_ORG}}

# Plane: how this project's tracker works

Set up {{DATE}}. The [status page](README.md) holds the settings, the map and the Friday routine; this page is what is
particular to Plane, on Plane Cloud or a self-hosted Plane. The facts below come from Plane's own pages and code as of
2026-12-12. Plans and tools change, so recheck any you rely on and correct this page.

## Connecting Claude

- **Plane Cloud:** Plane's hosted MCP server, `claude mcp add --transport http plane https://mcp.plane.so/http/mcp`,
  then `/mcp` in a session to sign in. It acts as the person who signs in. It is not in Claude's connector directory;
  this is Plane's own server.
- **Self-hosted Plane:** the hosted server can't reach it, so run Plane's MCP server on the laptop:

  ```bash
  claude mcp add --transport stdio plane --env PLANE_API_KEY=<key> --env PLANE_WORKSPACE_SLUG=<workspace> \
    --env PLANE_BASE_URL=https://<your Plane> -- uvx plane-mcp-server stdio
  ```

  Keep it at the default (local) scope so the key stays in your own Claude settings, never in the repo's `.mcp.json`.
- **API keys carry the full permissions of the person who made them;** Plane has no read-only key. So the rule that
  Claude changes Plane only on {{OWNER}}'s yes (routine step 3) is the only guard.
- **Without the MCP server:** the REST API at `https://api.plane.so/api/v1/` (self-hosted: your own address), with the
  key in an `X-API-Key` header, 60 requests a minute.

## Plane's terms

| On the status page | In Plane |
|---|---|
| Top item | on the Free plan, a parent work item (epics need a paid plan). A module also works: write its full link in Settings, and the note must end with that same link |
| Items on the map | the parent's sub-work items; deeper levels marked `↳` |
| Key | the work item ID, `WEB-123`: the project's identifier and a number |
| Done | a state in the "completed" group |
| Cancelled | a state in the "cancelled" group |
| Link to one item | `https://app.plane.so/<workspace>/browse/WEB-123/` (self-hosted: your own address) |

Each project sets its own states; the group a state belongs to is what counts.

## Reading and changing it

- The MCP server's `workitem` tool reads one item by its ID (`retrieve_by_identifier`) and lists items with a filter,
  for example `state__group = "started"`. Comments use `workitem_comment`.
- A state change sets the item's state by its ID: list the project's states with the `state` tool first.

## Plane's own weekly update

Plane's "Updates" feature is on paid plans only. On the Free plan, the Friday note goes wherever the status page's
"Note goes to" row says.

## Plan limits worth knowing

The Free plan has up to 12 users, and no epics, work item types, or GitHub or Slack integration. The self-hosted
Community edition is open source and matches the Free plan.

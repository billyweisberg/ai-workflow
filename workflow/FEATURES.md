# What the workflow template sets up

**Version:** workflow 0.14.0 (items 39–48 added in 0.2.0, 49–56 in 0.3.0, 57 in 0.4.0, 58–59 in 0.5.0; § How a repo gets it in 0.6.0; 60–63 and `configure.py add` in 0.7.0; `add --core` and `--claude-rules` in 0.8.0; `sync` in 0.10.0; the `status` pack and 65–67 in 0.13.0; 68–72 in 0.14.0)

Every element `configure.py new` puts in a target repo, plus the ones it deliberately doesn't. Paths are in the
**target** repo.

- **Layer:** `core` (always installed) or the pack or overlay that adds it (`--packs aws,jira,tester`, `--overlay exampleco`).
- **Kind:** *managed* means the workflow's own file, which a future `sync` may update; *seeded* means written once,
  then the project's.

## 1. Rules and guidance for sessions

| # | Element | What it is | Files | Layer · kind |
|---|---|---|---|---|
| 1 | **CLAUDE.md** | The repo's rules file, read by every session. The project section has `[FILL]` slots: what the repo is, vision, numbered project rules, related repos. A managed block holds the generic rules (2–5 below). | `CLAUDE.md` | core · seeded, with a managed block |
| 2 | **Working agreements** | Verify by reading or running; report faithfully; mark provenance; ask, don't simplify below spec; cite evidence; scale ceremony to the change; no live change without a go-ahead naming the account or system (except standing approvals, item 40); **the owner sends every note** (item 41); process rules live in the repo, not memory. | in `CLAUDE.md` managed block | core · managed |
| 3 | **Plain-language rule** | How to write anything read outside the repo: lead with the answer (one ask, by when); 7th–8th grade words, no jargon, verbs not noun forms, concrete; sentences under 20 words, paragraphs under 4, active voice, no filler or machine-sounding words; no bare internal codes, links with real descriptions; PR bodies, 1–3 line comments, "I" in notes, no security details; check before posting. Rewritten in 0.9.0 from the owner's writing style (D42). Formerly "rule 22". | in `CLAUDE.md` managed block | core · managed |
| 4 | **Shell rule** | zsh doesn't word-split; loops go in bash script files; `pipefail` with `tee`; prefer tested Python for gates. | in `CLAUDE.md` managed block | core · managed |
| 5 | **How work moves / skills summary** | The short form of the operating model, plus "never commit a secret". In 0.14.0: review findings are written down when they arrive; the state is updated at every merge, not at handoff; an Architect hands off only through the `architect-handoff` skill (item 68). | in `CLAUDE.md` managed block | core · managed |
| 6 | **Operating model** | Roles (Architect, Builder, Researcher, optional Tester); who decides; model tiering by tier with one dated line; sessions and background agents (**rule 0: own worktree**); the per-unit rhythm; the handoff types; git and **merge authority**; review; **keeping the status block to ~40 lines**; principles, including generic lessons that cost real projects the most to learn. | `docs/OPERATING_MODEL.md` | core · managed |
| 7 | **Review checklist** | The Architect's per-PR list: orient, scope fence, run the gate, read the code, oracle-light check, honesty, writing for other people, land it; plus the Tester-PR list. Ends with **Post the review** (item 72). | `docs/REVIEW_CHECKLIST.md` | core · managed |

## 2. State and planning

| # | Element | What it is | Files | Layer · kind |
|---|---|---|---|---|
| 8 | **PROJECT_STATE** | The cold-start file. CURRENT STATUS block (where we are, session handoff link, next step, What's live, Waiting on people, Open), then durable sections: How to work here, Watch-items, **Decisions that will surprise you**, **The things that cost the most to learn**. | `docs/PROJECT_STATE.md` | core · seeded |
| 9 | **PROJECT_STATE history** | Append-only archive that old status blocks move into verbatim. | `docs/PROJECT_STATE-history.md` | core · seeded |
| 10 | **TRACKER** | Finish line, Phase 0 foundations checklist (packs add their own setup rows), phases with a gate per unit, append-only decision log. The Architect ticks on merge. | `docs/TRACKER.md` | core · seeded |
| 11 | **Vision and requirements** | Vision, why now, FR/NFR tables that **cite evidence**, out of scope, open questions (OQ). | `docs/1_vision/01-vision-and-requirements.md` | core · seeded |
| 12 | **Ideas backlog** | Recorded-but-not-decided ideas, outside the finish line. | `docs/3_plan/01-ideas-backlog.md` | core · seeded |
| 13 | **Findings register** | `F1`, `F2` … with evidence, severity, status. Says other teams' security exposures go to the owner directly, not here. | `docs/8_issues/01-findings-register.md` | core · seeded |
| 70 | **Design queue, follow-ups, not ours** | Three running lists: design questions waiting for a decision (marked text or decision, and whether they block), review notes not fixed in their PR, and risks in things other teams own. Each line cites its PR (0.14.0). | `docs/8_issues/design-queue.md`, `follow-ups.md`, `not-ours.md` | core · seeded |

## 3. Docs layout and conventions

| # | Element | What it is | Files | Layer · kind |
|---|---|---|---|---|
| 14 | **Docs tree** | Numbered artifact folders by stage and underscore machinery folders. | `docs/0_research/` … `docs/8_issues/`, `docs/2_design/adr/`, `docs/_handoffs/`, `docs/_templates/` (`.gitkeep` where empty; `7_operate/` holds items 39–40) | core · managed |
| 15 | **Docs index and conventions** | The table of what lives where (packs add rows), and the conventions: numbered files, `Status:`/`Date:` headers, IDs for anything cited, claims cite evidence, operators can find everything, a plain-language explainer for other teams once needed. | `docs/README.md` | core · seeded |
| 16 | **Plain-language explainer** | A *convention*, not a file: `docs/how-<thing>-works.md`, linked from other teams' repos. Written when someone outside needs it. | — | core (convention) |
| 17 | **Operator runbooks** | A *convention*: every operator command gets a runbook entry under `docs/7_operate/` in the same unit. | — | core (convention) |

## 4. Decisions and handoffs

| # | Element | What it is | Files | Layer · kind |
|---|---|---|---|---|
| 18 | **ADRs** | One decision per file: context, options table, decision, consequences, revisit-when. | folder `docs/2_design/adr/`, template `docs/_templates/adr.md` | core · managed |
| 19 | **Handoffs are kept** | Every filled-in handoff stays in `docs/_handoffs/` after merge. | `docs/_handoffs/` | core |
| 20 | **Builder handoff** | CONTEXT, READ FIRST (with the authority to port from, word for word), DO THIS ONLY, **EVIDENCE (pasted output)**, GATE (with invariants and an independent cross-check when there is no external ground truth), SCOPE FENCE, DISCIPLINE (report marginal or unverified results too; the plain-language gate for cross-repo work; sub-split permission). The PR body is written from the PR template (item 71), every heading filled or `- None` (0.14.0). | `docs/_templates/builder-handoff.md` | core · managed |
| 21 | **Researcher handoff** | One bounded question, sources (with a note on format: documents may need an extractor), honesty mandate (specified / aspirational / absent; search for another copy before giving up; stop at the answer), deliverable shape. | `docs/_templates/researcher-handoff.md` | core · managed |
| 22 | **Architect session handoff** | Where things stand (table with evidence), in flight, waiting on people, next moves ranked (each with its handoff file, what it needs first and whose word it waits for), due by rule, procedures for live steps, decisions made, what worked and traps, how this handoff was prepared (0.14.0), **anything generic to back-port to ai-workflow**. | `docs/_templates/architect-session-handoff.md` | core · managed |
| 23 | **Proposal** | Work for another repo or team, written for them in plain language, scanned before it goes out. | `docs/_templates/proposal.md` | core · managed |
| 24 | **Tester handoff** | A synthetic-testing campaign: grounded expected values, correctness-test vs regression-pin, findings report, under the PR template's headings (0.14.0). | `docs/_templates/tester-handoff.md` | **tester** pack · managed |
| 71 | **PR template** | What changes and why, Evidence, then the seven headings the handoff script reads (Design questions, Not done, Could not check, Known limit, Marginal, Follow-up, Unfixed notes), each with a one-line hint in brackets and `- None`, so a blank heading means checked. A test keeps the template, the settings page and the script on the same headings (0.14.0). | `.github/pull_request_template.md` | core · seeded |
| 72 | **Posting the review** | The review goes on the PR before the merge: a verdict, then **Unfixed notes** and **Design questions**. The Architect logs each in its list, with the PR number (0.14.0). | `docs/REVIEW_CHECKLIST.md` § Post the review; one line in `docs/OPERATING_MODEL.md` | core · managed |

## 5. Scripts and CI

| # | Element | What it is | Files | Layer · kind |
|---|---|---|---|---|
| 25 | **Plain-language scanner** | Checks text for other people. Must fix: internal codes (built-in defaults plus the project's own patterns), filler, words with a simpler form, machine-sounding words. To judge: long sentences and paragraphs, passive voice, noun forms, dash chains, reading grade (`--strict` fails on them). `--text FILE`, `--pr N --repo owner/name` (skips its own files), `--suggest` (lists the repo's code-like words to build the patterns file), `--self-test`. Style checks added in 0.9.0 (D43–D45). | `scripts/plain_language_scan.py` (managed), `scripts/plain_language_patterns.txt` (seeded) | core |
| 26 | **Link checker** | Every relative Markdown link and every full link to this repo on `main` resolves; anchors checked; allowlist with stale-entry warnings; `--self-test`. | `scripts/check-links.py` (managed), `scripts/check-links.allow` (seeded) | core |
| 27 | **Scope fence** | Asserts paths a unit must not touch are diff-empty. | `scripts/scope-check.sh` | core · managed |
| 28 | **CI checks** | Offline, every PR: link self-test + check, scanner self-test, every skill's `test_*.py`. Project jobs go below. | `.github/workflows/checks.yml` | core · managed |
| 29 | **Self-test convention** | Every gate script proves it fails when it should (`--self-test`, run in CI). | (in the scripts and the operating model) | core |
| 64 | **Lint-clean shipped scripts** | Every Python file a layer ships passes ruff E, F, I, B, UP, ARG, SIM at 100 columns for Python 3.9 and 3.12, so a repo with that lint needn't exclude them. Tested here (D46). | every `.py` under `workflow/layers/` | all layers |
| 59 | **`scripts/` as the home for every script** | `scripts/README.md`: the workflow's gate scripts (managed; change them in ai-workflow), the project's own scripts and operator tools (a table to keep), and the rules (stdlib Python, bash only as small files, `--self-test` for gates wired into `checks.yml`, offline tests, `--help`, runbook entries, explicit cloud access, read-only by default). A docs-index row and a `CLAUDE.md` line point to it. | `scripts/README.md` | core · seeded |

## 6. Claude Code setup

| # | Element | What it is | Files | Layer · kind |
|---|---|---|---|---|
| 30 | **Skills convention** | Layout (`SKILL.md`, `scripts/`, `test_*.py`), **`Last verified:` line**, rules first, Python not shell, refuse on surprise, findable without the skill. Core installs one skill, `architect-handoff` (item 68); packs add their own. | `.claude/skills/README.md` | core · managed |
| 68 | **architect-handoff skill** | An Architect session's handoff as seven steps, each with a **Done when** checked by running or reading: nothing runs unseen, every finding is in a file, every decision is written down, the state is verified live, the handoff says how to work, a fresh reviewer reads it cold until the verdict is "ready", the kickoff prompt. Start at about two-thirds of the context. **Last verified** starts as "not yet run in this repo" (0.14.0). | `.claude/skills/architect-handoff/SKILL.md` | core · managed |
| 69 | **Handoff gatherer and its settings** | `handoff_gather.py`: `since` lists the PRs merged or opened since the last handoff or still open; `extract` collects the items under the PR template's headings in bodies, comments and reviews; `diff` exits 1 while any isn't in a list; `inflight` lists unfinished runs (waiting for approval too), open PRs and worktrees. Reads GitHub with `gh`, writes nothing. `--self-test` and 10 offline tests. The settings page says which repos, where the lists, unit status and decision log are, and the headings (0.14.0). | `scripts/handoff_gather.py` and `scripts/test_handoff_gather.py` in the skill (managed), `docs/7_operate/architect-handoff.md` (seeded) | core |
| 31 | **.gitignore** | Ignores `.claude/settings.local.json`, `.claude/worktrees/`, Python caches, `.DS_Store`. | `.gitignore` | core · seeded |
| 32 | **Auto-memory** | **Nothing is written to memory.** The template's rule is that process rules live in the repo; Claude Code's own memory conventions apply as-is. General memory notes were folded into the managed rules (item 2) instead of copied (DEFAULTS D4); facts about people and standing approvals have pages in the repo (items 39–40). | — | — |

## 7. Packs and overlay

| # | Element | What it is | Files | Layer · kind |
|---|---|---|---|---|
| 33 | **Status page and the Friday status routine** | For any project tracker. The status page: a **Settings** table (status day Friday, the tracker (a row its pack adds, linking its page), the top item, where the items live, who gets the note and who reads it, note title), the key ↔ repo map (milestones only, `↳` for sub-items, never invent a key), and the routine: check first since the last watermark (missed weeks covered); draft the tracker changes on the map's keys (done with a dated closing line, a comment on each item in progress, acceptance-criteria ticks, dropped work to the tracker's cancelled state or "won't do"); **apply only on the owner's yes or a standing approval**; the note in a fixed shape (Done this week / Next week / Waiting on, a key on every bullet, the top item's link on the last line, or one per tree when Settings has Tree rows (0.11.0), the owner's voice); shape check and scan; the owner posts it (or in the tracker's own update); watermark. A made-up example note. Also a `CLAUDE.md` "Status reporting" section, a docs-index row and Phase 0 rows 0.s and 0.s2. Was the Jira-only `jira-status` pack until 0.13.0. | `docs/7_operate/status/README.md` | **status** pack · seeded |
| 60 | **friday-status skill** | The routine as a skill: rules first (the owner posts, tracker changes on a yes, no invented keys, read-only until the yes, a read-only connection where the tracker has one), then settings (asks for anything unfilled; stops if the session has no tools for the tracker), what moved, the change list, the note in the scratchpad, both checks, the hand-over and the watermark. **Last verified** starts as "not yet run here". | `.claude/skills/friday-status/SKILL.md` | **status** pack · managed |
| 61 | **Status-note shape check** | `check_status_note.py NOTE`: three sections in order, each with a bullet; every bullet starts with key(s) and a colon, or is "None"; every key on the map or a tree's own key (decision-record codes never count); exactly one link, the top item's, on the last line, or with Tree rows in Settings one link per tree, in order, as the last lines (0.11.0). **When Settings gives a tree's link, the note's link must be that link** (0.13.0), so a Linear project or a Plane module, whose links carry no key, works; with only a key, the link must contain it. Reads the top item (or an older "Epic" row or `**Epic:**` line), Tree rows and keys from the status page; `--map`, `--epic` (comma-separated for several trees) and `--keys` override. 23 offline tests. | `.claude/skills/friday-status/scripts/` | **status** pack · managed |
| 62 | **Recording plan template** | The one-time plan for recording the work in the tracker: the top item, what happens to existing items (superseded work closed with a pointer), one item per manager-visible milestone with What it delivers / acceptance criteria / dates / evidence / closing comment, sub-items only for tracked milestones, the weekly status; what the top item sits under and how the work is framed (0.8.0). Applied on the owner's yes, then marked APPLIED with the keys. | `docs/_templates/status-recording-plan.md` | **status** pack · managed |
| 34 | **AWS accounts and access** | `CLAUDE.md` section: accounts table to fill in, region; how profiles work (granted's `credential_process`; `assume` interactively, **`AWS_PROFILE=<profile>` per command or per loop iteration**, `--profile` equivalent, D7); **no mutation without a go-ahead naming the account**; the traps (`AccessDenied` for a missing role, keep `HOME`/`PATH` in subprocesses, loops in bash files, UTC times). `docs/4_build/01-local-tooling.md`: the profile format, the usage table, re-auth, the account list, every trap including never `granted sso populate` over the real config and auto-reassume. Phase 0 row runs the check script. | `docs/4_build/01-local-tooling.md`; section in `CLAUDE.md` | **aws** pack · seeded |
| 35 | **Organisation cloud setup (example)** | `CLAUDE.md` section from an organisation overlay: the sign-in portal and re-auth command, the profile naming scheme, leave other sessions' profiles alone, the management account holds no workloads, immutable GitHub OIDC subjects (and the `environment:` subject), the tags for new resources, where the private account reference lives. `exampleco` is a made-up one showing the shape. | `CLAUDE.md` (`SLOT_CLAUDE_ACCESS`) | **exampleco** overlay (requires `aws`) |
| 63 | **Organisation Jira (example)** | On the Jira page: the site and issue-link form, the Jira connector (its writes still need the yes), the project's states (no Won't Do: close as superseded), Slack formatting for the note and why every bullet needs its key; where the Friday status note goes and who reads it (that note only). Only with the `jira` pack (0.13.0). | `docs/7_operate/status/jira.md` (`SLOT_JIRA_ORG`) | **exampleco** overlay |
| 65 | **Jira page** | How Claude connects (Atlassian's MCP server: the `claude mcp add` command, the site admin's read and write switches, which plans have it, the REST API and token rule without it); Jira's terms (epic as the top item, keys and what moving an item does, Done and "Won't do", the browse link); reading and changing (JQL, transitions, comments, rich-text descriptions); Atlassian's Friday project update; Free plan limits. The overlay's Jira text goes at its end. Plus a Settings row and Phase 0 row 0.tj. | `docs/7_operate/status/jira.md` | **jira** pack (needs status) · seeded |
| 66 | **Linear page** | How Claude connects (Linear's MCP server, its read-only server, sign-ins renewed within 25 days, the GraphQL API and limited keys without it); Linear's terms (a project or parent issue as the top item, issue IDs and what moving teams does, the Completed and Canceled state types, links); reading and changing (no MCP tool for project updates); Linear's project updates and Pulse; Free plan limits (250 issues). Plus a Settings row and Phase 0 row 0.tl. | `docs/7_operate/status/linear.md` | **linear** pack (needs status) · seeded |
| 67 | **Plane page** | How Claude connects (Plane Cloud's hosted MCP server; a local MCP server for a self-hosted Plane, with the key kept out of the repo; keys with full permissions; the REST API without it); Plane's terms (a parent work item or module as the top item on Free, work item IDs, the completed and cancelled state groups, the browse link); reading and changing (`workitem` and `state` tools); Updates are paid; Free plan limits and the self-hosted Community edition. Plus a Settings row and Phase 0 row 0.tp. | `docs/7_operate/status/plane.md` | **plane** pack (needs status) · seeded |
| 57 | **AWS profile check** | `bash scripts/aws-profile-check.sh` checks every profile in `CLAUDE.md`'s accounts table (one `sts get-caller-identity` each, compared with the table's ID); with names, checks those; `--list` prints every profile in `~/.aws/config` with its account ID and role, without calling AWS. Bash 3.2, keeps the inherited environment. 4 offline tests with a stub `aws`. | `scripts/aws-profile-check.sh` | **aws** pack · managed |
| 36 | **Machine-level AWS setup itself** | **Not touched.** `~/.aws/config`, `~/.granted/config` and `~/.zshrc` are the machine's; the overlay only documents them. | — | — |

## 8. Bookkeeping

| # | Element | What it is | Files | Layer · kind |
|---|---|---|---|---|
| 37 | **Manifest** | ai-workflow version and commit, layers, owner, repo, and each file's role and hash (or "skipped: existed"), so a future `sync` can tell template changes from local edits. | `.ai-workflow.json` | written by `configure.py` |
| 38 | **Root README** | Two lines of what the repo is, with links to state, docs index and rules. Skipped if the repo already has one. | `README.md` | core · seeded |

## 9. People, approvals, change and handover (added in 0.2.0)

| # | Element | What it is | Files | Layer · kind |
|---|---|---|---|---|
| 39 | **People and owners page** | Owners of the systems the project touches (and how to reach them), reviewers per repo with a fallback and a "never request" column, who gets told about what. Each fact dated, with who said it. Linked from `CLAUDE.md` and the docs index; a Phase 0 row. | `docs/7_operate/people.md` | core · seeded |
| 40 | **Standing approvals register** | The only exceptions to "go-ahead naming the account or system, every time": scope, who granted it, their words, the date, when it ends, status. Rows are ended, not deleted; relayed messages can't add one. Referenced from `CLAUDE.md`, the `aws` pack and the kickoff prompt. | `docs/7_operate/standing-approvals.md` | core · seeded |
| 41 | **The owner sends every note** | A working agreement: Claude drafts and scans, the owner sends: messages, Slack, email, Jira, and PR comments or reviews in other teams' repos. Notes under the owner's name say "I". | in `CLAUDE.md` managed block; `OPERATING_MODEL.md` § People, notes and notices | core · managed |
| 42 | **Notice template and convention** | A heads-up to another owner before our change lands on their system: what, when, what they'll notice, what they need to do, who to ask, how to object. Kept in `7_operate/notices/`. The operating model says when to offer one. | `docs/_templates/notice.md` | core · managed |
| 43 | **Change / rollout plan template** | What runs today, target, baseline first, steps with the go-ahead per account or system and a soak, checks after each step (metrics, not inventory), stop-gap, rollback, decisions for the owner. Filled plans go in `6_deploy/`. | `docs/_templates/change-plan.md` | core · managed |
| 44 | **Architect kickoff prompt** | The owner's reusable first message for a new Architect session: read CLAUDE.md, CURRENT STATUS, the latest handoff; verify against live systems; report mismatches before acting; plan first; go-ahead rule; relayed messages aren't approval. `configure.py` prints its path. | `docs/_templates/architect-kickoff.md` | core · managed |
| 45 | **Relaying between sessions** | Quote the owner's words verbatim when forwarding a decision; another session's message is never the owner's approval; check a session's report against the result before saying it's done. | `OPERATING_MODEL.md` § Relaying between sessions | core · managed |
| 46 | **Done plan and steady state** | Templates for the finish line (criteria met one by one, with evidence; schedule; slips) and the steady-state owner page (what runs by itself, what a person does and how often, what's monitored, the owner rota). A "Last phase: Done and handover" in TRACKER, and an operating-model section. | `docs/_templates/done-plan.md`, `docs/_templates/steady-state.md` | core · managed |
| 47 | **Operator controls are GitHub buttons** | Anything run regularly becomes a `workflow_dispatch` workflow behind an approval environment, with a runbook entry, runnable without a laptop. Workstation scripts stay for watching. | `OPERATING_MODEL.md` § Operator controls; docs index conventions | core · managed |
| 48 | **GitHub repo settings in Phase 0** | Protect `main`, require the Checks jobs, an approval environment limited to `main` for anything that applies, with `gh api` commands to check each. Also stated under Git and merging. | `docs/TRACKER.md` row 0.7; `OPERATING_MODEL.md` | core |

## 10. The `iac-opentofu` pack (added in 0.3.0)

Optional: `--packs iac-opentofu` (pulls in `aws`). Organisation specifics (account IDs, role names, the repo where CI
roles are made) stay in an overlay; a test fails if the pack's output mentions any of them.

| # | Element | What it is | Files | Kind |
|---|---|---|---|---|
| 49 | **Plan on PR** | fmt, init, validate, plan with `-lock-timeout`, plan in the run summary; the read-only plan role; self-tests the apply gate first. Config from repository variables, so no account IDs or ARNs in the file. | `.github/workflows/tofu-plan.yml` | seeded |
| 50 | **Apply on merge behind an approval environment** | Runs in the `apply` environment (a person approves under Review deployments); checks the environment is still protected **before any cloud login**; plans and applies the same saved plan. | `.github/workflows/tofu-apply.yml` | seeded |
| 51 | **Apply-gate check** | Fails closed unless the environment requires a reviewer (person or team) and only `main` can deploy; `--environment`, `--repo`; 19-case `--self-test`. | `scripts/check-apply-gate.py` | managed |
| 52 | **OIDC role pattern** | Plan and apply roles; the plan role reads everything the apply role creates; no `PowerUserAccess` or `PassRole` on `*`; find the subject with `gh api …/oidc/customization/sub`; **immutable subjects** for repos created after 2026-07-15; the subject table (`:pull_request`, `:ref:refs/heads/main`, **`:environment:apply`**); a trust-policy shape. | `docs/4_build/02-ci-plan-and-apply.md` | seeded |
| 53 | **git-SHA phantom-diff rule** | The `git_sha` variable with an obvious default; CI sets `TF_VAR_git_sha`; local plans must too. | same doc; `CLAUDE.md` § OpenTofu; both workflows | — |
| 54 | **OpenTofu rules in CLAUDE.md** | Plan on PR / apply on merge, fmt and validate, git SHA, modules as the unit of reuse, no hardcoded IDs, least-privilege CI roles, review plans from JSON. | `CLAUDE.md` § OpenTofu | seeded section |
| 55 | **plan-review skill (generic half)** | `plan_shape.py` with modes `moves`, `tags` and `report` with TAG / WRITE-ONLY / RECOMPUTED / OTHER labels and `--allow-resource`; the known false alarms (git-SHA tag, known-after-apply policies, `_wo` attributes, set blocks, the drift preamble) and the real changes that hide (mid-list policy inserts, a plan that can't read inventing a create, others' drift, `validate` isn't plan). 7 tests on 2 real OpenTofu 1.12.6 plans and 2 hand-made ones. | `.claude/skills/plan-review/` (SKILL.md, `plan_shape.py`, `test_plan_shape.py`, `fixtures/`) | managed |
| 56 | **Phase 0 rows and docs index row** | State backend and roles, the environment and variables, the first plan and apply. | `docs/TRACKER.md`, `docs/README.md` | — |
| 58 | **Setup guard on Plan and Apply** | A `setup` job (no credentials, no environment, `contents: read` only) runs `scripts/tofu-ci-ready.sh`: until `TOFU_PLAN_ROLE_ARN` / `TOFU_APPLY_ROLE_ARN`, `AWS_REGION` and the stack directory exist, the plan or apply job is **skipped, not failed**, and the run summary says what is missing. So the setup PR and its merge stay green. Once set up, nothing changes: the apply job still waits for the `apply` environment and runs the gate check before any cloud login. The plan workflow self-tests the gate on every PR either way. | `scripts/tofu-ci-ready.sh`; `setup` job in both workflows | managed script; workflows seeded |

## How a repo gets it (0.6.0)

Not elements in the target, but how it is made. Kept here so the list is complete.

- **`workflow/new_repo.py`**: a brand-new local repo end to end: the folder, `git init -b main`, an empty initial
  commit, branch `setup/workflow`, `configure.py new`, every installed gate, and a commit only if they all pass. No
  remote, no push (DEFAULTS D32–D34).
- **`workflow/NEW_REPO.md` and the `new-repo` skill**: the procedure a session in this repo follows for "create and
  configure a new repo called X", including the GitHub steps that need the owner's go-ahead and the hand-off to the
  new repo's first Architect session (item 44).
- **README § Working on this repo**: sessions here maintain the template and create repos; no other repo's session
  does.
- **`configure.py add <repo> --packs <p> [--overlay <o>]`** (0.7.0): packs into a repo that already exists, configured
  by ai-workflow or not. Writes the packs' files and any core file they need where missing, never touches an existing
  file (a pack already installed gets only its new files), takes an overlay's text only for those packs, prints the
  `CLAUDE.md` / docs index / TRACKER text to paste, warns about files the text refers to that the repo lacks, and
  records the addition in `.ai-workflow.json` (DEFAULTS D36–D38). No git changes. In 0.8.0: `--core FILE,...` writes
  chosen core files where missing (with their companions), and `--claude-rules` prints the core `CLAUDE.md` rules to
  paste, with their links to files the repo lacks (D40–D41). In 0.9.0 those links print as plain text (D47), and a
  pack's core files bring their companions too.
- **`configure.py sync <repo>`** (0.10.0): brings a configured repo up to the current templates. Unedited managed
  files are replaced; edited ones get the template's changes by a three-way merge against the file as ai-workflow wrote it
  (re-rendered from the recorded ai-workflow commit and checked by hash); the `CLAUDE.md` managed block likewise; new
  files added; seeded files only listed; nothing deleted; no git changes; recorded under `syncs` (DEFAULTS D48–D52).
  In 0.11.1 every command reads a layer's files without tool caches or files ai-workflow's git ignores, and sync drops a
  cache file an older version recorded (D54). In 0.14.0 it finds the `CLAUDE.md` rules `new` wrote when a pack was added
  later with `add` (D70).

## Left out of the template on purpose

| From | Left out | Why |
|---|---|---|
| The projects it was built from: their rules, skills, scripts and docs | Their product rules, accounts and secrets tables, deployment skills and pipelines, decision records, findings, handoffs and runbooks | Project content, not workflow. The structures they follow are items 13–23, their self-test pattern is item 29, their skill convention is item 30, and `plan-review`'s generic half is item 55. |
| Those projects' lessons | The ones tied to one cloud service | Project lessons. The generic ones (green layers, a finding is a claim, re-verify citations, read the reference first, denominators, pasted output, pipefail, environment subjects) are in items 4, 6, 20 and 35. |
| Auto-memory | The *content* of notes about people and a project's own approvals | Project-specific; each project fills its own people page and approvals register (items 39–40). General style notes were folded into item 2 (D4). |
| ai-workflow (this repo's first version) | `setup-project.sh`, `CLAUDE.md.snippet`, `templates/`, `prompts/architect-initial.md` and `architect-handoff.md`, hyphenated file names | Replaced by `configure.py`, the CLAUDE.md template, PROJECT_STATE and the Architect session handoff. |
| Other projects | An Operator role with run sheets; a numbered-scripts convention | Specific to those projects' environments; could be packs later (D3). |
| Per machine | `.claude/settings.local.json`, `.claude/worktrees/` | Machine-local; gitignored by item 31. |

## Not built yet

- `configure.py adopt` (a whole configuration of an existing repo) (D1). `add` (0.7.0) covers single packs and core
  files; `sync` (0.10.0) keeps them current.
- A check script for the status-block size (D6).
- `machine/` notes and the interview skill that would wrap `configure.py`.

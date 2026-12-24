# {{PROJECT_NAME}}

[FILL: one paragraph: what this repo is, what it builds or changes, and where it runs.]

**Before doing anything, read [`docs/PROJECT_STATE.md`](docs/PROJECT_STATE.md)**: current status, next action, blockers.
Then [`docs/README.md`](docs/README.md) for where everything lives, and
[`docs/OPERATING_MODEL.md`](docs/OPERATING_MODEL.md) before spawning or becoming an Architect, Builder or Researcher.

---

## Vision

[FILL: two or three sentences on what "done" looks like. Full requirements go in
[`docs/1_vision/01-vision-and-requirements.md`](docs/1_vision/01-vision-and-requirements.md).]

{{SLOT_CLAUDE_ACCESS}}
## Project rules

Numbered so they can be cited. Every rule says *why*, so a future session can tell when it no longer applies.

1. [FILL: the first load-bearing rule for this project, and why.]
2. [FILL: the invariants that must never silently break, and the command that proves each one.]

## Related repos

| Repo | Why you care |
|---|---|
| [FILL] | [FILL] |

{{SLOT_CLAUDE_EXTRA}}
<!-- ai-workflow:managed:begin (generic workflow rules from ai-workflow; edit in ai-workflow, not here) -->
## Working agreements

- **Verify by reading or running, never by trusting a summary**, including a subagent's summary or your own earlier note.
- **Report faithfully.** If a gate fails, say so with the output. If coverage was bounded, say what was skipped.
- **Mark provenance.** Say whether a claim was verified live, read from a doc, or is unchecked. "Probably" means go and check.
- **Ask, don't simplify below spec.** Flag design decisions for {{OWNER}}'s sign-off rather than choosing quietly.
- **Cite evidence**: a path, a commit SHA, or the API call that produced it.
- **Scale the ceremony to the change.** A one-line fix doesn't need a handoff; a change with blast radius does.
- **No change to a live system without {{OWNER}}'s go-ahead naming the account or system**, every time, except what
  [`docs/7_operate/standing-approvals.md`](docs/7_operate/standing-approvals.md) lists as active. Plan first.
- **{{OWNER}} sends every note.** Claude drafts and scans; {{OWNER}} sends: messages to people, Slack, email, Jira
  comments, and PR comments or reviews in other teams' repos. Who owns what, who reviews where, and who gets told
  about what: [`docs/7_operate/people.md`](docs/7_operate/people.md).
- **Process rules live in the repo, not in memory.** Auto-memory holds preferences and context about people. A rule a
  person or a fresh session needs goes in this file, `docs/OPERATING_MODEL.md` or a skill, so it can be found.

## Writing for other people (the plain-language rule)

Anything read outside this repo is written for its reader: other teams' repos and PRs, Slack, Jira, email, published
docs. Know who the reader is before you write.

**Lead with the answer**
- Start with the answer, result or ask, then give supporting detail.
- Say what you need from the reader, and by when. One ask per note.
- Notes give results and what people will notice, not how we got there. Offer the detail; don't list it.

**Words**
- Write at a 7th–8th grade reading level.
- Use the simplest word: "use", not "utilize"; "start", not "commence"; "about", not "approximately".
- No jargon. If a technical term is unavoidable, define it in one clause on first use. Spell out an abbreviation on
  first use, unless the reader uses it daily.
- Use verbs, not noun forms: "decide", not "make a decision".
- Be concrete: numbers, names and dates with a time zone. Not "soon" or "significantly".
- Call one thing by one name all the way through.

**Sentences**
- Short sentences (under 20 words) and short paragraphs (under 4 sentences).
- Active voice, subject first: "I moved the service", not "The service was moved".
- No filler or hedging: no "It is important to note that", "It's worth mentioning that", "In order to", "Due to the
  fact that", "As a matter of fact". If you're unsure, say so once, plainly.
- No machine-sounding writing: no "robust", "seamless", "leverage", "delve"; no chains of dashes; no bold on every
  line; no closing summary that repeats the note.

**Codes and links**
- **No bare internal codes**: no `ADR-nnn`, finding IDs, requirement, unit or phase IDs, and no "handoff",
  "Builder", "Architect". They mean nothing outside this repo. A code is fine *next to* its full link, never instead of
  one.
- When the reader needs more, give one full link with a real description, not "here".

**By kind of text**
- PR bodies lead with a plain summary of what changes and why. Evidence follows.
- Code comments: 1–3 plain lines saying what the code does and why, the way a teammate would.
- A note sent under {{OWNER}}'s name says "I", not "we". Use they/them for anyone whose pronouns you don't know.
- Never put security details (open ports, secrets, unpatched issues) in shared or published text. Tell {{OWNER}}
  directly.

**Check before you post:** `python3 scripts/plain_language_scan.py --text <file>` (or `--pr <N> --repo
<owner/repo>`). It must find nothing to fix: internal codes, filler phrases, words with a simpler form, machine-sounding
words. It also lists things to judge: long sentences and paragraphs, likely passive voice, noun forms, chains of
dashes, and a reading grade above 8. It can't judge plainness for you. Add this project's own codes to
[`scripts/plain_language_patterns.txt`](scripts/plain_language_patterns.txt); `--suggest` lists the candidates.

## Shell

- **The shell is zsh, and zsh does not word-split unquoted variables.** `for x in $list` and `cmd --ids $ids` pass one
  argument (or none), so a loop fails oddly or silently does nothing, and the result looks like a finding. Put anything
  that loops or passes a list of arguments in a **bash script file** (`bash <scratchpad>/x.sh`), quote `'*'`, write
  `${VAR}` before a colon, and remember macOS `/bin/bash` is 3.2 (no `declare -A`). A bare `echo ===` errors in zsh.
- Before trusting an empty or surprising result from a shell loop, check this first.
- **`cmd | tee log` reports `tee`'s exit code, not `cmd`'s**: a failed run looks like success. Use `set -o pipefail`.
- Prefer tested Python (standard library) to shell for anything a gate or an operator depends on.

## How work moves

[`docs/OPERATING_MODEL.md`](docs/OPERATING_MODEL.md) is authoritative. In short:

- The **Architect** plans, writes handoffs, reviews **against the code**, merges, and updates state. Never writes feature code.
- **Builders, Researchers and Testers** each take **one** scoped unit, on their own branch **in their own git worktree**,
  then stop for review.
- Every unit: handoff → branch → PR → gate → review → merge → tick [`docs/TRACKER.md`](docs/TRACKER.md) → update
  [`docs/PROJECT_STATE.md`](docs/PROJECT_STATE.md).
- Handoffs are written from [`docs/_templates/`](docs/_templates/) into [`docs/_handoffs/`](docs/_handoffs/) and **kept**.
- **Review findings are written down when they arrive.** A reviewer's report reaches the Architect as a message and
  is saved nowhere else. Before merging, the Architect (or the reviewer) posts the review's verdict and findings as a
  comment on the PR, and the Architect logs every unfixed note (minor, note, nit, accepted, before prod, known limit)
  in the follow-ups list and every design matter in the design queue, each with the PR number. Where those lists
  live: [`docs/7_operate/architect-handoff.md`](docs/7_operate/architect-handoff.md).
- **The state is updated at every merge, not at handoff.** On merge: tick the unit in the unit status (with its merge
  date), move its design questions to the design queue and its unfixed notes to follow-ups, and update anything
  applied in `docs/PROJECT_STATE.md`'s CURRENT STATUS block. A handoff then checks rather than gathers.
- **An Architect session hands off only through the `architect-handoff` skill**
  ([`.claude/skills/architect-handoff/SKILL.md`](.claude/skills/architect-handoff/SKILL.md)): every step's "Done when"
  checked, and a fresh cold read until its verdict is "ready". Start it at about two-thirds of the context window.
- Decisions become ADRs in [`docs/2_design/adr/`](docs/2_design/adr/), one per decision. Read them before proposing a
  design change.
- **Never commit a secret.** Pull secrets from a secrets store at run time.
- **Scripts live in [`scripts/`](scripts/)**: the workflow's gate scripts (managed by ai-workflow; change them there) and
  this project's own scripts and operator tools (tested Python, a `--self-test` for gates, run in CI from `checks.yml`).
  [`scripts/README.md`](scripts/README.md) lists them and the rules.

## Skills

Tested procedures with scripts live in [`.claude/skills/`](.claude/skills/). Use them instead of re-deriving the steps,
and read each one's **Last verified** line before trusting it. Conventions: [`.claude/skills/README.md`](.claude/skills/README.md).
<!-- ai-workflow:managed:end -->

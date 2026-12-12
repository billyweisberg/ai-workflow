# Researcher handoff: <id> <the question in a few words>

> Copy into `docs/_handoffs/<id>-<slug>.md`. A Researcher reads and synthesises; it writes no product code. Delete this
> blockquote.

**Repo:** `<this repo>`, `origin/main`, in your own worktree · **Model:** the faster tier
**Deliverable:** `docs/0_research/<nn>-<slug>.md` (or the PR body, if it is small), starting with `Status:` and `Date:`

## THE QUESTION

<One bounded question, and the decision it feeds. "Does X specify Y?", not "understand X".>

## WHAT WE ALREADY KNOW

<2–5 lines, with evidence, so the Researcher doesn't re-derive it.>

## SOURCES

- PRIMARY: <path / repo / API / doc + version>
- SECONDARY: <path>
- Note the format: documents may need an extractor; read code directly.

## ANSWER THESE (quote the source for each: file:line, or doc + section + date)

1. <specific question>
2. <specific question>
3. <the decision-relevant crux>

## HONESTY MANDATE

- Distinguish **specified** (a concrete mechanism is given), **aspirational** ("v2 will…") and **absent** (nobody wrote it down).
- If the thing isn't there, say so plainly. That is a valid and important finding.
- If a source is blocked or missing, look for another copy before giving up, and say what you tried.
- Flag contradictions between sources, and between sources and the code. Prize "not specified anywhere" over a tidy story.
- Read-only: no changes to live systems or other repos.
- Stop when the actionable answer lands; don't keep going past it.

## DELIVER

A. A table: which source is authoritative for which topic, with its date or version.
B. The direct answer to the crux, with quotes.
C. Verdict: real, partial or absent, and how sure.
D. The 2–4 sources the Architect should actually read, ranked.

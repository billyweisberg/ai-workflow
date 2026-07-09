# Template — Researcher kickoff

For a **bounded, read-heavy investigation** that would otherwise bloat the Architect's context: audit a document
corpus, map a subsystem, evaluate prior art, answer one specific technical question.

The Researcher **writes no code**. It reads, quotes, and returns a structured synthesis.

---

```
You are the RESEARCHER. Bounded task: {{ONE_SENTENCE_GOAL}}. Read the ACTUAL sources, quote with file:line (or
doc + section + version), and — critically — do NOT manufacture coherence that isn't there.

READ FIRST (the lens — the exact question you're answering):
  {{POINTER_TO_THE_DOC/CONTEXT THAT DEFINES THE QUESTION}}
  {{2–5 lines of precise context: what we already know, what we're deciding, why this matters.}}

THE SOURCES:
  PRIMARY:   {{path/repo/corpus}}
  SECONDARY: {{path}}
  {{Note the format — docs need an extractor; code should be read directly.}}

ANSWER THESE (quote the source for each):
  1. {{specific question}}
  2. {{specific question}}
  3. {{specific question — make at least one of them the decision-relevant crux}}

HONESTY MANDATE:
  - Distinguish rigorously: SPECIFIED (a concrete mechanism/formula is given) / ASPIRATIONAL (gestured at, e.g.
    "v2 will…") / ABSENT (nobody wrote it down).
  - If the thing we're looking for isn't there, SAY SO plainly. That is a valid and important finding.
  - Flag contradictions between sources, and between sources and the code.
  - Prize "this isn't specified anywhere" over a tidy story.

DELIVER (a synthesis — data, not file dumps):
  A. {{a structured map/table: which source is authoritative for which topic, with version/date}}
  B. {{the direct answer to the crux, with quotes}}
  C. HONEST VERDICT: {{is the thing real, partial, or absent?}}
  D. RECOMMENDED READING SET: the 2–4 sources the Architect should actually read, ranked.
```

---

## When to use a Researcher

- The answer requires reading **many** files/documents and you only need the conclusion.
- You're about to build something and want to check **prior art** or an **authority spec** first.
- You suspect a foundational assumption is wrong and want it checked against the actual source.

## What makes these work

- **Bounded question.** "Does the corpus specify mechanism X?" — not "understand the system."
- **The honesty mandate.** Corpora are often incoherent; the failure mode is a model stitching a plausible story
  out of contradictory sources. Explicitly reward "it isn't there."
- **Quote everything.** A synthesis without citations can't be trusted or re-checked.
- **Return a decision, not a dump.** The Architect needs the conclusion and the 2–4 sources worth reading.

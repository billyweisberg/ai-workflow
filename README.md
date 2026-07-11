# ai-workflow

A portable **Architect / Builder / Researcher / Tester** operating model for building software with an LLM
across long efforts — without drowning in context.

It has carried a real .NET project through 30+ reviewed, merged sub-phases with a correctness gate that never
broke. This repo packages it so you can drop it into any codebase in about two minutes.

---

## Quickstart

```bash
git clone https://github.com/billyweisberg/ai-workflow.git
cd ai-workflow

./scripts/setup-project.sh /path/to/your-repo \
  --name "Your Project" \
  --test-cmd "npm test"
```

That copies the playbook + checklist into `your-repo/docs/`, creates a **project-state doc** and a **tracker**,
appends an operating-model section to the repo's `CLAUDE.md`, and installs the `scope-check` helper.

Then paste [`prompts/architect-initial.md`](prompts/architect-initial.md) (with the placeholders filled) into a
fresh session to start your first Architect. That's it.

---

## The idea in three lines

1. **Role separation across sessions.** Architect / Builder / Researcher / Tester, each in its *own* session. No
   single session carries everything — this is the context-management move.
2. **Small–verifiable–reviewed rhythm.** Every unit is small, has a hard gate, is reviewed *against the code*,
   and merges before the next.
3. **State-as-handoff.** A persistent project-state doc lets any fresh session continue cold. Sessions are
   disposable; state lives in the repo.

**The one habit that matters most:** the Architect **independently runs the gates and reads the diff every
time.** Everything else is scaffolding around that.

---

## What's in here

| path | what it is |
| --- | --- |
| [`OPERATING-MODEL.md`](OPERATING-MODEL.md) | The canonical playbook — roles, rhythm, git discipline, principles. |
| [`REVIEW-CHECKLIST.md`](REVIEW-CHECKLIST.md) | The Architect's per-PR checklist. Keep it open during reviews. |
| [`prompts/architect-initial.md`](prompts/architect-initial.md) | Start the first Architect on a project. |
| [`prompts/architect-handoff.md`](prompts/architect-handoff.md) | Hand off to a **fresh** Architect when context fills. |
| [`prompts/builder-handoff.md`](prompts/builder-handoff.md) | The Builder handoff template (the Architect writes these). |
| [`prompts/researcher-kickoff.md`](prompts/researcher-kickoff.md) | A bounded, read-only investigation. |
| [`prompts/tester-handoff.md`](prompts/tester-handoff.md) | A synthetic testing / simulation campaign (integration + simulation, no human needed). |
| [`templates/CLAUDE.md.snippet`](templates/CLAUDE.md.snippet) | Append to your repo's `CLAUDE.md`. |
| [`templates/PROJECT-STATE.md`](templates/PROJECT-STATE.md) | The cold-handoff state doc. **Update it every merge.** |
| [`templates/TRACKER.md`](templates/TRACKER.md) | Phased plan + append-only decision log. |
| [`scripts/setup-project.sh`](scripts/setup-project.sh) | Bootstrap a target repo (idempotent; `--force` to overwrite). |
| [`scripts/scope-check.sh`](scripts/scope-check.sh) | Assert that "must not change" paths are diff-empty. |

---

## Day-to-day loop

```
Architect writes a handoff
   → you paste it into a fresh Builder session
      → Builder does ONE scoped thing, stops for review
         → Architect checks out the branch, RUNS the gates, READS the diff
            → merge --delete-branch
               → update tracker + project-state doc
                  → Architect writes the next handoff
```

When the Architect's context fills: update the project-state doc, start a new session, paste
[`prompts/architect-handoff.md`](prompts/architect-handoff.md). Nothing is lost — that's the design.

---

## Setting the invariants (do this first)

The gate is only as good as what it protects. Before the first Builder, name your **load-bearing invariants** —
the things that must never silently break. Examples:

- `parity tests 6/6 exact` (a golden-output regression suite)
- `the substrate stays dependency-free` (a diff-empty scope fence)
- `the default path is byte-identical` (new strategy seams must not change existing behavior)

Put them in `CLAUDE.md` and in every Builder handoff's **GATE** section. The Architect verifies them by running
and reading — never by trusting a summary.

---

## License

Use it however you like.

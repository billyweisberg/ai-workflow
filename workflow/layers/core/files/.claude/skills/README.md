# Skills in this repo

A skill is a **tested procedure with scripts**: the steps a session would otherwise re-derive, written down once and
proven. Claude Code loads each `.claude/skills/<name>/SKILL.md` and offers it when its description matches the task.

## Layout

```
.claude/skills/<name>/
  SKILL.md              frontmatter (name, description) + the procedure
  scripts/<tool>.py     the steps as code: Python 3 standard library, --help on every subcommand
  scripts/test_<tool>.py  offline tests (no credentials); CI runs every test_*.py here
```

## Conventions

- **Frontmatter `description` says when to use it**, in the words a request would use ("Use whenever …").
- **A `**Last verified:**` line near the top**: the date, against what (live or offline, read-only or not), and what was
  *not* exercised. Read it before trusting the skill; update it every time you re-prove it.
- **Rules first.** Any step that changes a live system says who must approve it, every time.
- **Python, not shell**, for anything a guard depends on, so zsh word-splitting and macOS `sed` can't break it.
- **Refuse on surprise.** A script that applies or changes something checks the expected shape first and stops if it
  doesn't match.
- **A person can find it without the skill.** Operator commands also get an entry in a runbook under `docs/7_operate/`;
  a skill must never say "see memory".
- Code that operators run in their day-to-day work may outgrow `.claude/skills/`; move it to its own folder when it does.

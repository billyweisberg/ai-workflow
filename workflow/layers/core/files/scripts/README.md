# scripts/

Every script this repo runs: the workflow's own gate scripts, and {{PROJECT_NAME}}'s scripts and operator tools.

## The workflow's scripts (installed by ai-workflow: don't edit them here)

Change these in ai-workflow, then run `configure.py sync` here, so every project gets the fix. `.ai-workflow.json` lists them as `managed`.

| Script | What it does |
|---|---|
| `check-links.py` | Every relative Markdown link (and every full link to this repo on `main`) resolves. `--self-test`. CI: `checks.yml` |
| `plain_language_scan.py` | Checks text for other people: internal codes, filler, words with a simpler form (must fix); long sentences, passive voice, reading grade (to judge). `--text FILE`, `--pr N --repo owner/name`, `--suggest`, `--strict`, `--self-test`. CI: `checks.yml` |
| `scope-check.sh` | Paths a unit must not touch are diff-empty: `scripts/scope-check.sh main <path>...` |

Packs add their own here too (for example `aws-profile-check.sh` from `aws`; `check-apply-gate.py` and
`tofu-ci-ready.sh` from `iac-opentofu`). `.ai-workflow.json` says which are installed.

Their data files belong to this project: `check-links.allow` and `plain_language_patterns.txt`.

## This project's scripts

| Script | What it does | Tested by |
|---|---|---|
| [FILL: as they're added] | | |

## Rules for a script here

- **Python 3, standard library**, for anything a gate or an operator depends on. Bash only for small wrappers, as a
  file (never a long inline `bash -c`), bash 3.2 compatible, with `set -uo pipefail`.
- **A gate script has a `--self-test`** that proves it fails when it should, and runs in CI: add a job to
  `.github/workflows/checks.yml` (both the self-test and the live check).
- **Offline tests** for anything with logic, runnable without credentials.
- **`--help` says what it does and how to run it.** Anything an operator runs gets a runbook entry under
  `docs/7_operate/`; anything they run regularly becomes a GitHub button (see `docs/OPERATING_MODEL.md`).
- **Cloud access is explicit**: the script takes the profile or role from its arguments or the environment it is given,
  and keeps the inherited environment for credential processes.
- **Read-only by default.** A script that changes a live system says so in its name or a flag, checks the expected
  shape first, and refuses on surprise.
- Add each new script to the table above in the same PR.

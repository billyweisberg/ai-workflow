#!/usr/bin/env python3
"""Create a brand-new local git repo and configure it with the workflow, end to end, locally.

  new_repo.py <path> --name "Project" [--repo owner/name] [--owner Alex]
              [--packs aws,jira-status,...] [--overlay exampleco] [--dry-run]

Steps (each printed as it runs):
  1. refuse if <path> already exists (use configure.py on an existing repo instead);
  2. mkdir, `git init -b main`, and an empty "Initial commit" on main, so main exists as a PR base later;
  3. `git checkout -b setup/workflow`;
  4. configure.py new with the given layers;
  5. `git add -A`, then every gate the layers installed: check-links.py, the scanner's and the apply gate's
     self-tests, and every .claude/skills/*/scripts/test_*.py;
  6. only if every gate passed: commit on setup/workflow ("Configure the ai-tools workflow (<version>)").

It never creates a GitHub repo, adds a remote or pushes: those are outward-facing and need the owner's go-ahead (see
workflow/NEW_REPO.md). --dry-run prints the plan and what configure.py would write, and creates nothing.
Exit 0 = configured and committed; 1 = a gate failed (files left staged, nothing committed); 2 = bad usage.

Python 3.9+ standard library only.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import configure  # noqa: E402

BRANCH = "setup/workflow"


def sh(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    r = subprocess.run(list(args), cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f"new_repo.py: `{' '.join(args)}` failed in {cwd}:\n{r.stdout}{r.stderr}")
    return r


def gates(repo: Path) -> list[tuple[str, list[str]]]:
    py = sys.executable
    found = [("links", [py, "scripts/check-links.py"]),
             ("plain-language scanner self-test", [py, "scripts/plain_language_scan.py", "--self-test"])]
    if (repo / "scripts/check-apply-gate.py").is_file():
        found.append(("apply gate self-test", [py, "scripts/check-apply-gate.py", "--self-test"]))
    for t in sorted(repo.glob(".claude/skills/*/scripts/test_*.py")):
        found.append((f"skill tests {t.relative_to(repo)}", [py, str(t.relative_to(repo))]))
    return found


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--name", required=True)
    ap.add_argument("--repo", help="GitHub owner/name it will have (recorded now; nothing is created on GitHub)")
    ap.add_argument("--owner", default="the project owner")
    ap.add_argument("--packs", default="")
    ap.add_argument("--overlay")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)

    repo = Path(a.path).expanduser().resolve()
    if repo.exists():
        print(f"new_repo.py: {repo} already exists. For an existing repo run configure.py new on it instead.",
              file=sys.stderr)
        return 2
    cfg_args = ["new", str(repo), "--name", a.name, "--owner", a.owner, "--no-next"]
    if a.repo:
        cfg_args += ["--repo", a.repo]
    if a.packs:
        cfg_args += ["--packs", a.packs]
    if a.overlay:
        cfg_args += ["--overlay", a.overlay]

    if a.dry_run:
        try:
            layers = configure.resolve_layers([p for p in a.packs.split(",") if p], a.overlay)
        except configure.ConfigError as e:
            print(f"new_repo.py: {e}", file=sys.stderr)
            return 2
        print(f"DRY RUN: would create {repo}, `git init -b main`, an empty initial commit, branch {BRANCH},")
        print(f"  then configure.py {' '.join(cfg_args[2:])}  (layers: "
              f"{', '.join(s['name'] for s in layers)}), run the gates and commit on {BRANCH}. Nothing created.")
        return 0

    print(f"1. creating {repo}")
    repo.mkdir(parents=True)
    sh(repo, "git", "init", "-q", "-b", "main")
    sh(repo, "git", "commit", "-q", "--allow-empty", "-m", "Initial commit")
    print(f"2. git repo with an empty initial commit on main; 3. branch {BRANCH}")
    sh(repo, "git", "checkout", "-q", "-b", BRANCH)

    print("4. configure.py " + " ".join(cfg_args[2:]))
    rc = configure.main(cfg_args)
    if rc:
        print(f"new_repo.py: configure.py failed (exit {rc}); {repo} holds only the empty initial commit", file=sys.stderr)
        return 1
    sh(repo, "git", "add", "-A")

    print("5. gates")
    failed = []
    for label, cmd in gates(repo):
        r = sh(repo, *cmd, check=False)
        ok = r.returncode == 0
        print(f"   {'PASS' if ok else 'FAIL'}  {label}")
        if not ok:
            failed.append(label)
            print("      " + (r.stdout + r.stderr).strip().replace("\n", "\n      ")[:2000])
    if failed:
        print(f"new_repo.py: {len(failed)} gate(s) failed; files are staged on {BRANCH}, nothing committed.",
              file=sys.stderr)
        return 1

    sh(repo, "git", "commit", "-q", "-m", f"Configure the ai-tools workflow ({configure.VERSION})",
       "-m", "Created with ai-tools workflow/new_repo.py. The [FILL] markers are for the first Architect session.")
    sha = sh(repo, "git", "rev-parse", "--short", "HEAD").stdout.strip()
    print(f"6. committed {sha} on {BRANCH}")
    print(f"""
Done, locally. Not done (each needs the owner's go-ahead; see workflow/NEW_REPO.md):
  - create the GitHub repo, add the remote, push main and {BRANCH}, open the PR
  - GitHub settings (TRACKER row 0.7)
First Architect session in the new repo: paste {repo / 'docs/_templates/architect-kickoff.md'}""")
    return 0


if __name__ == "__main__":
    sys.exit(main())

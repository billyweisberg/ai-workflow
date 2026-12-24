#!/usr/bin/env python3
"""Offline tests for handoff_gather.py: PRs come from a file, so no network and no gh.

Run: python3 .claude/skills/architect-handoff/scripts/test_handoff_gather.py
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "handoff_gather.py"

SETTINGS = """# Architect handoff: settings

| setting | value |
|---|---|
| Repos to check | `o/app`, `o/kit (kit)` |
| Design queue | `docs/8_issues/design-queue.md` |
| Follow-ups | `docs/8_issues/follow-ups*.md` |
| Not ours | `docs/8_issues/not-ours.md` |
| Unit status | `docs/TRACKER.md` |
"""
PRS = [
    {"repo": "o/app", "number": 21, "title": "Retry the sender", "state": "MERGED",
     "createdAt": "2026-03-02T10:00:00Z", "mergedAt": "2026-03-03T10:00:00Z",
     "body": "Adds retries.\n\n## Design questions\n- The spec says three retries; built as two "
             "because the queue's visibility timeout is short.\n\n## Known limit\n- None\n",
     "comments": [{"body": "Review: approve.\n\n**Unfixed notes**\n- nit: the backoff constant "
                           "should live in config, not the handler.\n"}]},
    {"repo": "o/kit", "number": 4, "title": "Kit timeout", "state": "OPEN",
     "createdAt": "2026-03-04T10:00:00Z", "mergedAt": None,
     "body": "## Follow-up\n- Document the timeout default in the kit's README.\n"},
    {"repo": "o/app", "number": 22, "title": "No headings", "state": "MERGED",
     "createdAt": "2026-03-05T10:00:00Z", "mergedAt": "2026-03-05T11:00:00Z",
     "body": "## Summary\nRenamed a variable. The tests pass.\n"},
    {"repo": "o/app", "number": 7, "title": "Older work", "state": "MERGED",
     "createdAt": "2026-02-01T10:00:00Z", "mergedAt": "2026-02-02T10:00:00Z",
     "body": "## Design questions\n- Something from before the last handoff entirely.\n"},
]


class TestHandoffGather(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "docs/7_operate").mkdir(parents=True)
        (self.root / "docs/8_issues").mkdir(parents=True)
        files = {"docs/7_operate/architect-handoff.md": SETTINGS,
                 "docs/8_issues/design-queue.md": "# Design queue\n",
                 "docs/8_issues/follow-ups.md": "# Follow-ups\n",
                 "docs/8_issues/not-ours.md": "# Not ours\n",
                 "prs.json": json.dumps(PRS),
                 "last.md": "# Architect handoff\n\n**Written:** 2026-03-01 ~09:00 UTC\n"}
        for rel, text in files.items():
            (self.root / rel).write_text(text, encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def run_it(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args, "--root", str(self.root),
                               "--prs-json", str(self.root / "prs.json"),
                               "--last-handoff", "last.md"], capture_output=True, text=True)

    def add(self, rel, line):
        path = self.root / rel
        path.write_text(path.read_text(encoding="utf-8") + line + "\n", encoding="utf-8")

    def test_self_test_passes(self):
        r = subprocess.run([sys.executable, str(SCRIPT), "--self-test"], capture_output=True,
                           text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_since_lists_only_prs_after_the_last_handoff(self):
        r = self.run_it("since")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("since 2026-03-01, or still open: 3", r.stdout)
        self.assertIn("#21 (merged 2026-03-03): Retry the sender", r.stdout)
        self.assertIn("kit #4 (open, opened 2026-03-04)", r.stdout)
        self.assertNotIn("#7", r.stdout)

    def test_extract_reads_bodies_and_review_comments(self):
        r = self.run_it("extract")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("(body) The spec says three retries", r.stdout)
        self.assertIn("(comment) nit: the backoff constant", r.stdout)
        self.assertIn("(body) Document the timeout default", r.stdout)
        self.assertNotIn("None", r.stdout.split("item(s) under")[0])
        self.assertIn("3 item(s) under", r.stdout)
        self.assertIn("1 PR(s) have none of these headings; read them by hand: #22", r.stdout)

    def test_diff_fails_until_every_item_is_logged(self):
        r = self.run_it("diff")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("3 of 3 item(s) are not in", r.stdout)
        self.add("docs/8_issues/design-queue.md",
                 "| 2026-03-03 | PR #21 | **decision:** three retries or two? Built as two "
                 "(visibility timeout) | no |")
        self.add("docs/8_issues/follow-ups.md", "- #21: move the backoff constant into config")
        r = self.run_it("diff")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("1 of 3", r.stdout)
        self.assertIn("kit #4 (body): Document the timeout default", r.stdout)
        self.add("docs/8_issues/follow-ups.md",
                 "- kit #4: all items (README note), next kit release")
        r = self.run_it("diff")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("OK: all 3 item(s) from 3 PR(s)", r.stdout)
        self.assertIn("note: 1 PR(s) have none of the headings", r.stdout)

    def test_a_line_without_the_pr_or_its_words_doesnt_count(self):
        self.add("docs/8_issues/design-queue.md",
                 "| 2026-03-03 | unit 3 | retries built as two, visibility |")
        self.add("docs/8_issues/follow-ups.md", "- #21: something unrelated to anything here")
        self.add("docs/8_issues/follow-ups.md", "- #4: Document the timeout default in the README")
        r = self.run_it("diff")
        self.assertEqual(r.returncode, 1)
        self.assertIn("3 of 3", r.stdout, "plain #4 is this repo's PR 4, not kit's")

    def test_diff_sees_findings_in_every_common_shape(self):
        # Each of these was once skipped, so diff said OK with four findings unlogged.
        pr = {"repo": "o/app", "number": 30, "title": "Shapes", "state": "MERGED",
              "createdAt": "2026-03-06T10:00:00Z", "mergedAt": "2026-03-06T11:00:00Z",
              "body": "## Design questions\n\n**Retry count.** The spec says three, built two.\n\n"
                      "## Not done\nLeft out:\n- the load test\n\n"
                      "## Known limit\n- None of the alarms fire on a stall\n",
              "reviews": [{"body": "Approve.\n\n**Unfixed notes**\n- nit: constant in config\n"}]}
        (self.root / "prs.json").write_text(json.dumps([pr]), encoding="utf-8")
        r = self.run_it("diff")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("4 of 4 item(s)", r.stdout)
        self.assertIn("#30 (review): nit: constant in config", r.stdout)

    def test_an_older_pr_still_open_is_checked(self):
        prs = [dict(PRS[3], state="OPEN", mergedAt=None)]
        (self.root / "prs.json").write_text(json.dumps(prs), encoding="utf-8")
        r = self.run_it("diff")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("#7 (body): Something from before", r.stdout)

    def with_gh(self, code, *args):
        """Run the script with a stand-in `gh` first on PATH."""
        bin_dir = self.root / "bin"
        bin_dir.mkdir(exist_ok=True)
        gh = bin_dir / "gh"
        gh.write_text(f"#!{sys.executable}\nimport json, sys\na = sys.argv[1:]\n{code}",
                      encoding="utf-8")
        gh.chmod(0o755)
        env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
        return subprocess.run([sys.executable, str(SCRIPT), *args, "--root", str(self.root)],
                              capture_output=True, text=True, env=env)

    def test_inflight_lists_runs_waiting_for_approval(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        r = self.with_gh(
            "kit = 'o/kit' in a\n"
            "waiting = a[0] == 'run' and a[a.index('--status') + 1] == 'waiting' and not kit\n"
            "run = {'name': 'Apply', 'headBranch': 'main', 'url': 'https://x/1'}\n"
            "print(json.dumps([run] if waiting else []))\n", "inflight")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- o/app: Apply on `main`, waiting (https://x/1)", r.stdout)

    def test_too_many_prs_to_list_is_an_error_not_an_ok(self):
        r = self.with_gh("print(json.dumps([{'number': n} for n in range(300)]))\n",
                         "diff", "--last-handoff", "last.md")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("300 or more PRs", r.stderr)

    def test_usage_errors_exit_2(self):
        r = subprocess.run([sys.executable, str(SCRIPT), "diff", "--root", str(self.root),
                            "--settings", "docs/nope.md", "--last-handoff", "2026-03-01"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("no settings page", r.stderr)
        r = subprocess.run([sys.executable, str(SCRIPT), "diff", "--root", str(self.root),
                            "--last-handoff", "not-a-file-or-date"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("neither a YYYY-MM-DD date nor a file", r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=1)

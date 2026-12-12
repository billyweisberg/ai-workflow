#!/usr/bin/env python3
"""Offline tests for check_status_note.py.

Run: python3 .claude/skills/friday-status/scripts/test_check_status_note.py
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "check_status_note.py"

# The layout ai-workflow installs: a Settings table and the map.
MAP = """# Status
| setting | value |
|---|---|
| Status day | Friday |
| Tracker | Jira |
| Top item (the note's one link) | [ABC-1 "Move it"](https://example.atlassian.net/browse/ABC-1) |

| key | story | status | where |
|---|---|---|---|
| ABC-12 | first moves | Done | TRACKER 1.1 |
| ABC-13 | rollback | In Progress | TRACKER 1.2 |
| ↳ ABC-14 | rehearsal | Done | TRACKER 1.2a |
| ABC-15 | the rest | In Progress | ADR-003 |
"""
# Older layouts: an "Epic" Settings row (before 0.13.0), or an "**Epic:**" line and no
# Settings table.
EPIC_ROW_MAP = MAP.replace("| Top item (the note's one link) |", "| Epic (the note's one link) |")
OLD_MAP = """# Jira
**Epic:** [ABC-1 "Move it"](https://example.atlassian.net/browse/ABC-1). Set up 2026-10-02.

| key | story | status | where |
|---|---|---|---|
| ABC-12 | first moves | Done | x |
| ↳ ABC-14 | rehearsal | Done | x |
"""
# A note that covers two trees: the top item, then a second tree from a "Tree" row.
TWO_TREES = MAP.replace(
    "(https://example.atlassian.net/browse/ABC-1) |\n",
    "(https://example.atlassian.net/browse/ABC-1) |\n"
    "| Tree (another link in the note) "
    "| [XYZ-5 \"Status pages\"](https://example.atlassian.net/browse/XYZ-5) |\n",
) + "\n| key | epic | status |\n|---|---|---|\n| XYZ-6 | status page design | In Progress |\n"
GOOD = """*Demo: weekly status (Jan 9)*

*Done this week*
• ABC-12: first two services moved; users saw no change
• ABC-13, ABC-14: rollback plan written and rehearsed

*Next week*
• ABC-15: move the remaining three services, one a day

*Waiting on*
• None

Jira: https://example.atlassian.net/browse/ABC-1
"""


class TestCheckStatusNote(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        (self.dir / "map.md").write_text(MAP, encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def run_check(self, note, *extra, map_text=None):
        if map_text is not None:
            (self.dir / "map.md").write_text(map_text, encoding="utf-8")
        (self.dir / "note.txt").write_text(note, encoding="utf-8")
        return subprocess.run([sys.executable, str(SCRIPT), str(self.dir / "note.txt"), "--map",
                               str(self.dir / "map.md"), *extra], capture_output=True, text=True)

    def assertProblem(self, note, needle, **kw):
        r = self.run_check(note, **kw)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn(needle, r.stdout)

    def test_good_note_passes(self):
        r = self.run_check(GOOD)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("OK", r.stdout)

    def test_markdown_headings_and_dash_bullets_pass(self):
        note = GOOD.replace("*Done this week*", "## Done this week").replace("• ", "- ")
        self.assertEqual(self.run_check(note).returncode, 0)

    def test_bullet_without_key(self):
        self.assertProblem(GOOD.replace("• ABC-15: move", "• move"),
                           "doesn't start with its tracker key")

    def test_invented_key(self):
        self.assertProblem(GOOD.replace("ABC-15:", "ABC-99:"), "ABC-99 is not on the map")

    def test_decision_record_codes_are_not_map_keys(self):
        self.assertProblem(GOOD.replace("ABC-15:", "ADR-003:"), "ADR-003 is not on the map")

    def test_two_links(self):
        note = GOOD.replace("one a day", "one a day (https://example.com/plan)")
        self.assertProblem(note, "2 links; want exactly one")

    def test_link_not_to_the_top_item(self):
        self.assertProblem(GOOD.replace("browse/ABC-1\n", "browse/ABC-12\n"),
                           "should be to the top item ABC-1 "
                           "(https://example.atlassian.net/browse/ABC-1)")

    def test_link_not_last(self):
        note = GOOD.replace("Jira: https://example.atlassian.net/browse/ABC-1\n",
                            "Jira: https://example.atlassian.net/browse/ABC-1\n\nThanks all\n")
        self.assertProblem(note, "should be on the last line")

    def test_two_trees_pass_with_a_link_each_in_order(self):
        note = (GOOD.replace("• None", "• XYZ-6: status page design agreed")
                + "Jira: https://example.atlassian.net/browse/XYZ-5\n")
        r = self.run_check(note, map_text=TWO_TREES)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("a link to each of ABC-1, XYZ-5", r.stdout)

    def test_two_trees_one_link_is_short(self):
        self.assertProblem(GOOD, "1 links; want exactly 2, one per tree: ABC-1, XYZ-5",
                           map_text=TWO_TREES)

    def test_two_trees_wrong_order(self):
        note = (GOOD.replace("browse/ABC-1\n", "browse/XYZ-5\n")
                + "Jira: https://example.atlassian.net/browse/ABC-1\n")
        self.assertProblem(note, "should be to tree ABC-1 (Settings order: ABC-1, XYZ-5)",
                           map_text=TWO_TREES)

    def test_two_trees_links_must_be_the_last_lines(self):
        note = GOOD + "\nThanks all\nJira: https://example.atlassian.net/browse/XYZ-5\n"
        self.assertProblem(note, "the 2 tree links should be the last 2 lines", map_text=TWO_TREES)
        both = "browse/ABC-1 and https://example.atlassian.net/browse/XYZ-5\n"
        note = GOOD.replace("browse/ABC-1\n", both)
        self.assertProblem(note, "the 2 tree links should be the last 2 lines", map_text=TWO_TREES)

    def test_second_tree_key_is_allowed_on_bullets(self):
        note = (GOOD.replace("• None", "• XYZ-5: initiative set up")
                + "Jira: https://example.atlassian.net/browse/XYZ-5\n")
        self.assertEqual(self.run_check(note, map_text=TWO_TREES).returncode, 0)
        self.assertProblem(GOOD.replace("• None", "• XYZ-5: initiative set up"),
                           "XYZ-5 is not on the map", map_text=MAP)

    def test_unfilled_tree_row_keeps_one_link(self):
        todo = "[" + "FILL"  # split so ai-workflow doesn't count it as a marker left to fill
        row = f"| Tree (another link in the note) | {todo}: key] |\n"
        pending = MAP.replace("| Status day | Friday |\n", "| Status day | Friday |\n" + row)
        r = self.run_check(GOOD, map_text=pending)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("one link to ABC-1", r.stdout)

    def test_epic_override_takes_several_trees(self):
        note = GOOD + "Jira: https://example.atlassian.net/browse/XYZ-5\n"
        r = self.run_check(note, "--epic", "ABC-1,XYZ-5")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_sections_missing_out_of_order_and_empty(self):
        self.assertProblem(GOOD.replace("*Waiting on*\n• None\n", ""),
                           "missing section(s): 'waiting on'")
        swapped = (GOOD.replace("*Done this week*", "*TMP*")
                   .replace("*Next week*", "*Done this week*")
                   .replace("*TMP*", "*Next week*"))
        self.assertProblem(swapped, "sections out of order")
        self.assertProblem(GOOD.replace("• None\n", ""), "section 'waiting on' has no bullets")

    def test_bullet_before_first_section(self):
        self.assertProblem("• ABC-12: early\n" + GOOD, "bullet before the first section")

    def test_older_layout_and_overrides(self):
        self.assertEqual(self.run_check(GOOD, map_text=EPIC_ROW_MAP).returncode, 0)
        note = GOOD.replace("ABC-13, ABC-14", "ABC-14").replace("ABC-15:", "ABC-12:")
        self.assertEqual(self.run_check(note, map_text=OLD_MAP).returncode, 0)
        keys = "ABC-12,ABC-13,ABC-14,ABC-15"
        r = self.run_check(GOOD, "--epic", "ABC-1", "--keys", keys, map_text="")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    # 0.13.0: a top item whose link carries no key (a Linear project, a Plane module): the note's
    # link must be the link Settings gives.
    LINEAR = MAP.replace(
        '[ABC-1 "Move it"](https://example.atlassian.net/browse/ABC-1)',
        "[Website relaunch](https://linear.app/acme/project/website-relaunch-1a2b3c4d)")

    def test_top_item_link_without_a_key(self):
        note = GOOD.replace("Jira: https://example.atlassian.net/browse/ABC-1",
                            "Linear: https://linear.app/acme/project/website-relaunch-1a2b3c4d")
        r = self.run_check(note, map_text=self.LINEAR)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("one link to https://linear.app/acme/project/website-relaunch-1a2b3c4d",
                      r.stdout)
        self.assertProblem(GOOD, "should be to the top item https://linear.app/acme/project/",
                           map_text=self.LINEAR)

    def test_settings_link_wins_over_a_key_in_the_note_link(self):
        moved = GOOD.replace("browse/ABC-1\n", "browse/ABC-1?focusedCommentId=7\n")
        self.assertProblem(moved, "should be to the top item ABC-1")

    def test_trailing_slash_is_the_same_link(self):
        plane = MAP.replace(
            '[ABC-1 "Move it"](https://example.atlassian.net/browse/ABC-1)',
            '[WEB-1 "Relaunch"](https://app.plane.so/acme/browse/WEB-1/)')
        note = GOOD.replace("Jira: https://example.atlassian.net/browse/ABC-1",
                            "Plane: https://app.plane.so/acme/browse/WEB-1")
        r = self.run_check(note, map_text=plane)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("one link to WEB-1", r.stdout)

    def test_bare_link_in_settings(self):
        bare = MAP.replace(
            '[ABC-1 "Move it"](https://example.atlassian.net/browse/ABC-1)',
            "Payments module: https://app.plane.so/acme/projects/9f1c/modules/77ab")
        note = GOOD.replace("Jira: https://example.atlassian.net/browse/ABC-1",
                            "Plane: https://app.plane.so/acme/projects/9f1c/modules/77ab")
        self.assertEqual(self.run_check(note, map_text=bare).returncode, 0)

    def test_unfilled_map_is_a_usage_error(self):
        todo = "[" + "FILL"  # split so ai-workflow doesn't count it as a marker left to fill
        unfilled = (f"| Epic (the note's one link) | {todo}: key] |\n"
                    f"| key | story |\n|---|---|\n| {todo}] | {todo}] |\n")
        r = self.run_check(GOOD, map_text=unfilled)
        self.assertEqual(r.returncode, 2)
        self.assertIn("no top item", r.stderr)
        r = self.run_check(GOOD, "--epic", "ABC-1", map_text=unfilled)
        self.assertEqual(r.returncode, 2)
        self.assertIn("no keys yet", r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=1)

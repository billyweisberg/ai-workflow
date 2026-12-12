#!/usr/bin/env python3
"""Offline tests for plan_shape.py. CI runs every .claude/skills/*/scripts/test_*.py.

Fixtures in fixtures/: tofu-moves-only.json and tofu-in-place-change.json came from real
`tofu show -json` output (OpenTofu 1.12.6, terraform_data resources, local state); tags-only.json
and tags-plus-create-and-replace.json are hand-made in the same shape, to cover tags, write-only
attributes and deferred policies.
"""
import io
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import plan_shape  # noqa: E402


def run(fixture, mode, *allow):
    plan = json.loads((HERE / "fixtures" / fixture).read_text())
    out = io.StringIO()
    return plan_shape.shape(plan, mode, allow, out=out), out.getvalue()


class TestPlanShape(unittest.TestCase):
    def test_moves_only_passes_moves(self):
        rc, out = run("tofu-moves-only.json", "moves")
        self.assertEqual(rc, 0, out)
        self.assertIn("MOVE     terraform_data.a -> terraform_data.b", out)

    def test_in_place_change_fails_moves_and_tags(self):
        for mode in ("moves", "tags"):
            rc, out = run("tofu-in-place-change.json", mode)
            self.assertEqual(rc, 1, out)
            self.assertIn("update terraform_data.a: OTHER", out)

    def test_tags_only_passes_tags_and_labels_everything(self):
        rc, out = run("tags-only.json", "tags")
        self.assertEqual(rc, 0, out)
        self.assertIn("TAG: tags.application, tags_all.application", out)
        self.assertIn("RECOMPUTED: policy", out)
        self.assertIn("expect the apply to report fewer changes", out)

    def test_tags_only_fails_moves(self):
        rc, out = run("tags-only.json", "moves")
        self.assertEqual(rc, 1, out)

    def test_create_and_replace_fail_tags_unless_allowed(self):
        rc, out = run("tags-plus-create-and-replace.json", "tags")
        self.assertEqual(rc, 1)
        self.assertIn("create aws_s3_bucket.new", out)
        self.assertIn("replace aws_instance.x", out)
        rc, out = run("tags-plus-create-and-replace.json", "tags",
                      r"^aws_s3_bucket\.new$", r"^aws_instance\.x$")
        self.assertEqual(rc, 0, out)

    def test_report_never_fails(self):
        rc, _ = run("tags-plus-create-and-replace.json", "report")
        self.assertEqual(rc, 0)

    def test_bad_input_exits_2(self):
        bad = HERE / "fixtures" / "tags-only.json"
        self.assertEqual(plan_shape.main([str(bad.with_name("missing.json"))]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=1)

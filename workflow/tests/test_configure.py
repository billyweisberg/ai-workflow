#!/usr/bin/env python3
"""Offline tests for configure.py: run `python3 workflow/tests/test_configure.py` from the ai-workflow root.

Each test configures a throwaway git repo in a temp dir and checks what landed, then runs the target's own gate
scripts (link checker, scanner self-test) so a template change that breaks them fails here first.
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKFLOW))
import configure  # noqa: E402

ALL = ["--packs", "aws,jira,tester", "--overlay", "exampleco"]
# Strings only an organisation layer may add (here the example one), and AWS account IDs: core and packs never
# contain them, so they stay reusable by any organisation.
ORG_SPECIFIC = re.compile(r"exampleco|awsapps\.com|\b\d{12}\b", re.I)


def run(*args, cwd=None, check=True):
    return subprocess.run(list(args), cwd=cwd, capture_output=True, text=True, check=check)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ai-workflow-test-")
        self.repo = Path(self._tmp.name) / "target"
        self.repo.mkdir()
        run("git", "init", "-q", "-b", "main", cwd=self.repo)

    def tearDown(self):
        self._tmp.cleanup()

    def configure(self, *extra, expect=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = configure.main(["new", str(self.repo), "--name", "Demo", "--repo", "o/demo", "--owner", "Alex",
                                 "--date", "2026-01-02", *extra])
        self.assertEqual(rc, expect, f"stdout:\n{out.getvalue()}\nstderr:\n{err.getvalue()}")
        return out.getvalue() + err.getvalue()

    def add(self, *extra, expect=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = configure.main(["add", str(self.repo), "--date", "2026-01-03", *extra])
        self.assertEqual(rc, expect, f"stdout:\n{out.getvalue()}\nstderr:\n{err.getvalue()}")
        return out.getvalue() + err.getvalue()

    def commit(self, msg="c"):
        run("git", "add", "-A", cwd=self.repo)
        run("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", msg, cwd=self.repo)

    def files(self):
        return sorted(p.relative_to(self.repo).as_posix() for p in self.repo.rglob("*")
                      if p.is_file() and ".git" not in p.relative_to(self.repo).parts)

    def gate(self):
        run("git", "add", "-A", cwd=self.repo)
        links = run(sys.executable, "scripts/check-links.py", cwd=self.repo, check=False)
        self.assertEqual(links.returncode, 0, links.stdout + links.stderr)
        scan = run(sys.executable, "scripts/plain_language_scan.py", "--self-test", cwd=self.repo, check=False)
        self.assertEqual(scan.returncode, 0, scan.stdout + scan.stderr)


class TestNew(Base):
    def test_core_lands_complete_and_clean(self):
        self.configure()
        files = self.files()
        for must in ["CLAUDE.md", "README.md", ".gitignore", ".ai-workflow.json", ".github/workflows/checks.yml",
                     ".claude/skills/README.md", "docs/OPERATING_MODEL.md", "docs/REVIEW_CHECKLIST.md",
                     "docs/PROJECT_STATE.md", "docs/PROJECT_STATE-history.md", "docs/TRACKER.md", "docs/README.md",
                     "docs/2_design/adr/.gitkeep", "docs/_handoffs/.gitkeep", "docs/_templates/builder-handoff.md",
                     "docs/_templates/researcher-handoff.md", "docs/_templates/architect-session-handoff.md",
                     "docs/_templates/proposal.md", "docs/_templates/adr.md", "docs/8_issues/01-findings-register.md",
                     "scripts/check-links.py", "scripts/plain_language_scan.py", "scripts/scope-check.sh",
                     "docs/7_operate/people.md", "docs/7_operate/standing-approvals.md",
                     "docs/_templates/architect-kickoff.md", "docs/_templates/notice.md",
                     "docs/_templates/change-plan.md", "docs/_templates/done-plan.md",
                     "docs/_templates/steady-state.md", "scripts/README.md"]:
            self.assertIn(must, files)
        for f in files:
            text = (self.repo / f).read_text(encoding="utf-8", errors="ignore")
            self.assertNotRegex(text, r"\{\{[A-Z][A-Z0-9_]*\}\}", f"unrendered placeholder in {f}")
            self.assertNotRegex(text, ORG_SPECIFIC, f"organisation-specific text in core file {f}")
        self.assertIn("Alex", (self.repo / "docs/OPERATING_MODEL.md").read_text())
        self.assertTrue((self.repo / "scripts/scope-check.sh").stat().st_mode & 0o111, "scope-check.sh must stay executable")
        self.gate()

    def test_gap_rules_are_in_place(self):
        out = self.configure()
        self.assertIn("docs/_templates/architect-kickoff.md", out, "configure.py must say where the kickoff prompt is")
        claude = (self.repo / "CLAUDE.md").read_text()
        self.assertIn("**Alex sends every note.**", claude)
        self.assertIn("docs/7_operate/standing-approvals.md", claude)
        model = (self.repo / "docs/OPERATING_MODEL.md").read_text()
        for heading in ["## Relaying between sessions", "## People, notes and notices",
                        "## Operator controls are GitHub buttons", "## Finish line and steady state"]:
            self.assertIn(heading, model)
        self.assertIn("quote Alex's words verbatim", model)
        tracker = (self.repo / "docs/TRACKER.md").read_text()
        self.assertIn("## Last phase: Done and handover", tracker)
        self.assertIn("gh api repos/o/demo/branches/main/protection", tracker)
        m = json.loads((self.repo / ".ai-workflow.json").read_text())
        self.assertEqual(m["files"]["docs/7_operate/people.md"]["role"], "seeded")
        self.assertEqual(m["files"]["docs/7_operate/standing-approvals.md"]["role"], "seeded")
        self.assertEqual(m["files"]["docs/_templates/notice.md"]["role"], "managed")
        self.assertEqual(m["files"]["scripts/README.md"]["role"], "seeded")
        self.assertIn("scripts/README.md", claude)
        self.assertIn("../scripts/README.md", (self.repo / "docs/README.md").read_text())

    def test_role_templates_carry_the_older_lines(self):
        # 0.10.3: six generic lines an older copy of the role templates had and these lacked.
        self.configure()
        builder = (self.repo / "docs/_templates/builder-handoff.md").read_text()
        self.assertLess(builder.index("**Model:**"), builder.index("## CONTEXT"))
        self.assertLess(builder.index("## CONTEXT"), builder.index("## READ FIRST"))
        for line in ["<One paragraph: what's already built, why this unit exists, what it must not touch.>",
                     "- If porting from an authority: name the exact source file and the contract to honor word",
                     "- [ ] Invariants hold: <e.g. golden or parity suite N/N exact; the default path byte-identical>",
                     "- [ ] No external ground truth? An independent cross-check: expected values hand-derived",
                     "never read off the code under test.",
                     "if something is marginal, weak or unverified, say that"]:
            self.assertIn(line, builder)
        gate = builder[builder.index("## GATE"):builder.index("## SCOPE FENCE")]
        self.assertIn("Invariants hold", gate)
        self.assertIn("No external ground truth?", gate)
        research = (self.repo / "docs/_templates/researcher-handoff.md").read_text()
        sources = research[research.index("## SOURCES"):research.index("## ANSWER THESE")]
        self.assertIn("- Note the format: documents may need an extractor; read code directly.", sources)

    def test_architect_handoff_skill_lands_in_core(self):
        # 0.14.0: the handoff skill, its script and settings, the three lists, the rules and template sections.
        out = self.configure()
        self.assertNotIn("handoff_gather.py:", out, "the script isn't a page with [FILL] markers")
        skill = ".claude/skills/architect-handoff"
        files = self.files()
        for must in [f"{skill}/SKILL.md", f"{skill}/scripts/handoff_gather.py",
                     f"{skill}/scripts/test_handoff_gather.py", "docs/7_operate/architect-handoff.md",
                     "docs/8_issues/design-queue.md", "docs/8_issues/follow-ups.md", "docs/8_issues/not-ours.md"]:
            self.assertIn(must, files)
        m = json.loads((self.repo / ".ai-workflow.json").read_text())
        self.assertEqual(m["files"][f"{skill}/SKILL.md"]["role"], "managed")
        self.assertEqual(m["files"][f"{skill}/scripts/handoff_gather.py"]["role"], "managed")
        for seeded in ["docs/7_operate/architect-handoff.md", "docs/8_issues/design-queue.md",
                       "docs/8_issues/follow-ups.md", "docs/8_issues/not-ours.md"]:
            self.assertEqual(m["files"][seeded]["role"], "seeded", seeded)
        self.assertTrue((self.repo / skill / "scripts/handoff_gather.py").stat().st_mode & 0o111)
        self.assertIn("| Repos to check | `o/demo` |", (self.repo / "docs/7_operate/architect-handoff.md").read_text())
        claude = (self.repo / "CLAUDE.md").read_text()
        block = claude[claude.index("ai-workflow:managed:begin"):]
        for rule in ("**Review findings are written down when they arrive.**",
                     "**The state is updated at every merge, not at handoff.**",
                     "**An Architect session hands off only through the `architect-handoff` skill**"):
            self.assertIn(rule, block)
        handoff = (self.repo / "docs/_templates/architect-session-handoff.md").read_text()
        for section in ("## Due by rule", "## Procedures for live steps", "## What worked and traps",
                        "## How this handoff was prepared", "the CURRENT STATUS block"):
            self.assertIn(section, handoff)
        self.assertIn("Waits for: <whose word", handoff)
        self.assertIn("the CURRENT STATUS block", (self.repo / "docs/_templates/architect-kickoff.md").read_text())
        self.assertIn("## CURRENT STATUS", (self.repo / "docs/PROJECT_STATE.md").read_text())
        self.assertIn("architect-handoff", (self.repo / "docs/OPERATING_MODEL.md").read_text())
        for args in (["--self-test"], []):
            script = skill + ("/scripts/handoff_gather.py" if args else "/scripts/test_handoff_gather.py")
            r = run(sys.executable, script, *args, cwd=self.repo, check=False)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.gate()

    def test_pr_template_headings_match_what_the_handoff_script_reads(self):
        # 0.14.0: Builders and reviewers write under the headings the script collects, so findings reach a list.
        self.configure("--packs", "tester")
        tpl = (self.repo / ".github/pull_request_template.md").read_text()
        headings = [line[3:].strip() for line in tpl.splitlines() if line.startswith("## ")]
        self.assertEqual(headings[:2], ["What changes and why", "Evidence"])
        settings = (self.repo / "docs/7_operate/architect-handoff.md").read_text()
        row = next(line for line in settings.splitlines() if line.startswith("| PR headings |"))
        from_settings = [h.strip() for h in row.split("|")[2].split(",")]
        sys.path.insert(0, str(self.repo / ".claude/skills/architect-handoff/scripts"))
        try:
            import handoff_gather
        finally:
            sys.path.pop(0)
        self.assertEqual(sorted(headings[2:]), sorted(from_settings), "PR template vs settings page")
        self.assertEqual(sorted(from_settings), sorted(handoff_gather.DEFAULT_HEADINGS), "settings vs script")
        for line in tpl.splitlines():  # a hint with two bracket pairs would be read as an item
            if line.startswith("("):
                self.assertTrue(line.endswith(")") and line.count("(") == 1, line)
        self.assertEqual(handoff_gather.extract(tpl, from_settings), [], "an untouched template has no items")
        scan = run(sys.executable, "scripts/plain_language_scan.py", "--text", ".github/pull_request_template.md",
                   cwd=self.repo, check=False)
        self.assertEqual(scan.returncode, 0, "hints left in a PR body must pass its scan:\n" + scan.stdout)
        filled = tpl.replace("## Could not check\n\n(Anything you could not run or verify, and what would check "
                             "it.)\n\n- None", "## Could not check\n\n- The load test: no staging account.")
        self.assertEqual(handoff_gather.extract(filled, from_settings), ["The load test: no staging account."])
        m = json.loads((self.repo / ".ai-workflow.json").read_text())
        self.assertEqual(m["files"][".github/pull_request_template.md"]["role"], "seeded")
        self.assertIn("Write the PR body from `.github/pull_request_template.md`",
                      (self.repo / "docs/_templates/builder-handoff.md").read_text())
        self.assertIn("Could not check", (self.repo / "docs/_templates/tester-handoff.md").read_text())
        review = (self.repo / "docs/REVIEW_CHECKLIST.md").read_text()
        self.assertIn("## Post the review (before the merge)", review)
        self.assertIn("**Unfixed notes** as a heading", review)
        self.assertIn("for each PR it lists as having none of them",
                      (self.repo / ".claude/skills/architect-handoff/SKILL.md").read_text())

    def test_manifest_records_roles_and_hashes(self):
        self.configure()
        m = json.loads((self.repo / ".ai-workflow.json").read_text())
        self.assertEqual(m["repo"], "o/demo")
        self.assertEqual(m["layers"], ["core"])
        self.assertEqual(m["files"]["docs/OPERATING_MODEL.md"]["role"], "managed")
        self.assertEqual(m["files"]["docs/PROJECT_STATE.md"]["role"], "seeded")
        self.assertEqual(m["files"]["CLAUDE.md"]["role"], "seeded")
        self.assertRegex(m["files"]["docs/TRACKER.md"]["sha256"], r"^[0-9a-f]{64}$")

    def test_all_packs_and_overlay(self):
        out = self.configure(*ALL)
        self.assertIn("packs/aws", out)
        claude = (self.repo / "CLAUDE.md").read_text()
        self.assertIn("## Accounts & access", claude)
        self.assertIn("## ExampleCo: AWS and GitHub", claude)
        self.assertIn("## Status reporting", claude)
        self.assertLess(claude.index("## Accounts & access"), claude.index("## Project rules"))
        self.assertLess(claude.index("## Status reporting"), claude.index("ai-workflow:managed:begin"))
        self.assertNotIn("\n\n\n", claude, "slot handling must not leave double blank lines")
        tracker = (self.repo / "docs/TRACKER.md").read_text()
        self.assertIn("gh api repos/o/demo/environments`\n- [ ] 0.a", tracker)
        self.assertIn("docs/_templates/tester-handoff.md", self.files())
        self.assertIn("docs/7_operate/status/jira.md", self.files())
        self.gate()

    def test_core_only_has_no_blank_line_runs(self):
        self.configure()
        for f in ["CLAUDE.md", "docs/TRACKER.md", "docs/README.md"]:
            self.assertNotIn("\n\n\n", (self.repo / f).read_text(), f)

    def test_overlay_pulls_in_its_required_pack(self):
        out = self.configure("--overlay", "exampleco")
        self.assertIn("packs/aws", out)

    def test_dry_run_writes_nothing(self):
        out = self.configure("--dry-run", *ALL)
        self.assertIn("DRY RUN", out)
        self.assertEqual(self.files(), [])

    def test_existing_files_are_skipped_not_overwritten(self):
        (self.repo / "README.md").write_text("mine\n")
        run("git", "add", "-A", cwd=self.repo)
        run("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init", cwd=self.repo)
        out = self.configure()
        self.assertIn("skipped (exists): README.md", out)
        self.assertEqual((self.repo / "README.md").read_text(), "mine\n")
        m = json.loads((self.repo / ".ai-workflow.json").read_text())
        self.assertEqual(m["files"]["README.md"]["skipped"], "existed")

    def test_force_overwrites(self):
        (self.repo / "README.md").write_text("mine\n")
        run("git", "add", "-A", cwd=self.repo)
        run("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init", cwd=self.repo)
        self.configure("--force")
        self.assertIn("# Demo", (self.repo / "README.md").read_text())

    def test_refuses_dirty_tree_unless_allowed(self):
        (self.repo / "scratch.txt").write_text("x")
        out = self.configure(expect=2)
        self.assertIn("uncommitted changes", out)
        self.configure("--allow-dirty")

    def test_refuses_second_run(self):
        self.configure()
        run("git", "add", "-A", cwd=self.repo)
        run("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "configured", cwd=self.repo)
        self.assertIn("already configured", self.configure(expect=2))

    def test_refuses_non_repo_and_unknown_pack(self):
        plain = Path(self._tmp.name) / "plain"
        plain.mkdir()
        rc = configure.main(["new", str(plain), "--name", "X"])
        self.assertEqual(rc, 2)
        self.assertIn("no such pack", self.configure("--packs", "nope", expect=2))

    def test_makes_no_git_changes(self):
        self.configure(*ALL)
        self.assertEqual(run("git", "branch", "--list", cwd=self.repo).stdout.strip(), "")  # still unborn main
        self.assertEqual(run("git", "status", "--porcelain", "--", ".", cwd=self.repo).stdout.count("A "), 0)


class TestIacPack(Base):
    def test_iac_opentofu_pack(self):
        out = self.configure("--packs", "iac-opentofu")
        self.assertIn("packs/aws", out, "iac-opentofu requires aws")
        files = self.files()
        for must in [".github/workflows/tofu-plan.yml", ".github/workflows/tofu-apply.yml", "scripts/check-apply-gate.py",
                     ".claude/skills/plan-review/SKILL.md", ".claude/skills/plan-review/scripts/plan_shape.py",
                     ".claude/skills/plan-review/scripts/test_plan_shape.py", "docs/4_build/02-ci-plan-and-apply.md"]:
            self.assertIn(must, files)
        for f in files:  # no overlay chosen, so nothing organisation-specific may appear
            text = (self.repo / f).read_text(encoding="utf-8", errors="ignore")
            self.assertNotRegex(text, ORG_SPECIFIC, f"organisation-specific text in {f}")
        claude = (self.repo / "CLAUDE.md").read_text()
        self.assertIn("## OpenTofu", claude)
        self.assertIn("TF_VAR_git_sha", claude)
        tracker = (self.repo / "docs/TRACKER.md").read_text()
        self.assertIn("gh api repos/o/demo/actions/oidc/customization/sub", tracker)
        self.gate()
        for cmd in (["scripts/check-apply-gate.py", "--self-test"], [".claude/skills/plan-review/scripts/test_plan_shape.py"]):
            r = run(sys.executable, *cmd, cwd=self.repo, check=False)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        # Text checks, so they run without PyYAML: the apply waits for the environment, the gate runs before any
        # cloud login, and both workflows pass the commit SHA.
        wf = self.repo / ".github/workflows"
        plan_text, apply_text = (wf / "tofu-plan.yml").read_text(), (wf / "tofu-apply.yml").read_text()
        for name, text in (("tofu-plan.yml", plan_text), ("tofu-apply.yml", apply_text)):
            self.assertNotIn("\t", text, f"{name}: tabs are invalid YAML indentation")
            self.assertRegex(text, r"(?m)^on:$", name)
            self.assertRegex(text, r"(?m)^jobs:$", name)
            self.assertIn("TF_VAR_git_sha: ${{ github.sha }}", text, name)
        self.assertRegex(apply_text, r"(?m)^    environment: apply$")
        self.assertLess(apply_text.index("name: The apply environment is still protected"),
                        apply_text.index("name: Assume the apply role"), "the gate check must run before any cloud login")
        self.assertLess(apply_text.index("tofu plan -input=false"), apply_text.index("tofu apply -input=false"))
        self.assertIn("tofu apply -input=false -no-color -auto-approve tfplan", apply_text, "apply the saved plan")
        self.assertIn("scripts/tofu-ci-ready.sh", files)

    def _blocks(self, text, work_job):
        setup = text[text.index("\n  setup:\n"):text.index(f"\n  {work_job}:\n")]
        work = text[text.index(f"\n  {work_job}:\n"):]
        return setup, work

    def test_unconfigured_guard_skips_and_cannot_bypass_the_gate(self):
        self.configure("--packs", "iac-opentofu")
        wf = self.repo / ".github/workflows"
        for name, job, var in (("tofu-plan.yml", "plan", "TOFU_PLAN_ROLE_ARN"), ("tofu-apply.yml", "apply", "TOFU_APPLY_ROLE_ARN")):
            setup, work = self._blocks((wf / name).read_text(), job)
            # the work job only runs when the setup job says ready
            self.assertIn("    needs: setup\n    if: needs.setup.outputs.ready == 'true'\n", work, name)
            # the setup job can't reach the cloud or an environment
            self.assertIn("    permissions:\n      contents: read\n    outputs:", setup, name)
            for forbidden in ("environment:", "id-token", "configure-aws-credentials", "tofu "):
                self.assertNotIn(forbidden, setup, f"{name}: setup job must not use {forbidden}")
            self.assertIn(f"ROLE_ARN: ${{{{ vars.{var} }}}}", setup, name)
        _, apply = self._blocks((wf / "tofu-apply.yml").read_text(), "apply")
        # the gate stays on the apply job, before any cloud login, and the job still waits for the environment
        self.assertIn("    environment: apply\n", apply)
        self.assertLess(apply.index("check-apply-gate.py --environment apply"), apply.index("configure-aws-credentials"))
        # the plan workflow still self-tests the gate on every PR, set up or not
        setup, _ = self._blocks((wf / "tofu-plan.yml").read_text(), "plan")
        self.assertIn("check-apply-gate.py --self-test", setup)

    def _ready(self, **env):
        out, summary = Path(self._tmp.name) / "out", Path(self._tmp.name) / "summary"
        out.write_text(""); summary.write_text("")
        base = {"PATH": "/usr/bin:/bin", "WORKFLOW": "Apply", "ROLE_VAR": "TOFU_APPLY_ROLE_ARN",
                "GITHUB_OUTPUT": str(out), "GITHUB_STEP_SUMMARY": str(summary)}
        r = subprocess.run(["/bin/bash", "scripts/tofu-ci-ready.sh"], cwd=self.repo, capture_output=True, text=True,
                           env={**base, **env})
        return r, out.read_text(), summary.read_text()

    def test_ready_script(self):
        self.configure("--packs", "iac-opentofu")
        r, out, summary = self._ready(STACK_DIR="stacks/main")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(out, "ready=false\n")
        self.assertIn("## Apply skipped: OpenTofu CI is not set up yet", summary)
        for missing in ("`TOFU_APPLY_ROLE_ARN` is not set", "`AWS_REGION` is not set", "`stacks/main` does not exist"):
            self.assertIn(missing, summary)
        self.assertIn("::notice title=Apply skipped::", r.stdout)
        (self.repo / "stacks/main").mkdir(parents=True)
        r, out, summary = self._ready(STACK_DIR="stacks/main", ROLE_ARN="arn:aws:iam::000000000000:role/x",
                                      AWS_REGION="us-east-1")
        self.assertEqual((r.returncode, out, summary), (0, "ready=true\n", ""), r.stdout + r.stderr)
        r, out, _ = self._ready(STACK_DIR="stacks/main", ROLE_ARN="x")  # region still missing
        self.assertEqual(out, "ready=false\n")
        for drop in ("WORKFLOW", "ROLE_VAR"):  # misuse exits 2, as documented, and writes no output
            r, out, _ = self._ready(STACK_DIR="stacks/main", **{drop: ""})
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertEqual(out, "")
            self.assertIn("set WORKFLOW (Plan or Apply) and ROLE_VAR", r.stderr)

    def test_iac_workflows_parse_as_yaml(self):
        """The full parse needs PyYAML (Homebrew's python3 has it; macOS /usr/bin/python3 doesn't). The safety checks
        above don't depend on it; only this structural parse is skipped without it."""
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML not installed: workflow YAML not parsed (text checks in test_iac_opentofu_pack still ran)")
        self.configure("--packs", "iac-opentofu")
        for wf in ("tofu-plan.yml", "tofu-apply.yml", "checks.yml"):
            doc = yaml.safe_load((self.repo / ".github/workflows" / wf).read_text())
            self.assertIn("jobs", doc, wf)
        apply = yaml.safe_load((self.repo / ".github/workflows/tofu-apply.yml").read_text())
        self.assertEqual(apply["jobs"]["apply"]["environment"], "apply")
        steps = [s.get("name", s.get("uses", "")) for s in apply["jobs"]["apply"]["steps"]]
        self.assertLess(steps.index("The apply environment is still protected"), steps.index("Assume the apply role"))
        plan = yaml.safe_load((self.repo / ".github/workflows/tofu-plan.yml").read_text())
        for doc, job in ((plan, "plan"), (apply, "apply")):
            self.assertEqual(doc["jobs"][job]["needs"], "setup")
            self.assertEqual(doc["jobs"][job]["if"], "needs.setup.outputs.ready == 'true'")
            self.assertEqual(doc["jobs"]["setup"]["permissions"], {"contents": "read"})
            self.assertNotIn("environment", doc["jobs"]["setup"])


SKILL_TEST = ".claude/skills/friday-status/scripts/test_check_status_note.py"
CHECKER = ".claude/skills/friday-status/scripts/check_status_note.py"
STATUS_PAGE = "docs/7_operate/status/README.md"
TOOLS = {"jira": "Jira", "linear": "Linear", "plane": "Plane"}
TOP_FILL = ("| Top item (the note's one link) | [FILL: the epic, project or parent item the work sits under: "
            "its key or name, and its full link] |")


class TestStatus(Base):
    """The Friday status routine (status pack) and the trackers' own pages (jira, linear, plane packs)."""

    def no_org_text(self):
        for f in self.files():  # no overlay chosen, so nothing organisation-specific may appear
            text = (self.repo / f).read_text(encoding="utf-8", errors="ignore")
            self.assertNotRegex(text, ORG_SPECIFIC, f"organisation-specific text in {f}")

    def fill_page(self, top: str, rows: str = "| ABC-2 | x | Done |"):
        page = self.repo / STATUS_PAGE
        text = page.read_text()
        self.assertIn(TOP_FILL, text)
        text = text.replace(TOP_FILL, f"| Top item (the note's one link) | {top} |")
        page.write_text(text.replace("| [FILL] | [FILL] | [FILL] |", rows, 1))

    def check_note(self, text: str):
        note = Path(self._tmp.name) / "note.txt"
        note.write_text(text)
        return run(sys.executable, CHECKER, str(note), cwd=self.repo, check=False)

    def test_status_pack_alone_lands_generic(self):
        out = self.configure("--packs", "status")
        files = self.files()
        for must in [STATUS_PAGE, "docs/_templates/status-recording-plan.md", ".claude/skills/friday-status/SKILL.md",
                     CHECKER, SKILL_TEST]:
            self.assertIn(must, files)
        for tool in TOOLS:
            self.assertNotIn(f"docs/7_operate/status/{tool}.md", files)
        self.no_org_text()
        page = (self.repo / STATUS_PAGE).read_text()
        self.assertIn("| Status day | Friday |\n| Top item (the note's one link) |", page,
                      "no tracker pack: no Tracker row, and the empty slot leaves no gap in the table")
        for shape in ("**Done this week**, **Next week**, **Waiting on**", "every bullet starts with its tracker key",
                      "exactly one link", "check_status_note.py", "plain_language_scan.py --text"):
            self.assertIn(shape, page)
        self.assertNotIn("\n\n\n", page)
        claude = (self.repo / "CLAUDE.md").read_text()
        self.assertIn("**Every Friday**, the `friday-status` skill", claude)
        self.assertIn("0.s2 First Friday status run", (self.repo / "docs/TRACKER.md").read_text())
        m = json.loads((self.repo / ".ai-workflow.json").read_text())
        self.assertEqual(m["files"][STATUS_PAGE]["role"], "seeded")
        self.assertEqual(m["files"][".claude/skills/friday-status/SKILL.md"]["role"], "managed")
        # only real fill-in markers are counted: none in the skill or its tests
        self.assertNotIn("friday-status", out.split("[FILL] markers left")[1])
        self.assertTrue((self.repo / CHECKER).stat().st_mode & 0o111)
        self.gate()
        r = run(sys.executable, SKILL_TEST, cwd=self.repo, check=False)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_each_tracker_pack_adds_its_page_and_pulls_in_status(self):
        for tool, name in TOOLS.items():
            with self.subTest(tool=tool):
                self.setUp()
                out = self.configure("--packs", tool)
                self.assertIn("packs/status", out)
                files = self.files()
                self.assertIn(STATUS_PAGE, files)
                self.assertIn(f"docs/7_operate/status/{tool}.md", files)
                for other in set(TOOLS) - {tool}:
                    self.assertNotIn(f"docs/7_operate/status/{other}.md", files)
                self.no_org_text()
                page = (self.repo / STATUS_PAGE).read_text()
                self.assertIn(f"| Status day | Friday |\n| Tracker | {name}: how Claude connects", page)
                self.assertIn(f"[its page]({tool}.md)", page)
                tool_page = (self.repo / f"docs/7_operate/status/{tool}.md").read_text()
                self.assertIn("claude mcp add --transport", tool_page)
                self.assertIn("[status page](README.md)", tool_page)
                self.assertNotIn("{{", tool_page)
                self.assertNotIn("\n\n\n", tool_page)
                tracker = (self.repo / "docs/TRACKER.md").read_text()
                self.assertIn(f"{name}: Claude connected", tracker)
                m = json.loads((self.repo / ".ai-workflow.json").read_text())
                self.assertEqual(m["layers"], ["core", "packs/status", f"packs/{tool}"])
                self.assertEqual(m["files"][f"docs/7_operate/status/{tool}.md"]["role"], "seeded")
                self.gate()

    def test_overlay_adds_its_jira_text_to_the_jira_page(self):
        self.configure("--packs", "jira", "--overlay", "exampleco")
        page = (self.repo / "docs/7_operate/status/jira.md").read_text()
        self.assertIn("### ExampleCo Jira", page)
        self.assertIn("https://exampleco.atlassian.net/browse/", page)
        self.assertIn("**The EX project** has only", page)
        self.assertIn('**Done**: no "Won\'t Do"', page)
        self.assertIn("**Where the Friday status note goes** (this note only;", page)
        self.assertIn("weekly status thread in #exampleco-platform", page)
        self.assertLess(page.index("## Plan limits worth knowing"), page.index("### ExampleCo Jira"))
        self.assertNotIn("ExampleCo", (self.repo / STATUS_PAGE).read_text())
        self.gate()

    def test_overlay_jira_text_needs_the_jira_pack(self):
        self.configure("--packs", "plane", "--overlay", "exampleco")
        for f in self.files():
            if f.startswith("docs/7_operate/status/"):
                self.assertNotIn("ExampleCo Jira", (self.repo / f).read_text(), f)
        self.gate()

    def test_checker_runs_on_the_installed_page(self):
        self.configure("--packs", "jira")
        note = ("*Demo*\n\n*Done this week*\n• ABC-2: done\n\n*Next week*\n• None\n\n*Waiting on*\n• None\n\n"
                "Jira: https://example.atlassian.net/browse/ABC-1\n")
        r = self.check_note(note)
        self.assertEqual(r.returncode, 2, "an unfilled page has no top item yet")
        self.assertIn("no top item", r.stderr)
        self.fill_page('[ABC-1 "Move it"](https://example.atlassian.net/browse/ABC-1)')
        r = self.check_note(note)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_top_item_link_with_no_key(self):
        # 0.13.0: a Linear project's link carries no key; the note must end with the link Settings gives.
        self.configure("--packs", "linear")
        link = "https://linear.app/demo/project/relaunch-1a2b3c4d"
        self.fill_page(f"[Relaunch]({link})", "| ENG-2 | x | Done |")
        body = "*Demo*\n\n*Done this week*\n• ENG-2: done\n\n*Next week*\n• None\n\n*Waiting on*\n• None\n\n"
        r = self.check_note(body + f"Linear: {link}\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = self.check_note(body + "Linear: https://linear.app/demo/project/other-9f9f\n")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn(f"should be to the top item {link}", r.stdout)

    def test_note_covering_two_trees(self):
        # 0.11.0: a Tree row in Settings means one more link at the end of the note, in order.
        self.configure("--packs", "status")
        text = (self.repo / STATUS_PAGE).read_text()
        self.assertIn("`| Tree (another link in the note) | [KEY \"title\"](link) |`", text)
        skill = (self.repo / ".claude/skills/friday-status/SKILL.md").read_text()
        self.assertIn("(if Settings has Tree rows, one", skill)
        self.assertIn("or one link per tree the status page lists", (self.repo / "CLAUDE.md").read_text())
        self.fill_page("ABC-1 |\n| Tree (another link in the note) | XYZ-5",
                       "| ABC-2 | x | Done |\n| XYZ-6 | y | Done |")
        body = "*Demo*\n\n*Done this week*\n• ABC-2: done\n• XYZ-6: done\n\n*Next week*\n• None\n\n*Waiting on*\n• None\n\n"
        r = self.check_note(body + "Jira: https://example.atlassian.net/browse/ABC-1\n")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("want exactly 2, one per tree: ABC-1, XYZ-5", r.stdout)
        r = self.check_note(body + "Jira: https://example.atlassian.net/browse/ABC-1\n"
                            "Status pages: https://example.atlassian.net/browse/XYZ-5\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.gate()


class TestAdd(Base):
    """configure.py add: packs into a repo that already exists, configured by ai-workflow or not."""

    def test_unconfigured_repo_gets_pack_core_file_and_paste_text(self):
        (self.repo / "CLAUDE.md").write_text("# Mine\n")
        (self.repo / "docs").mkdir()
        (self.repo / "docs/TRACKER.md").write_text("# T\n")
        self.commit()
        out = self.add("--packs", "jira", "--overlay", "exampleco", "--name", "Mine", "--owner", "Alex")
        files = self.files()
        for must in [STATUS_PAGE, ".claude/skills/friday-status/SKILL.md", SKILL_TEST, "scripts/plain_language_scan.py",
                     "scripts/plain_language_patterns.txt",  # the pack's core file brings its companion
                     "docs/_templates/status-recording-plan.md", ".ai-workflow.json"]:
            self.assertIn(must, files)
        self.assertNotIn("docs/4_build/01-local-tooling.md", files, "the overlay's own requirement (aws) isn't added")
        self.assertEqual((self.repo / "CLAUDE.md").read_text(), "# Mine\n", "existing files are never touched")
        self.assertIn("### ExampleCo Jira", (self.repo / "docs/7_operate/status/jira.md").read_text())
        self.assertIn("Alex posts it", (self.repo / STATUS_PAGE).read_text())
        for paste in ("--- paste into CLAUDE.md", "## Status reporting", "--- paste into docs/TRACKER.md", "0.s2",
                      "0.tj Jira", "--- paste into docs/README.md"):
            self.assertIn(paste, out)
        self.assertNotIn("--- paste into docs/7_operate/status/README.md", out,
                         "the status page was written in this run, with its Tracker row already in it")
        self.assertNotIn("## ExampleCo: AWS and GitHub", out, "the overlay's AWS text isn't offered without the aws pack")
        self.assertIn("! docs/PROJECT_STATE.md", out)
        self.assertNotIn("! docs/TRACKER.md", out)
        m = json.loads((self.repo / ".ai-workflow.json").read_text())
        self.assertEqual(m["layers"], ["packs/status", "packs/jira", "overlays/exampleco"])
        self.assertIsNone(m["configured"])
        self.assertEqual(m["additions"][0]["version"], configure.VERSION)
        self.assertEqual(m["files"]["scripts/plain_language_scan.py"]["layer"], "core")
        self.assertEqual(run("git", "log", "--oneline", cwd=self.repo).stdout.count("\n"), 1, "no commits made")
        for cmd in ([SKILL_TEST], ["scripts/plain_language_scan.py", "--self-test"]):
            r = run(sys.executable, *cmd, cwd=self.repo, check=False)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("already configured", self.configure(expect=2), "`new` still refuses afterwards")

    def test_installed_pack_gets_only_missing_files(self):
        self.configure("--packs", "status")
        (self.repo / STATUS_PAGE).write_text("# our tuned page\n")
        for p in sorted((self.repo / ".claude/skills/friday-status").rglob("*"), reverse=True):
            p.unlink() if p.is_file() else p.rmdir()
        (self.repo / ".claude/skills/friday-status").rmdir()
        self.commit()
        out = self.add("--packs", "jira")  # status is installed; jira is new and needs it
        self.assertIn("packs/status: already installed", out)
        self.assertIn("packs/jira: new", out)
        self.assertIn("+ .claude/skills/friday-status/SKILL.md", out)
        self.assertIn("+ docs/7_operate/status/jira.md", out)
        self.assertIn("--- paste into docs/7_operate/status/README.md, a row of the Settings table ---\n"
                      "| Tracker | Jira:", out)
        self.assertIn(f"= {STATUS_PAGE} (exists", out)
        self.assertEqual((self.repo / STATUS_PAGE).read_text(), "# our tuned page\n")
        m = json.loads((self.repo / ".ai-workflow.json").read_text())
        self.assertEqual(m["layers"], ["core", "packs/status", "packs/jira"], "no duplicate layer entries")
        self.assertEqual(m["version"], configure.VERSION)
        self.assertEqual(len(m["additions"]), 1)
        self.assertEqual(m["project_name"], "Demo", "name and owner come from the manifest")
        self.gate()

    def test_core_files_and_rules(self):
        (self.repo / "CLAUDE.md").write_text("# Mine\n")
        (self.repo / "docs/7_operate").mkdir(parents=True)
        (self.repo / "docs/7_operate/people.md").write_text("# our people\n")
        self.commit()
        out = self.add("--core", "docs/7_operate/people.md,docs/7_operate/standing-approvals.md,scripts/check-links.py,"
                       "docs/_templates/notice.md", "--claude-rules", "--name", "Mine", "--owner", "Alex")
        files = self.files()
        for must in ["docs/7_operate/standing-approvals.md", "scripts/check-links.py", "scripts/check-links.allow",
                     "docs/_templates/notice.md"]:
            self.assertIn(must, files)
        self.assertEqual((self.repo / "docs/7_operate/people.md").read_text(), "# our people\n")
        self.assertIn("= docs/7_operate/people.md (exists", out)
        # the rules block is printed rendered, with its links to files this repo lacks listed
        self.assertIn("--- the core rules: paste into CLAUDE.md", out)
        self.assertIn("<!-- ai-workflow:managed:begin", out)
        self.assertIn("**Alex sends every note.**", out)
        self.assertNotRegex(out, r"\{\{[A-Z][A-Z0-9_]*\}\}")
        self.assertIn("! docs/OPERATING_MODEL.md", out)
        self.assertNotIn("! docs/7_operate/standing-approvals.md", out, "files written in this run aren't missing")
        # a link to a missing file is printed as plain text, so pasting it can't break the link checker
        self.assertNotIn("](docs/OPERATING_MODEL.md)", out)
        self.assertIn("`docs/OPERATING_MODEL.md`", out)
        self.assertIn("](docs/7_operate/standing-approvals.md)", out, "links to files that exist are kept")
        m = json.loads((self.repo / ".ai-workflow.json").read_text())
        self.assertEqual(m["layers"], [], "core files alone don't make the repo a core install")
        self.assertEqual(m["additions"][0]["core_files"][0], "docs/7_operate/people.md")
        self.assertEqual(m["files"]["docs/7_operate/standing-approvals.md"]["role"], "seeded")
        self.assertEqual(m["files"]["docs/_templates/notice.md"]["role"], "managed")
        run("git", "add", "-A", cwd=self.repo)
        r = run(sys.executable, "scripts/check-links.py", "--self-test", cwd=self.repo, check=False)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        # a pack's expected file written by --core in the same run isn't flagged as missing
        (self.repo / "docs/7_operate/standing-approvals.md").unlink()
        self.commit("x")
        out2 = self.add("--packs", "jira", "--core", "docs/7_operate/standing-approvals.md")
        self.assertIn("+ docs/7_operate/standing-approvals.md", out2)
        self.assertNotIn("! docs/7_operate/standing-approvals.md", out2)

    def test_core_handoff_skill_brings_its_companions(self):
        (self.repo / "CLAUDE.md").write_text("# Mine\n")
        self.commit()
        out = self.add("--core", ".claude/skills/architect-handoff/SKILL.md", "--name", "Mine", "--owner", "Alex")
        for rel in (".claude/skills/architect-handoff/scripts/handoff_gather.py",
                    ".claude/skills/architect-handoff/scripts/test_handoff_gather.py",
                    "docs/7_operate/architect-handoff.md", "docs/8_issues/design-queue.md",
                    "docs/8_issues/follow-ups.md", "docs/8_issues/not-ours.md"):
            self.assertIn(f"+ {rel}", out)
            self.assertTrue((self.repo / rel).is_file(), rel)

    def test_rules_only_writes_nothing(self):
        run("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "i", cwd=self.repo)
        out = self.add("--claude-rules", "--name", "X", "--owner", "Alex")
        self.assertIn("**Alex sends every note.**", out)
        self.assertEqual(self.files(), [], "printing the rules creates no files, not even the record")
        self.assertIn("not core file(s): docs/nope.md", self.add("--core", "docs/nope.md", "--name", "X", expect=2))
        self.assertIn("needs --packs, --core or --claude-rules", self.add("--name", "X", expect=2))

    def test_refusals_and_dry_run(self):
        run("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "i", cwd=self.repo)
        self.assertIn("pass --name", self.add("--packs", "jira", expect=2))
        out = self.add("--packs", "jira", "--name", "X", "--dry-run")
        self.assertIn("DRY RUN", out)
        self.assertEqual(self.files(), [])
        (self.repo / "scratch.txt").write_text("x")
        self.assertIn("uncommitted changes", self.add("--packs", "jira", "--name", "X", expect=2))
        self.assertIn("no such pack", self.add("--packs", "nope", "--name", "X", "--allow-dirty", expect=2))


STUB_AWS = """#!/bin/bash
[ -n "${HOME:-}" ] || { echo '$HOME is not defined' >&2; exit 1; }
case "$AWS_PROFILE" in
  good) echo 111111111111 ;;
  other) echo 222222222222 ;;
  *) echo "The config profile ($AWS_PROFILE) could not be found" >&2; exit 255 ;;
esac
"""


class TestAwsProfileCheck(Base):
    def setUp(self):
        super().setUp()
        self.configure("--packs", "aws")
        self.bin = Path(self._tmp.name) / "bin"
        self.bin.mkdir()
        (self.bin / "aws").write_text(STUB_AWS)
        (self.bin / "aws").chmod(0o755)
        self.env = dict(__import__("os").environ, PATH=f"{self.bin}:/usr/bin:/bin")

    def check(self, *args, env=None):
        return subprocess.run(["/bin/bash", "scripts/aws-profile-check.sh", *args], cwd=self.repo, capture_output=True,
                              text=True, env=env or self.env)

    def set_table(self, rows):
        claude = self.repo / "CLAUDE.md"
        text = claude.read_text()
        start = text.index("| [FILL: name]")
        end = text.index("\n", start)
        claude.write_text(text[:start] + "\n".join(rows) + text[end:])

    def test_table_profiles_ok_mismatch_and_fail(self):
        self.set_table(["| tools | `111111111111` | deploy | `good` |",
                        "| qa | 999999999999 | consumer | other |",
                        "| gone | [FILL] | x | missing |",
                        "| mgmt | `111111111111` | mgmt | `good`, `other` |"])
        r = self.check()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"OK +good +111111111111")
        self.assertRegex(r.stdout, r"MISMATCH +other +reached 222222222222, the table says 999999999999")
        self.assertRegex(r.stdout, r"FAIL +missing +The config profile \(missing\) could not be found")
        # a cell with two profiles: each is checked on its own, against the row's ID
        self.assertNotIn("good,other", r.stdout)
        self.assertEqual(len(re.findall(r"OK +good +111111111111", r.stdout)), 2, r.stdout)
        self.assertRegex(r.stdout, r"MISMATCH +other +reached 222222222222, the table says 111111111111")
        self.assertEqual(len(r.stdout.strip().splitlines()), 5, r.stdout)

    def test_profiles_from_arguments(self):
        r = self.check("good", "other")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(r.stdout.count("OK "), 2)

    def test_unfilled_table_is_usage_error(self):
        r = self.check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("no profiles in CLAUDE.md's accounts table yet", r.stderr)

    def test_list_reads_config_without_aws(self):
        cfg = Path(self._tmp.name) / "config"
        cfg.write_text("[default]\nregion = us-east-1\n[profile a-admin]\ngranted_sso_account_id     = 111111111111\n"
                       "granted_sso_role_name      = admin\ncredential_process = granted credential-process --profile a-admin\n"
                       "[profile b-readonly]\ngranted_sso_account_id = 222222222222\ngranted_sso_role_name = readonly\n")
        r = self.check("--list", env=dict(self.env, AWS_CONFIG_FILE=str(cfg), PATH="/usr/bin:/bin"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r"a-admin +111111111111 +admin")
        self.assertRegex(r.stdout, r"b-readonly +222222222222 +readonly")
        self.assertNotIn("default", r.stdout)


class TestNewRepo(unittest.TestCase):
    """new_repo.py end to end in a temp dir. Git identity comes from the environment so the test runs anywhere."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ai-workflow-newrepo-")
        self.path = Path(self._tmp.name) / "thing"
        import os
        # Newer git repacks in the background after a commit (`maintenance --auto --detach`), which races with
        # deleting the temp dir: turn automatic maintenance and gc off for these runs.
        self.env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                        GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="maintenance.auto",
                        GIT_CONFIG_VALUE_0="false", GIT_CONFIG_KEY_1="gc.auto", GIT_CONFIG_VALUE_1="0")

    def tearDown(self):
        self._tmp.cleanup()

    def run_new(self, *extra):
        return subprocess.run([sys.executable, str(WORKFLOW / "new_repo.py"), str(self.path), "--name", "Thing",
                               "--repo", "o/thing", *extra], capture_output=True, text=True, env=self.env)

    def test_creates_configures_gates_and_commits(self):
        r = self.run_new("--packs", "aws,iac-opentofu,jira", "--overlay", "exampleco")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        log = run("git", "log", "--format=%s", "setup/workflow", cwd=self.path).stdout.split("\n")
        self.assertEqual(log[:2], [f"Configure ai-workflow ({configure.VERSION})", "Initial commit"])
        self.assertEqual(run("git", "log", "--format=%s", "main", cwd=self.path).stdout.strip(), "Initial commit")
        self.assertEqual(run("git", "status", "--porcelain", cwd=self.path).stdout, "")
        self.assertEqual(run("git", "remote", cwd=self.path).stdout, "", "must not add a remote")
        for gate in ("PASS  links", "PASS  plain-language scanner self-test", "PASS  apply gate self-test",
                     "PASS  skill tests .claude/skills/plan-review/scripts/test_plan_shape.py",
                     f"PASS  skill tests {SKILL_TEST}"):
            self.assertIn(gate, r.stdout)
        self.assertIn("architect-kickoff.md", r.stdout)
        self.assertNotIn("git checkout -b setup/workflow && git add -A", r.stdout, "configure.py's own next steps are suppressed")

    def test_refuses_existing_path_and_dry_run_creates_nothing(self):
        r = self.run_new("--dry-run", "--packs", "aws")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("DRY RUN", r.stdout)
        self.assertFalse(self.path.exists())
        self.path.mkdir()
        r = self.run_new()
        self.assertEqual(r.returncode, 2)
        self.assertIn("already exists", r.stderr)

    def test_unknown_pack_in_dry_run(self):
        self.assertEqual(self.run_new("--dry-run", "--packs", "nope").returncode, 2)


LAYERS = WORKFLOW / "layers"
SCANNER = LAYERS / "core" / "files" / "scripts" / "plain_language_scan.py"
# The lint rules a typical Python repo here uses (line length 100; pyflakes, imports, bugbear, pyupgrade, args, simplify).
RUFF_RULES = ["--line-length", "100", "--select", "E,F,I,B,UP,ARG,SIM"]


def load_scanner():
    spec = importlib.util.spec_from_file_location("plain_language_scan", SCANNER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestShippedScripts(unittest.TestCase):
    """Every Python file a repo gets must pass the lint its own CI runs, so no repo has to exclude it."""

    def shipped(self):
        found = sorted(LAYERS.rglob("*.py"))
        self.assertGreaterEqual(len(found), 7)
        return found

    def test_lines_fit_100_columns(self):
        long = [f"{f.relative_to(LAYERS)}:{n}: {len(line)}" for f in self.shipped()
                for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1) if len(line) > 100]
        self.assertEqual(long, [])

    def test_ruff_clean_for_python_3_9_and_3_12(self):
        ruff = os.environ.get("AI_WORKFLOW_RUFF") or shutil.which("ruff")
        if not ruff:
            self.skipTest("no ruff: set AI_WORKFLOW_RUFF to a ruff binary, or put ruff on PATH")
        for target in ("py39", "py312"):
            r = run(ruff, "check", "--isolated", "--no-cache", "--target-version", target, *RUFF_RULES,
                    *map(str, self.shipped()), check=False)
            self.assertEqual(r.returncode, 0, f"{target}:\n{r.stdout}{r.stderr}")


class TestScanner(Base):
    def scan_text(self, text, *extra):
        f = self.repo / "draft.md"
        f.write_text(text, encoding="utf-8")
        return run(sys.executable, str(SCANNER), "--text", str(f), *extra, check=False)

    def test_must_fix_fails_and_judgement_only_lists(self):
        r = self.scan_text("In order to save money, I utilized the robust old image.\n")
        self.assertEqual(r.returncode, 1, r.stdout)
        for kind in ("must fix (3)", "[filler]", "[simpler word]", "[machine-sounding]"):
            self.assertIn(kind, r.stdout)
        long = "The servers were moved to the new site last week by the team, and nobody using them " \
               "noticed any change at all.\n"
        r = self.scan_text(long)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("[long sentence]", r.stdout)
        self.assertIn("[passive?]", r.stdout)
        self.assertIn("clean: nothing to fix", r.stdout)
        self.assertEqual(self.scan_text(long, "--strict").returncode, 1)
        r = self.scan_text("I moved two servers on Monday. Nobody saw a change.\n", "--strict")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "clean: nothing to fix"))

    def test_codes_still_fail_and_code_blocks_skip_style(self):
        r = self.scan_text("Meets REQ-4 in Phase B.\n\n```\nin order to utilize it\n```\n")
        self.assertEqual(r.returncode, 1)
        self.assertIn("[requirement ID]", r.stdout)
        self.assertIn("[phase ID]", r.stdout)
        self.assertNotIn("[filler]", r.stdout)

    def test_suggest_lists_shapes_from_tracked_markdown(self):
        (self.repo / "a.md").write_text("See §4, §5 and §6. Then B1, B2 and B3. REQ-1, REQ-2, REQ-3.\n",
                                        encoding="utf-8")
        (self.repo / "untracked.md").write_text("Z1 Z2 Z3 Z4\n", encoding="utf-8")
        run("git", "add", "a.md", cwd=self.repo)
        r = run(sys.executable, str(SCANNER), "--suggest", cwd=self.repo, check=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("§n", r.stdout)
        self.assertIn(r"project code: \bB\d+\b", r.stdout)
        self.assertRegex(r.stdout, r"REQ-n .*already caught")
        self.assertNotIn("Zn", r.stdout)

    def test_pr_skips_the_scanners_own_files_and_checks_the_body(self):
        mod = load_scanner()
        view = {"title": "Add the scanner", "body": "In order to help, this adds it.",
                "commits": [{"oid": "abcdef123456", "messageHeadline": "Add it", "messageBody": ""}]}
        diff = ("+++ b/scripts/plain_language_patterns.txt\n@@ -0,0 +1,1 @@\n+review code: ADR-001\n"
                "+++ b/docs/x.md\n@@ -0,0 +1,1 @@\n+See ADR-002.\n")
        mod.gh = lambda *a: json.dumps(view) if a[1] == "view" else diff
        fix, _judge, _grade = mod.scan_pr("1", "o/r", *mod.load_patterns(Path("/nonexistent")))
        text = "\n".join(fix)
        self.assertIn("ADR-002", text)
        self.assertNotIn("ADR-001", text)
        self.assertIn("body:1: [filler]", text)


SKILL = ".claude/skills/friday-status/SKILL.md"


def edit(path: Path, old: str, new: str):
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


class TestSync(Base):
    """configure.py sync, against a copy of the layers changed the way a later ai-workflow version would change them."""

    def setUp(self):
        super().setUp()
        self.layers = Path(self._tmp.name) / "layers"
        shutil.copytree(configure.LAYERS, self.layers)
        self.saved = (configure.LAYERS, configure.old_configure)

    def tearDown(self):
        configure.LAYERS, configure.old_configure = self.saved
        configure._OLD.clear()
        super().tearDown()

    def sync(self, *extra, expect=0):
        configure.LAYERS = self.layers  # "the new ai-workflow version"
        try:
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = configure.main(["sync", str(self.repo), "--date", "2026-02-01", *extra])
        finally:
            configure.LAYERS = self.saved[0]
        self.assertEqual(rc, expect, f"stdout:\n{out.getvalue()}\nstderr:\n{err.getvalue()}")
        return out.getvalue() + err.getvalue()

    def manifest(self):
        return json.loads((self.repo / ".ai-workflow.json").read_text())

    def template(self, rel, layer="core"):
        return self.layers / ("core" if layer == "core" else layer) / "files" / rel

    def test_cache_files_never_ship_and_a_recorded_one_is_dropped(self):
        # 0.11.1: 0.11.0 shipped a `.ruff_cache` file left in a pack folder, and recorded it as managed.
        self.configure("--packs", "status")
        self.commit("setup")
        pack = self.layers / "packs/status/files"
        for junk in (".ruff_cache/0.15.16/362934801565155139", ".ruff_cache/CACHEDIR.TAG",
                     ".claude/skills/friday-status/scripts/__pycache__/check_status_note.cpython-314.pyc",
                     ".pytest_cache/v/cache/lastfailed", "docs/.DS_Store"):
            (pack / junk).parent.mkdir(parents=True, exist_ok=True)
            (pack / junk).write_text("cache\n")
        out = self.sync("--dry-run")
        self.assertNotIn("cache", out.lower())
        self.assertNotIn("added", out)
        self.assertNotIn("DS_Store", out)
        # a repo synced with 0.11.0 has the stray file on disk and in its record
        rel = ".ruff_cache/0.15.16/362934801565155139"
        (self.repo / rel).parent.mkdir(parents=True)
        (self.repo / rel).write_text("cache\n")
        m = self.manifest()
        m["files"][rel] = {"role": "managed", "layer": "packs/status", "sha256": configure.sha(b"cache\n")}
        m.setdefault("syncs", []).append({"version": "0.11.0", "added": [rel], "files": [rel]})
        (self.repo / ".ai-workflow.json").write_text(json.dumps(m, indent=2) + "\n")
        self.commit("synced with 0.11.0")
        out = self.sync()
        self.assertIn("a cache file an older ai-workflow shipped by mistake: dropped from .ai-workflow.json", out)
        self.assertIn(f"- {rel}", out)
        self.assertIn("Wrote only .ai-workflow.json (recorded the CLAUDE.md block; dropped a cache file from the record)",
                      out)
        m = self.manifest()
        self.assertNotIn(rel, m["files"])
        self.assertEqual(m["syncs"][-1]["dropped"], [rel])
        self.assertTrue((self.repo / rel).exists(), "sync deletes nothing, not even the stray file")
        self.commit("re-synced")
        self.assertIn("Nothing to change.", self.sync())

    def test_files_ai_workflow_git_ignores_are_not_template_files(self):
        root = Path(self._tmp.name) / "fake-ai-workflow"
        files = root / "layer/files"
        for rel in ("a.md", "scripts/run.py", "secret.local", ".ruff_cache/x", "scripts/__pycache__/run.pyc"):
            (files / rel).parent.mkdir(parents=True, exist_ok=True)
            (files / rel).write_text("x\n")
        (root / ".gitignore").write_text("*.local\n")
        run("git", "init", "-q", cwd=root)
        found = [rel for rel, _ in configure.layer_files({"dir": root / "layer"})]
        self.assertEqual(found, ["a.md", "scripts/run.py"])
        for rel, want in ((".ruff_cache/0/x", True), ("a/__pycache__/b.pyc", True), ("b.pyc", True),
                          ("docs/.DS_Store", True), ("docs/cache.md", False), (".github/workflows/x.yml", False),
                          (".claude/skills/a/SKILL.md", False)):
            self.assertEqual(configure.is_junk(rel), want, rel)

    def test_sync_adds_the_handoff_skill_and_keeps_a_repos_own_lists(self):
        # A repo set up before 0.14.0: no skill, no settings page; its own design queue already exists.
        self.configure()
        new_files = [".claude/skills/architect-handoff/SKILL.md",
                     ".claude/skills/architect-handoff/scripts/handoff_gather.py",
                     ".claude/skills/architect-handoff/scripts/test_handoff_gather.py",
                     "docs/7_operate/architect-handoff.md", "docs/8_issues/design-queue.md",
                     "docs/8_issues/follow-ups.md", "docs/8_issues/not-ours.md",
                     ".github/pull_request_template.md"]
        m = self.manifest()
        for rel in new_files:
            (self.repo / rel).unlink()
            del m["files"][rel]
        (self.repo / "docs/8_issues/design-queue.md").write_text("# Our own queue\n")
        (self.repo / ".github/pull_request_template.md").write_text("## Ours\n")
        (self.repo / ".ai-workflow.json").write_text(json.dumps(m, indent=2) + "\n")
        self.commit("older repo")
        out = self.sync()
        kept = ("docs/8_issues/design-queue.md", ".github/pull_request_template.md")
        for rel in new_files:
            if rel not in kept:
                self.assertIn(f"+ {rel}", out)
        self.assertNotIn("design-queue.md", out, "a seeded file the repo already has is its own")
        self.assertNotIn("pull_request_template", out)
        self.assertEqual((self.repo / ".github/pull_request_template.md").read_text(), "## Ours\n")
        self.assertEqual((self.repo / "docs/8_issues/design-queue.md").read_text(), "# Our own queue\n")
        self.assertTrue((self.repo / ".claude/skills/architect-handoff/scripts/handoff_gather.py").stat().st_mode
                        & 0o111)

    def test_updates_merges_and_leaves_the_rest(self):
        self.configure("--packs", "status")
        self.commit("setup")  # as new_repo.py does: the history then holds the version ai-workflow wrote
        r = self.repo
        # this repo's own edits
        edit(r / "docs/OPERATING_MODEL.md", "\n", "\nOur note at the top.\n")
        edit(r / SKILL, "**Last verified:** not yet run", "**Last verified:** 2026-01-20, first real run")
        edit(r / "docs/_templates/notice.md", "# Notice:", "# Our notice:")
        (r / "docs/7_operate/people.md").write_text("# our people\n")
        (r / "scripts/scope-check.sh").unlink()
        edit(r / "CLAUDE.md", "## Vision", "## Vision (ours)")
        self.commit("our edits")
        # the new template
        for rel in ("docs/REVIEW_CHECKLIST.md", "docs/OPERATING_MODEL.md"):
            self.template(rel).write_text(self.template(rel).read_text() + "\nA new closing line.\n")
        sk = self.template(SKILL, "packs/status")
        sk.write_text(sk.read_text() + "\nA new last step.\n")
        edit(self.template("docs/_templates/notice.md"), "# Notice:", "# Heads-up:")
        edit(self.template("docs/7_operate/people.md"), "\n", "\nA new line in a seeded file.\n")
        (self.template("docs/new-page.md")).write_text("# New page for {{PROJECT_NAME}}\n")
        self.template("docs/_templates/proposal.md").unlink()
        edit(self.template("CLAUDE.md"), "- **Process rules live in the repo",
             "- **A new working agreement.**\n- **Process rules live in the repo")
        before = self.manifest()

        dry = self.sync("--dry-run")
        self.assertIn("DRY RUN", dry)
        self.assertEqual(self.manifest(), before, "a dry run writes nothing")
        self.assertEqual(run("git", "status", "--porcelain", cwd=r).stdout, "")

        out = self.sync("--diff")
        self.assertIn("~ docs/REVIEW_CHECKLIST.md", out)
        self.assertTrue((r / "docs/REVIEW_CHECKLIST.md").read_text().endswith("A new closing line.\n"))
        # merged: our edit and the template's change both kept
        for rel in ("docs/OPERATING_MODEL.md", SKILL):
            self.assertRegex(out, rf"merged: .*\n(?:    ~ .*\n)*    ~ {re.escape(rel)}")
        om = (r / "docs/OPERATING_MODEL.md").read_text()
        self.assertIn("Our note at the top.", om)
        self.assertIn("A new closing line.", om)
        skill = (r / SKILL).read_text()
        self.assertIn("2026-01-20, first real run", skill)
        self.assertIn("A new last step.", skill)
        # conflict: left alone, with the template's change shown
        self.assertIn("! docs/_templates/notice.md", out)
        self.assertIn("# Our notice:", (r / "docs/_templates/notice.md").read_text())
        self.assertIn("+# Heads-up:", out)
        # seeded: reported, never touched
        self.assertIn("? docs/7_operate/people.md", out)
        self.assertEqual((r / "docs/7_operate/people.md").read_text(), "# our people\n")
        # added, removed here, gone from the template
        self.assertEqual((r / "docs/new-page.md").read_text(), "# New page for Demo\n")
        self.assertIn("- scripts/scope-check.sh", out)
        self.assertFalse((r / "scripts/scope-check.sh").exists(), "a file removed here stays removed")
        self.assertIn("- docs/_templates/proposal.md", out)
        self.assertTrue((r / "docs/_templates/proposal.md").exists(), "never deleted")
        # CLAUDE.md: the managed block updated, the rest left as ours
        claude = (r / "CLAUDE.md").read_text()
        self.assertIn("- **A new working agreement.**", claude)
        self.assertIn("## Vision (ours)", claude)
        self.assertIn("CLAUDE.md managed block: updated", out)
        self.assertNotIn("? CLAUDE.md", out, "a change inside the block isn't also reported as a seeded change")
        # the record
        m = self.manifest()
        s = m["syncs"][-1]
        self.assertEqual(s["version"], configure.VERSION)
        self.assertEqual(s["updated"], ["docs/REVIEW_CHECKLIST.md"])
        self.assertEqual(sorted(s["merged"]), sorted([SKILL, "docs/OPERATING_MODEL.md"]))
        self.assertEqual(s["added"], ["docs/new-page.md"])
        new_sha = hashlib.sha256((r / "docs/REVIEW_CHECKLIST.md").read_bytes()).hexdigest()
        self.assertEqual(m["files"]["docs/REVIEW_CHECKLIST.md"]["sha256"], new_sha)
        self.assertIn("claude_block", m)
        self.assertEqual(run("git", "log", "--oneline", cwd=r).stdout.count("\n"), 2, "no commits made")

        # a second sync has nothing to bring; the conflict and the seeded change are still listed
        self.commit("synced")
        again = self.sync()
        self.assertIn("Nothing to change.", again)
        self.assertIn("! docs/_templates/notice.md", again)
        self.assertIn("CLAUDE.md managed block: up to date", again)

    def test_a_second_sync_keeps_the_first_written_date(self):
        self.configure()  # {{DATE}} = 2026-01-02 in the operating model's "As of" line
        self.commit("setup")
        tpl = self.template("docs/OPERATING_MODEL.md")
        tpl.write_text(tpl.read_text() + "\nA new closing line.\n")
        dry = self.sync("--dry-run", "--diff")
        self.assertIn("+++ docs/OPERATING_MODEL.md (after sync)", dry, "--diff shows what an update writes")
        self.assertIn("+A new closing line.", dry)
        self.sync()
        om = (self.repo / "docs/OPERATING_MODEL.md").read_text()
        self.assertIn("As of 2026-01-02", om)
        self.assertIn("A new closing line.", om)
        self.commit("synced")
        again = self.sync("--date", "2026-03-01")  # a later day: the date must not change
        self.assertIn("Nothing to change.", again)
        self.assertNotIn("~ docs/OPERATING_MODEL.md", again)
        self.assertEqual(len(self.manifest()["syncs"]), 1, "a sync with nothing to change records nothing")

    def test_add_only_repo_syncs_its_files_and_core_files_only(self):
        (self.repo / "CLAUDE.md").write_text("# Mine\n")
        self.commit()
        self.add("--packs", "jira", "--name", "Mine", "--owner", "Alex")
        self.commit("add")
        scan = "scripts/plain_language_scan.py"
        self.template(scan).write_text(self.template(scan).read_text() + "# a template change\n")
        self.template("docs/brand-new-core-page.md").write_text("# new\n")
        out = self.sync()
        self.assertIn(f"~ {scan}", out)
        self.assertFalse((self.repo / "docs/brand-new-core-page.md").exists(),
                         "core isn't installed here, so new core files aren't added")
        self.assertIn("CLAUDE.md managed block: none", out)

    def test_add_only_repo_gets_block_updates_once_it_pastes_the_block(self):
        (self.repo / "CLAUDE.md").write_text("# Mine\n\nOur own rules.\n")
        self.commit()
        out = self.add("--packs", "jira", "--name", "Mine", "--owner", "Alex", "--claude-rules")
        end = "<!-- ai-workflow:managed:end -->"
        block = out[out.index("<!-- ai-workflow:managed:begin"):out.index(end) + len(end)]
        self.assertNotIn("](docs/OPERATING_MODEL.md)", block, "add prints links to missing files as plain text")
        claude = self.repo / "CLAUDE.md"
        claude.write_text(claude.read_text() + "\n" + block + "\n")
        self.commit("paste the rules")

        first = self.sync()
        self.assertIn("CLAUDE.md managed block: up to date", first)
        rec = self.manifest()["claude_block"]
        self.assertEqual(rec["sha256"], hashlib.sha256((block + "\n").encode()).hexdigest(),
                         "the block as pasted (with its closing newline) is recorded")
        self.commit("synced")
        self.assertIn("Nothing to change.", self.sync(), "recorded once, not every time")

        # the template changes inside the block: an unedited block is replaced, its plain-text links kept plain
        snapshot = Path(self._tmp.name) / "layers-then"
        shutil.copytree(self.layers, snapshot)
        edit(self.template("CLAUDE.md"), "- **Process rules live in the repo",
             "- **A new working agreement.**\n- **Process rules live in the repo")
        out = self.sync()
        self.assertIn("CLAUDE.md managed block: updated", out)
        text = claude.read_text()
        self.assertIn("- **A new working agreement.**", text)
        self.assertNotIn("](docs/OPERATING_MODEL.md)", text)
        self.assertTrue(text.startswith("# Mine\n\nOur own rules.\n"), "the rest of CLAUDE.md is untouched")
        self.commit("synced again")

        # edited inside the markers, and the template changes again: merged, against the block as last synced
        edit(claude, "- **A new working agreement.**", "- **A new working agreement.** Ours, reworded.")
        self.commit("our edit")
        shutil.rmtree(snapshot)
        shutil.copytree(self.layers, snapshot)  # ai-workflow as of the last sync
        edit(self.template("CLAUDE.md"), "## Shell\n", "## Shell\n\n- A new shell rule.\n")

        class AiWorkflowThen:
            @staticmethod
            def load_layer(kind, name):
                configure.LAYERS, now = snapshot, configure.LAYERS
                try:
                    return configure.load_layer(kind, name)
                finally:
                    configure.LAYERS = now
            build_plan = staticmethod(configure.build_plan)

        configure.old_configure = lambda commit: AiWorkflowThen
        out = self.sync()
        self.assertIn("CLAUDE.md managed block: merged", out)
        text = claude.read_text()
        self.assertIn("Ours, reworded.", text)
        self.assertIn("- A new shell rule.", text)

    def test_base_from_the_workflow_commit_when_history_lacks_it(self):
        self.configure()  # not committed: this repo's history can't supply the version ai-workflow wrote
        edit(self.repo / "docs/OPERATING_MODEL.md", "\n", "\nOur note at the top.\n")
        tpl = self.template("docs/OPERATING_MODEL.md")
        tpl.write_text(tpl.read_text() + "\nA new closing line.\n")
        configure.old_configure = lambda commit: None
        self.assertIn("! docs/OPERATING_MODEL.md", self.sync("--dry-run", "--allow-dirty"))

        original = self.saved[0]

        class OldAiWorkflow:  # stands in for ai-workflow at the recorded commit: the unchanged layers
            @staticmethod
            def load_layer(kind, name):
                configure.LAYERS, now = original, configure.LAYERS
                try:
                    return configure.load_layer(kind, name)
                finally:
                    configure.LAYERS = now
            build_plan = staticmethod(configure.build_plan)

        configure.old_configure = lambda commit: OldAiWorkflow
        out = self.sync("--allow-dirty")
        self.assertIn("~ docs/OPERATING_MODEL.md", out)
        om = (self.repo / "docs/OPERATING_MODEL.md").read_text()
        self.assertIn("Our note at the top.", om)
        self.assertIn("A new closing line.", om)

    def test_block_base_found_after_a_pack_was_added_later(self):
        # 0.14.0 fix: a repo set up with `new`, then given a pack with `add`, records the added pack in its layers;
        # rebuilding the CLAUDE.md `new` wrote must leave that pack out, or the block's base is never found.
        self.check_block_base_after_add("jira")

    def test_block_base_found_when_the_added_pack_requires_one_already_there(self):
        # iac-opentofu requires aws, so the addition's own layer list names aws too, though `new` wrote with it.
        self.check_block_base_after_add("iac-opentofu")

    def check_block_base_after_add(self, pack):
        self.configure("--packs", "aws")
        edit(self.repo / "CLAUDE.md", "## Vision", "## Vision (filled in before the first commit)")
        self.commit("setup, already edited: history can't supply the version ai-workflow wrote")
        self.add("--packs", pack)
        self.commit(f"{pack} added")
        tpl = self.template("CLAUDE.md")
        edit(tpl, "## Shell\n", "## Shell\n\n- A new shell rule.\n")
        original = self.saved[0]

        class OldWorkflow:  # ai-workflow at the recorded commit: the unchanged layers
            @staticmethod
            def load_layer(kind, name):
                configure.LAYERS, now = original, configure.LAYERS
                try:
                    return configure.load_layer(kind, name)
                finally:
                    configure.LAYERS = now
            build_plan = staticmethod(configure.build_plan)

        configure.old_configure = lambda commit: OldWorkflow
        out = self.sync()
        self.assertIn("CLAUDE.md managed block: updated", out)
        self.assertIn("- A new shell rule.", (self.repo / "CLAUDE.md").read_text())

    def test_old_workflow_commit_loads(self):
        # the oldest commit in this checkout that has configure.py: sync rebuilds old templates from such commits
        first = run("git", "log", "--diff-filter=A", "--format=%h", "--", "configure.py", cwd=WORKFLOW,
                    check=False).stdout.split()
        old = configure.old_configure(first[-1]) if first else None
        if old is None:
            self.skipTest("no commit with workflow/configure.py in this checkout yet")
        plan = old.build_plan(configure.layers_from_ids(["core"], old.load_layer),
                              {"PROJECT_NAME": "X", "REPO_SLUG": "o/x", "OWNER": "Alex", "DATE": "2026-01-02"})
        # its own marker pattern: commits before 0.12.0 wrote ai-tools:managed markers, later ones ai-workflow:managed
        self.assertRegex(plan["CLAUDE.md"]["content"].decode(), old.MANAGED_BLOCK)
        self.assertIsNone(configure.old_configure("not-a-commit"))

    def test_refusals(self):
        run("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "i",
            cwd=self.repo)
        self.assertIn("has no .ai-workflow.json", self.sync(expect=2))
        self.configure()
        self.assertIn("uncommitted changes", self.sync(expect=2))


class TestRender(unittest.TestCase):
    def test_unknown_placeholder_fails(self):
        with self.assertRaises(configure.ConfigError):
            configure.render("hello {{NOPE}}", {}, "x")

    def test_lowercase_and_spaced_braces_are_left_alone(self):
        text = "${{ github.token }} and {{ imagebuilder:buildDate }} and {{.Client.Version}}"
        self.assertEqual(configure.render(text, {}, "x"), text)

    def test_slot_lines(self):
        t = "a\n\n{{SLOT_X}}\nb\n{{SLOT_Y_ROWS}}\nc\n"
        self.assertEqual(configure.render(t, {"SLOT_X": "", "SLOT_Y_ROWS": ""}, "x"), "a\n\nb\nc\n")
        self.assertEqual(configure.render(t, {"SLOT_X": "S", "SLOT_Y_ROWS": "r1\nr2"}, "x"), "a\n\nS\n\nb\nr1\nr2\nc\n")


if __name__ == "__main__":
    unittest.main(verbosity=1)

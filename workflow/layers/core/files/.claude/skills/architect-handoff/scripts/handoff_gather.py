#!/usr/bin/env python3
"""Gather what an Architect handoff must carry, so "ready" is a command, not a memory.

  handoff_gather.py since --last-handoff FILE|YYYY-MM-DD
      PRs merged or opened since the last handoff.
  handoff_gather.py extract --last-handoff FILE|YYYY-MM-DD
      The items in those PRs' bodies and comments, under the headings the settings name.
  handoff_gather.py diff --last-handoff FILE|YYYY-MM-DD
      Each item not yet in the design queue, the follow-ups list or the not-ours list.
  handoff_gather.py inflight
      Workflow runs, open PRs and worktrees, in the handoff's "In flight" shape.
  handoff_gather.py --self-test
      Offline: proves the parsing and the matching.

Common options: --settings (default docs/7_operate/architect-handoff.md); --root (default: the git
top level); --prs-json FILE (read PRs from a file instead of GitHub: a list of objects with repo,
number, title, body, state, createdAt, mergedAt and optional comments).

The settings page is a Markdown table (| setting | value |). This script reads the rows "Repos",
"Design queue", "Follow-ups", "Not ours" and "PR headings"; the other rows are for the person and
the skill.

An item counts as logged when a line (a table row, or a bullet with its continuation) in one of
the lists names its PR and shares at least two of its longer words with it, or says "all items"
beside the PR. A PR is named as "PR #12", "#12", a link to it, or, for a repo given a label in the
settings, as "<label> #12".

Exit codes: 0 = done (diff: nothing missing); 1 = diff found items not logged; 2 = bad usage,
missing settings or a failed gh call. GitHub is read with `gh` (read-only); nothing is written.
Installed by ai-workflow (core). Python 3 standard library only.
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_SETTINGS = "docs/7_operate/architect-handoff.md"
DEFAULT_HEADINGS = ["Design questions", "Marginal", "Not done", "Known limit", "Follow-up",
                    "Could not check", "Unfixed notes"]
DEFAULT_LISTS = {"design queue": ["docs/8_issues/design-queue.md"],
                 "follow-ups": ["docs/8_issues/follow-ups.md"],
                 "not ours": ["docs/8_issues/not-ours.md"]}
NONE = {"none", "nothing", "n/a", "na", "none.", "no", "-", "none this time", "nothing to note"}
STOP = {"about", "after", "again", "being", "could", "every", "first", "their", "there", "these",
        "thing", "those", "where", "which", "while", "would", "should", "still", "other", "under",
        "until", "before", "because", "between", "without", "within", "doesn", "isn't", "can't"}
DATE = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")
BULLET = re.compile(r"^(\s*)(?:[-*•]|\d+[.)])\s+(.*\S)\s*$")
HASH_HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")
BOLD_HEADING = re.compile(r"^\*\*([^*]+?)\*\*:?\s*(.*)$")
COLON_HEADING = re.compile(r"^([A-Za-z][A-Za-z '/-]{2,40}):\s*$")
# A PR body's footer or a rule ends a section: what follows isn't one of its items.
SECTION_END = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,}|🤖|Co-Authored-By:|Generated with)", re.I)


class Usage(Exception):
    pass


# --- settings ------------------------------------------------------------------------------------

def table_rows(text: str) -> dict[str, str]:
    """{first cell, lower case: second cell} for every two-or-more-cell table row."""
    rows = {}
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and not set(cells[0]) <= set("-: "):
            rows[cells[0].lower()] = cells[1]
    return rows


def values(cell: str) -> list[str]:
    """Items in a settings cell: its code spans if it has any, else its comma-separated parts."""
    if "[FILL" in cell:
        return []
    spans = re.findall(r"`([^`]+)`", cell)
    parts = spans or [p.strip() for p in re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", cell).split(",")]
    return [p for p in parts if p and p.lower() not in NONE]


def setting(rows: dict[str, str], name: str) -> str | None:
    for key, cell in rows.items():
        if key.startswith(name):
            return cell
    return None


def load_settings(path: Path) -> dict:
    """repos: [(owner/name, label or None)], lists: {name: [path or glob]}, headings: [str]."""
    if not path.is_file():
        raise Usage(f"no settings page at {path}; pass --settings")
    rows = table_rows(path.read_text(encoding="utf-8"))
    repos = []
    for item in values(setting(rows, "repos") or ""):
        m = re.match(r"^([\w.-]+/[\w.-]+)(?:\s*\(([\w.-]+)\))?$", item.strip())
        if m:
            repos.append((m.group(1), m.group(2)))
    lists = {name: values(setting(rows, name) or "") or default
             for name, default in DEFAULT_LISTS.items()}
    headings = values(setting(rows, "pr headings") or "") or DEFAULT_HEADINGS
    return {"repos": repos, "lists": lists, "headings": headings}


# --- the last handoff's date ----------------------------------------------------------------------

def since_date(value: str, root: Path) -> str:
    """YYYY-MM-DD from a date, or a handoff file: its Written:/Date: line, else the date in its
    name (architect-2026-01-02-....md), else its last commit."""
    if DATE.fullmatch(value.strip()):
        return value.strip()
    path = Path(value) if Path(value).is_absolute() else root / value
    if not path.is_file():
        raise Usage(f"--last-handoff: {value} is neither a YYYY-MM-DD date nor a file")
    for line in path.read_text(encoding="utf-8").splitlines()[:20]:
        if re.search(r"(?i)\b(written|date)\b", line):
            m = DATE.search(line)
            if m:
                return m.group(1)
    m = DATE.search(path.name)
    if m:
        return m.group(1)
    r = subprocess.run(["git", "-C", str(root), "log", "-1", "--format=%cs", "--", str(path)],
                       capture_output=True, text=True)
    if r.returncode == 0 and DATE.fullmatch(r.stdout.strip()):
        return r.stdout.strip()
    raise Usage(f"--last-handoff: no date found in {value} (a 'Written:' or 'Date:' line)")


# --- PRs -----------------------------------------------------------------------------------------

def gh_json(args: list[str]):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise Usage(f"gh {' '.join(args[:3])} failed: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout or "[]")


def default_repo(root: Path) -> list[tuple[str, str | None]]:
    r = subprocess.run(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"],
                       capture_output=True, text=True, cwd=root)
    if r.returncode != 0 or not r.stdout.strip():
        raise Usage("no repos in the settings and `gh repo view` found none: fill the 'Repos' row")
    return [(r.stdout.strip(), None)]


def fetch_prs(repos: list[tuple[str, str | None]], since: str) -> list[dict]:
    fields = "number,title,body,state,createdAt,mergedAt,url,comments"
    prs = []
    for repo, _label in repos:
        for pr in gh_json(["pr", "list", "--repo", repo, "--state", "all", "--limit", "300",
                           "--search", f"updated:>={since}", "--json", fields]):
            prs.append(dict(pr, repo=repo))
    return prs


def in_window(pr: dict, since: str) -> bool:
    return (pr.get("mergedAt") or "")[:10] >= since or (pr.get("createdAt") or "")[:10] >= since


def load_prs(a, settings: dict, root: Path) -> tuple[list[dict], str]:
    since = since_date(a.last_handoff, root) if a.last_handoff else "0000-00-00"
    if a.prs_json:
        prs = json.loads(Path(a.prs_json).read_text(encoding="utf-8"))
    else:
        if not a.last_handoff:
            raise Usage("pass --last-handoff FILE|YYYY-MM-DD (or --prs-json FILE)")
        prs = fetch_prs(settings["repos"] or default_repo(root), since)
    return sorted((p for p in prs if in_window(p, since)),
                  key=lambda p: (p.get("repo", ""), p["number"])), since


# --- extracting items ----------------------------------------------------------------------------

def heading_text(line: str) -> tuple[str | None, str]:
    """(heading text, rest of the line) if the line is a heading of any of the three kinds."""
    s = line.strip()
    m = HASH_HEADING.match(s)
    if m:
        return m.group(1), ""
    m = BOLD_HEADING.match(s)
    if m and not BULLET.match(line):
        return m.group(1).rstrip(":"), m.group(2)
    m = COLON_HEADING.match(s)
    if m:
        return m.group(1), ""
    return None, ""


def matches(heading: str, wanted: list[str]) -> bool:
    h = re.sub(r"[^a-z ]", "", heading.lower()).strip()
    return any(h.startswith(re.sub(r"[^a-z ]", "", w.lower()).strip()) for w in wanted)


def is_none(text: str) -> bool:
    """An item that says there's nothing, or is only a note in brackets."""
    t = re.sub(r"[*_`]", "", text).strip().lower().rstrip(".")
    return (t in NONE or t.startswith("none ") and len(t) < 40
            or t.startswith("(") and t.endswith(")") and t.count("(") == 1)


def extract(text: str, wanted: list[str]) -> list[str]:
    """Items under the wanted headings: each bullet (with its indented lines), or each paragraph."""
    items: list[str] = []
    inside = False
    current: list[str] | None = None

    def close():
        nonlocal current
        if current:
            item = " ".join(x.strip() for x in current).strip()
            if item and not is_none(item):
                items.append(item)
        current = None

    for line in (text or "").splitlines():
        if SECTION_END.match(line):
            close()
            inside = False
            continue
        heading, rest = heading_text(line)
        if heading is not None:
            close()
            inside = matches(heading, wanted)
            if inside and rest.strip():
                current = [rest]
                close()
            continue
        if not inside:
            continue
        b = BULLET.match(line)
        if b and len(b.group(1)) < 2:
            close()
            current = [b.group(2)]
        elif not line.strip():
            close()
        elif current is not None:
            current.append(line)
        else:
            current = [line]
    close()
    return items


def has_headings(pr: dict, wanted: list[str]) -> bool:
    """Whether the PR's body or any comment has one of the wanted headings (with items or not)."""
    for text in [pr.get("body") or ""] + [c.get("body") or "" for c in pr.get("comments") or []]:
        for line in text.splitlines():
            heading, _ = heading_text(line)
            if heading is not None and matches(heading, wanted):
                return True
    return False


def unheaded(prs: list[dict], wanted: list[str], labels, primary) -> list[str]:
    """PRs with none of the headings: their items can't be seen, so they're read by hand."""
    return [label_of(pr, labels, primary) for pr in prs if not has_headings(pr, wanted)]


def some(labels: list[str], limit: int = 20) -> str:
    """The first `limit` labels, and how many more."""
    more = f" and {len(labels) - limit} more" if len(labels) > limit else ""
    return ", ".join(labels[:limit]) + more


def pr_items(pr: dict, wanted: list[str]) -> list[dict]:
    texts = [("body", pr.get("body") or "")]
    texts += [("comment", c.get("body") or "") for c in pr.get("comments") or []]
    out = []
    for source, text in texts:
        for item in extract(text, wanted):
            out.append({"repo": pr.get("repo", ""), "number": pr["number"], "source": source,
                        "item": item})
    return out


# --- matching items against the lists ------------------------------------------------------------

def entries(text: str) -> list[str]:
    """Table rows, and bullets or paragraphs with their continuation lines, one string each."""
    out: list[str] = []
    current: list[str] = []
    for line in text.splitlines():
        if line.lstrip().startswith("|") or BULLET.match(line) or not line.strip():
            if current:
                out.append(" ".join(current))
                current = []
            if line.strip():
                (out.append(line) if line.lstrip().startswith("|") else current.append(line))
        else:
            current.append(line)
    if current:
        out.append(" ".join(current))
    return out


def words(text: str) -> set[str]:
    plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return {w for w in re.findall(r"[a-z0-9][a-z0-9_.-]*[a-z0-9]", plain.lower())
            if len(w) >= 5 and w not in STOP and not w.isdigit()}


def names_pr(entry: str, repo: str, number: int, labels: dict[str, str | None],
             primary: str) -> bool:
    n = str(number)
    if re.search(rf"github\.com/{re.escape(repo)}/pull/{n}\b", entry):
        return True
    label = labels.get(repo)
    if label and re.search(rf"(?i)\b{re.escape(label)}\s*(?:PR\s*)?#\s*{n}\b", entry):
        return True
    if repo != primary:
        return False
    for m in re.finditer(rf"(?i)(?<![\w/-])(?:PR\s*#?\s*|#){n}\b", entry):
        before = entry[max(0, m.start() - 20):m.start()].lower()
        if not any(lab and before.rstrip().endswith(lab.lower())
                   for r, lab in labels.items() if r != repo):
            return True
    return False


def logged(item: dict, lists: list[str], labels: dict[str, str | None], primary: str) -> bool:
    want = words(item["item"])
    for entry in lists:
        if not names_pr(entry, item["repo"], item["number"], labels, primary):
            continue
        if "all items" in entry.lower() or len(want & words(entry)) >= min(2, len(want)):
            return True
    return False


def list_entries(settings: dict, root: Path) -> tuple[list[str], list[str]]:
    """(every entry in every list, the list files that don't exist)."""
    found, missing = [], []
    for patterns in settings["lists"].values():
        for pattern in patterns:
            paths = sorted(glob.glob(str(root / pattern)))
            if not paths:
                missing.append(pattern)
            for p in paths:
                found += entries(Path(p).read_text(encoding="utf-8"))
    return found, missing


# --- commands ------------------------------------------------------------------------------------

def label_of(pr: dict, labels: dict[str, str | None], primary: str) -> str:
    if pr.get("repo") == primary or not pr.get("repo"):
        return f"#{pr['number']}"
    return f"{labels.get(pr['repo']) or pr['repo']} #{pr['number']}"


def cmd_since(prs: list[dict], since: str, labels, primary) -> int:
    print(f"PRs merged or opened since {since}: {len(prs)}")
    for pr in prs:
        when = f"merged {pr['mergedAt'][:10]}" if pr.get("mergedAt") else \
            f"{(pr.get('state') or 'open').lower()}, opened {(pr.get('createdAt') or '')[:10]}"
        print(f"  {label_of(pr, labels, primary)} ({when}): {pr.get('title', '')}")
    return 0


def cmd_extract(prs, settings, labels, primary) -> int:
    total = 0
    for pr in prs:
        items = pr_items(pr, settings["headings"])
        if items:
            print(f"{label_of(pr, labels, primary)}: {pr.get('title', '')}")
            for it in items:
                print(f"  - ({it['source']}) {it['item']}")
            total += len(items)
    print(f"{total} item(s) under: {', '.join(settings['headings'])}")
    bare = unheaded(prs, settings["headings"], labels, primary)
    if bare:
        print(f"{len(bare)} PR(s) have none of these headings; read them by hand: {some(bare)}")
    return 0


def cmd_diff(prs, settings, root: Path, labels, primary) -> int:
    lists, missing_files = list_entries(settings, root)
    for pattern in missing_files:
        print(f"note: no list file matches {pattern}")
    missing = [it for pr in prs for it in pr_items(pr, settings["headings"])
               if not logged(it, lists, labels, primary)]
    checked = sum(len(pr_items(pr, settings["headings"])) for pr in prs)
    bare = unheaded(prs, settings["headings"], labels, primary)
    if bare:
        print(f"note: {len(bare)} PR(s) have none of the headings, so their items can't be seen; "
              f"read them by hand: {some(bare)}")
    if not missing:
        print(f"OK: all {checked} item(s) from {len(prs)} PR(s) are in a list")
        return 0
    print(f"{len(missing)} of {checked} item(s) are not in the design queue, follow-ups or "
          "not-ours list:")
    by_pr = {pr.get("repo", ""): {} for pr in prs}
    for pr in prs:
        by_pr[pr.get("repo", "")][pr["number"]] = pr
    for it in missing:
        pr = by_pr[it["repo"]][it["number"]]
        print(f"  {label_of(pr, labels, primary)} ({it['source']}): {it['item'][:200]}")
    print("Log each where it belongs, citing the PR (or write 'all items' beside the PR if "
          "one line covers them), then run diff again.")
    return 1


def cmd_inflight(settings, root: Path) -> int:
    repos = settings["repos"] or default_repo(root)
    print("## In flight\n")
    runs, prs = [], []
    for repo, _label in repos:
        for r in gh_json(["run", "list", "--repo", repo, "--status", "in_progress", "--json",
                          "name,headBranch,url"]):
            runs.append(f"{repo}: {r['name']} on `{r['headBranch']}` ({r['url']})")
        for p in gh_json(["pr", "list", "--repo", repo, "--state", "open", "--json",
                          "number,title,headRefName,isDraft"]):
            draft = " (draft)" if p.get("isDraft") else ""
            prs.append(f"{repo} #{p['number']}{draft}: {p['title']} (`{p['headRefName']}`)")
    wt = subprocess.run(["git", "-C", str(root), "worktree", "list"], capture_output=True,
                        text=True)
    trees = wt.stdout.strip().splitlines()[1:] if wt.returncode == 0 else []
    for title, rows in (("Workflow runs in progress", runs), ("Open PRs", prs),
                        ("Worktrees besides the main one", trees)):
        print(f"- **{title}:** {'none' if not rows else ''}")
        for row in rows:
            print(f"  - {row}")
    print("- **Background agents:** this script can't see them; name each one running, "
          "or say none.")
    return 0


# --- self-test ---------------------------------------------------------------------------------

def self_test() -> int:
    body = """Adds the thing.

## Design questions
- The spec says retry three times; built as two because of the queue's visibility timeout.
- None

**Known limit:** the alarm can't see a stuck plan before the first run

**Marginal**
1. Coverage of the edge path is thin: only the happy path has a fixture.
   It needs a second fixture later.

## Tests
- not an item

## Follow-up
(for the Architect; no design file changed)
- Document the default.

---
🤖 Generated with a tool
"""
    items = extract(body, DEFAULT_HEADINGS)
    assert len(items) == 4, items
    assert items[3] == "Document the default.", items
    assert items[0].startswith("The spec says retry"), items
    assert items[1].startswith("the alarm can't see"), items
    assert "second fixture" in items[2], items
    assert extract("## Design questions\nNone.\n", DEFAULT_HEADINGS) == []
    assert extract("Design questions:\n- one real question here about queues\n", DEFAULT_HEADINGS)
    settings_text = """| setting | value |
|---|---|
| Repos to check | `o/main`, `o/kit (kit)` |
| Design queue | `docs/dq.md` |
| Follow-ups | `docs/follow-ups-*.md` |
| Not ours | [FILL: path] |
| PR headings | Design questions, Known limit |
"""
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "s.md").write_text(settings_text, encoding="utf-8")
        s = load_settings(root / "s.md")
        assert s["repos"] == [("o/main", None), ("o/kit", "kit")], s["repos"]
        assert s["lists"]["follow-ups"] == ["docs/follow-ups-*.md"], s["lists"]
        assert s["lists"]["not ours"] == DEFAULT_LISTS["not ours"], "unfilled falls back"
        assert s["headings"] == ["Design questions", "Known limit"], s["headings"]
        (root / "docs").mkdir()
        (root / "docs/dq.md").write_text(
            "| Date | PR | Question |\n|---|---|---|\n"
            "| 2026-01-02 | PR #12 | retry count: built as two because of the visibility "
            "timeout |\n",
            encoding="utf-8")
        (root / "docs/follow-ups-2026.md").write_text(
            "- kit #3: all items, folded into the next unit\n"
            "- #12 alarm cannot see a stuck plan before\n  the first run\n", encoding="utf-8")
        (root / "h.md").write_text("# Handoff\n**Written:** 2026-01-01 ~10:00 UTC\n",
                                   encoding="utf-8")
        assert since_date("h.md", root) == "2026-01-01"
        assert since_date("2026-02-03", root) == "2026-02-03"
        (root / "architect-2025-12-30-late.md").write_text("# Handoff, no date line\n",
                                                          encoding="utf-8")
        assert since_date("architect-2025-12-30-late.md", root) == "2025-12-30", "name's date"
        lists, missing_files = list_entries(s, root)
        assert missing_files == ["docs/8_issues/not-ours.md"], missing_files
        labels = dict(s["repos"])
        prs = [{"repo": "o/main", "number": 12, "body": body, "createdAt": "2026-01-01"},
               {"repo": "o/kit", "number": 3, "body": "## Known limit\n- anything at all here\n"},
               {"repo": "o/kit", "number": 12,
                "body": "## Known limit\n- retry count visibility\n"}]
        found = {(it["repo"], it["number"], it["item"][:12]): logged(it, lists, labels, "o/main")
                 for pr in prs for it in pr_items(pr, s["headings"])}
        assert found[("o/main", 12, "The spec say")], found
        assert found[("o/main", 12, "the alarm ca")], found
        assert found[("o/kit", 3, "anything at ")], "'all items' covers a PR"
        assert not found[("o/kit", 12, "retry count ")], "another repo's #12 isn't this one"
        assert not logged({"repo": "o/main", "number": 99, "item": "retry visibility timeout"},
                          lists, labels, "o/main"), "an unnamed PR is not logged"
        assert has_headings(prs[0], s["headings"])
        assert not has_headings({"body": "## Summary\n- did it\n"}, s["headings"])
        assert has_headings({"body": "x", "comments": [{"body": "**Known limit:** none"}]},
                            s["headings"]), "a heading with only None still counts as present"
        assert some(["#1", "#2", "#3"], 2) == "#1, #2 and 1 more"
        assert in_window({"mergedAt": "2026-01-05T00:00:00Z"}, "2026-01-01")
        assert not in_window({"createdAt": "2025-12-01", "mergedAt": None}, "2026-01-01")
    print("handoff_gather.py self-test: OK")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", choices=["since", "extract", "diff", "inflight"])
    ap.add_argument("--last-handoff", help="the last handoff file, or its date (YYYY-MM-DD)")
    ap.add_argument("--settings", default=DEFAULT_SETTINGS)
    ap.add_argument("--root", help="the repo's top folder (default: git's top level, else here)")
    ap.add_argument("--prs-json", help="read PRs from this file instead of GitHub")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.command:
        ap.print_usage(sys.stderr)
        return 2
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    root = Path(a.root or (top.stdout.strip() if top.returncode == 0 else ".")).resolve()
    try:
        settings = load_settings(root / a.settings)
        if a.command == "inflight":
            return cmd_inflight(settings, root)
        labels = dict(settings["repos"])
        primary = settings["repos"][0][0] if settings["repos"] else ""
        prs, since = load_prs(a, settings, root)
        if not primary and prs:
            primary = prs[0].get("repo", "")
        if a.command == "since":
            return cmd_since(prs, since, labels, primary)
        if a.command == "extract":
            return cmd_extract(prs, settings, labels, primary)
        return cmd_diff(prs, settings, root, labels, primary)
    except Usage as e:
        print(f"handoff_gather.py: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Check a weekly status note's shape before the owner posts it.

  check_status_note.py NOTE [--map docs/7_operate/jira/README.md] [--epic KEY[,KEY...]]
                      [--keys KEY,KEY,...]

Checks, so the reader can match every bullet to a ticket:
  - three sections, in this order: "Done this week", "Next week", "Waiting on", each with at least
    one bullet;
  - every bullet starts with its Jira key(s) and a colon ("ABC-12: ...", "ABC-12, ABC-13: ..."),
    or is "None";
  - every key is on the map (or is a tree's own key): no invented keys;
  - exactly one link, to the epic, on the last line. A note that covers more than one Jira tree
    has one link per tree instead, each on its own line, in Settings order, as the last lines.

The trees and the allowed keys come from the Jira page: its Settings row "Epic" (or an "**Epic:**"
line), then any rows starting "Tree" (one more tree each, in page order), and the keys in the
first column of its tables. --epic (comma-separated, in order) and --keys override them, for a
repo laid out differently.

Exit 0 = the shape is right, 1 = problems (listed by line), 2 = bad usage or nothing to check
against. It checks the shape only, not whether the note is plain or true: also run
scripts/plain_language_scan.py --text NOTE.
Installed by ai-workflow (jira-status pack). Python 3 standard library only.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

KEY = r"[A-Z][A-Z0-9]+-\d+"
KEY_RE = re.compile(rf"\b{KEY}\b")
SECTIONS = ["done this week", "next week", "waiting on"]
BULLET = re.compile(r"^\s*(?:[•\-–]|\*(?=\s))\s+(.*\S)\s*$")
LEAD_KEYS = re.compile(rf"^({KEY}(?:\s*(?:,|/|&|\band\b)\s*{KEY})*)\s*:\s*\S")
NONE = {"none", "nothing", "none this week", "nothing this week", "nothing new"}
URL = re.compile(r"https?://[^\s>)\]]+")
NOT_JIRA = re.compile(r"^(?:ADR|N?FR|OQ)-")


def read_map(path: Path) -> tuple[list[str], set[str]]:
    """(tree keys: the epic first, then each "Tree" row's; keys in the first column of the page's
    tables) from the Jira page. A row with no key yet (still to fill) adds no tree."""
    epic, more, keys = None, [], set()
    for line in path.read_text(encoding="utf-8").splitlines():
        is_row = line.lstrip().startswith("|")
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if is_row else []
        setting = re.match(r"(?i)^(epic|tree)\b", cells[0]) if cells else None
        if setting and len(cells) > 1:
            m = KEY_RE.search(cells[1])
            if m and setting.group(1).lower() == "epic":
                epic = epic or m.group(0)
            elif m and m.group(0) not in more:
                more.append(m.group(0))
            continue
        if cells:
            keys.update(k for k in KEY_RE.findall(cells[0]) if not NOT_JIRA.match(k))
        elif re.match(r"^\*\*Epic:\*\*", line.strip()):
            m = KEY_RE.search(line)
            epic = epic or (m.group(0) if m else None)
    trees = ([epic] if epic else []) + [k for k in more if k != epic]
    return trees, keys


def section_of(line: str) -> str | None:
    text = re.sub(r"[*_#:`]", "", line).strip().lower()
    for s in SECTIONS:
        if text == s or (text.startswith(s) and len(text) <= len(s) + 12):
            return s
    return None


def check(note: str, trees: list[str], allowed: set[str]) -> list[str]:
    """Problems with the note's shape, by line. trees: the epic, then any more trees, in order."""
    problems: list[str] = []
    lines = note.splitlines()
    seen: list[str] = []
    bullets = {s: 0 for s in SECTIONS}
    current = None
    for n, line in enumerate(lines, 1):
        b = BULLET.match(line)
        if not b:
            s = section_of(line)
            if s:
                if s in seen:
                    problems.append(f"line {n}: section '{s}' appears twice")
                seen.append(s)
                current = s
            continue
        body = b.group(1)
        if current is None:
            problems.append(f"line {n}: bullet before the first section")
        else:
            bullets[current] += 1
        if body.strip(" .").lower() in NONE:
            continue
        m = LEAD_KEYS.match(body)
        if not m:
            problems.append(
                f"line {n}: bullet doesn't start with its Jira key and a colon: {body[:60]!r}")
            continue
        for k in KEY_RE.findall(m.group(1)):
            if k not in allowed and k not in trees:
                problems.append(f"line {n}: {k} is not on the Jira map "
                                "(never invent a key; add it to the map if it's real)")
    missing = [s for s in SECTIONS if s not in seen]
    if missing:
        problems.append("missing section(s): " + ", ".join(f"'{s}'" for s in missing))
    elif [s for s in seen if s in SECTIONS] != SECTIONS:
        problems.append("sections out of order: want " + " → ".join(f"'{s}'" for s in SECTIONS))
    for s in SECTIONS:
        if s in seen and not bullets[s]:
            problems.append(f"section '{s}' has no bullets (write a bullet 'None')")
    problems += check_links(lines, trees)
    return problems


def check_links(lines: list[str], trees: list[str]) -> list[str]:
    """One link per tree, in order, each alone on one of the last lines (one tree: the epic)."""
    problems: list[str] = []
    links = [(n, u) for n, line in enumerate(lines, 1) for u in URL.findall(line)]
    filled = [n for n, line in enumerate(lines, 1) if line.strip()]
    want = max(len(trees), 1)
    if len(links) != want:
        what = ("exactly one, to the epic" if want == 1
                else f"exactly {want}, one per Jira tree: " + ", ".join(trees))
        problems.append(f"{len(links)} links; want {what}"
                        + ("" if not links else ": " + ", ".join(f"line {n}" for n, _ in links)))
    if want > 1 and len(links) != want:
        return problems  # which link is meant for which tree is a guess: the count is the problem
    tail = links[-want:]
    for i in range(len(tail)):
        n, u = tail[i]
        tree = trees[i] if trees else None
        if tree and not re.search(rf"(?<![A-Z0-9-]){re.escape(tree)}\b", u):
            order = ", ".join(trees)
            which = f"the epic {tree}" if want == 1 else f"tree {tree} (Settings order: {order})"
            problems.append(f"line {n}: the link should be to {which}: {u}")
    if tail and [n for n, _ in tail] != filled[-len(tail):]:
        problems.append(f"line {tail[-1][0]}: the epic link should be on the last line" if want == 1
                        else f"the {want} tree links should be the last {want} lines, one per line")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("note")
    ap.add_argument("--map", default="docs/7_operate/jira/README.md",
                    help="the Jira page with the epic and the map")
    ap.add_argument("--epic", help="the epic's key, or the tree keys comma-separated in order "
                                   "(default: from the map)")
    ap.add_argument("--keys", help="comma-separated keys allowed on bullets (default: the map's)")
    a = ap.parse_args(argv)

    note = Path(a.note)
    if not note.is_file():
        print(f"check_status_note.py: no such file: {note}", file=sys.stderr)
        return 2
    trees, allowed = [], set()
    mp = Path(a.map)
    if not (a.epic and a.keys):
        if not mp.is_file():
            print(f"check_status_note.py: no Jira page at {mp}; pass --map, or --epic and --keys",
                  file=sys.stderr)
            return 2
        trees, allowed = read_map(mp)
    if a.epic:
        trees = [k.strip() for k in a.epic.split(",") if k.strip()]
    if a.keys:
        allowed = {k.strip() for k in a.keys.split(",") if k.strip()}
    if not trees:
        print("check_status_note.py: no epic key: fill the Settings row 'Epic' on the Jira page, "
              "or pass --epic",
              file=sys.stderr)
        return 2
    if not allowed:
        print("check_status_note.py: the Jira map has no keys yet: fill it in, or pass --keys",
              file=sys.stderr)
        return 2

    problems = check(note.read_text(encoding="utf-8"), trees, allowed)
    if problems:
        print(f"{note}: {len(problems)} problem(s)")
        for p in problems:
            print(f"  {p}")
        return 1
    each = ", ".join(trees)
    links = f"one link to {each}" if len(trees) == 1 else f"a link to each of {each}"
    print(f"{note}: OK (three sections, every bullet keyed, {links})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Check a weekly status note's shape before the owner posts it.

  check_status_note.py NOTE [--map docs/7_operate/status/README.md] [--epic KEY[,KEY...]]
                      [--keys KEY,KEY,...]

Checks, so the reader can match every bullet to an item in the project tracker:
  - three sections, in this order: "Done this week", "Next week", "Waiting on", each with at least
    one bullet;
  - every bullet starts with its tracker key(s) and a colon ("ABC-12: ...", "ABC-12, ABC-13: ..."),
    or is "None";
  - every key is on the map (or is a tree's own key): no invented keys;
  - exactly one link, the top item's, on the last line. A note that covers more than one tree has
    one link per tree instead, each on its own line, in Settings order, as the last lines.

The trees and the allowed keys come from the status page: its Settings row "Top item" (or "Epic",
or an "**Epic:**" line), then any rows starting "Tree" (one more tree each, in page order), and the
keys in the first column of its tables. When a tree's row has a link, the note's link must be that
link (so a Linear project or a Plane module, whose links carry no key, works too); when it has only
a key, the note's link must contain the key. --epic (keys, comma-separated, in order) and --keys
override the page, for a repo laid out differently.

Exit 0 = the shape is right, 1 = problems (listed by line), 2 = bad usage or nothing to check
against. It checks the shape only, not whether the note is plain or true: also run
scripts/plain_language_scan.py --text NOTE.
Installed by ai-workflow (status pack). Python 3 standard library only.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import NamedTuple

KEY = r"[A-Z][A-Z0-9]+-\d+"
KEY_RE = re.compile(rf"\b{KEY}\b")
SECTIONS = ["done this week", "next week", "waiting on"]
BULLET = re.compile(r"^\s*(?:[•\-–]|\*(?=\s))\s+(.*\S)\s*$")
LEAD_KEYS = re.compile(rf"^({KEY}(?:\s*(?:,|/|&|\band\b)\s*{KEY})*)\s*:\s*\S")
NONE = {"none", "nothing", "none this week", "nothing this week", "nothing new"}
URL = re.compile(r"https?://[^\s>)\]]+")
NOT_A_KEY = re.compile(r"^(?:ADR|N?FR|OQ)-")  # decision-record and requirement codes
SETTING = re.compile(r"(?i)^(top item|epic|tree)\b")


class Tree(NamedTuple):
    key: str | None   # the item's key, if it has one
    link: str | None  # the link Settings gives for it, if any

    def label(self) -> str:
        return self.key or self.link or "?"


def tree_from(text: str) -> Tree | None:
    """A tree from a Settings cell: its link (first URL) and key (outside the link first). None if
    the cell has neither yet (still to fill)."""
    links = URL.findall(text)
    keys = KEY_RE.findall(URL.sub(" ", text)) or [k for u in links for k in KEY_RE.findall(u)]
    if not (links or keys):
        return None
    return Tree(keys[0] if keys else None, links[0] if links else None)


def read_map(path: Path) -> tuple[list[Tree], set[str]]:
    """(trees: the top item first, then each "Tree" row's; keys in the first column of the page's
    tables) from the status page. A row with no key or link yet (still to fill) adds no tree."""
    top, more, keys = None, [], set()
    for line in path.read_text(encoding="utf-8").splitlines():
        is_row = line.lstrip().startswith("|")
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if is_row else []
        setting = SETTING.match(cells[0]) if cells else None
        if setting and len(cells) > 1:
            t = tree_from("|".join(cells[1:]))
            if t and setting.group(1).lower() != "tree":
                top = top or t
            elif t and t not in more:
                more.append(t)
            continue
        if cells:
            keys.update(k for k in KEY_RE.findall(cells[0]) if not NOT_A_KEY.match(k))
        elif re.match(r"^\*\*Epic:\*\*", line.strip()):
            top = top or tree_from(line)
    trees = ([top] if top else []) + [t for t in more if t != top]
    return trees, keys


def section_of(line: str) -> str | None:
    text = re.sub(r"[*_#:`]", "", line).strip().lower()
    for s in SECTIONS:
        if text == s or (text.startswith(s) and len(text) <= len(s) + 12):
            return s
    return None


def check(note: str, trees: list[Tree], allowed: set[str]) -> list[str]:
    """Problems with the note's shape, by line. trees: the top item, then any more, in order."""
    problems: list[str] = []
    lines = note.splitlines()
    tree_keys = {t.key for t in trees if t.key}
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
                f"line {n}: bullet doesn't start with its tracker key and a colon: {body[:60]!r}")
            continue
        for k in KEY_RE.findall(m.group(1)):
            if k not in allowed and k not in tree_keys:
                problems.append(f"line {n}: {k} is not on the map "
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


def same_link(a: str, b: str) -> bool:
    return a.rstrip("/") == b.rstrip("/")


def check_links(lines: list[str], trees: list[Tree]) -> list[str]:
    """One link per tree, in order, each alone on one of the last lines (one tree: the top item)."""
    problems: list[str] = []
    links = [(n, u) for n, line in enumerate(lines, 1) for u in URL.findall(line)]
    filled = [n for n, line in enumerate(lines, 1) if line.strip()]
    want = max(len(trees), 1)
    if len(links) != want:
        what = ("exactly one, the top item's" if want == 1
                else f"exactly {want}, one per tree: " + ", ".join(t.label() for t in trees))
        problems.append(f"{len(links)} links; want {what}"
                        + ("" if not links else ": " + ", ".join(f"line {n}" for n, _ in links)))
    if want > 1 and len(links) != want:
        return problems  # which link is meant for which tree is a guess: the count is the problem
    tail = links[-want:]
    for i in range(len(tail)):
        n, u = tail[i]
        tree = trees[i] if trees else None
        if tree is None:
            continue
        if tree.link:
            ok = same_link(u, tree.link)
        else:
            ok = bool(re.search(rf"(?<![A-Z0-9-]){re.escape(tree.key or '')}\b", u))
        if not ok:
            which = (f"the top item {tree.label()}" if want == 1
                     else f"tree {tree.label()} (Settings order: "
                          + ", ".join(t.label() for t in trees) + ")")
            target = f" ({tree.link})" if tree.link and tree.key else ""
            problems.append(f"line {n}: the link should be to {which}{target}: {u}")
    if tail and [n for n, _ in tail] != filled[-len(tail):]:
        problems.append(f"line {tail[-1][0]}: the top item's link should be on the last line"
                        if want == 1
                        else f"the {want} tree links should be the last {want} lines, one per line")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("note")
    ap.add_argument("--map", default="docs/7_operate/status/README.md",
                    help="the status page with the top item and the map")
    ap.add_argument("--epic", help="the top item's key, or the tree keys comma-separated in order "
                                   "(default: from the map)")
    ap.add_argument("--keys", help="comma-separated keys allowed on bullets (default: the map's)")
    a = ap.parse_args(argv)

    note = Path(a.note)
    if not note.is_file():
        print(f"check_status_note.py: no such file: {note}", file=sys.stderr)
        return 2
    trees: list[Tree] = []
    allowed: set[str] = set()
    mp = Path(a.map)
    if not (a.epic and a.keys):
        if not mp.is_file():
            print(f"check_status_note.py: no status page at {mp}; pass --map, or --epic and --keys",
                  file=sys.stderr)
            return 2
        trees, allowed = read_map(mp)
    if a.epic:
        trees = [Tree(k.strip(), None) for k in a.epic.split(",") if k.strip()]
    if a.keys:
        allowed = {k.strip() for k in a.keys.split(",") if k.strip()}
    if not trees:
        print("check_status_note.py: no top item: fill the Settings row 'Top item' on the status "
              "page (its key or link), or pass --epic",
              file=sys.stderr)
        return 2
    if not allowed:
        print("check_status_note.py: the map has no keys yet: fill it in, or pass --keys",
              file=sys.stderr)
        return 2

    problems = check(note.read_text(encoding="utf-8"), trees, allowed)
    if problems:
        print(f"{note}: {len(problems)} problem(s)")
        for p in problems:
            print(f"  {p}")
        return 1
    each = ", ".join(t.label() for t in trees)
    links = f"one link to {each}" if len(trees) == 1 else f"a link to each of {each}"
    print(f"{note}: OK (three sections, every bullet keyed, {links})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

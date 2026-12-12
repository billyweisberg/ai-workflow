#!/usr/bin/env python3
"""Check text for other people (other teams' repos, PRs, Slack, Jira, email) for plain language.

  plain_language_scan.py --text FILE          scan a draft saved to a file (note, PR body, comment)
  plain_language_scan.py --pr N [--repo O/R]  scan a PR: title and body (everything below), commit
                                              messages and added lines (internal codes only)
  plain_language_scan.py --suggest            list code-like words in this repo's Markdown, to build
                                              scripts/plain_language_patterns.txt
  plain_language_scan.py --self-test          prove the checks work
  add --strict to make the "to judge" list fail too

Must fix (exit 1):
  - internal codes: decision records (ADR-001), requirement and question IDs (FR-2, NFR-1, REQ-4,
    OQ-3), finding codes (F12), unit IDs (1.2a, 4.8c-2), "Phase 2" or "Phase B", "research 06",
    workflow jargon (handoff, Builder, Architect, Researcher), and this project's own codes from
    scripts/plain_language_patterns.txt;
  - filler phrases ("in order to", "it is important to note that"), words with a simpler form
    ("utilize", "commence") and machine-sounding words ("robust", "seamless", "leverage").
To judge (listed, exit 0 unless --strict): sentences of 20 words or more, paragraphs of 4 sentences
or more, likely passive voice, noun forms ("make a decision"), chains of dashes, and a reading
grade above 8 (Flesch-Kincaid, an estimate).

Ignored: anything inside a URL; for the style checks, code blocks and `inline code` too. Dotted
numbers on a line about versions, sizes and durations, "Image Builder", and Co-Authored-By trailers
are not codes. A code right next to its full link is allowed by the rule but is still listed: judge
it. It can't judge plainness: read the text as someone who has never seen this repo. A PR that
quotes old text (a before/after) shows hits in the quote; the rule is for the new text.

Installed by ai-tools (merged from two earlier projects' scanners). Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PATTERNS_FILE = HERE / "plain_language_patterns.txt"
SELF_FILES = ("plain_language_scan.py", "plain_language_patterns.txt")

URL = re.compile(r"https?://\S+")
TRAILER = re.compile(r"\s*Co-Authored-By:", re.I)
UNIT_ID = "unit ID"
UNIT_RX = (
    r"(?<![\w.])\d{1,2}\.\d{1,2}[a-z]?(?:-\d{1,2})?(?![\w.%])"
    r"(?!\s?(?:KB|MB|GB|TB|ms\b|min\b|h\b|s\b|x\b))"
)
DEFAULT_CODES = [
    (r"\bADR-\d{1,4}\b", "decision record"),
    (r"\b(?:N?FR|REQ)-\d+(?:\.\d+)?\b", "requirement ID"),
    (r"\bOQ-\d+\b", "open-question ID"),
    (r"\bF\d{1,3}\b", "finding code"),
    (UNIT_RX, UNIT_ID),
    (r"\bPhase[- ](?:\d|[A-Z]\b)", "phase ID"),
    (r"\bresearch \d{2}\b", "research number"),
    (r"(?i)\bhandoffs?\b", "workflow jargon"),
    (r"(?<!Image )\bBuilders?\b", "workflow jargon"),
    (r"\bArchitects?\b", "workflow jargon"),
    (r"\bResearchers?\b", "workflow jargon"),
]
# On a line that looks like it is about versions, a dotted number is a version, not a unit ID.
VERSIONISH = re.compile(
    r"\b(v?\d+\.\d+\.\d+|~>|>=|<=|version|release|python|node|terraform|tofu|provider|agent"
    r"|packer|aws-cli)\b",
    re.I,
)

# Must fix: (regex, kind, what to write instead). Case-insensitive, whole words.
FILLER = "filler"
SIMPLER = "simpler word"
MACHINE = "machine-sounding"
STYLE_FIX = [
    (r"it is important to note(?: that)?", FILLER, "say it"),
    (r"it'?s important to note(?: that)?", FILLER, "say it"),
    (r"it(?: i|')s worth (?:noting|mentioning)(?: that)?", FILLER, "say it"),
    (r"it should be noted(?: that)?", FILLER, "say it"),
    (r"in order to", FILLER, "to"),
    (r"due to the fact that", FILLER, "because"),
    (r"as a matter of fact", FILLER, "drop it"),
    (r"at this point in time", FILLER, "now"),
    (r"needless to say", FILLER, "drop it"),
    (r"for all intents and purposes", FILLER, "drop it"),
    (r"in the event that", SIMPLER, "if"),
    (r"util(?:iz|is)(?:e|es|ed|ing|ation)", SIMPLER, "use"),
    (r"commenc(?:e|es|ed|ing)", SIMPLER, "start"),
    (r"approximately", SIMPLER, "about"),
    (r"facilitat(?:e|es|ed|ing)", SIMPLER, "help"),
    (r"prior to", SIMPLER, "before"),
    (r"subsequently", SIMPLER, "later, then"),
    (r"numerous", SIMPLER, "many"),
    (r"endeavou?r(?:s|ed|ing)?", SIMPLER, "try"),
    (r"terminat(?:e|es|ed|ing)", SIMPLER, "end, stop"),
    (r"ascertain(?:s|ed|ing)?", SIMPLER, "find out"),
    (r"expedit(?:e|es|ed|ing)", SIMPLER, "speed up"),
    (r"with regards? to|in regards? to", SIMPLER, "about"),
    (r"robust(?:ly|ness)?", MACHINE, "say what it survives"),
    (r"seamless(?:ly)?", MACHINE, "say what the user sees"),
    (r"leverag(?:e|es|ed|ing)", MACHINE, "use"),
    (r"delv(?:e|es|ed|ing)", MACHINE, "look into"),
    (r"cutting-edge|game-changer|deep dive", MACHINE, "say what it is"),
]
STYLE_FIX = [(re.compile(r"\b(?:" + rx + r")\b", re.I), kind, fix) for rx, kind, fix in STYLE_FIX]

# To judge.
MAX_SENTENCE_WORDS = 20  # flag 20 or more: "under 20 words"
MAX_PARAGRAPH_SENTENCES = 4  # flag 4 or more: "under 4 sentences"
MAX_GRADE = 8.0
MIN_GRADE_WORDS = 30  # too little text makes the grade meaningless
IRREGULAR = (  # past participles that don't end in -ed
    "done|made|given|taken|seen|known|shown|written|built|sent|set|put|found|held|kept|left|lost"
    "|used|paid|said|sold|told|thought|brought|bought|caught|taught|chosen|driven|broken|spoken"
    "|frozen|hidden|forgotten|gotten|begun|drawn|grown|thrown|flown|worn|torn|split|cut|shut|run"
)
PASSIVE = re.compile(
    r"\b(?:am|is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?"
    r"((?:\w{3,}(?<!e)ed)|" + IRREGULAR + r")\b",
    re.I,
)
NOUN_FORM = re.compile(
    r"\b(?:make|makes|made|making|perform|performs|performed|conduct|conducts|conducted"
    r"|carry out|carried out|provide|provides|provided|give|gives|gave|take|takes|took"
    r"|reach|reached|undertake|undertook)\s+(?:a|an|the)\s+"
    r"\w+(?:tion|sion|ment|ance|ence|sis|ysis)\b"
    r"|\bthe\s+\w+(?:tion|ment)\s+of\b",
    re.I,
)
DASH_CHAIN = re.compile(r"(?:—|\s--?\s).*(?:—|\s--?\s)")

FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`[^`]*`")
MD_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
LIST_ITEM = re.compile(r"^\s*(?:[-*+•]|\d+[.)])\s+")
SENTENCE_END = re.compile(r"(?<=[.!?])[\"')\]]*\s+(?=[\"'(\[]?[A-Z0-9])")
WORD = re.compile(r"[A-Za-z0-9][\w'’-]*")


def load_patterns(path: Path):
    """Return (codes, allows). Each line of the file is `<kind>: <regex>`, or `allow: <regex>` for
    text to blank out before scanning. Blank lines and `#` comments are ignored."""
    codes = [(re.compile(rx), kind) for rx, kind in DEFAULT_CODES]
    allows = []
    if path.is_file():
        for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            kind, sep, rx = line.partition(":")
            if not sep or not rx.strip():
                sys.exit(f"{path}:{n}: want '<kind>: <regex>' or 'allow: <regex>', got {raw!r}")
            try:
                compiled = re.compile(rx.strip())
            except re.error as e:
                sys.exit(f"{path}:{n}: bad regex: {e}")
            if kind.strip().lower() == "allow":
                allows.append(compiled)
            else:
                codes.append((compiled, kind.strip()))
    return codes, allows


def blank(rx, line):
    return rx.sub(lambda m: " " * len(m.group(0)), line)


def where(label, n):
    return f"{label}:{n}" if n else label


def scan(label, lines, codes, allows):
    """Internal codes, line by line. `lines` is a list of (line number or 0, text)."""
    hits = []
    for n, raw in lines:
        if TRAILER.match(raw):
            continue
        line = URL.sub("<url>", raw)
        for rx in allows:
            line = blank(rx, line)
        for rx, kind in codes:
            for m in rx.finditer(line):
                if kind == UNIT_ID and VERSIONISH.search(line):
                    continue
                hits.append(f"{where(label, n)}: [{kind}] {m.group(0)!r} in: {raw.strip()[:140]}")
    return hits


def prose_lines(lines, allows):
    """(n, text) for the prose in Markdown: no code blocks, inline code, URLs or trailers."""
    out, fenced = [], False
    for n, raw in lines:
        if FENCE.match(raw):
            fenced = not fenced
            continue
        if fenced or TRAILER.match(raw):
            continue
        line = URL.sub("link", INLINE_CODE.sub("code", MD_LINK.sub(r"\1", raw)))
        for rx in allows:
            line = blank(rx, line)
        out.append((n, line))
    return out


def blocks(prose):
    """Group prose lines into (first line number, text, is_paragraph): paragraphs and list items.
    Headings, tables and quote markers are dropped or stripped."""
    found, cur = [], None
    for n, line in prose:
        text = line.strip().lstrip(">").strip()
        if not text or text.startswith(("#", "|")) or re.fullmatch(r"[-=*_ ]{3,}", text):
            cur = None
            continue
        if LIST_ITEM.match(text):
            cur = [n, LIST_ITEM.sub("", text), False]
            found.append(cur)
        elif cur is not None:
            cur[1] += " " + text
        else:
            cur = [n, text, True]
            found.append(cur)
    return [tuple(b) for b in found]


def sentences(text):
    return [s for s in SENTENCE_END.split(text.strip()) if WORD.search(s)]


def syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 1
    count = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and count > 1:
        count -= 1
    return max(count, 1)


def grade(texts):
    """Flesch-Kincaid grade over a list of sentences, or None if there's too little text."""
    words = [w for s in texts for w in WORD.findall(s)]
    if len(words) < MIN_GRADE_WORDS or not texts:
        return None
    syl = sum(syllables(w) for w in words)
    return 0.39 * len(words) / len(texts) + 11.8 * syl / len(words) - 15.59


def style(label, lines, allows):
    """Return (must_fix, to_judge, grade) for the prose in `lines` (Markdown or plain text)."""
    prose = prose_lines(lines, allows)
    fix, judge = [], []
    for n, line in prose:
        for rx, kind, instead in STYLE_FIX:
            for m in rx.finditer(line):
                fix.append(f"{where(label, n)}: [{kind}] {m.group(0)!r}: {instead}")
        for m in NOUN_FORM.finditer(line):
            judge.append(f"{where(label, n)}: [noun form] {m.group(0)!r}: use the verb")
        for m in PASSIVE.finditer(line):
            judge.append(f"{where(label, n)}: [passive?] {m.group(0)!r}: say who does it")
    every = []
    for n, text, is_paragraph in blocks(prose):
        sents = sentences(text)
        every += sents
        if is_paragraph and len(sents) >= MAX_PARAGRAPH_SENTENCES:
            judge.append(f"{where(label, n)}: [long paragraph] {len(sents)} sentences")
        for s in sents:
            count = len(WORD.findall(s))
            if count >= MAX_SENTENCE_WORDS:
                judge.append(f"{where(label, n)}: [long sentence] {count} words: {s[:80]}…")
            if DASH_CHAIN.search(s):
                judge.append(f"{where(label, n)}: [dash chain] {s[:80]}…")
    judge.sort(key=lambda h: int(re.search(r":(\d+): \[", h).group(1)) if ": [" in h else 0)
    return fix, judge, grade(every)


def gh(*args):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr.strip())
    return r.stdout


def origin_slug():
    r = subprocess.run(["git", "remote", "get-url", "origin"], cwd=HERE, capture_output=True,
                       text=True)
    url = r.stdout.strip() if r.returncode == 0 else ""
    m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$", url)
    return m.group(1) if m else None


def scan_pr(pr_number, repo, codes, allows):
    pr = json.loads(gh("pr", "view", pr_number, "--repo", repo, "--json", "title,body,commits"))
    text = [(1, pr["title"])]
    body = list(enumerate((pr["body"] or "").splitlines(), 1))
    hits = scan("title", text, codes, allows) + scan("body", body, codes, allows)
    fix_t, judge_t, _ = style("title", text, allows)
    fix_b, judge_b, level = style("body", body, allows)
    for c in pr["commits"]:
        msg = c["messageHeadline"] + "\n" + c.get("messageBody", "")
        hits += scan(f"commit {c['oid'][:8]}", list(enumerate(msg.splitlines(), 1)), codes, allows)
    f, n = "?", 0
    for line in gh("pr", "diff", pr_number, "--repo", repo).splitlines():
        if line.startswith("+++ b/"):
            f = line[6:]
        elif line.startswith("@@"):
            n = int(re.search(r"\+(\d+)", line).group(1)) - 1
        elif line.startswith("+") and not line.startswith("+++"):
            n += 1
            if not f.endswith(SELF_FILES):  # the scanner's own files hold every code on purpose
                hits += scan(f"diff {f}:{n}", [(0, line[1:])], codes, allows)
        elif not line.startswith("-"):
            n += 1
    return hits + fix_t + fix_b, judge_t + judge_b, level


# --suggest: code-like words, grouped by shape.
CANDIDATES = [
    re.compile(r"\b[A-Z]{1,6}-\d{1,4}(?:\.\d+)?\b"),  # REQ-12, ABC-391
    re.compile(r"\b[A-Z]{1,3}\d{1,3}[a-z]?\b"),  # B0, F12, S3
    re.compile(r"\b[A-Z][a-z]+-\d{1,3}\b"),  # Tier-1
    re.compile(r"§\s?\d+(?:\.\d+)*"),  # §4.2
    re.compile(r"\b(?:Phase|Stage|Step|Wave|Milestone|Track|Bucket|Tier|Unit|Gate|Lane)\s+"
               r"(?:\d{1,2}[a-z]?|[A-Z])\b"),
    re.compile(UNIT_RX),
]
COMMON = {"S3", "EC2", "P50", "P90", "P95", "P99", "H1", "H2", "H3", "UTF-8", "SHA-256", "SHA-1",
          "IPv4", "IPv6", "ISO-8601", "AES-256", "TLS-1", "X-509"}


def shape(token):
    """The family a token belongs to: digits become #, a lone capital after a word becomes @."""
    s = re.sub(r"\d+", "#", token)
    s = re.sub(r"^§\s?#(?:\.#)*$", "§#", s)
    return re.sub(r"^(\w+) [A-Z]$", r"\1 @", s)


def shown(fam):
    return fam.replace("#", "n").replace("@", "X")


def shape_regex(fam):
    if fam == "§#":
        return r"§\s?\d+(?:\.\d+)*"
    parts = {"#": r"\d+", "@": "[A-Z]", " ": " ", "-": "-"}
    return r"\b" + "".join(parts.get(c, re.escape(c)) for c in fam) + r"\b"


def suggest_from(files, codes, allows, min_count=3):
    """files: {path: text}. Return report lines, most common shape first."""
    fams = defaultdict(lambda: {"count": 0, "files": set(), "examples": []})
    for path, text in files.items():
        fenced = False
        for raw in text.splitlines():
            if FENCE.match(raw):
                fenced = not fenced
            if fenced or FENCE.match(raw):
                continue
            line = URL.sub("link", raw)
            for rx in allows:
                line = blank(rx, line)
            seen = set()
            for rx in CANDIDATES:
                for m in rx.finditer(line):
                    if m.span() in seen:
                        continue
                    seen.add(m.span())
                    tok = m.group(0)
                    if rx.pattern == UNIT_RX and VERSIONISH.search(line):
                        continue
                    fam = fams[shape(tok)]
                    fam["count"] += 1
                    fam["files"].add(path)
                    if tok not in fam["examples"] and len(fam["examples"]) < 4:
                        fam["examples"].append(tok)
    out = []
    ranked = sorted(fams.items(), key=lambda kv: -kv[1]["count"])
    for fam, d in ranked:
        if d["count"] < min_count:
            continue
        ex = d["examples"]
        caught = all(scan("x", [(1, e)], codes, []) for e in ex)
        jira = "a Jira key? fine next to its link; " if re.fullmatch(r"[A-Z]{2,6}-#", fam) else ""
        note = ("already caught" if caught else
                "common technical term? probably fine" if set(ex) <= COMMON else
                f"{jira}if internal, add:  project code: {shape_regex(fam)}")
        out.append(f"{d['count']:5}  {shown(fam):14} in {len(d['files']):3} files  e.g. "
                   f"{', '.join(ex)}  -> {note}")
    return out


def repo_markdown():
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=Path.cwd(),
                         capture_output=True, text=True)
    if top.returncode:
        sys.exit("--suggest runs inside a git checkout")
    root = Path(top.stdout.strip())
    names = subprocess.run(["git", "ls-files", "*.md"], cwd=root, capture_output=True, text=True)
    files = {}
    for name in names.stdout.splitlines():
        p = root / name
        if p.is_file():
            files[name] = p.read_text(encoding="utf-8", errors="replace")
    return files


def self_test():
    codes, allows = load_patterns(Path("/nonexistent"))
    flagged = {
        "See ADR-004 for why.": "decision record",
        "This closes F12.": "finding code",
        "Done in 4.8c-2 last week.": UNIT_ID,
        "Covered by FR-2.1 and OQ-3.": "requirement ID",
        "That meets REQ-12.": "requirement ID",
        "Phase 2 starts Monday.": "phase ID",
        "Phase B starts Monday.": "phase ID",
        "Phase-3 is next.": "phase ID",
        "The handoff says to wait.": "workflow jargon",
        "A Builder opened it.": "workflow jargon",
        "Per research 06.": "research number",
    }
    for text, kind in flagged.items():
        hits = scan("t", [(1, text)], codes, allows)
        assert any(f"[{kind}]" in h for h in hits), f"should flag {kind}: {text!r} -> {hits}"
    plain = [
        "I moved the servers to the new image on Tuesday; nothing changed for your service.",
        "Details: https://github.com/o/r/blob/main/docs/ADR-004-F12.md",
        "Upgrade to version 1.13.5 of the provider.",
        "AWS Image Builder runs the build.",
        "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>",
        "It took 2.5 min and used 1.5 GB.",
        "Phase out the old servers.",
    ]
    for text in plain:
        hits = scan("t", [(1, text)], codes, allows)
        assert hits == [], f"should be clean: {text!r} -> {hits}"

    must_fix = {
        "In order to save money, we stopped it.": FILLER,
        "It is important to note that the bill is lower.": FILLER,
        "We utilized the old image.": SIMPLER,
        "The move commences on Monday.": SIMPLER,
        "This is a robust design.": MACHINE,
        "We leverage the shared cluster.": MACHINE,
    }
    for text, kind in must_fix.items():
        fix, _, _ = style("t", [(1, text)], allows)
        assert any(f"[{kind}]" in h for h in fix), f"should flag {kind}: {text!r} -> {fix}"
    judged = {
        "The servers were moved by the team.": "passive?",
        "We need to make a decision by Friday.": "noun form",
        " ".join(["word"] * 24) + ".": "long sentence",
        "One. Two is here. Three is here. Four is here.": "long paragraph",
        "It works — mostly — for now.": "dash chain",
    }
    for text, kind in judged.items():
        fix, judge, _ = style("t", [(1, text)], allows)
        assert fix == [], f"should be nothing to fix: {text!r} -> {fix}"
        assert any(f"[{kind}]" in h for h in judge), f"should list {kind}: {text!r} -> {judge}"
    clean_note = [
        "*Cloud move: weekly status (Jan 9)*",
        "",
        "• ABC-12: I moved two services. Users saw no change.",
        "• ABC-13: I wrote the rollback plan and tested it.",
        "",
        "```",
        "in order to utilize the robust thing, we leverage it",
        "```",
        "Run `utilize --robust` to see it. Details: https://example.com/in-order-to",
    ]
    fix, judge, _ = style("t", list(enumerate(clean_note, 1)), allows)
    assert fix == [] and judge == [], f"note should be clean: {fix} {judge}"
    long_words = ("Organizational transformation necessitates comprehensive institutional "
                  "reconfiguration.")
    hard = grade([long_words] * 6)
    easy = grade(["I moved the two web servers to the new site on Monday."] * 4)
    assert hard and easy and hard > MAX_GRADE > easy, f"grade estimate is off: {hard} {easy}"

    with tempfile.TemporaryDirectory() as d:
        pf = Path(d) / "p.txt"
        pf.write_text("# project codes\nticket code: \\bABC-\\d+\\b\nallow: \\bF1 race\\b\n",
                      encoding="utf-8")
        codes2, allows2 = load_patterns(pf)
        assert scan("t", [(1, "Tracked in ABC-273.")], codes2, allows2), "project pattern must flag"
        assert scan("t", [(1, "An F1 race car.")], codes2, allows2) == [], "allow must blank it"
    docs = {"a.md": "See B1 and B2. See B3. Then §4 and §4.2 and §5.\nPhase A, Phase B, Phase C.\n",
            "b.md": "Store it in S3, S3 and S3. ADR-001, ADR-002, ADR-003.\n"}
    report = "\n".join(suggest_from(docs, codes, allows))
    for want in ("Bn", "§n", "Phase X", "probably fine", "already caught", r"\bB\d+\b"):
        assert want in report, f"--suggest should show {want!r}:\n{report}"
    print("self-test: OK (codes: every default kind, plus project patterns and allow lines; "
          "passes URLs, versions, sizes, Image Builder, trailers. Style: filler, simpler words, "
          "machine words; judges passive, noun forms, long sentences and paragraphs, dashes, "
          "grade; skips code. --suggest groups codes by shape)")
    return 0


def report(fix, judge, level, strict):
    if fix:
        print(f"must fix ({len(fix)}):")
        print("\n".join("  " + h for h in fix))
    if judge:
        print(f"to judge ({len(judge)}):")
        print("\n".join("  " + h for h in judge))
    if level is not None:
        verdict = "OK" if level <= MAX_GRADE else f"aim for {MAX_GRADE:.0f} or lower"
        print(f"reading grade: about {level:.1f} ({verdict})")
    failed = bool(fix) or (strict and (bool(judge) or (level or 0) > MAX_GRADE))
    if not fix:
        print("clean: nothing to fix" + (", but --strict fails on the list" if failed else ""))
    return 1 if failed else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pr", help="PR number to scan")
    ap.add_argument("--repo", help="owner/name of the PR's repo (default: this checkout's origin)")
    ap.add_argument("--text", help="path to a file holding the draft (not the text itself)")
    ap.add_argument("--suggest", action="store_true", help="list code-like words in the repo")
    ap.add_argument("--strict", action="store_true", help="the 'to judge' list fails too")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    codes, allows = load_patterns(PATTERNS_FILE)
    if a.suggest:
        lines = suggest_from(repo_markdown(), codes, allows)
        print("count  shape          spread           examples -> what to do")
        print("\n".join(lines) if lines else "nothing code-like found 3 or more times")
        print(f"\nAdd the internal ones to {PATTERNS_FILE.name}; 'allow:' lines for false hits.")
        return 0
    if a.pr:
        repo = a.repo or origin_slug()
        if not repo:
            ap.error("--repo is needed (no GitHub origin remote here)")
        fix, judge, level = scan_pr(a.pr, repo, codes, allows)
    elif a.text:
        p = Path(a.text)
        if not p.is_file():
            ap.error(f"--text takes a file path; no such file: {a.text[:80]!r}")
        lines = list(enumerate(p.read_text(encoding="utf-8").splitlines(), 1))
        fix, judge, level = style(a.text, lines, allows)
        fix = scan(a.text, lines, codes, allows) + fix
    else:
        ap.error("give --pr, --text, --suggest or --self-test")
    return report(fix, judge, level, a.strict)


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""check-links.py — every relative Markdown link in this repo must resolve.

Docs here cite each other heavily (ADRs, handoffs, the state file), and a file
that gets moved or deleted leaves dead links nobody notices until someone
follows one. This checks, for every tracked `*.md` file (`git ls-files`):

  1. Each relative link target is a tracked file or directory.
  2. If the link has a `#anchor` and the target is a Markdown file, that file
     has a heading with that GitHub-style slug (or an explicit
     `<a name="..."/id="...">`). A bare `#anchor` is checked against the file
     it appears in.
  3. Each full link of the form
     https://github.com/<owner>/<repo>/blob/main/<path>
     (or /tree/main/) to THIS repo points at a tracked path. Those are the
     links we put in other teams' repos, so they must stay valid on main.
     <owner>/<repo> comes from `.ai-workflow.json` ("repo"), else from the
     `origin` remote; with neither, these links are not checked.

Links inside fenced code blocks and inline code spans are ignored. Every other
http(s)/mailto link is ignored: this makes no network calls.

Failures print as `file:line: target` and the exit code is 1.

ALLOWLIST: `scripts/check-links.allow` holds one `path:line` per line (blank
lines and `#` comments ignored). A failure at that exact file and line is
reported as allowed instead of failing. An entry that no longer matches any
failure is reported as stale (a warning, not a failure) so it can be deleted.

Exit codes: 0 = clean (allowlisted entries aside), 1 = broken links,
2 = the check could not run.

USAGE
    python3 scripts/check-links.py
    python3 scripts/check-links.py --self-test

Python 3 standard library only. No network, no cloud, no credentials.
Installed by ai-workflow (generalised from an earlier project's scripts/check-links.py).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

REPO_ROOT = Path(__file__).resolve().parent.parent
ALLOW_FILE = "scripts/check-links.allow"



def repo_slug(root: Path) -> str | None:
    """This repo's GitHub owner/name: `.ai-workflow.json` "repo", else origin."""
    manifest = root / ".ai-workflow.json"
    if manifest.is_file():
        try:
            slug = json.loads(manifest.read_text(encoding="utf-8")).get("repo")
        except ValueError:
            slug = None
        if slug and "/" in slug:
            return slug
    r = subprocess.run(
        ["git", "remote", "get-url", "origin"], cwd=root, capture_output=True, text=True
    )
    if r.returncode == 0:
        m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$", r.stdout.strip())
        if m:
            return m.group(1)
    return None


def github_prefixes(slug: str | None) -> tuple[str, ...]:
    if not slug:
        return ()
    return (
        f"https://github.com/{slug}/blob/main/",
        f"https://github.com/{slug}/tree/main/",
    )

# `](target)` or `](target "title")`; matching from the closing bracket means
# image-in-link forms like [![alt](img)](page) yield both targets.
_INLINE_LINK_RE = re.compile(r"\]\(\s*<?([^)\s>]+)>?(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")
# Reference definition: `[label]: target`
_REF_DEF_RE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s+.*)?$")
_FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*$")
_CODE_SPAN_RE = re.compile(r"(`+)(.+?)\1")
_HTML_ANCHOR_RE = re.compile(r"""<a\s[^>]*?(?:name|id)\s*=\s*["']([^"']+)["']""", re.I)
_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


class CheckError(Exception):
    """The check could not run (as opposed to finding broken links)."""


def git_ls_files(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, capture_output=True, text=True
    )
    if result.returncode != 0:
        raise CheckError(f"git ls-files failed in {root}:\n{result.stderr.strip()}")
    return [p for p in result.stdout.split("\0") if p]


def slugify(heading: str) -> str:
    """GitHub's heading -> anchor slug (before the -1/-2 duplicate suffix)."""
    text = heading
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links/images -> text
    text = text.replace("`", "").replace("*", "")
    text = re.sub(r"<[^>]+>", "", text)  # inline html tags
    text = re.sub(r"\s+#+$", "", text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def md_lines(text: str):
    """Yield (lineno, line, in_fence) for each line of a Markdown document."""
    fence: str | None = None
    for lineno, line in enumerate(text.splitlines(), start=1):
        m = _FENCE_RE.match(line)
        if fence is None:
            if m:
                fence = m.group(1)[0] * 3
                yield lineno, line, True
                continue
            yield lineno, line, False
        else:
            # A closing fence uses the same character and is not followed by text.
            if m and m.group(1)[0] == fence[0] and not line.strip().strip(fence[0]):
                fence = None
            yield lineno, line, True


def anchors_of(text: str) -> set[str]:
    """Every anchor a Markdown document offers: heading slugs (with GitHub's
    -1, -2 suffixes for repeats) and explicit <a name/id> anchors."""
    seen: dict[str, int] = {}
    anchors: set[str] = set()
    for _, line, in_fence in md_lines(text):
        if in_fence:
            continue
        m = _HEADING_RE.match(line)
        if m:
            slug = slugify(m.group(1))
            n = seen.get(slug, 0)
            anchors.add(slug if n == 0 else f"{slug}-{n}")
            seen[slug] = n + 1
        anchors.update(_HTML_ANCHOR_RE.findall(line))
    return anchors


def extract_links(text: str):
    """Yield (lineno, target) for each link outside code."""
    for lineno, line, in_fence in md_lines(text):
        if in_fence:
            continue
        scrubbed = _CODE_SPAN_RE.sub("", line)
        for m in _INLINE_LINK_RE.finditer(scrubbed):
            yield lineno, m.group(1)
        m = _REF_DEF_RE.match(scrubbed)
        if m:
            yield lineno, m.group(1)


def resolve(target: str, src: str, prefixes=()):
    """Map a link target to (repo_path, fragment), or None to skip it.

    repo_path is a normalised repo-relative POSIX path ('' = repo root).
    """
    target = target.strip()
    for prefix in prefixes:
        if target.startswith(prefix):
            rest = target[len(prefix):]
            path, _, frag = rest.partition("#")
            path = unquote(path.split("?", 1)[0]).rstrip("/")
            return path, frag
    if _SCHEME_RE.match(target) or target.startswith("//"):
        return None  # external; no network calls here
    path, _, frag = target.partition("#")
    path = unquote(path.split("?", 1)[0])
    if path == "":
        return src, frag  # same-file anchor
    if path.startswith("/"):
        parts = path.lstrip("/").split("/")
    else:
        parts = src.split("/")[:-1] + path.split("/")
    out: list[str] = []
    for part in parts:
        if part in ("", "."):
            continue
        if part == "..":
            if not out:
                return "../" + path, frag  # escapes the repo; will not exist
            out.pop()
        else:
            out.append(part)
    return "/".join(out), frag


def check(root: Path, slug: str | None = None) -> tuple[list[tuple[str, int, str]], list[str]]:
    """Return (failures, stale_allow_entries). failures: (file, line, target)
    after the allowlist is applied. allowed hits are returned via stale logic."""
    prefixes = github_prefixes(slug if slug is not None else repo_slug(root))
    all_files = git_ls_files(root)
    tracked = set(all_files)
    dirs = {""}
    for f in all_files:
        parts = f.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            dirs.add("/".join(parts[:i]))
    md_files = sorted(f for f in all_files if f.endswith(".md"))

    anchor_cache: dict[str, set[str]] = {}

    def anchors_for(path: str) -> set[str]:
        if path not in anchor_cache:
            anchor_cache[path] = anchors_of((root / path).read_text(encoding="utf-8"))
        return anchor_cache[path]

    failures: list[tuple[str, int, str]] = []
    for src in md_files:
        text = (root / src).read_text(encoding="utf-8")
        for lineno, target in extract_links(text):
            res = resolve(target, src, prefixes)
            if res is None:
                continue
            path, frag = res
            if path not in tracked and path not in dirs:
                failures.append((src, lineno, target))
                continue
            is_md = bool(frag) and path in tracked and path.endswith(".md")
            if is_md and unquote(frag).lower() not in {a.lower() for a in anchors_for(path)}:
                failures.append((src, lineno, target))

    allowed: set[tuple[str, int]] = set()
    allow_path = root / ALLOW_FILE
    if allow_path.is_file():
        for raw in allow_path.read_text(encoding="utf-8").splitlines():
            entry = raw.strip()
            if not entry or entry.startswith("#"):
                continue
            file_, _, line_ = entry.rpartition(":")
            if not file_ or not line_.isdigit():
                raise CheckError(f"{ALLOW_FILE}: bad entry {entry!r}, want path:line")
            allowed.add((file_, int(line_)))

    hit = {(f, ln) for f, ln, _ in failures}
    stale = sorted(f"{f}:{ln}" for f, ln in allowed - hit)
    failures = [x for x in failures if (x[0], x[1]) not in allowed]
    return failures, stale


def self_test() -> int:
    """Build fixture repos and prove the checker fails on each kind of break,
    passes on good links, and honours code fences and the allowlist."""

    def make_repo(files: dict[str, str]) -> Path:
        d = Path(tempfile.mkdtemp(prefix="check-links-selftest-"))
        subprocess.run(["git", "init", "-q"], cwd=d, check=True)
        for rel, content in files.items():
            p = d / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=d, check=True)
        return d

    SLUG = "example-org/example-repo"
    gh = github_prefixes(SLUG)[0]
    good = {
        "README.md": (
            "# Top\n\n## Some Heading, With `Code`\n\n"
            "[a](docs/a.md) [b](./docs/a.md#target-heading) [self](#some-heading-with-code)\n"
            "[dir](docs/) [ext](https://example.com/nope) [mail](mailto:x@y.z)\n"
            f"[full]({gh}docs/a.md#target-heading) [titled](docs/a.md \"title\")\n"
            "![img](docs/pic.png) [![badge](docs/pic.png)](docs/a.md)\n"
            "[ref][r]\n\n[r]: docs/a.md\n"
            "```\n[in fence](docs/missing.md)\n```\n"
            "inline `[in code](docs/missing.md)` is ignored\n"
            "## Dup\n## Dup\n[second](#dup-1)\n"
        ),
        "docs/a.md": "# A\n\n## Target Heading\n\n[up](../README.md#top)\n",
        "docs/pic.png": "x",
    }
    d = make_repo(good)
    failures, stale = check(d, SLUG)
    assert failures == [], f"good fixture must pass, got {failures}"
    assert stale == [], stale

    # Each break must be reported, on the right file:line, and nothing else.
    bad = dict(good)
    bad["README.md"] = (
        "[missing file](docs/missing.md)\n"                       # 1
        "[missing anchor](docs/a.md#no-such-heading)\n"           # 2
        "[bad self anchor](#nope)\n"                              # 3
        f"[bad full]({gh}docs/gone.md)\n"                         # 4
        "[escapes](../../outside.md)\n"                           # 5
        "[ok](docs/a.md#target-heading)\n"                        # 6
        "```\n[fenced](docs/missing.md)\n```\n"                   # 7-9
        "[after fence](docs/missing2.md)\n"                       # 10
        "# Top\n"                                                # (docs/a.md links here)
    )
    d = make_repo(bad)
    failures, stale = check(d, SLUG)
    got = sorted((f, ln) for f, ln, _ in failures)
    want = [("README.md", n) for n in (1, 2, 3, 4, 5, 10)]
    assert got == want, f"want {want}, got {got}"

    # The allowlist suppresses exactly the listed file:line, and a leftover
    # entry is reported as stale rather than silently kept.
    (d / ALLOW_FILE).parent.mkdir(exist_ok=True)
    (d / ALLOW_FILE).write_text(
        "# comment\n\nREADME.md:1\nREADME.md:99\n", encoding="utf-8"
    )
    subprocess.run(["git", "add", "-A"], cwd=d, check=True)
    failures, stale = check(d, SLUG)
    got = sorted((f, ln) for f, ln, _ in failures)
    assert got == [("README.md", n) for n in (2, 3, 4, 5, 10)], got
    assert stale == ["README.md:99"], stale

    # An untracked file does not satisfy a link: CI sees only what is committed.
    d = make_repo({"README.md": "[x](later.md)\n"})
    (d / "later.md").write_text("# later\n", encoding="utf-8")
    failures, _ = check(d, SLUG)
    assert [(f, ln) for f, ln, _ in failures] == [("README.md", 1)], failures

    # The repo's own slug comes from .ai-workflow.json first, then the origin remote.
    d = make_repo({"README.md": "# r\n"})
    assert repo_slug(d) is None
    subprocess.run(["git", "remote", "add", "origin", "git@github.com:o/r.git"], cwd=d, check=True)
    assert repo_slug(d) == "o/r", repo_slug(d)
    subprocess.run(["git", "remote", "set-url", "origin", "https://github.com/o/r2"], cwd=d,
                   check=True)
    assert repo_slug(d) == "o/r2", repo_slug(d)
    (d / ".ai-workflow.json").write_text('{"repo": "m/n"}', encoding="utf-8")
    assert repo_slug(d) == "m/n", repo_slug(d)

    print(
        "self-test: OK (repo slug from manifest or remote; missing file, missing anchor, "
        "bad self-anchor, bad full GitHub link and repo-escaping link fail; good links, fences, "
        "code spans, duplicates and refs pass; allowlist applies exactly "
        "and reports stale entries; untracked targets do not count)"
    )
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="check-links.py", description="Check relative Markdown links."
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Verify the checker's own logic against fixtures in a temp dir.",
    )
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()

    try:
        failures, stale = check(REPO_ROOT)
    except CheckError as exc:
        print(f"check-links.py: {exc}", file=sys.stderr)
        return 2

    for entry in stale:
        print(
            f"check-links.py: stale allowlist entry (no longer a failure): "
            f"{entry} in {ALLOW_FILE}",
            file=sys.stderr,
        )
    if failures:
        print("check-links.py: broken links:\n", file=sys.stderr)
        for f, ln, target in failures:
            print(f"{f}:{ln}: {target}", file=sys.stderr)
        print(f"\n{len(failures)} broken link(s).", file=sys.stderr)
        return 1
    print("check-links.py: all relative Markdown links resolve.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

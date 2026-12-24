#!/usr/bin/env python3
"""Configure a target git repo with the Architect / Builder / Researcher workflow.

  configure.py new <target> --name "Project" [--repo owner/name] [--owner "Alex"]
                            [--packs aws,jira,tester] [--overlay exampleco]
                            [--dry-run] [--force] [--allow-dirty]
  configure.py add <target> [--packs jira] [--overlay exampleco] [--core FILE,...] [--claude-rules]
                            [--name "Project"] [--owner "Alex"] [--dry-run] [--allow-dirty]
  configure.py sync <target> [--dry-run] [--diff] [--allow-dirty]
  configure.py list                      show the packs and overlays available

What `new` does:
  - renders the core layer, the chosen packs and the overlay into <target> ({{NAME}} placeholders, SLOT_* fragments);
  - skips any file that already exists (--force overwrites it);
  - writes .ai-workflow.json: the ai-workflow version and commit, the layers, and every file's role (managed or seeded)
    and hash, so a later `sync` can tell template changes from local edits;
  - lists the [FILL] markers left for the first Architect session.

It makes **no git changes** in the target (no branch, no commit, no push) and refuses a target with uncommitted
changes unless --allow-dirty, so `git status` shows exactly what it wrote and `git clean`/`git checkout` undoes it.

What `add` does, on a repo that already exists (configured with `new` or not):
  - writes the packs' files (and any core file a pack needs, such as the plain-language scanner) where missing, and
    never touches a file that exists: a pack already installed gets only the files it didn't have;
  - takes an overlay's text only for those packs, without adding the overlay's own requirements;
  - --core writes chosen core files where missing (people page, approvals register, a template, a gate script), and
    --claude-rules prints the core CLAUDE.md rules to paste, listing its links to files the repo doesn't have;
  - prints the text that `new` would have put in CLAUDE.md, docs/README.md and docs/TRACKER.md, to paste by hand,
    and warns about files the new text refers to that the repo doesn't have;
  - records the addition in .ai-workflow.json (creating it for a repo that has none). No git changes either.

What `sync` does, on a repo with .ai-workflow.json (from `new` or `add`), to bring it to this ai-workflow version:
  - a managed file unedited since ai-workflow wrote it (its hash matches the record) is replaced with the new template;
  - a managed file edited here, whose template also changed, is merged three ways: the version ai-workflow wrote (re-
    rendered from the ai-workflow commit the record names, and checked against the recorded hash), this repo's version
    and the new template. A clean merge is written and listed; a conflict is left alone and listed (--diff shows it);
  - the ai-workflow managed block in CLAUDE.md is treated the same way; the rest of CLAUDE.md is the project's;
  - a seeded file is never touched; if its template changed since it was written, sync says so (--diff shows how);
  - a new file in an installed layer is added; a removed one is listed, never deleted;
  - records what it did in .ai-workflow.json (`syncs`). No git changes; review with git diff.

Not built yet (see ../DEFAULTS.md D1): `adopt` (a whole configuration of an existing repo).

Python 3.9+ standard library only.
"""
from __future__ import annotations

import argparse
import atexit
import datetime as dt
import difflib
import hashlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

VERSION = "0.14.0"
HERE = Path(__file__).resolve().parent
LAYERS = HERE / "layers"
MANIFEST = ".ai-workflow.json"
PLACEHOLDER = re.compile(r"\{\{([A-Z][A-Z0-9_]*)\}\}")
# A slot alone on its line: dropped when empty; otherwise its text, then a blank line (none for *_ROWS slots).
SLOT_LINE = re.compile(r"^[ \t]*\{\{(SLOT_[A-Z0-9_]+)\}\}[ \t]*\n", re.M)
FILL = re.compile(r"\[FILL\b")


class ConfigError(Exception):
    pass


# --------------------------------------------------------------------------- layers

def layer_dir(kind: str, name: str) -> Path:
    return LAYERS / "core" if kind == "core" else LAYERS / kind / name


def load_layer(kind: str, name: str) -> dict:
    d = layer_dir(kind, name)
    meta = d / "layer.json"
    if not meta.is_file():
        raise ConfigError(f"no such {kind[:-1] if kind != 'core' else 'layer'}: {name!r} (try `configure.py list`)")
    spec = json.loads(meta.read_text(encoding="utf-8"))
    spec.update(kind=kind, name=name, dir=d)
    spec.setdefault("requires", [])
    spec.setdefault("seeded", [])
    spec.setdefault("slots", {})
    spec.setdefault("expects", [])     # files of the repo the layer's text refers to (`add` warns if missing)
    spec.setdefault("core_files", [])  # core files the layer needs to work (`add` writes them if missing)
    return spec


def available(kind: str) -> list[tuple[str, str]]:
    base = LAYERS / kind
    out = []
    for d in sorted(base.iterdir()) if base.is_dir() else []:
        if (d / "layer.json").is_file():
            out.append((d.name, json.loads((d / "layer.json").read_text(encoding="utf-8")).get("description", "")))
    return out


def resolve_layers(packs: list[str], overlay: str | None) -> list[dict]:
    """core, then packs (with what they require, in order), then the overlay (and what it requires)."""
    order: list[dict] = [load_layer("core", "core")]
    seen = {("core", "core")}

    def add(kind: str, name: str, chain: tuple = ()):
        if (kind, name) in seen:
            return
        if (kind, name) in chain:
            raise ConfigError(f"requirement cycle: {' -> '.join(n for _, n in chain)} -> {name}")
        spec = load_layer(kind, name)
        for req in spec["requires"]:
            add("packs", req, chain + ((kind, name),))
        seen.add((kind, name))
        order.append(spec)

    for p in packs:
        add("packs", p)
    if overlay:
        add("overlays", overlay)
    return order


# --------------------------------------------------------------------------- rendering

def render(text: str, values: dict[str, str], where: str) -> str:
    missing = sorted({m.group(1) for m in PLACEHOLDER.finditer(text)} - values.keys())
    if missing:
        raise ConfigError(f"{where}: unknown placeholder(s) {', '.join(missing)}")
    def slot_line(m):
        v = values[m.group(1)]
        return "" if not v else v + ("\n" if m.group(1).endswith("_ROWS") else "\n\n")
    return PLACEHOLDER.sub(lambda m: values[m.group(1)], SLOT_LINE.sub(slot_line, text))


# Tool caches and OS litter: never template files, wherever they turn up (a lint run inside a layer folder leaves
# `.ruff_cache/`; 0.11.0 shipped one that way).
JUNK_DIRS = {".git", ".ruff_cache", ".pytest_cache", ".mypy_cache", "__pycache__", ".venv", "node_modules"}
JUNK_FILES = {".DS_Store", "Thumbs.db"}


def is_junk(rel: str) -> bool:
    parts = rel.split("/")
    return bool(JUNK_DIRS.intersection(parts[:-1])) or parts[-1] in JUNK_FILES or rel.endswith((".pyc", ".pyo"))


_IGNORED: dict[Path, set[str]] = {}


def git_ignored(root: Path) -> set[str]:
    """Files under root that ai-workflow's own git ignores (paths relative to root): they aren't part of the template.
    Empty when ai-workflow isn't a git checkout (an exported copy), where is_junk still applies."""
    if root not in _IGNORED:
        r = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--others", "--ignored", "--exclude-standard",
                            "--", "."], capture_output=True, text=True)
        _IGNORED[root] = set(r.stdout.split("\0")) - {""} if r.returncode == 0 else set()
    return _IGNORED[root]


def layer_files(spec: dict):
    root = spec["dir"] / "files"
    if not root.is_dir():
        return
    ignored = git_ignored(root)
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if p.is_file() and not is_junk(rel) and rel not in ignored:
            yield rel, p


def slot_texts(layers: list[dict], values: dict[str, str]) -> dict[str, str]:
    """{SLOT_X: every layer's rendered fragment for it, joined} for the slots these layers fill."""
    slots: dict[str, list[str]] = {}
    for spec in layers:
        for slot, frag in spec["slots"].items():
            if not slot.startswith("SLOT_"):
                raise ConfigError(f"{spec['name']}/layer.json: slot names start with SLOT_, got {slot!r}")
            text = (spec["dir"] / frag).read_text(encoding="utf-8")
            slots.setdefault(slot, []).append(render(text, values, f"{spec['name']}/{frag}").strip("\n"))
    return {slot: ("\n" if slot.endswith("_ROWS") else "\n\n").join(parts) for slot, parts in slots.items()}


def build_plan(layers: list[dict], values: dict[str, str]) -> dict[str, dict]:
    """Return {target_path: {content: bytes, mode: int, role, layer}} for every file the layers provide."""
    filled = slot_texts(layers, values)
    full = dict(values)
    for slot in {m for spec in layers for _rel, src in layer_files(spec)
                 for m in PLACEHOLDER.findall(_peek(src)) if m.startswith("SLOT_")}:
        full.setdefault(slot, "")
    full.update(filled)

    plan: dict[str, dict] = {}
    for spec in layers:
        seeded = set(spec["seeded"])
        for rel, src in layer_files(spec):
            if rel in plan:
                raise ConfigError(f"{rel} is provided by both {plan[rel]['layer']} and {spec['name']}")
            raw = src.read_bytes()
            try:
                content = render(raw.decode("utf-8"), full, f"{spec['name']}/{rel}").encode("utf-8")
            except UnicodeDecodeError:
                content = raw
            plan[rel] = {
                "content": content,
                "mode": src.stat().st_mode & 0o777,
                "role": "seeded" if rel in seeded else "managed",
                "layer": spec["name"],
            }
    return plan


def _peek(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return ""


# --------------------------------------------------------------------------- git helpers

def git(target: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(target), *args], capture_output=True, text=True)
    if check and r.returncode:
        raise ConfigError(f"git {' '.join(args)} failed in {target}: {r.stderr.strip()}")
    return r.stdout.strip() if r.returncode == 0 else ""


def origin_slug(target: Path) -> str | None:
    url = git(target, "remote", "get-url", "origin", check=False)
    m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$", url)
    return m.group(1) if m else None


def workflow_commit() -> str:
    sha = git(HERE, "rev-parse", "--short", "HEAD", check=False) or "uncommitted"
    dirty = git(HERE, "status", "--porcelain", "--", ".", check=False)
    return sha + ("-dirty" if dirty else "")


# --------------------------------------------------------------------------- commands

def git_top(target_arg: str) -> Path:
    target = Path(target_arg).expanduser().resolve()
    if not target.is_dir():
        raise ConfigError(f"not a directory: {target} (create it and run `git init` first)")
    top = git(target, "rev-parse", "--show-toplevel", check=False)
    if not top or Path(top).resolve() != target:
        raise ConfigError(f"not the top of a git repo: {target} (run `git init` there first)")
    return target


def refuse_dirty(target: Path, allow_dirty: bool) -> None:
    if git(target, "status", "--porcelain") and not allow_dirty:
        raise ConfigError(f"{target} has uncommitted changes; commit or stash them first (or --allow-dirty), "
                          "so `git status` shows only what this writes")


def fill_counts(plan: dict[str, dict], rels: list[str]) -> list[str]:
    out = []
    for rel in rels:
        n = len(FILL.findall(plan[rel]["content"].decode("utf-8", errors="ignore")))
        if n:
            out.append(f"    {rel}: {n}")
    return out


def cmd_new(a: argparse.Namespace) -> int:
    target = git_top(a.target)
    if (target / MANIFEST).exists() and not a.force:
        raise ConfigError(f"{target} is already configured ({MANIFEST} exists). To add a pack, use `add`; "
                          "--force re-renders and overwrites.")
    refuse_dirty(target, a.allow_dirty)

    packs = [p.strip() for p in (a.packs or "").split(",") if p.strip()]
    layers = resolve_layers(packs, a.overlay)
    slug = a.repo or origin_slug(target)
    values = {
        "PROJECT_NAME": a.name,
        "REPO_SLUG": slug or "[FILL: owner/repo]",
        "OWNER": a.owner,
        "DATE": a.date or dt.datetime.now(dt.timezone.utc).date().isoformat(),
    }
    plan = build_plan(layers, values)

    written, skipped = [], []
    files_meta = {}
    for rel, item in sorted(plan.items()):
        dst = target / rel
        exists = dst.exists()
        if exists and not a.force:
            skipped.append(rel)
            files_meta[rel] = {"role": item["role"], "layer": item["layer"], "skipped": "existed"}
            continue
        written.append(rel)
        files_meta[rel] = {"role": item["role"], "layer": item["layer"],
                           "sha256": hashlib.sha256(item["content"]).hexdigest()}
        if not a.dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(item["content"])
            dst.chmod(item["mode"])

    manifest = {
        "tool": "ai-workflow",
        "version": VERSION,
        "workflow_commit": workflow_commit(),
        "configured": values["DATE"],
        "project_name": a.name,
        "owner": a.owner,
        "repo": slug,
        "layers": [f"{s['kind']}/{s['name']}" if s["kind"] != "core" else "core" for s in layers],
        "files": files_meta,
    }
    if not a.dry_run:
        (target / MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=False) + "\n", encoding="utf-8")

    verb = "would write" if a.dry_run else "wrote"
    print(f"{'DRY RUN: ' if a.dry_run else ''}configuring {target}")
    print(f"  layers: {', '.join(manifest['layers'])}")
    print(f"  repo: {slug or '(unknown: no --repo and no GitHub origin; fill it in later)'}")
    print(f"  {verb} {len(written)} file(s) + {MANIFEST}; skipped {len(skipped)} that already existed")
    for rel in skipped:
        print(f"    skipped (exists): {rel}")

    fills = fill_counts(plan, written)
    if fills:
        print("  [FILL] markers left for the first Architect session:")
        print("\n".join(fills))
    if a.dry_run:
        print("Nothing was written.")
        return 0
    if a.no_next:
        return 0
    print(f"""
Next:
  1. cd {target} && git status            review what was written
  2. git checkout -b setup/workflow && git add -A
  3. python3 scripts/check-links.py && python3 scripts/plain_language_scan.py --self-test
  4. commit, open a PR, and start the first Architect session with the prompt in
     {target / 'docs/_templates/architect-kickoff.md'}""")
    return 0


# Where each slot's text lives in a configured repo, for the paste instructions `add` prints.
SLOT_HOME = {
    "SLOT_CLAUDE_ACCESS": "CLAUDE.md, a section above the project rules",
    "SLOT_CLAUDE_EXTRA": "CLAUDE.md, a section above the ai-workflow managed block (or near the end, if it has none)",
    "SLOT_DOCS_INDEX_ROWS": "docs/README.md, rows of the index table (paths are relative to docs/)",
    "SLOT_TRACKER_ROWS": "docs/TRACKER.md, rows of the Phase 0 / foundations list (paths are relative to docs/)",
    "SLOT_STATUS_TRACKER_ROWS": "docs/7_operate/status/README.md, a row of the Settings table",
}


def layer_id(spec: dict) -> str:
    return "core" if spec["kind"] == "core" else f"{spec['kind']}/{spec['name']}"


# A core file that `add` writes (named with --core, or one a pack needs) brings its companion along, if missing.
CORE_COMPANIONS = {
    "scripts/check-links.py": ["scripts/check-links.allow"],
    "scripts/plain_language_scan.py": ["scripts/plain_language_patterns.txt"],
    ".claude/skills/architect-handoff/SKILL.md": [
        ".claude/skills/architect-handoff/scripts/handoff_gather.py",
        ".claude/skills/architect-handoff/scripts/test_handoff_gather.py",
        "docs/7_operate/architect-handoff.md", "docs/8_issues/design-queue.md",
        "docs/8_issues/follow-ups.md", "docs/8_issues/not-ours.md", ".github/pull_request_template.md"],
}
MANAGED_BLOCK = re.compile(r"<!-- ai-workflow:managed:begin.*?<!-- ai-workflow:managed:end -->\n?", re.S)
MD_LINK = re.compile(r"\[([^\]]*)\]\(([^)#\s]+)(#[^)\s]*)?\)")


def plain_missing_links(block: str, target: Path, written=()) -> tuple[str, list[str]]:
    """Turn links to files the repo doesn't have into their plain text (they'd break its link checker).
    Returns (block, the missing paths). Files written in the same run count as present."""
    def missing(path: str) -> bool:
        return "://" not in path and not (target / path).exists() and path not in written

    absent = sorted({m.group(2) for m in MD_LINK.finditer(block) if missing(m.group(2))})
    return MD_LINK.sub(lambda m: m.group(1) if missing(m.group(2)) else m.group(0), block), absent


def cmd_add(a: argparse.Namespace) -> int:
    """Add packs (and an overlay's text for them), chosen core files, or the core rules text, to a repo that already
    exists, configured or not."""
    target = git_top(a.target)
    refuse_dirty(target, a.allow_dirty)
    mpath = target / MANIFEST
    manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.is_file() else None
    present = set(manifest.get("layers", [])) if manifest else set()

    packs = [p.strip() for p in (a.packs or "").split(",") if p.strip()]
    core = [c.strip() for c in (a.core or "").split(",") if c.strip()]
    if not (packs or core or a.claude_rules):
        raise ConfigError("add needs --packs, --core or --claude-rules (see `list`)")
    layers = [s for s in resolve_layers(packs, None) if s["kind"] != "core"] if packs else []
    overlay = load_layer("overlays", a.overlay) if a.overlay else None
    if overlay:  # only its text for these packs: its own requirements are not added
        layers.append(overlay)
    pack_layers = [s for s in layers if s["kind"] == "packs"]

    name = (manifest or {}).get("project_name") or a.name
    if not name:
        raise ConfigError(f"{target} has no {MANIFEST}: pass --name (and --owner) for the project")
    slug = (manifest or {}).get("repo") or a.repo or origin_slug(target)
    values = {
        "PROJECT_NAME": name,
        "REPO_SLUG": slug or "[FILL: owner/repo]",
        "OWNER": (manifest or {}).get("owner") or a.owner,
        "DATE": a.date or dt.datetime.now(dt.timezone.utc).date().isoformat(),
    }
    plan = build_plan(layers, values)
    core_plan = build_plan([load_layer("core", "core")], values)
    unknown = [c for c in core if c not in core_plan]
    if unknown:
        raise ConfigError(f"not core file(s): {', '.join(unknown)}. Core files:\n  " + "\n  ".join(sorted(core_plan)))
    wanted = [rel for spec in pack_layers for rel in spec["core_files"]] + core
    wanted += [comp for rel in wanted for comp in CORE_COMPANIONS.get(rel, [])]
    for rel in wanted:
        if rel not in plan:
            plan[rel] = dict(core_plan[rel], layer="core")

    written, skipped, files_meta = [], [], {}
    for rel, item in sorted(plan.items()):
        dst = target / rel
        if dst.exists():
            skipped.append(rel)
            continue
        written.append(rel)
        files_meta[rel] = {"role": item["role"], "layer": item["layer"],
                           "sha256": hashlib.sha256(item["content"]).hexdigest()}
        if not a.dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(item["content"])
            dst.chmod(item["mode"])

    ids = [layer_id(s) for s in layers]
    new_ids = [i for i in ids if i not in present]
    addition = {"version": VERSION, "workflow_commit": workflow_commit(), "date": values["DATE"], "layers": ids,
                "files_written": written}
    if core:
        addition["core_files"] = core
    if manifest is None:
        manifest = {"tool": "ai-workflow", "version": VERSION, "workflow_commit": addition["workflow_commit"],
                    "configured": None, "project_name": name, "owner": values["OWNER"], "repo": slug,
                    "layers": [], "files": {}}
    manifest["layers"] = list(manifest.get("layers", [])) + new_ids
    manifest.setdefault("files", {}).update(files_meta)
    manifest.setdefault("additions", []).append(addition)
    if written and not a.dry_run:  # nothing written: the record isn't created or changed
        mpath.write_text(json.dumps(manifest, indent=2, sort_keys=False) + "\n", encoding="utf-8")

    pre = "DRY RUN: " if a.dry_run else ""
    print(f"{pre}adding to {target}")
    for i in ids:
        print(f"  {i}: {'already installed: only files it did not have' if i in present else 'new'}")
    print(f"  {'would write' if a.dry_run else 'wrote'} {len(written)} file(s){f' + {MANIFEST}' if written else ''}; "
          f"left {len(skipped)} that already exist untouched")
    for rel in written:
        print(f"    + {rel}")
    for rel in skipped:
        print(f"    = {rel} (exists; compare by hand if you want the new version)")
    missing = sorted({e for s in pack_layers for e in s["expects"] if not (target / e).exists() and e not in written})
    if missing:
        print("  Expected but missing (the new text refers to them; point it at this repo's own files instead):")
        for e in missing:
            print(f"    ! {e}")
    fills = fill_counts(plan, written)
    if fills:
        print("  [FILL] markers left:")
        print("\n".join(fills))

    texts = slot_texts(layers, values)
    written_text = [plan[rel]["content"].decode("utf-8", "ignore") for rel in written]
    for slot in sorted({s for spec in pack_layers for s in spec["slots"]}):
        if texts.get(slot) and not any(texts[slot] in w for w in written_text):  # else already written in
            print(f"\n--- paste into {SLOT_HOME.get(slot, slot)} ---\n{texts[slot]}\n--- end ---")
    if a.claude_rules:
        block = MANAGED_BLOCK.search(core_plan["CLAUDE.md"]["content"].decode("utf-8")).group(0).rstrip("\n")
        block, absent = plain_missing_links(block, target, written)
        print("\n--- the core rules: paste into CLAUDE.md, the parts this repo doesn't already say ---")
        print(block)
        print("--- end ---")
        if absent:
            print("  Links to files this repo doesn't have are plain text above (add the files with --core and"
                  " re-run to keep the links, or point them at this repo's own files):")
            for m in absent:
                print(f"    ! {m}")
    print(f"\n{'Nothing was written.' if a.dry_run else 'No git changes made: review with git status, then commit.'}")
    return 0


# --------------------------------------------------------------------------- sync

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def layers_from_ids(ids: list[str], loader) -> list[dict]:
    """Load layers by their manifest ids ("core", "packs/aws", "overlays/exampleco") with a given load_layer."""
    out = []
    for i in ids:
        kind, _, name = ("core", "", "core") if i == "core" else i.partition("/")
        out.append(loader(kind, name))
    return out


_OLD: dict[str, object] = {}


def old_configure(commit: str):
    """ai-workflow's own configure.py as it was at `commit` (with that commit's layers), or None if it can't be had."""
    commit = re.sub(r"-dirty$", "", commit or "")
    if commit in _OLD:
        return _OLD[commit]
    mod = None
    if re.fullmatch(r"[0-9a-f]{4,40}", commit or ""):
        r = subprocess.run(["git", "-C", str(HERE.parent), "archive", commit, "workflow"], capture_output=True)
        if r.returncode == 0:
            tmp = Path(tempfile.mkdtemp(prefix=f"ai-workflow-{commit}-"))
            atexit.register(shutil.rmtree, tmp, True)
            with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tar:
                try:
                    tar.extractall(tmp, filter="data")
                except TypeError:  # Python before 3.12 (and 3.9.6 on macOS) has no filter argument
                    tar.extractall(tmp)
            spec = importlib.util.spec_from_file_location(f"ai_workflow_configure_{commit}", tmp / "workflow/configure.py")
            try:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
            except Exception:  # an old version that can't load is just a missing base
                mod = None
    _OLD[commit] = mod
    return mod


def written_date(manifest: dict, rel: str) -> str:
    """The {{DATE}} in the file: the date of the newest run that wrote it fresh (`new`, an addition, or a sync that
    added it). A sync that updated or merged it kept the date already in the file."""
    fresh = [a["date"] for a in manifest.get("additions", []) if rel in a.get("files_written", [])]
    fresh += [s["date"] for s in manifest.get("syncs", []) if rel in s.get("added", [])]
    return max(fresh) if fresh else (manifest.get("configured") or "")


def file_origin(manifest: dict, rel: str) -> dict:
    """Which run last wrote `rel`: its ai-workflow commit and layers (newest sync, then addition, then `new`), and the
    date its {{DATE}} was rendered with."""
    date = written_date(manifest, rel)
    for s in reversed(manifest.get("syncs", [])):
        if rel in s.get("files", []):
            return {"commit": s["workflow_commit"], "date": date, "layers": manifest.get("layers", []),
                    "how": "sync"}
    for a in reversed(manifest.get("additions", [])):
        if rel in a.get("files_written", []):
            return {"commit": a["workflow_commit"], "date": date, "layers": a.get("layers", []), "how": "add"}
    removed = [r["layer"] for r in manifest.get("removed_layers", [])]
    added = [i for a in manifest.get("additions", []) for i in a.get("layers", [])]
    return {"commit": manifest.get("workflow_commit", ""), "date": manifest.get("configured") or "",
            "layers": manifest.get("layers", []), "removed": removed, "added": added, "how": "new"}


def layer_sets(origin: dict, entry_layer: str) -> list[list[str]]:
    """The layer combinations to try when re-rendering a file as ai-workflow first wrote it (checked by hash)."""
    ids = list(origin["layers"])
    sets = []
    if origin["how"] == "add":
        sets.append(["core"] if entry_layer == "core" else [i for i in ids if i != "core"])
    sets.append(ids if "core" in ids else ["core", *ids])
    removed = origin.get("removed", [])
    if removed:  # the layers it had then: removed packs went before the overlays
        packs = [i for i in ids if not i.startswith("overlays/")]
        sets.append(packs + removed + [i for i in ids if i.startswith("overlays/")])
        sets.append(ids + removed)
    added = origin.get("added", [])
    if added:  # the layers `new` wrote with: `add` puts its packs after them, so try each shorter list. An
        # addition also names packs the repo already had (one it requires), so its own list can't say which.
        sets += [ids[:n] for n in range(len(ids) - 1, 0, -1)]
    sets.append(["core"])
    return sets


def base_content(manifest: dict, values: dict, target: Path, rel: str, entry: dict):
    """The exact bytes ai-workflow wrote for `rel` (matching the recorded hash), or None."""
    want = entry.get("sha256")
    if not want:
        return None
    origin = file_origin(manifest, rel)
    mod = old_configure(origin["commit"])
    if mod is not None:
        vals = dict(values, DATE=origin["date"] or values["DATE"])
        for ids in layer_sets(origin, entry.get("layer", "")):
            try:
                plan = mod.build_plan(layers_from_ids(ids, mod.load_layer), vals)
            except Exception:
                continue
            item = plan.get(rel)
            if item and sha(item["content"]) == want:
                return item["content"]
    # Fallback: the version committed in this repo's own history.
    log = git(target, "log", "--reverse", "--format=%H", "--", rel, check=False).split()
    for c in log[:60]:  # oldest first: ai-workflow's version is usually the first commit of the file
        r = subprocess.run(["git", "-C", str(target), "show", f"{c}:{rel}"], capture_output=True)
        if r.returncode == 0 and sha(r.stdout) == want:
            return r.stdout
    return None


def outside_block(data: bytes) -> str:
    return MANAGED_BLOCK.sub("", data.decode("utf-8", "replace"))


def merge3(ours: bytes, base: bytes, theirs: bytes):
    """git merge-file: (merged bytes, clean?) or (None, False) for binary files or errors."""
    if b"\0" in ours + base + theirs:
        return None, False
    with tempfile.TemporaryDirectory() as d:
        paths = []
        for name, data in (("ours", ours), ("base", base), ("theirs", theirs)):
            p = Path(d) / name
            p.write_bytes(data)
            paths.append(str(p))
        r = subprocess.run(["git", "merge-file", "-p", "-L", "this repo", "-L", "as ai-workflow wrote it",
                            "-L", "new template", *paths], capture_output=True)
    if r.returncode < 0:
        return None, False
    return r.stdout, r.returncode == 0


def text_diff(a: bytes, b: bytes, a_name: str, b_name: str) -> str:
    return "".join(difflib.unified_diff(a.decode("utf-8", "replace").splitlines(True),
                                        b.decode("utf-8", "replace").splitlines(True), a_name, b_name, n=2))


def new_plan(manifest: dict, values_for) -> dict[str, dict]:
    """What the current templates give this repo: its layers rendered as `new` or `add` would, per file date."""
    ids = list(manifest.get("layers", []))
    full = "core" in ids
    entries = manifest.get("files", {})
    cache: dict[tuple, dict] = {}

    def plan(layer_ids: tuple, date: str) -> dict:
        if (layer_ids, date) not in cache:
            cache[(layer_ids, date)] = build_plan(layers_from_ids(list(layer_ids), load_layer), values_for(date))
        return cache[(layer_ids, date)]

    main_ids = tuple(ids) if full else tuple(i for i in ids if i != "core")
    today = values_for(None)["DATE"]
    names = set(plan(main_ids, today)) if main_ids else set()
    core_names = set(plan(("core",), today))
    if not full:  # core files this repo took with `add`, and those its packs need
        packs = [s for s in layers_from_ids(list(main_ids), load_layer) if s["kind"] == "packs"]
        wanted = {r for r, e in entries.items() if e.get("layer") == "core"}
        wanted |= {r for s in packs for r in s["core_files"]}
        wanted |= {c for r in list(wanted) for c in CORE_COMPANIONS.get(r, [])}
        core_only = sorted((wanted & core_names) - names)
    else:
        core_only = []
    out = {}
    for rel in sorted(names) + core_only:
        date = file_origin(manifest, rel)["date"] if rel in entries else ""  # keeps {{DATE}} as first written
        out[rel] = plan(main_ids if rel in names else ("core",), date or today)[rel]
    return out


def cmd_sync(a: argparse.Namespace) -> int:
    target = git_top(a.target)
    mpath = target / MANIFEST
    if not mpath.is_file():
        raise ConfigError(f"{target} has no {MANIFEST}: use `add` (or `new`) first; sync works from that record")
    refuse_dirty(target, a.allow_dirty)
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    entries = manifest.setdefault("files", {})
    today = a.date or dt.datetime.now(dt.timezone.utc).date().isoformat()

    def values_for(date):
        return {"PROJECT_NAME": manifest.get("project_name") or "[FILL: project name]",
                "REPO_SLUG": manifest.get("repo") or "[FILL: owner/repo]",
                "OWNER": manifest.get("owner") or "the project owner",
                "DATE": date or today}

    values = values_for(None)
    plan = new_plan(manifest, values_for)
    found: dict[str, list] = {k: [] for k in ("updated", "merged", "added", "conflict", "seeded", "removed", "edited",
                                              "foreign", "gone", "current", "nobase", "junk")}
    writes: dict[str, bytes] = {}
    recorded: list[str] = []
    diffs: list[str] = []

    for rel, item in plan.items():
        new = item["content"]
        dst = target / rel
        entry = entries.get(rel)
        if entry is None:
            if dst.exists():
                if item["role"] == "managed" and dst.read_bytes() != new:  # a seeded file is the project's anyway
                    found["foreign"].append(rel)
            else:
                found["added"].append(rel)
                writes[rel] = new
            continue
        recorded_sha = entry.get("sha256")
        if not dst.exists():
            found["removed"].append(rel)
            continue
        here = dst.read_bytes()
        if entry["role"] == "seeded":
            if recorded_sha and sha(new) != recorded_sha and here != new:
                base = base_content(manifest, values, target, rel, entry)
                if rel == "CLAUDE.md" and base is not None and outside_block(base) == outside_block(new):
                    continue  # the change is inside the managed block, which sync_block handles
                found["seeded"].append(rel)
                if a.diff:
                    diffs.append(text_diff(base, new, f"{rel} (as ai-workflow wrote it)", f"{rel} (new template)")
                                 if base is not None else
                                 text_diff(here, new, f"{rel} (this repo)", f"{rel} (new template)"))
            continue
        if here == new:
            found["current"].append(rel)
            if recorded_sha != sha(new):
                recorded.append(rel)
            continue
        if not recorded_sha:  # existed before ai-workflow: never ours to change
            if entry["role"] == "managed":
                found["foreign"].append(rel)
            continue
        if sha(new) == recorded_sha:
            found["edited"].append(rel)  # edited here; the template hasn't changed: nothing to bring
            continue
        if sha(here) == recorded_sha:
            found["updated"].append(rel)
            writes[rel] = new
            if a.diff:
                diffs.append(text_diff(here, new, f"{rel} (this repo)", f"{rel} (after sync)"))
            continue
        base = base_content(manifest, values, target, rel, entry)
        if base is None:
            found["nobase"].append(rel)
            if a.diff:
                diffs.append(text_diff(here, new, f"{rel} (this repo)", f"{rel} (new template)"))
            continue
        merged, clean = merge3(here, base, new)
        if clean:
            found["merged"].append(rel)
            writes[rel] = merged
            if a.diff:
                diffs.append(text_diff(here, merged, f"{rel} (this repo)", f"{rel} (after sync)"))
        else:
            found["conflict"].append(rel)
            if a.diff:
                diffs.append(text_diff(base, new, f"{rel} (as ai-workflow wrote it)", f"{rel} (new template)"))
    for rel in entries:
        if rel in plan:
            continue
        if is_junk(rel):  # a cache file an older ai-workflow shipped by mistake: drop it from the record
            found["junk"].append(rel)
        elif (target / rel).exists():
            found["gone"].append(rel)

    block_note, block_write, block_record = sync_block(manifest, values, target, a.diff, diffs, set(writes))
    block_recorded = bool(block_record) and manifest.get("claude_block") != block_record

    pre = "DRY RUN: " if a.dry_run else ""
    sync_files = sorted(found["updated"] + found["merged"] + found["added"] + recorded)
    changed = bool(writes or recorded or block_write or block_recorded or found["junk"])
    if changed and not a.dry_run:
        for rel, data in writes.items():
            dst = target / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
            dst.chmod(plan[rel]["mode"])
        for rel in found["updated"] + found["added"] + recorded:
            entries[rel] = {"role": plan[rel]["role"], "layer": plan[rel]["layer"], "sha256": sha(plan[rel]["content"])}
        for rel in found["merged"]:  # the base for next time is the template as of now
            entries[rel] = dict(entries[rel], sha256=sha(plan[rel]["content"]))
        for rel in found["junk"]:
            del entries[rel]
        if block_write is not None:
            (target / "CLAUDE.md").write_bytes(block_write)
        if block_recorded:
            manifest["claude_block"] = block_record
        manifest.setdefault("syncs", []).append({
            "version": VERSION, "workflow_commit": workflow_commit(), "date": today, "files": sync_files,
            "updated": found["updated"], "merged": found["merged"], "added": found["added"],
            "claude_block": block_note, **({"dropped": found["junk"]} if found["junk"] else {})})
        mpath.write_text(json.dumps(manifest, indent=2, sort_keys=False) + "\n", encoding="utf-8")

    print(f"{pre}sync {target} to workflow {VERSION} (ai-workflow {workflow_commit()})")
    labels = [
        ("updated", "~", "updated: unedited here, the template changed"),
        ("merged", "~", "merged: your edits kept and the template's changes added (review these)"),
        ("added", "+", "added: new in the template"),
        ("conflict", "!", "conflict: edited here and in the template; left alone, merge by hand (--diff)"),
        ("nobase", "!", "edited here and in the template, and the version ai-workflow wrote can't be found: "
                        "left alone, compare by hand (--diff)"),
        ("seeded", "?", "seeded (yours): the template changed since this was written; merge by hand if you want "
                        "(--diff)"),
        ("removed", "-", "removed here: left removed"),
        ("gone", "-", "no longer in the template: left in place; delete it if nothing uses it"),
        ("foreign", "=", "exists but not written by ai-workflow, and differs from the template: left alone"),
        ("junk", "-", f"a cache file an older ai-workflow shipped by mistake: dropped from {MANIFEST}; the file "
                      "itself is left (delete it if it's there; it's not part of the workflow)"),
    ]
    for key, mark, text in labels:
        if found[key]:
            print(f"  {text}:")
            print("\n".join(f"    {mark} {rel}" for rel in found[key]))
    print(f"  CLAUDE.md managed block: {block_note}")
    print(f"  unchanged: {len(found['current'])} up to date, {len(found['edited'])} edited here with no template "
          "change")
    if diffs:
        print("\n" + "\n".join(diffs))
    if a.dry_run:
        print("Nothing was written.")
    elif changed:
        n = len(writes) + (block_write is not None)
        why = "; ".join(w for w, on in (("recorded the CLAUDE.md block", block_recorded),
                                        ("dropped a cache file from the record", found["junk"]),
                                        ("recorded files already up to date", recorded)) if on)
        print(f"Wrote {n} file(s) and {MANIFEST}" if n else f"Wrote only {MANIFEST} ({why})",
              end=". No git changes made: review with git diff, run the gates, then commit.\n")
    else:
        print("Nothing to change.")
    return 0


def core_block(mod, values: dict) -> str | None:
    """The managed block of core CLAUDE.md, rendered by a configure module (this one, or an old ai-workflow one)."""
    try:
        text = mod.build_plan([mod.load_layer("core", "core")], values)["CLAUDE.md"]["content"].decode("utf-8")
    except Exception:
        return None
    m = MANAGED_BLOCK.search(text)
    return m.group(0) if m else None


def sync_block(manifest: dict, values: dict, target: Path, show: bool, diffs: list, written=()):
    """CLAUDE.md's ai-workflow managed block. Returns (what happened, new CLAUDE.md bytes or None, record or None).
    The record ({sha256, commit}: the block as this repo has it now, and the ai-workflow commit it came from) is the
    base the next sync merges from; it is returned whenever the block matches the template, written or not."""
    path = target / "CLAUDE.md"
    if not path.is_file():
        return "no CLAUDE.md", None, None
    now = path.read_text(encoding="utf-8")
    here = MANAGED_BLOCK.search(now)
    if not here:
        return "none (no ai-workflow:managed markers; `add --claude-rules` prints the rules to paste by hand)", None, None
    # The block as this repo would have it: links to files it doesn't have are plain text (as `add --claude-rules`
    # prints them), so a block pasted from there matches.
    new, _ = plain_missing_links(core_block(sys.modules[__name__], values), target, written)
    current = here.group(0)
    record = {"sha256": sha(new.encode()), "commit": workflow_commit()}
    if current == new:
        return "up to date", None, record
    rec = manifest.get("claude_block")
    if rec and sha(current.encode()) == rec.get("sha256"):  # unedited since the last sync: no base needed
        result, note = new, "updated"
    else:
        base_block = None
        old = core_block(old_configure(rec["commit"]), values) if rec and old_configure(rec["commit"]) else None
        for candidate in ([plain_missing_links(old, target)[0], old] if old else []):
            if sha(candidate.encode()) == rec["sha256"]:
                base_block = candidate
                break
        entry = manifest.get("files", {}).get("CLAUDE.md")
        if base_block is None and not rec and entry:  # never synced: the block in the CLAUDE.md ai-workflow wrote
            base = base_content(manifest, values, target, "CLAUDE.md", entry)
            m = MANAGED_BLOCK.search(base.decode("utf-8")) if base else None
            base_block = m.group(0) if m else None
        if base_block is None:
            if show:
                diffs.append(text_diff(current.encode(), new.encode(), "CLAUDE.md block (this repo)",
                                       "CLAUDE.md block (new template)"))
            return ("differs, and the block ai-workflow wrote can't be found: left alone, compare by hand (--diff); "
                    "if it should simply match, paste the block `add --claude-rules` prints"), None, None
        if current == base_block:
            result, note = new, "updated"
        else:
            merged, clean = merge3(current.encode(), base_block.encode(), new.encode())
            if not clean:
                if show:
                    diffs.append(text_diff(base_block.encode(), new.encode(),
                                           "CLAUDE.md block (as ai-workflow wrote it)", "CLAUDE.md block (new template)"))
                return "conflict: edited inside the markers and in the template; left alone (--diff)", None, None
            result, note = merged.decode("utf-8"), "merged: your edits inside the markers kept (review it)"
    if show:
        diffs.append(text_diff(current.encode(), result.encode(), "CLAUDE.md block (this repo)",
                               "CLAUDE.md block (after sync)"))
    return note, (now[:here.start()] + result + now[here.end():]).encode("utf-8"), record

def cmd_list(_a: argparse.Namespace) -> int:
    for kind in ("packs", "overlays"):
        print(f"{kind}:")
        for name, desc in available(kind):
            print(f"  {name:14} {desc}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new", help="configure a git repo with the workflow")
    n.add_argument("target")
    n.add_argument("--name", required=True, help="project display name")
    n.add_argument("--repo", help="GitHub owner/name (default: from the origin remote)")
    n.add_argument("--owner", default="the project owner", help='who signs off decisions, e.g. "Alex"')
    n.add_argument("--packs", help="comma-separated packs (see `list`)")
    n.add_argument("--overlay", help="an organisation overlay (see `list`)")
    n.add_argument("--date", help=argparse.SUPPRESS)  # fixed date for tests
    n.add_argument("--no-next", action="store_true", help=argparse.SUPPRESS)  # new_repo.py prints its own
    n.add_argument("--dry-run", action="store_true")
    n.add_argument("--force", action="store_true", help="overwrite existing files")
    n.add_argument("--allow-dirty", action="store_true", help="run on a target with uncommitted changes")
    n.set_defaults(func=cmd_new)
    ad = sub.add_parser("add", help="add packs to a repo that already exists (configured or not)")
    ad.add_argument("target")
    ad.add_argument("--packs", help="comma-separated packs (see `list`)")
    ad.add_argument("--core", help="comma-separated core files to write where missing, e.g. "
                                   "docs/7_operate/people.md,scripts/check-links.py")
    ad.add_argument("--claude-rules", action="store_true",
                    help="print the core CLAUDE.md rules (the ai-workflow managed block) to paste")
    ad.add_argument("--overlay", help="an overlay whose text for these packs to include (its requirements aren't added)")
    ad.add_argument("--name", help="project display name (needed only without .ai-workflow.json)")
    ad.add_argument("--owner", default="the project owner", help="who signs off (used only without .ai-workflow.json)")
    ad.add_argument("--repo", help="GitHub owner/name (used only without .ai-workflow.json; default: origin)")
    ad.add_argument("--date", help=argparse.SUPPRESS)
    ad.add_argument("--dry-run", action="store_true")
    ad.add_argument("--allow-dirty", action="store_true", help="run on a target with uncommitted changes")
    ad.set_defaults(func=cmd_add)
    sy = sub.add_parser("sync", help="bring a configured repo's ai-workflow files up to this version")
    sy.add_argument("target")
    sy.add_argument("--diff", action="store_true",
                    help="show what sync writes, and the template's changes for files it leaves for you")
    sy.add_argument("--date", help=argparse.SUPPRESS)
    sy.add_argument("--dry-run", action="store_true")
    sy.add_argument("--allow-dirty", action="store_true", help="run on a target with uncommitted changes")
    sy.set_defaults(func=cmd_sync)
    sub.add_parser("list", help="show packs and overlays").set_defaults(func=cmd_list)
    a = ap.parse_args(argv)
    try:
        return a.func(a)
    except ConfigError as e:
        print(f"configure.py: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

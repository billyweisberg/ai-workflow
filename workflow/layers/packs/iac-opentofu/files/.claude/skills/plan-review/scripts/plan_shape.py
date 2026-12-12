#!/usr/bin/env python3
"""Prove an OpenTofu/Terraform plan has the shape you expect, from its JSON.

  plan_shape.py <plan.json> --mode moves|tags|report [--allow-resource REGEX ...]

Get the JSON with `tofu plan -out=p.tfplan && tofu show -json p.tfplan > p.json`. Modes:
  moves   a refactor: only moved blocks; no create, delete, replace, forget or update
          (except --allow-resource)
  tags    every update touches only tags / tags_all; no create, delete, replace or forget
  report  no assertions; lists every change with the attribute paths that change

Always printed: moves, imports, creates, deletes, replacements, forgets and, per update, the
changed attribute paths, each labelled:
  TAG          tags, tags_all
  WRITE-ONLY   *_wo attributes: null in the JSON on both sides. The text plan shows
               `(write-only attribute)` on every update; it is not a change
  RECOMPUTED   an attribute that becomes unknown, usually because a data source it reads (a
               policy document built from another resource's ARN) is deferred to apply. It
               often resolves to no change: expect the apply's summary to show fewer changes
               than the plan
  OTHER        everything else: read each one
Exit 0 = the plan matches the mode; 1 = violations (listed); 2 = the file can't be read as plan
JSON.

The script proves shape; you still judge intent. Installed by the ai-workflow `iac-opentofu` pack
(the generic half of an earlier project's plan-review skill). Python 3 standard library only.
"""
import argparse
import json
import re
import sys


def paths(before, after, unknown, p=()):
    """Yield (path, kind) for attribute paths whose value differs or becomes unknown."""
    if isinstance(unknown, bool) and unknown:
        yield p, "unknown"
        return
    if before == after and not unknown:
        return
    if isinstance(before, dict) and isinstance(after, dict):
        u = unknown if isinstance(unknown, dict) else {}
        for k in sorted(set(before) | set(after) | set(u)):
            yield from paths(before.get(k), after.get(k), u.get(k), p + (k,))
    elif isinstance(before, list) and isinstance(after, list) and len(before) == len(after):
        u = unknown if isinstance(unknown, list) else [None] * len(after)
        for i, x in enumerate(before):
            yield from paths(x, after[i], u[i] if i < len(u) else None, p + (i,))
    elif before != after:
        yield p, "changed"


def label(p, kind):
    keys = [k for k in p if isinstance(k, str)]
    if not keys:
        return "OTHER"
    if keys[0] in ("tags", "tags_all"):
        return "TAG"
    if keys[-1].endswith("_wo"):
        return "WRITE-ONLY"
    if kind == "unknown":
        return "RECOMPUTED"
    return "OTHER"


ALLOWED = {"moves": {"WRITE-ONLY"}, "tags": {"TAG", "WRITE-ONLY", "RECOMPUTED"}}


def shape(plan: dict, mode: str, allow_resource=(), out=sys.stdout) -> int:
    allow = [re.compile(r) for r in allow_resource]
    say = lambda s: print(s, file=out)  # noqa: E731
    violations = []
    counts = {k: 0 for k in ("move", "import", "create", "update", "delete", "replace", "forget")}
    for rc in plan.get("resource_changes", []):
        addr, ch = rc["address"], rc["change"]
        acts = ch["actions"]
        exempt = any(r.search(addr) for r in allow)
        if rc.get("previous_address"):
            counts["move"] += 1
            say(f"MOVE     {rc['previous_address']} -> {addr}")
        if ch.get("importing"):
            counts["import"] += 1
            say(f"IMPORT   {addr}")
            if mode == "moves" and not exempt:
                violations.append(f"import {addr}")
        if acts in (["no-op"], ["read"]):
            continue
        kind = "replace" if ("create" in acts and "delete" in acts) else acts[0]
        counts[kind] = counts.get(kind, 0) + 1
        if kind != "update":
            say(f"{kind.upper():8} {addr}{'  (exempt)' if exempt else ''}")
            if mode in ALLOWED and not exempt:
                violations.append(f"{kind} {addr}")
            continue
        labels = {}
        before, after = ch.get("before") or {}, ch.get("after") or {}
        for p, k in paths(before, after, ch.get("after_unknown") or {}):
            labels.setdefault(label(p, k), set()).add(".".join(str(x) for x in p))
        summary = "; ".join(f"{lab}: {', '.join(sorted(v)[:6])}{' ...' if len(v) > 6 else ''}"
                            for lab, v in sorted(labels.items()))
        detail = summary or "(no attribute diff; provider-side refresh)"
        say(f"UPDATE   {addr}{'  (exempt)' if exempt else ''}\n         {detail}")
        if exempt or mode not in ALLOWED:
            continue
        bad = set(labels) - ALLOWED[mode]
        if bad:
            violations.append(f"update {addr}: {', '.join(sorted(bad))} " +
                              str(sorted(x for b in bad for x in labels[b])[:6]))
        if mode == "tags" and "RECOMPUTED" in labels:
            say("         note: RECOMPUTED paths can't be proven from the plan; "
                "expect the apply to report fewer changes")
    say("\nsummary: " + ", ".join(f"{v} {k}" for k, v in counts.items()))
    if violations:
        say(f"VIOLATIONS for mode '{mode}':\n  " + "\n  ".join(violations))
        return 1
    say(f"OK for mode '{mode}'")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan_json")
    ap.add_argument("--mode", choices=["moves", "tags", "report"], default="report")
    ap.add_argument("--allow-resource", action="append", default=[],
                    help="address regex exempt from the mode's assertions (say why in the review)")
    a = ap.parse_args(argv)
    try:
        with open(a.plan_json, encoding="utf-8") as f:
            plan = json.load(f)
        if not isinstance(plan, dict) or "resource_changes" not in plan:
            raise ValueError("no resource_changes: is this `tofu show -json <planfile>` output?")
    except (OSError, ValueError) as e:
        print(f"plan_shape.py: {a.plan_json}: {e}", file=sys.stderr)
        return 2
    return shape(plan, a.mode, a.allow_resource)


if __name__ == "__main__":
    sys.exit(main())

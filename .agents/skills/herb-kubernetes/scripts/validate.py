#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Validate a HERB case and print the coverage tables for case-report.md.

Usage: scripts/validate.py <case-dir>

Checks:
  chronological      events.jsonl and timeline.jsonl sorted by time
  sources_covered    every source has events or a covered_by pointer
  timeline_events    every timeline event ID exists in events.jsonl
  moment_kinds       every moment kind present, or a `missing` entry for it
  artifact_types     every sources/<type>/ has files, or a README.md absence note
                     that has no TODO left in it
  narrative_cites    every decision/review_finding/released/delay moment cited
                     in narrative.md
  baseline_verified  baseline.yaml has passing build and test results
Reports (not failures): day-precision events, current-version-only sources.
Exit 1 if any check fails.
"""
import collections, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from herb_common import ARTIFACT_TYPES, MOMENT_KINDS, case_dir, load_yaml, read_jsonl  # noqa: E402

NARRATED = re.compile(r"^(decision_|review_finding|released_to_users|delay)")


def main(argv):
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(argv) == 2 else 2
    root = case_dir(argv[1])
    for f in ("events.jsonl", "timeline.jsonl", "sources/sources.jsonl"):
        if not (root / f).exists():
            print(f"FAIL missing {f}")
            return 1
    ev = read_jsonl(root / "events.jsonl")
    tl = read_jsonl(root / "timeline.jsonl")
    src = read_jsonl(root / "sources/sources.jsonl")
    results = {}

    def check(name, problems):
        results[name] = problems
        print(f"{'PASS' if not problems else 'FAIL'} {name}" + "".join(f"\n     - {p}" for p in problems[:15])
              + (f"\n     ... {len(problems) - 15} more" if len(problems) > 15 else ""))

    ats = [e["at"] for e in ev]
    tats = [t["occurred_at"] for t in tl if "occurred_at" in t]
    check("chronological", [f"{n} out of order" for n, xs in (("events", ats), ("timeline", tats)) if xs != sorted(xs)])

    with_events = {e["source"] for e in ev}
    check("sources_covered", [s["file"] for s in src
                              if s["file"] not in with_events and not s.get("covered_by")
                              and s["kind"] not in ("patch",)])

    ids = {e["id"] for e in ev}
    check("timeline_events", [f"{t['id']} -> {x}" for t in tl for x in t.get("events", []) if x not in ids])

    present = {t["moment"] for t in tl}
    missing_kinds = {t.get("missing_kind") for t in tl if t["moment"] == "missing"}
    check("moment_kinds", [k for k in MOMENT_KINDS if k not in present and k not in missing_kinds
                           and not (k.startswith("decision") and "decision_revised" in missing_kinds)])

    probs = []
    for t in ARTIFACT_TYPES:
        d = root / "sources" / t
        files = [p for p in d.rglob("*") if p.is_file()] if d.exists() else []
        real = [p for p in files if p.name != "README.md"]
        if not real:
            note = d / "README.md"
            if not note.exists():
                probs.append(f"{t}: empty with no README.md absence note")
            elif "TODO" in note.read_text():
                probs.append(f"{t}: README.md still has TODO")
    check("artifact_types", probs)

    narr = (root / "narrative.md").read_text() if (root / "narrative.md").exists() else ""
    check("narrative_cites", [t["id"] for t in tl if NARRATED.match(t["moment"])
                              and not re.search(rf"\b{t['id']}\b", narr)] + ([] if narr else ["narrative.md missing"]))

    bl = load_yaml(root / "baseline.yaml") if (root / "baseline.yaml").exists() else {}
    v = bl.get("verification") or {}
    def passed(x):
        return (x or {}).get("result") == "pass" if isinstance(x, dict) else str(x or "").startswith("pass")
    check("baseline_verified", [f"verification.{k} not pass" for k in ("build", "test") if not passed(v.get(k))])

    # Reports
    day = sum(e.get("precision") == "day" for e in ev)
    cvo = [s["file"] for s in src if s.get("current_version_only")]
    print(f"\nINFO {day} day-precision events; {len(cvo)} current-version-only sources")

    print("\n## Coverage (paste into case-report.md)\n")
    print("| Artifact type | Files |\n|---|---|")
    for t in ARTIFACT_TYPES:
        d = root / "sources" / t
        n = sum(1 for p in d.rglob("*") if p.is_file() and p.name != "README.md") if d.exists() else 0
        print(f"| {t} | {n or 'absent (see README)'} |")
    cnt = collections.Counter(t["moment"] for t in tl)
    print("\n| Moment kind | Count |\n|---|---|")
    for k in MOMENT_KINDS + ["missing"]:
        print(f"| {k} | {cnt.get(k, 0)} |")
    print(f"\nTotals: {len(src)} sources, {len(ev)} events ({sum(not e['bot'] for e in ev)} non-bot), "
          f"{len(tats)} moments, {cnt.get('missing', 0)} missing.")
    return 1 if any(results.values()) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

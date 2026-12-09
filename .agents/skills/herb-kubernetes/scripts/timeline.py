#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Resolve hand-authored moments.yaml against events.jsonl into timeline.jsonl.

Usage: scripts/timeline.py <case-dir>

Each moment has a stable `id` and `anchors`: {source, at, actor?, kind?}.
  source  substring of the event's source path
  at      timestamp prefix (e.g. 2021-02-09 or 2020-10-05T18)
An anchor resolves to the first matching event. Any unresolved anchor is a
hard error, so every timeline entry stays traceable. occurred_at and
knowable_at default to the earliest anchored event; set `knowable_at`
explicitly in moments.yaml when the team learned of it later.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from herb_common import GAP_KINDS, MOMENT_KINDS, case_dir, die, load_yaml, read_jsonl, write_jsonl  # noqa: E402

REQUIRED = ("id", "moment", "class", "design_dependent", "basis", "summary", "anchors")
CLASSES = ("external", "decision", "evidence", "outcome")
DELAY_CAUSES = ("engineering", "review_bandwidth", "release_process", "unknown")


def main(argv):
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(argv) == 2 else 2
    root = case_dir(argv[1])
    if not (root / "events.jsonl").exists():
        die("events.jsonl missing; run scripts/events.py first")
    events = read_jsonl(root / "events.jsonl")
    spec = load_yaml(root / "moments.yaml")
    errors, out, ids = [], [], set()

    sources = sorted({e["source"] for e in events})
    warnings = []

    def find(a):
        at = str(a["at"])
        hits = {s for s in sources if a["source"] in s}
        if len(hits) > 1 and not a.get("kind") and not a.get("actor"):
            warnings.append(f"anchor source '{a['source']}' matches {len(hits)} files; add kind/actor or a longer substring")
        for e in events:
            if (a["source"] in e["source"] and e["at"].startswith(at)
                    and a.get("actor") in (None, e["actor"]) and a.get("kind") in (None, e["kind"])):
                return e
        errors.append(f"unresolved anchor {a}")

    for m in spec.get("moments") or []:
        mid = m.get("id", "?")
        for k in REQUIRED:
            if k not in m:
                errors.append(f"{mid}: missing field '{k}'")
        if mid in ids:
            errors.append(f"{mid}: duplicate id")
        ids.add(mid)
        if m.get("moment") not in MOMENT_KINDS:
            errors.append(f"{mid}: unknown moment '{m.get('moment')}'")
        if m.get("class") not in CLASSES:
            errors.append(f"{mid}: unknown class '{m.get('class')}'")
        if m.get("moment") == "delay" and m.get("delay_cause") not in DELAY_CAUSES:
            errors.append(f"{mid}: delay needs delay_cause in {DELAY_CAUSES}")
        evs = [e for e in (find(a) for a in m.get("anchors") or []) if e]
        if not evs:
            continue
        first = min(e["at"] for e in evs)
        extra = {k: v for k, v in m.items() if k not in REQUIRED + ("knowable_at",)}
        out.append(dict(id=mid, occurred_at=first, knowable_at=str(m.get("knowable_at", first)),
                        moment=m["moment"], **{"class": m["class"]}, design_dependent=m["design_dependent"],
                        basis=m["basis"], summary=m["summary"], events=[e["id"] for e in evs], **extra))

    for x in spec.get("missing") or []:
        if x.get("id") in ids:
            errors.append(f"{x.get('id')}: duplicate id")
        ids.add(x.get("id"))
        if x.get("missing_kind") not in MOMENT_KINDS + GAP_KINDS:
            errors.append(f"{x.get('id')}: missing_kind '{x.get('missing_kind')}' not a moment kind or one of {GAP_KINDS}")
        out.append(dict(id=x["id"], moment="missing", missing_kind=x["missing_kind"],
                        summary=x["summary"], searched=x["searched"]))

    for w in sorted(set(warnings)):
        print(f"warning: {w}")
    if errors:
        die("moments.yaml has problems:\n  " + "\n  ".join(errors))
    out.sort(key=lambda o: (o.get("occurred_at") or "~", o["id"]))
    write_jsonl(root / "timeline.jsonl", out)
    print(f"{len(out)} entries ({sum('occurred_at' in o for o in out)} moments)")


if __name__ == "__main__":
    sys.exit(main(sys.argv))

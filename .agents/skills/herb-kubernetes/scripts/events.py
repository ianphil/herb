#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Build sources/sources.jsonl and events.jsonl for a HERB case.

Usage: scripts/events.py <case-dir>

Reads every file under <case-dir>/sources/ and emits one event per atomic
historical action (issue/PR opened, comment, review, inline review comment,
commit, force-push, KEP revision, merge/close) plus the dated meeting items
listed in case.yaml `meetings`. Companion files that carry no events of their
own (diffs, patches, kep.yaml, changelog extracts, test snapshots) get a
`covered_by` pointer; rules for non-standard files come from case.yaml
`covered_by` (glob -> parent).

Event IDs are sequential after a stable sort (at, kind).
"""
import fnmatch, json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from herb_common import DEFAULT_BOTS, case_dir, die, load_yaml, write_jsonl  # noqa: E402


def main(argv):
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(argv) == 2 else 2
    root = case_dir(argv[1])
    cfg = load_yaml(root / "case.yaml")
    S = root / "sources"
    if not S.is_dir():
        die(f"{S} missing; run scripts/collect.py first")
    bots = set(cfg.get("bots") or DEFAULT_BOTS)
    events, sources = [], []
    rel = lambda p: str(p.relative_to(root))

    def ev(at, actor, kind, source, url, locator=None, **extra):
        if at:
            events.append(dict(at=at, actor=actor, kind=kind, source=source, locator=locator, url=url,
                               bot=actor in bots, **extra))

    for p in sorted(S.rglob("*.json")):
        r = rel(p)
        if "/commits/pr-" in r or p.name.endswith(("-timeline.json", "-edits.json")):
            continue
        try:
            d = json.loads(p.read_text())
        except json.JSONDecodeError as e:
            die(f"{r}: invalid JSON ({e})")
        if isinstance(d, list):  # inline review comments
            sources.append(dict(file=r, type=p.parent.name, kind="review_comments", count=len(d)))
            for c in d:
                ev(c["created_at"], c["user"]["login"], "review_comment", r, c["html_url"],
                   locator=f'{c["path"]}:{c.get("line") or c.get("original_line")}', id_=c["id"])
            continue
        is_pr = "mergedAt" in d or "/pull/" in d.get("url", "")
        url, num = d.get("url"), d.get("number")
        author = (d.get("author") or {}).get("login")
        sources.append(dict(file=r, type=p.parent.name, kind="pr" if is_pr else "issue", number=num,
                            title=d.get("title"), url=url, author=author, created=d.get("createdAt"),
                            current_version_only=["body"] if d.get("body") is not None else []))
        ev(d.get("createdAt"), author, "pr_opened" if is_pr else "issue_opened", r, url, title=d.get("title"))
        if d.get("mergedAt"):
            ev(d["mergedAt"], None, "pr_merged", r, url)
        elif d.get("closedAt"):
            ev(d["closedAt"], None, "pr_closed" if is_pr else "issue_closed", r, url)
        for c in d.get("comments") or []:
            ev(c["createdAt"], c["author"]["login"], "comment", r, c.get("url") or url)
        for rv in d.get("reviews") or []:
            ev(rv.get("submittedAt"), rv["author"]["login"], f'review_{rv["state"].lower()}', r, url,
               has_body=bool(rv.get("body")))
        repo = "/".join((url or "https://github.com/kubernetes/kubernetes/").split("/")[3:5])
        for c in d.get("commits") or []:
            ev(c.get("committedDate"), ((c.get("authors") or [{}])[0]).get("login"), "commit", r,
               f'https://github.com/{repo}/commit/{c["oid"]}', sha=c["oid"])

    for p in sorted(S.rglob("*-edits.json")):
        r, parent = rel(p), rel(p).replace("-edits.json", ".json")
        edits = json.loads(p.read_text()).get("edits") or []
        sources.append(dict(file=r, type=p.parent.name, kind="body_edits", count=len(edits), covered_by=parent))
        for s_ in sources:
            if s_["file"] == parent:
                s_["current_version_only"] = []  # history recovered (or body never edited)
                if edits:
                    s_["body_versions"] = r
        for e in edits:
            if e.get("editedAt") and e.get("createdAt") != e.get("editedAt") or e.get("diff") is not None:
                ev(e["editedAt"], (e.get("editor") or {}).get("login"), "body_edited", parent, None, locator=r)

    for p in sorted(S.glob("reviews/*-timeline.json")):
        r = rel(p)
        sources.append(dict(file=r, type="reviews", kind="pr_timeline"))
        for t in json.loads(p.read_text()):
            if t.get("event") == "head_ref_force_pushed":
                ev(t["created_at"], t["actor"]["login"], "force_push", r, None, sha=t.get("commit_id"))

    for p in sorted(S.glob("commits/pr-*/*.patch")):
        sources.append(dict(file=rel(p), type="commits", kind="patch"))

    for p in sorted(S.glob("proposals/*-revisions/*README.md")):
        m = re.match(r"(\d{4}-\d{2}-\d{2})-([0-9a-f]+)-README", p.name)
        if not m:
            die(f"{rel(p)}: expected <date>-<sha>-README.md")
        sources.append(dict(file=rel(p), type="proposals", kind="kep_revision", date=m[1], commit=m[2]))
        ev(m[1], None, "kep_revision", rel(p), f"https://github.com/kubernetes/enhancements/commit/{m[2]}",
           sha=m[2], precision="day")

    meetings = cfg.get("meetings") or []
    meeting_files = {m["source"] for m in meetings}
    extra_rules = cfg.get("covered_by") or {}
    snapshots = {label: f"test snapshot at merge of {v['pr']}" for label, v in (cfg.get("test_snapshots") or {}).items()}

    def parent(r):
        m = re.search(r"-pr-(\d+)\.diff$|commits/pr-(\d+)/", r)
        if m:
            n = int(m[1] or m[2])
            return next((s["file"] for s in sources if s.get("number") == n and s["kind"] == "pr"), None)
        if r.endswith("-kep.yaml"):
            return r.replace("-kep.yaml", "-README.md")
        if r in meeting_files:
            return "events: meeting_agenda_item"
        m = re.match(r"sources/tests/([^/]+)/", r)
        if m and m[1] in snapshots:
            return snapshots[m[1]]
        for pat, target in extra_rules.items():
            if fnmatch.fnmatch(r, pat):
                return target
        return None

    seen = {s["file"] for s in sources}
    for p in sorted(S.rglob("*")):
        if p.is_file() and rel(p) not in seen and p.name not in ("sources.jsonl", "README.md"):
            sources.append(dict(file=rel(p), type=p.parts[len(S.parts)], kind="artifact", covered_by=parent(rel(p))))

    for m in meetings:
        ev(str(m["at"]), None, "meeting_agenda_item", m["source"], None, locator=m.get("locator"),
           precision="day", title=m["title"])

    events.sort(key=lambda e: (e["at"], e["kind"]))
    write_jsonl(root / "events.jsonl", [{"id": f"EV{i:05d}", **e} for i, e in enumerate(events, 1)])
    write_jsonl(S / "sources.jsonl", sources)
    print(f"{len(sources)} sources; {len(events)} events; {sum(not e['bot'] for e in events)} non-bot")


if __name__ == "__main__":
    sys.exit(main(sys.argv))

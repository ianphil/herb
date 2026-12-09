#!/usr/bin/env python3
"""Build sources/sources.jsonl and events.jsonl from raw artifacts in sources/.

shortcut: first-pass helper for case 1847; generalize once a second case exists.
"""
import json, re, pathlib

ROOT = pathlib.Path(__file__).parent
S = ROOT / "sources"
BOTS = {"k8s-ci-robot", "fejta-bot", "k8s-triage-robot", "k8s-github-robot", "k8s-merge-robot"}
events, sources = [], []

def ev(at, actor, kind, source, url, locator=None, **extra):
    if not at:
        return
    events.append(dict(at=at, actor=actor, kind=kind, source=source, locator=locator, url=url,
                       bot=actor in BOTS, **extra))

def rel(p): return str(p.relative_to(ROOT))

# Issues and PRs (gh JSON)
for p in sorted(S.rglob("*.json")):
    r = rel(p)
    if p.name in ("sources.jsonl",) or "/commits/pr-" in r or p.name.endswith("-timeline.json"):
        continue
    d = json.loads(p.read_text())
    if isinstance(d, list):  # inline review comments
        sources.append(dict(file=r, type=p.parent.name, kind="review_comments", count=len(d)))
        for c in d:
            ev(c["created_at"], c["user"]["login"], "review_comment", r, c["html_url"],
               locator=f'{c["path"]}:{c.get("line") or c.get("original_line")}', id_=c["id"])
        continue
    is_pr = "mergedAt" in d or "/pull/" in d.get("url", "")
    url, num = d.get("url"), d.get("number")
    cvo = d.get("body") is not None  # issue/PR bodies are current version only
    sources.append(dict(file=r, type=p.parent.name, kind="pr" if is_pr else "issue", number=num,
                        title=d.get("title"), url=url, author=(d.get("author") or {}).get("login"),
                        created=d.get("createdAt"), current_version_only=["body"] if cvo else []))
    ev(d.get("createdAt"), (d.get("author") or {}).get("login"), "pr_opened" if is_pr else "issue_opened",
       r, url, title=d.get("title"))
    if d.get("mergedAt"):
        ev(d["mergedAt"], None, "pr_merged", r, url)
    elif d.get("closedAt"):
        ev(d["closedAt"], None, "pr_closed" if is_pr else "issue_closed", r, url)
    for c in d.get("comments") or []:
        ev(c["createdAt"], c["author"]["login"], "comment", r, c.get("url") or url)
    for rv in d.get("reviews") or []:
        ev(rv.get("submittedAt"), rv["author"]["login"], f'review_{rv["state"].lower()}', r, url,
           has_body=bool(rv.get("body")))
    for c in d.get("commits") or []:
        ev(c.get("committedDate"), ((c.get("authors") or [{}])[0]).get("login"), "commit", r,
           f'https://github.com/kubernetes/kubernetes/commit/{c["oid"]}', sha=c["oid"])

# Force pushes (PR revisions overwritten on GitHub)
for p in sorted(S.glob("reviews/*-timeline.json")):
    r = rel(p)
    sources.append(dict(file=r, type="reviews", kind="pr_timeline"))
    for t in json.loads(p.read_text()):
        if t.get("event") == "head_ref_force_pushed":
            ev(t["created_at"], t["actor"]["login"], "force_push", r, None, sha=t.get("commit_id"))

# Per-commit patches
for p in sorted(S.glob("commits/pr-*/*.patch")):
    sources.append(dict(file=rel(p), type="commits", kind="patch"))

# KEP revisions (git history of enhancements repo)
for p in sorted(S.glob("proposals/*-revisions/*README.md")):
    m = re.match(r"(\d{4}-\d{2}-\d{2})-([0-9a-f]+)-README", p.name)
    sources.append(dict(file=rel(p), type="proposals", kind="kep_revision", date=m[1], commit=m[2]))
    ev(m[1], None, "kep_revision", rel(p), f"https://github.com/kubernetes/enhancements/commit/{m[2]}",
       sha=m[2], precision="day")

# Companion artifacts: covered by the event of their parent artifact
def parent(r):
    import re as _re
    m = _re.search(r"kubernetes-pr-(\d+)\.diff$|commits/pr-(\d+)/", r)
    if m:
        n = m[1] or m[2]
        return next((s["file"] for s in sources if s.get("number") == int(n) and s["kind"] == "pr"), None)
    if r.endswith("-kep.yaml"):
        return r.replace("-kep.yaml", "-README.md")
    if "sig-apps-meeting-notes" in r:
        return "events: meeting_agenda_item"
    if "/changelog-" in r:
        return "release events (T38/T46/T52) and linked PRs"
    if "/tests/alpha/" in r:
        return "sources/commits/kubernetes-pr-99728.json"
    if "/tests/ga/" in r:
        return "sources/commits/kubernetes-pr-128247.json"

# Everything else: index only
for p in sorted(S.rglob("*")):
    if p.is_file() and not any(s["file"] == rel(p) for s in sources) and p.name != "sources.jsonl":
        sources.append(dict(file=rel(p), type=p.parts[len(S.parts)], kind="artifact", covered_by=parent(rel(p))))

# Meeting-note entries (dates hand-resolved from the Google Doc structure)
notes = "sources/discussions/sig-apps-meeting-notes.txt"
for at, line, what in [
    ("2020-01-27", 1425, "SIG Apps agenda: interest in kubernetes#55045"),
    ("2020-06-15", 1324, "SIG Apps agenda: #55045 [Matthew, KK]; also the scale up/down use case"),
    ("2022-09-19", 793, "SIG Apps agenda: Auto remove PVCs to beta"),
    ("2024-03-04", 568, "SIG Apps agenda: KEP update but stays Beta"),
]:
    ev(at, None, "meeting_agenda_item", notes, None, locator=f"line {line}", precision="day", title=what)

events.sort(key=lambda e: (e["at"], e["kind"]))
for i, e in enumerate(events, 1):
    e["id"] = f"EV{i:05d}"
(ROOT / "events.jsonl").write_text("".join(json.dumps({"id": e.pop("id"), **e}) + "\n" for e in events))
(S / "sources.jsonl").write_text("".join(json.dumps(s) + "\n" for s in sources))
print(len(sources), "sources;", len(events), "events;", sum(not e["bot"] for e in events), "non-bot")

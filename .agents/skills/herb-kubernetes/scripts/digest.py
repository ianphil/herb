#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Print a readable digest of a collected issue or PR for timeline annotation.

Usage: scripts/digest.py <case-dir> <source-substring> [--all] [--since DATE] [--until DATE] [--width N]

<source-substring> selects files in sources/ (e.g. kubernetes-pr-111113, enhancements-issue-3329).
Prints: title, body (comment-stripped), then a merged chronological stream of
top-level comments, review bodies, and top-level inline review comments, each
with its timestamp and actor so it can be copied straight into an anchor.
By default skips bots, empty reviews, /commands-only comments, and inline
replies; --all keeps them.
"""
import json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from herb_common import DEFAULT_BOTS, case_dir, die, load_yaml  # noqa: E402

CMD_ONLY = re.compile(r"^(\s*/[\w-]+[^\n]*\n?)+\s*$")


def clean(text):
    text = re.sub(r"<!--.*?-->", "", text or "", flags=re.S)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def main(argv):
    args = argv[1:]
    if len(args) < 2 or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args and args[0] in ("-h", "--help") else 2
    root = case_dir(args[0])
    sub = args[1]
    opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
    keep_all, since, until, width = "--all" in args, opt("--since", ""), opt("--until", "~"), int(opt("--width", 600))
    bots = set(load_yaml(root / "case.yaml").get("bots") or DEFAULT_BOTS)
    files = [p for p in sorted((root / "sources").rglob(f"*{sub}*.json"))
             if "/commits/pr-" not in str(p) and not p.name.endswith("-timeline.json")]
    if not files:
        die(f"no sources match '{sub}'")
    items, head = [], None
    for p in files:
        d = json.loads(p.read_text())
        rel = str(p.relative_to(root))
        if isinstance(d, list):  # inline review comments
            for c in d:
                if c.get("in_reply_to_id") and not keep_all:
                    continue
                items.append((c["created_at"], c["user"]["login"], "inline",
                              f'[{c["path"].split("/")[-1]}:{c.get("original_line")}] {c["body"]}', rel))
            continue
        head = head or d
        for c in d.get("comments") or []:
            items.append((c["createdAt"], c["author"]["login"], "comment", c["body"], rel))
        for r in d.get("reviews") or []:
            if r.get("body") or keep_all:
                items.append((r.get("submittedAt") or "", r["author"]["login"], f'review:{r["state"].lower()}', r.get("body", ""), rel))
    if head:
        print(f'# {head.get("title")}\n{head.get("url")}  by {(head.get("author") or {}).get("login")}  '
              f'opened {head.get("createdAt")}  merged {head.get("mergedAt")}  closed {head.get("closedAt")}\n')
        print(clean(head.get("body"))[: width * 4], "\n")
    shown = 0
    for at, actor, kind, body, rel in sorted(items):
        if not (since <= at <= until):
            continue
        if not keep_all and (actor in bots or CMD_ONLY.match(body or "") or not (body or "").strip()):
            continue
        b = re.sub(r"\s+", " ", clean(body))
        print(f"{at} {actor} {kind}: {b[:width]}{'…' if len(b) > width else ''}")
        shown += 1
    print(f"\n# {shown} items shown from {len(files)} file(s)")


if __name__ == "__main__":
    sys.exit(main(sys.argv))

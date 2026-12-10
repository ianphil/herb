#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Collect raw historical artifacts for a HERB case into <case-dir>/sources/.

Usage:
  scripts/collect.py <case-dir> [STEP ...] [--force]
  scripts/collect.py triage <kep-number> ...        # quick candidate table
  scripts/collect.py refs <kep> [--deep]            # PR/issue table from the tracking issue
                                                    #   --deep: + KEP README + linked issues' threads
  scripts/collect.py search <case-dir>              # ranked follow-up candidates
  scripts/collect.py meeting-dates <file> <regex>   # suggest case.yaml `meetings` entries

STEPs (default: all, in this order):
  issues      case.yaml issues.<folder>   -> sources/<folder>/<stem>.json
  prs         case.yaml prs.<folder>      -> sources/<folder>/<stem>.json
  inline      case.yaml inline_reviews    -> sources/reviews/<stem>-inline.json
  timelines   case.yaml pr_timelines      -> sources/reviews/<stem>-timeline.json
  patches     case.yaml patches           -> sources/commits/pr-N/{commits.json,<sha12>.patch} + <stem>.diff
  kep         KEP revision history        -> sources/proposals/kep-revisions/<date>-<sha8>-{README.md,kep.yaml}
  drafts      case.yaml kep_draft_prs     -> sources/proposals/prN-revisions/<date>-<sha8>-README.md
  changelog   case.yaml changelog_*       -> sources/docs/changelog-<v>.txt
  meetings    case.yaml meeting_docs      -> sources/discussions/<name>.txt
  tests       case.yaml test_snapshots    -> sources/tests/<label>/<path_with_underscores>
  edits       body edit history (GraphQL userContentEdits) for every collected issue/PR
              -> sources/<folder>/<stem>-edits.json (each version's full text, newest first)
  community   case.yaml community_files   -> sources/discussions/<basename> (kubernetes/community, pinned SHA)
  absences    writes README.md in any empty artifact folder (edit the text by hand)

Existing files are skipped unless --force. Requires: gh (authenticated), git, curl.
"""
import json, pathlib, re, subprocess, sys, tempfile, time

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from herb_common import (ARTIFACT_TYPES, case_dir, die, gh, gh_api_paginated, gh_json, load_yaml,  # noqa: E402
                         need, parse_ref, run, stem, write_json)

ISSUE_FIELDS = "number,title,author,createdAt,closedAt,body,comments,url"
PR_FIELDS = "number,title,author,createdAt,mergedAt,closedAt,state,body,comments,reviews,url,commits,files"
CACHE = pathlib.Path(tempfile.gettempdir()) / "herb-cache"


class Ctx:
    def __init__(self, root, force):
        self.root, self.force = root, force
        self.cfg = load_yaml(root / "case.yaml")
        self.S = root / "sources"

    def skip(self, path):
        if path.exists() and not self.force:
            return True
        path.parent.mkdir(parents=True, exist_ok=True)
        return False

    def say(self, msg):
        print(f"  {msg}")


def step_issues(c):
    for folder, refs in (c.cfg.get("issues") or {}).items():
        for ref in refs:
            repo, n = parse_ref(ref)
            p = c.S / folder / f"{stem(repo, n, False)}.json"
            if c.skip(p):
                continue
            write_json(p, gh_json("issue", "view", str(n), "-R", repo, "--json", ISSUE_FIELDS))
            c.say(p.relative_to(c.root))


def step_prs(c):
    for folder, refs in (c.cfg.get("prs") or {}).items():
        for ref in refs:
            repo, n = parse_ref(ref)
            p = c.S / folder / f"{stem(repo, n, True)}.json"
            if c.skip(p):
                continue
            write_json(p, gh_json("pr", "view", str(n), "-R", repo, "--json", PR_FIELDS))
            c.say(p.relative_to(c.root))


def step_inline(c):
    for ref in c.cfg.get("inline_reviews") or []:
        repo, n = parse_ref(ref)
        p = c.S / "reviews" / f"{stem(repo, n, True)}-inline.json"
        if not c.skip(p):
            write_json(p, gh_api_paginated(f"repos/{repo}/pulls/{n}/comments"))
            c.say(p.relative_to(c.root))


def step_timelines(c):
    for ref in c.cfg.get("pr_timelines") or []:
        repo, n = parse_ref(ref)
        p = c.S / "reviews" / f"{stem(repo, n, True)}-timeline.json"
        if not c.skip(p):
            data = gh_api_paginated(f"repos/{repo}/issues/{n}/timeline")
            write_json(p, data)
            fp = sum(e.get("event") == "head_ref_force_pushed" for e in data)
            c.say(f"{p.relative_to(c.root)} ({fp} force-pushes)")


def _patch(repo, sha, tries=3):
    # patch-diff.githubusercontent.com is flaky; the commits API with patch Accept is reliable.
    for i in range(tries):
        r = subprocess.run(["gh", "api", f"repos/{repo}/commits/{sha}", "-H", "Accept: application/vnd.github.patch"],
                           capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout
        time.sleep(2 * (i + 1))
    die(f"could not fetch patch {repo}@{sha}: {r.stderr.strip()[:300]}")


def step_patches(c):
    for ref in c.cfg.get("patches") or []:
        repo, n = parse_ref(ref)
        d = c.S / "commits" / f"pr-{n}"
        cj = d / "commits.json"
        if c.skip(cj):
            commits = json.loads(cj.read_text())
        else:
            commits = gh_api_paginated(f"repos/{repo}/pulls/{n}/commits")
            write_json(cj, commits)
        for cm in commits:
            p = d / f"{cm['sha'][:12]}.patch"
            if not c.skip(p):
                p.write_text(_patch(repo, cm["sha"]))
        diff = c.S / "commits" / f"{stem(repo, n, True)}.diff"
        if not c.skip(diff):
            diff.write_text(gh("pr", "diff", str(n), "-R", repo))
        c.say(f"pr-{n}: {len(commits)} commits")


def _clone(repo, extra_fetch=None):
    """Blobless clone cached under the temp dir."""
    d = CACHE / repo.replace("/", "_")
    if not (d / ".git").exists():
        d.parent.mkdir(parents=True, exist_ok=True)
        run(["git", "clone", "-q", "--filter=blob:none", f"https://github.com/{repo}", str(d)])
    for ref in extra_fetch or []:
        run(["git", "-C", str(d), "fetch", "-q", "origin", ref])
    return d


def _kep_dir(repo_dir, kep):
    hits = sorted(repo_dir.glob(f"keps/sig-*/{kep}-*"))
    if not hits:
        die(f"KEP {kep} folder not found under keps/sig-*/ (moved or not merged?)")
    return hits[0].relative_to(repo_dir)


def step_kep(c):
    kep = c.cfg["kep"]
    r = _clone("kubernetes/enhancements")
    kd = _kep_dir(r, kep)
    out = c.S / "proposals" / "kep-revisions"
    log = run(["git", "-C", str(r), "log", "--follow", "--format=%H %aI", "--", f"{kd}/README.md"]).split("\n")
    n = 0
    for line in filter(None, log):
        sha, date = line.split()
        # --follow crosses renames; find the path at that commit
        files = run(["git", "-C", str(r), "show", "--name-only", "--format=", sha]).split()
        readme = next((f for f in files if re.search(rf"/{kep}-[^/]+/README\.md$", f)), f"{kd}/README.md")
        for name, path in (("README.md", readme), ("kep.yaml", readme.replace("README.md", "kep.yaml"))):
            p = out / f"{date[:10]}-{sha[:8]}-{name}"
            if c.skip(p):
                continue
            r2 = subprocess.run(["git", "-C", str(r), "show", f"{sha}:{path}"], capture_output=True, text=True)
            if r2.returncode == 0:
                p.write_text(r2.stdout)
                n += 1
    c.say(f"KEP {kep} at {kd}: {n} files written")


def step_drafts(c):
    kep = c.cfg["kep"]
    for pr in c.cfg.get("kep_draft_prs") or []:
        r = _clone("kubernetes/enhancements", [f"pull/{pr}/head:herb-pr{pr}"])
        # The PR's own commit list; works for merged and unmerged PRs alike.
        commits = gh_api_paginated(f"repos/kubernetes/enhancements/pulls/{pr}/commits")
        out = c.S / "proposals" / f"pr{pr}-revisions"
        for cm in commits:
            sha, date = cm["sha"], cm["commit"]["author"]["date"]
            files = run(["git", "-C", str(r), "ls-tree", "-r", "--name-only", sha, "keps/"]).split()
            readme = next((f for f in files if re.search(rf"/{kep}-[^/]+/README\.md$", f)), None)
            if not readme:
                continue
            p = out / f"{date[:10]}-{sha[:8]}-README.md"
            if not c.skip(p):
                p.write_text(run(["git", "-C", str(r), "show", f"{sha}:{readme}"]))
        c.say(f"PR {pr}: {len(commits)} commits -> {out.relative_to(c.root)}")


def step_changelog(c):
    keys = c.cfg.get("changelog_keys") or []
    if not keys:
        return
    pat = re.compile("|".join(re.escape(k) for k in keys), re.I)
    for v in c.cfg.get("changelog_versions") or []:
        p = c.S / "docs" / f"changelog-{v}.txt"
        if c.skip(p):
            continue
        text = run(["curl", "-sfL", f"https://raw.githubusercontent.com/kubernetes/kubernetes/master/CHANGELOG/CHANGELOG-{v}.md"])
        # skip download tables: checksums can contain PR numbers
        hits = [f"{i}:{l[:400]}" for i, l in enumerate(text.splitlines(), 1)
                if pat.search(l) and not re.search(r"\.(tar\.gz|zip)\b", l)]
        p.write_text("".join(h + "\n" for h in hits))
        c.say(f"{p.relative_to(c.root)}: {len(hits)} lines")


def step_meetings(c):
    for name, doc in (c.cfg.get("meeting_docs") or {}).items():
        p = c.S / "discussions" / f"{name}.txt"
        if c.skip(p):
            continue
        text = run(["curl", "-sL", f"https://docs.google.com/document/d/{doc}/export?format=txt"])
        if text.lstrip().startswith("<"):
            c.say(f"WARN {name}: doc not exportable anonymously; record as missing")
            continue
        p.write_text(text)
        c.say(f"{p.relative_to(c.root)} ({len(text)} bytes); now resolve agenda dates into case.yaml meetings")


def step_tests(c):
    for label, spec in (c.cfg.get("test_snapshots") or {}).items():
        repo, n = parse_ref(spec["pr"])
        sha = gh("api", f"repos/{repo}/pulls/{n}", "-q", ".merge_commit_sha").strip()
        for f in spec["files"]:
            p = c.S / "tests" / label / f.replace("/", "_")
            if not c.skip(p):
                p.write_text(gh("api", f"repos/{repo}/contents/{f}?ref={sha}", "-H", "Accept: application/vnd.github.raw"))
        c.say(f"tests/{label} @ {sha[:12]}")


def step_community(c):
    files = c.cfg.get("community_files") or []
    if not files:
        return
    r = _clone("kubernetes/community")
    sha = run(["git", "-C", str(r), "rev-parse", "HEAD"]).strip()
    for f in files:
        p = c.S / "discussions" / pathlib.Path(f).name
        if c.skip(p):
            continue
        p.write_text(run(["git", "-C", str(r), "show", f"{sha}:{f}"]))
        c.say(f"{p.relative_to(c.root)} @ community {sha[:12]}")


EDITS_Q = """query($owner:String!,$name:String!,$n:Int!,$endCursor:String){repository(owner:$owner,name:$name){
issueOrPullRequest(number:$n){... on Issue{userContentEdits(first:100,after:$endCursor){totalCount pageInfo{hasNextPage endCursor}
nodes{createdAt editedAt deletedAt editor{login} diff}}} ... on PullRequest{userContentEdits(first:100,after:$endCursor){totalCount
pageInfo{hasNextPage endCursor} nodes{createdAt editedAt deletedAt editor{login} diff}}}}}}"""


def step_edits(c):
    refs = [(f, r) for kind in ("issues", "prs") for f, rs in (c.cfg.get(kind) or {}).items() for r in rs]
    n_edited = 0
    for folder, ref in refs:
        repo, n = parse_ref(ref)
        p = c.S / folder / f"{stem(repo, n, kind_is_pr(c, folder, ref))}-edits.json"
        if c.skip(p):
            continue
        owner, name = repo.split("/")
        out = gh("api", "graphql", "--paginate", "-f", f"query={EDITS_Q}", "-F", f"owner={owner}",
                 "-F", f"name={name}", "-F", f"n={n}")
        nodes, dec, i = [], json.JSONDecoder(), 0
        while i < len(out.strip()):  # --paginate emits one JSON object per page
            page, i = dec.raw_decode(out, i)
            while i < len(out) and out[i].isspace():
                i += 1
            nodes += page["data"]["repository"]["issueOrPullRequest"]["userContentEdits"]["nodes"]
        write_json(p, {"ref": ref, "edits": nodes})
        n_edited += bool(nodes)
    c.say(f"{len(refs)} bodies checked, {n_edited} with edit history")


def kind_is_pr(c, folder, ref):
    return ref in ((c.cfg.get("prs") or {}).get(folder) or [])


def step_absences(c):
    for t in ARTIFACT_TYPES:
        d = c.S / t
        d.mkdir(parents=True, exist_ok=True)
        if not any(d.iterdir()):
            (d / "README.md").write_text(f"Empty: no {t} artifacts found. Searched: TODO (list where and how).\n")
            c.say(f"{t}/README.md written: fill in what was searched")


STEPS = dict(issues=step_issues, prs=step_prs, inline=step_inline, timelines=step_timelines,
             patches=step_patches, kep=step_kep, drafts=step_drafts, changelog=step_changelog,
             meetings=step_meetings, tests=step_tests, edits=step_edits, community=step_community, absences=step_absences)


def triage(keps):
    print(f"{'KEP':>6}  {'state':6}  {'comments':>8}  title")
    for k in keps:
        d = gh_json("issue", "view", str(k), "-R", "kubernetes/enhancements", "--json", "number,title,state,comments")
        print(f"{d['number']:>6}  {d['state']:6}  {len(d['comments']):>8}  {d['title']}"
              + ("   <- still open: no settled outcome" if d["state"] == "OPEN" else ""))


REF = re.compile(r"(?:https://github\.com/)?(kubernetes/(?:kubernetes|enhancements|website|community))(?:/(?:pull|issues)/|#)(\d+)")


def refs(kep, deep=False):
    """Every kubernetes/* PR or issue linked from the tracking issue body and comments.
    With deep: also from the KEP README and from every linked issue's body and comments (one hop)."""
    d = gh_json("issue", "view", str(kep), "-R", "kubernetes/enhancements", "--json", "body,comments")
    text = d["body"] + "\n".join(c["body"] for c in d["comments"])
    found = set(REF.findall(text))
    if deep:
        r = _clone("kubernetes/enhancements")
        readme = _kep_dir(r, kep) / "README.md"
        found |= set(REF.findall((r / readme).read_text()))
        for repo, n in list(found):
            x = gh_json("api", f"repos/{repo}/issues/{n}")
            if "pull_request" in x:
                continue
            cs = gh_api_paginated(f"repos/{repo}/issues/{n}/comments")
            found |= set(REF.findall((x.get("body") or "") + "\n".join(c["body"] or "" for c in cs)))
    # bare "#123" in the body refers to kubernetes/enhancements
    found |= {("kubernetes/enhancements", n) for n in re.findall(r"(?m)^\s*-\s*#(\d+)", d["body"])}
    rows = []
    for repo, n in found:
        if repo == "kubernetes/enhancements" and int(n) == int(kep):
            continue
        x = gh_json("api", f"repos/{repo}/issues/{n}")
        pr = "pull_request" in x
        merged = (x.get("pull_request") or {}).get("merged_at")
        rows.append((x["created_at"][:10], f"{repo}#{n}", "pr" if pr else "issue",
                     (merged or "unmerged")[:10] if pr else x["state"], x["user"]["login"], x["comments"], x["title"]))
    print(f"{'created':10}  {'ref':32} {'kind':5} {'merged/state':12} {'author':18} {'cmts':>4}  title")
    for r in sorted(rows):
        print(f"{r[0]:10}  {r[1]:32} {r[2]:5} {r[3]:12} {r[4][:18]:18} {r[5]:>4}  {r[6][:90]}")
    print("\nSort into case.yaml issues.<folder> / prs.<folder>. Unmerged PRs usually belong in experiments.")


def search(root):
    cfg = load_yaml(root / "case.yaml")
    known = {parse_ref(r)[1] for v in list((cfg.get("issues") or {}).values()) + list((cfg.get("prs") or {}).values()) for r in v}
    keys = cfg.get("search_keys") or []
    kep = str(cfg.get("kep", ""))
    seen = {}
    for key in keys:
        for kind in ("issues", "prs"):
            for d in gh_json("search", kind, "--repo", "kubernetes/kubernetes", key, "--limit", "100",
                             "--json", "number,title,state,createdAt,body"):
                seen.setdefault(d["number"], (kind, d))
    rows = []
    for n, (kind, d) in seen.items():
        if n in known or re.match(r"(?i)automated cherry pick", d["title"]):
            continue
        text = f"{d['title']}\n{d.get('body') or ''}"
        score = sum(k.lower() in d["title"].lower() for k in keys) * 3 \
            + sum(k.lower() in text.lower() for k in keys) \
            + (3 if kep and re.search(rf"\b{kep}\b", text) else 0)
        rows.append((score, kind, n, d))
    rows.sort(key=lambda r: (-r[0], r[3]["createdAt"]))
    for score, kind, n, d in rows:
        print(f"{score:>2} {kind[:-1]:5} #{n:<7} {d['state']:7} {d['createdAt'][:10]} {d['title'][:100]}")
    print(f"\n{len(rows)} new candidates (known refs and cherry-picks hidden), ranked by mentions of "
          "search_keys/KEP in title (x3) and body.\nKeep: defects, requests, or design changes about this feature. "
          "Drop: incidental mentions, test/infra churn, other features' work.")


DATE_HDR = re.compile(r"^\W*(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{1,2})(?:st|nd|rd|th)?\b(?:,? (20\d\d))?")
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def meeting_dates(path, pattern):
    """For each line matching pattern, the nearest preceding date header.

    Headers are short lines starting with a month name. Headers without a year
    inherit it from the previous header; the year rolls when the month jumps the
    wrong way for the document's order (detected from the first two years seen).
    """
    p = pathlib.Path(path)
    lines = p.read_text().splitlines()
    rx = re.compile(pattern, re.I)
    years = [int(m[3]) for l in lines if len(l.strip()) < 80 and (m := DATE_HDR.match(l)) and m[3]]
    newest_first = len(years) < 2 or years[0] >= years[-1]
    last, year, prev_month = None, None, None
    for i, line in enumerate(lines, 1):
        m = DATE_HDR.match(line) if len(line.strip()) < 80 else None
        if m:
            month, note = MONTHS.index(m[1][:3]) + 1, ""
            if m[3]:
                year = int(m[3])
            elif year and prev_month:
                # Roll the year only across a Dec/Jan boundary; notes contain stray out-of-order headers.
                if newest_first and prev_month <= 2 and month >= 11:
                    year -= 1
                elif not newest_first and prev_month >= 11 and month <= 2:
                    year += 1
                note = " (year inferred)"
            if year:
                prev_month = month
                last = (f"{year}-{month:02d}-{int(m[2]):02d}", i, note)
        if rx.search(line) and last and not m:
            title = re.sub(r"\s+", " ", line.strip(" *\t"))[:110].replace('"', "'")
            print(f'  - {{at: "{last[0]}", source: sources/discussions/{p.name}, locator: line {i}, '
                  f'title: "{title}"}}   # header line {last[1]}{last[2]}')
    print("\n# Review each: check the header really is this item's meeting, then paste under `meetings:`.")


def main(argv):
    args = [a for a in argv[1:] if a != "--force"]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args else 2
    need("gh", "git", "curl")
    if args[0] == "triage":
        return triage(args[1:]) or 0
    if args[0] == "search":
        return search(case_dir(args[1])) or 0
    if args[0] == "refs":
        return refs(args[1], "--deep" in argv) or 0
    if args[0] == "meeting-dates":
        return meeting_dates(args[1], args[2]) or 0
    c = Ctx(case_dir(args[0]), "--force" in argv)
    steps = args[1:] or list(STEPS)
    for s in steps:
        if s not in STEPS:
            die(f"unknown step '{s}'. Steps: {', '.join(STEPS)}")
    for s in steps:
        print(f"[{s}]")
        STEPS[s](c)
    print("done. Next: scripts/events.py, then author moments.yaml, then scripts/timeline.py")


if __name__ == "__main__":
    sys.exit(main(sys.argv))

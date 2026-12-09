#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Collect raw historical artifacts for a HERB case into <case-dir>/sources/.

Usage:
  scripts/collect.py <case-dir> [STEP ...] [--force]
  scripts/collect.py triage <kep-number> ...        # quick candidate table
  scripts/collect.py search <case-dir>              # list follow-up candidates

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
        base = run(["git", "-C", str(r), "merge-base", "origin/HEAD", f"herb-pr{pr}"]).strip()
        shas = run(["git", "-C", str(r), "log", "--reverse", "--format=%H %aI", f"{base}..herb-pr{pr}"]).split("\n")
        out = c.S / "proposals" / f"pr{pr}-revisions"
        for line in filter(None, shas):
            sha, date = line.split()
            files = run(["git", "-C", str(r), "ls-tree", "-r", "--name-only", sha, "keps/"]).split()
            readme = next((f for f in files if re.search(rf"/{kep}-[^/]+/README\.md$", f)), None)
            if not readme:
                continue
            p = out / f"{date[:10]}-{sha[:8]}-README.md"
            if not c.skip(p):
                p.write_text(run(["git", "-C", str(r), "show", f"{sha}:{readme}"]))
        c.say(f"PR {pr} drafts -> {out.relative_to(c.root)}")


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


def step_absences(c):
    for t in ARTIFACT_TYPES:
        d = c.S / t
        d.mkdir(parents=True, exist_ok=True)
        if not any(d.iterdir()):
            (d / "README.md").write_text(f"Empty: no {t} artifacts found. Searched: TODO (list where and how).\n")
            c.say(f"{t}/README.md written: fill in what was searched")


STEPS = dict(issues=step_issues, prs=step_prs, inline=step_inline, timelines=step_timelines,
             patches=step_patches, kep=step_kep, drafts=step_drafts, changelog=step_changelog,
             meetings=step_meetings, tests=step_tests, absences=step_absences)


def triage(keps):
    print(f"{'KEP':>6}  {'state':6}  {'comments':>8}  title")
    for k in keps:
        d = gh_json("issue", "view", str(k), "-R", "kubernetes/enhancements", "--json", "number,title,state,comments")
        print(f"{d['number']:>6}  {d['state']:6}  {len(d['comments']):>8}  {d['title']}"
              + ("   <- still open: no settled outcome" if d["state"] == "OPEN" else ""))


def search(root):
    cfg = load_yaml(root / "case.yaml")
    known = {parse_ref(r)[1] for v in list((cfg.get("issues") or {}).values()) + list((cfg.get("prs") or {}).values()) for r in v}
    seen = {}
    for key in cfg.get("search_keys") or []:
        for kind in ("issues", "prs"):
            for d in gh_json("search", kind, "--repo", "kubernetes/kubernetes", key, "--limit", "100",
                             "--json", "number,title,state,createdAt"):
                seen.setdefault(d["number"], (kind, d))
    for n, (kind, d) in sorted(seen.items(), key=lambda x: x[1][1]["createdAt"]):
        flag = " " if n in known else "+"
        print(f"{flag} {kind[:-1]:5} #{n:<7} {d['state']:7} {d['createdAt'][:10]} {d['title']}")
    print("\n'+' = not yet in case.yaml. Prune by hand; add relevant ones under issues/prs.followups.")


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

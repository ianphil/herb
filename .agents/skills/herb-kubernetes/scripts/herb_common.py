"""Shared helpers for HERB scripts. Imported by the sibling scripts; not run directly."""
import json, pathlib, re, shutil, subprocess, sys

DEFAULT_BOTS = ["k8s-ci-robot", "fejta-bot", "k8s-triage-robot", "k8s-github-robot", "k8s-merge-robot"]
ARTIFACT_TYPES = ["requests", "tracking", "proposals", "discussions", "backlog", "experiments",
                  "reviews", "commits", "tests", "docs", "followups"]
MOMENT_KINDS = ["problem_known", "requirement_added", "constraint_added", "alternative_proposed",
                "evidence_obtained", "decision_made", "decision_revised", "implementation_began",
                "review_finding", "released_to_users", "feedback_received", "delay"]


def die(msg):
    sys.exit(f"error: {msg}")


def need(*tools):
    for t in tools:
        if not shutil.which(t):
            die(f"'{t}' not found on PATH")


def load_yaml(path):
    import yaml
    path = pathlib.Path(path)
    if not path.exists():
        die(f"{path} not found")
    return yaml.safe_load(path.read_text()) or {}


def case_dir(arg):
    d = pathlib.Path(arg).resolve()
    if not (d / "case.yaml").exists():
        die(f"{d} has no case.yaml (copy assets/case.yaml from the skill)")
    return d


def parse_ref(ref):
    """'kubernetes/kubernetes#123' -> ('kubernetes/kubernetes', 123)"""
    m = re.fullmatch(r"([\w.-]+/[\w.-]+)#(\d+)", str(ref).strip())
    if not m:
        die(f"bad reference '{ref}', expected owner/repo#number")
    return m[1], int(m[2])


def stem(repo, number, is_pr):
    """File stem convention: <repo>-pr-N for PRs; k8s-issue-N / <repo>-issue-N for issues."""
    name = repo.split("/")[1]
    if is_pr:
        return f"{name}-pr-{number}"
    return f"k8s-issue-{number}" if name == "kubernetes" else f"{name}-issue-{number}"


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        die(f"{' '.join(map(str, cmd))} failed:\n{r.stderr.strip()[:2000]}")
    return r.stdout


def gh(*args):
    return run(["gh", *args])


def gh_json(*args):
    out = gh(*args)
    return json.loads(out) if out.strip() else None


def gh_api_paginated(path, accept=None):
    """Paginated REST list, merged into one JSON array."""
    args = ["api", "--paginate", path] + (["-H", f"Accept: {accept}"] if accept else [])
    out = gh(*args)
    # --paginate concatenates arrays as ][; normalise
    return json.loads("[" + re.sub(r"\]\s*\[", ",", out.strip())[1:-1] + "]") if out.strip() else []


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def read_jsonl(path):
    return [json.loads(l) for l in pathlib.Path(path).read_text().splitlines() if l.strip()]


def write_jsonl(path, rows):
    pathlib.Path(path).write_text("".join(json.dumps(r) + "\n" for r in rows))

GAP_KINDS = ["discussion", "recording", "revision", "ci_history", "adoption", "delay_rationale", "validation", "other"]

#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Find and verify the baseline commit; update <case-dir>/baseline.yaml in place.

Usage: scripts/baseline.py <case-dir> [--commit SHA] [--also-before DATE ...]

Reads case.yaml `baseline`: {repo, before, build: [pkgs], test: [pkgs]}.
Without --commit, picks the last default-branch commit before `before`.
Shallow-fetches that commit, records go.mod and build-image versions, runs
`go build` and `go test` on the listed packages (GOFLAGS=-mod=vendor), and
updates baseline.yaml: script-owned keys (repository, base_commit,
base_commit_date, selection_rule, toolchain, fetch, verification.build/test/
host/date) are overwritten; hand-written keys (alternative_bases,
verification.not_run, related_state, environment_constraints, ...) are kept.
--also-before DATE prints the last commit before each DATE as a candidate
alternative base. Choosing the rule and alternatives is a judgment call.

Requires: gh, git, go.
"""
import pathlib, platform, re, subprocess, sys, tempfile, time

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from herb_common import case_dir, die, gh, load_yaml, need, run  # noqa: E402


def main(argv):
    args = argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args else 2
    need("gh", "git", "go")
    import yaml
    root = case_dir(args[0])
    b = load_yaml(root / "case.yaml").get("baseline") or die("case.yaml has no `baseline` section")
    repo = b["repo"]
    sha = args[args.index("--commit") + 1] if "--commit" in args else None
    if not sha:
        out = gh("api", f"repos/{repo}/commits?until={b['before']}&per_page=1",
                 "-q", '.[0]|.sha+" "+.commit.committer.date')
        sha, date = out.split()
    else:
        date = gh("api", f"repos/{repo}/commits/{sha}", "-q", ".commit.committer.date").strip()
    print(f"base {sha} ({date})")

    work = pathlib.Path(tempfile.gettempdir()) / "herb-baseline" / f"{repo.replace('/', '_')}-{sha[:12]}"
    if not (work / ".git").exists():
        work.mkdir(parents=True, exist_ok=True)
        run(["git", "init", "-q"], cwd=work)
        run(["git", "remote", "add", "origin", f"https://github.com/{repo}"], cwd=work)
        run(["git", "fetch", "-q", "--depth", "1", "origin", sha], cwd=work)
        run(["git", "checkout", "-q", "FETCH_HEAD"], cwd=work)

    def read(p):
        f = work / p
        return f.read_text().strip() if f.exists() else None

    gomod = re.search(r"^go (\S+)", read("go.mod") or "", re.M)
    env = {"GOFLAGS": "-mod=vendor", "GOTOOLCHAIN": "local"}

    def go(cmd, pkgs):
        if not pkgs:
            return None
        t = time.time()
        r = subprocess.run(["go", cmd, *pkgs], cwd=work, capture_output=True, text=True,
                           env={**__import__("os").environ, **env})
        res = {"cmd": f"GOFLAGS=-mod=vendor go {cmd} {' '.join(pkgs)}",
               "result": "pass" if r.returncode == 0 else "fail", "seconds": round(time.time() - t, 1)}
        if r.returncode:
            res["error_tail"] = (r.stdout + r.stderr).strip()[-1500:]
        print(f"  go {cmd}: {res['result']} ({res['seconds']}s)")
        return res

    report = {
        "repository": f"https://github.com/{repo}",
        "base_commit": sha, "base_commit_date": date,
        "selection_rule": f"last default-branch commit before {b['before']}" if "--commit" not in args else "given",
        "toolchain": {"go_mod": gomod[1] if gomod else None,
                      "build_image": read("build/build-image/cross/VERSION")},
        "fetch": f"git init k && cd k && git remote add origin https://github.com/{repo}\n"
                 f"git fetch --depth 1 origin {sha} && git checkout FETCH_HEAD",
        "verification": {"host": f"{platform.system().lower()}/{platform.machine()}, "
                                 + run(["go", "env", "GOVERSION"]).strip(),
                         "date": time.strftime("%Y-%m-%d"),
                         "build": go("build", b.get("build")), "test": go("test", b.get("test"))},
        "workdir": str(work),
    }
    report.pop("workdir")
    out = root / "baseline.yaml"
    old = yaml.safe_load(out.read_text()) if out.exists() else {}
    if old.get("base_commit") not in (None, sha):
        print(f"note: base_commit changed {old['base_commit'][:12]} -> {sha[:12]}")
    if old.get("selection_rule") and "--commit" not in args:
        report["selection_rule"] = old["selection_rule"]  # keep the hand-written wording
    merged = {**old, **report}
    merged["verification"] = {**(old.get("verification") or {}), **report["verification"]}
    for k in ("alternative_bases", "related_state", "environment_constraints"):
        merged.setdefault(k, "TODO" if k != "alternative_bases" else [])
    merged["verification"].setdefault("not_run", ["TODO: list checks not run (codegen, integration, e2e)"])
    out.write_text("# State of the software before the engineering effort began.\n"
                   "# Script-owned keys are rewritten by scripts/baseline.py; others are hand-written.\n"
                   + yaml.safe_dump(merged, sort_keys=False, width=120))
    print(f"updated {out.relative_to(root)} (workdir {work})")
    for d in (args[i + 1] for i, a in enumerate(args) if a == "--also-before"):
        alt = gh("api", f"repos/{repo}/commits?until={d}&per_page=1", "-q", '.[0]|.sha+" "+.commit.committer.date')
        print(f"alternative: last commit before {d}: {alt.strip()}")
    return 0 if all((v or {}).get("result", "pass") == "pass" for v in (report["verification"]["build"], report["verification"]["test"])) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

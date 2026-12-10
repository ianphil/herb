# Case report: KEP-3017 human replay

The third HERB case: a small one, used to test the v0.4.0 tools at low cost.

## Coverage

| Artifact type | Files | Where / what was searched |
|---|---|---|
| requests | 1 | kubernetes#72320 (2018 bug report, found in KEP text) |
| tracking | 1 | enhancements#3017 |
| proposals | 25 | 8 KEP PRs; 8 KEP revisions (README + kep.yaml); first-draft commit of enhancements#3018 |
| discussions | 1 | SIG Apps notes (Google Doc); 5 dated agenda items (2020–2024). The tracking issue's "discussion link" is a YouTube playlist (M04) |
| backlog | 5 | Earlier fixes found through #72320's comments: #80389, #81175, #83906, #85571, #94381 |
| experiments | 4 | #105296 (always evict unready, held), #108233 (first implementation, abandoned), #113376 (folded into #113375), website#32567 |
| reviews | 12 | Inline comments on 10 PRs; force-push timelines on 2 |
| commits | 31 | 5 implementation PR JSONs; per-commit patches and squashed diffs for 6 PRs |
| tests | 4 | Eviction unit and integration tests at the alpha and GA merges |
| docs | 9 | 5 website PRs; CHANGELOG extracts 1.26/1.27/1.28/1.31 |
| followups | 3 | `collect.py search` found 7 candidates; I kept the e2e flake (#125800/#125832) and gate removal (#129500) |

| Moment kind | Count |
|---|---|
| problem_known | 1 |
| requirement_added | 1 |
| constraint_added | 1 |
| alternative_proposed | 3 |
| evidence_obtained | 1 |
| decision_made | 4 |
| decision_revised | 2 |
| implementation_began | 3 |
| review_finding | 2 |
| released_to_users | 3 |
| feedback_received | 2 |
| delay | 3 |
| missing | 4 |

Totals: 96 sources, 995 events (886 non-bot), 26 moments, 4 missing entries. Collection took about 1 minute.

## Validation

`scripts/validate.py`: all 7 checks pass. 14 events have day precision; 32 sources keep only their current version.

**Baseline.** The starting commit is `1e02fc05`, the last one before the tracking issue opened. Its packages (`pkg/registry/core/pod/storage`, `pkg/controller/disruption`, `pkg/apis/policy/...`) build, and the eviction tests pass. `cmd/kube-apiserver` doesn't build at the starting commit without codegen (missing generated OpenAPI); I recorded that under `not_run`.

**Checked by hand:**
- The starting commit's `canIgnorePDB` and the not-ready branch match what the narrative describes (code from #83906/#94381).
- KEP milestone history from `kep.yaml` revisions: alpha 1.24 → 1.26, stable 1.26 → 1.28 → 1.30, then 1.31 via #4669.

## Missing information

- **M01:** the SIG Apps mailing-list thread and the email granting the 1.26 exception.
- **M02:** why GA wasn't attempted in 1.28 or 1.29, and why it slipped from 1.30.
- **M03:** measured adoption of `AlwaysAllow`.
- **M04:** meeting recordings, including the YouTube playlist the tracking issue lists as its discussion link.

## Limitations

- **The origin issue isn't linked from the tracking issue.** I found #72320 and the earlier fixes by reading the KEP text and #72320's comments; `collect.py refs` lists only links in the tracking issue.
- **Pre-KEP fixes are summarized.** #83906 (54 comments) and #94381 (23) are collected in full, but the timeline condenses them into two moments.
- **Delay causes are judgment calls.** The 1.24 slip is classed as review bandwidth, though the record shows the author was inactive rather than waiting on reviewers. The 1.30 slip is classed as engineering, though no reason is stated (M02).

## Friction (input for HERB tooling)

1. **Fixed: `meeting-dates` got old notes' years wrong.** Older SIG Apps headers omit the year ("January 13th"). The script carried the last explicit year forward and rolled it only when the month moved backwards, so it mis-dated everything after June 2021. A stray out-of-order header ("December 28th" between November and October) also broke it. It now rolls the year only across a December/January boundary and flags inferred years. I re-checked the dates on case 3329's notes.
2. **Fixed: the origin issue and pre-KEP history weren't reachable through `refs`.** `refs --deep` now also scans the KEP README and the threads of linked issues. On this case it finds all six links I had found by hand (#72320, #105296, #80389, #83906, #85571, #94381).
3. **Fixed: the `baseline.build` default needed care.** `cmd/kube-apiserver` needs generated code at older commits; `SKILL.md` step 5 now recommends building `pkg/...` packages.
4. **Tools that held up:**
   - `refs`: one call gave the whole PR list.
   - `digest`: replaced every ad hoc `jq` query.
   - Anchors copied from digest timestamps resolved on the first try, with no ambiguity warnings.

## Distillation dry run (herb-distill, 2026-12-09)

`herb-distill` was run on this case, and the packet was revised after the 3x agent reviewed it (skill v0.8.0). It lives outside the repo under neutral paths: `builders/p07/brief.md`, and `operator/p07/{evaluator.md,run-record.md}`. It is a draft awaiting Operator approval; the seed repo, the environment smoke tests and the harness validation are all pending.

- **Cutoff:** 2021-09-27T21:11:41Z, just before #105296 (the first public behavior-change proposal).
- **Starting commit:** `2210c9ca` (2021-09-27), not the replay's `1e02fc05`, which postdates the cutoff and the #105296 debate. It builds and the tests pass, and it contains no solution symbols.

Lessons for the replay:
1. **Body edit history matters.** The brief's claims rest on issue bodies and comments. With edit history fetched, every issue and PR body is dated by version; #72320 and #80389 were never edited, so their creation dates hold.
2. **The cutoff can split a moment.** T09 combines statements from before and after the cutoff: the pre-cutoff canary-pod example (EV00349) and the post-cutoff readiness-gate argument on #105296. Distillation needs event-level citations, which the timeline provides.
3. **Study-defined requirements are needed.** "No behavior change unless opted in" became known historically only after the cutoff (T10). The evaluator record lists it as a study-defined requirement, justified by facts known before the cutoff.

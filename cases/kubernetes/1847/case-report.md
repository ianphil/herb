# Case report: KEP-1847 human replay

## Coverage

| Artifact type | Status | Where / what was searched |
|---|---|---|
| Original feature requests | ✅ | `requests/` kubernetes#55045 (111 comments) |
| Enhancement tracking issues | ✅ ⚠ body is current version only | `tracking/` enhancements#1847 |
| KEPs and revision histories | ✅ | 16 merged revisions + 3 commits of unmerged PR 1915, plus metadata for 7 enhancements PRs |
| SIG discussions and meeting notes | ⚠ partial | SIG Apps notes exported (4 dated agenda items). SIG Storage notes doc not exportable (M01). Recordings not transcribed |
| Design proposals and alternatives | ✅ | KEP drafts; 5 alternatives drawn out of the issue and review threads (T04, T07, T15, T20, T24) |
| Backlog items and dependencies | ⚠ | `backlog/`: KEP-1698 (generic ephemeral volumes) and kubernetes#74374 (PVC protection). No backlog tool found; work was tracked through the issue and KEP |
| Experiments and prototypes | ✅ | `experiments/` kubernetes#75163 (prototype, unmerged) |
| PRs and review comments | ✅ ⚠ | Inline + top-level reviews + comments for all implementation PRs. PR 99378 was force-pushed 29 times, so intermediate revisions are lost (M04) |
| Commits and patches | ✅ | `commits/pr-*/`: per-commit patches for 11 PRs, plus squashed diffs |
| Test plans and results | ⚠ | Plans are in KEP revisions; test code at the alpha and GA merge commits. CI history is not retained (M05) |
| Release notes and docs | ✅ | CHANGELOG extracts for 1.22–1.32; 6 website PRs |
| Subsequent defects and enhancements | ✅ | `followups/`: 6 issues, 9 PRs (search: feature-gate name, field name, author) |

| Moment kind | Count | Moment kind | Count |
|---|---|---|---|
| problem_known | 2 | implementation_began | 3 |
| requirement_added | 7 | review_finding | 4 |
| constraint_added | 7 | released_to_users | 4 |
| alternative_proposed | 5 | feedback_received | 4 |
| evidence_obtained | 2 | delay | 5 |
| decision_made / revised | 3 / 6 | missing | 6 |

Totals: 139 sources indexed, 1,988 events (1,801 non-bot), 52 timeline moments and 6 missing entries.

## Validation

| Check | Result |
|---|---|
| Baseline builds, tests run | ✅ `e5d1dc95`: controller and kube-controller-manager build; statefulset unit tests pass (go1.26.3). ⚠ codegen and e2e not run |
| Sources indexed; events cite sources; timeline cites events | ✅ (`build_timeline.py` fails on any unresolved anchor; companion files have `covered_by`) |
| Chronological | ✅ events.jsonl and timeline.jsonl |
| `knowable_at` historical | ⚠ set equal to `occurred_at` (all public GitHub events). Issue and PR bodies are current version only and flagged in sources.jsonl |
| Every artifact type and moment kind covered | ✅ or documented absence (table above) |
| Narrative cites timeline | ✅ every decision, review finding, release and delay moment |

## Missing information

M01–M06 are listed in `timeline.jsonl`:
- M01: SIG Storage notes and recordings
- M02: offline mutability discussion
- M03: customer validation for beta
- M04: lost revisions of PR 99378
- M05: CI history
- M06: why the 1.25 beta slipped.

## Limitations

- **Day-level precision.** KEP revisions use author dates and meeting items use meeting dates (23 events, marked `precision: day`).
- **Classification is judgment.** `class`, `design_dependent` and `delay_cause` are one reviewer's call, each with a `basis` line, and are open to downstream override.
- **Timeline granularity.** About 450 review comments map onto 52 moments. Many small review findings (nits, docs wording) are kept in events.jsonl but not promoted.

## Friction (input for HERB tooling)

1. **Issue bodies have no history.** `gh` returns only current issue and PR bodies. Recovering edits needs the GraphQL `userContentEdits` API.
2. **KEPs move directories** (`sig-storage` → `sig-apps`). `git log --follow` misses revisions from unmerged PRs, so PR heads must be fetched.
3. **Review data comes in three parts:** inline comments, top-level reviews and the PR timeline (force pushes) each need a separate API call.
4. **Patch endpoints are flaky.** `patch-diff.githubusercontent.com` returned "server unavailable"; the commits API with the patch Accept header works.
5. **Meeting notes are a nested Google Doc.** Dates had to be resolved by hand from indentation. SIG Storage's doc can't be exported anonymously.
6. **Testgrid and GCS logs** don't keep CI history from 2021–2022.
7. **The best search key for follow-ups** was the feature-gate name, then author PR history.
8. ~~Timeline IDs renumber.~~ Fixed in v0.3.0: IDs are now stable in `moments.yaml`.
9. **Base commit choice.** "Last commit before the tracking issue" is simple, but two alternatives are recorded in baseline.yaml.
10. ~~Throwaway build scripts.~~ Fixed in v0.3.0: replaced by the skill's `scripts/` (collect, events, timeline, baseline, validate) driven by `case.yaml` and `moments.yaml`. The refactor also fixed commit URLs on enhancements PRs (they pointed at kubernetes/kubernetes) and removed a tarball-checksum false positive in changelog-1.25.

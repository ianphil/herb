# Case report: KEP-3329 human replay

The second HERB case, and the first built end to end with the v0.3.0 skill scripts.

## Coverage

| Artifact type | Files | Where / what was searched |
|---|---|---|
| requests | 1 | kubernetes#17244 (2015 RFE, linked from the tracking issue) |
| tracking | 1 | enhancements#3329 |
| proposals | 53 | 12 KEP PRs; 20 KEP revisions (README + kep.yaml) from `git log --follow`; first-draft commit of enhancements#3374 |
| discussions | 4 | SIG Apps notes (Google Doc), WG Batch notes (Google Doc), SIG Node notes 2022/2023 (community repo archive); 10 dated agenda items |
| backlog | 7 | kubernetes#109712, #109870, #112910, #116552; enhancements#3322; KEP-3939 (#3940) and KEP-3850 (#3967) PRs |
| experiments | 4 | Closed, unmerged PRs: #112318 (graceful-shutdown condition), #113248 (ResourceExhausted), #113399 (admission failures), #115841 (exit 0 matching) |
| reviews | 16 | Inline comments on 12 PRs (key KEP and implementation); force-push timelines on 4 |
| commits | 74 | 33 implementation PR JSONs; per-commit patches and squashed diffs for 11 |
| tests | 6 | Snapshots at the alpha (#111113) and GA (#125442) merge commits |
| docs | 16 | 9 website PRs; CHANGELOG extracts 1.25–1.31 |
| followups | 29 | `collect.py search` on the gate, field and condition names, hand-pruned to defects and requests about this feature |

| Moment kind | Count |
|---|---|
| problem_known | 1 |
| requirement_added | 4 |
| constraint_added | 3 |
| alternative_proposed | 7 |
| evidence_obtained | 2 |
| decision_made | 5 |
| decision_revised | 4 |
| implementation_began | 1 |
| review_finding | 5 |
| released_to_users | 5 |
| feedback_received | 9 |
| delay | 2 |
| missing | 6 |

Totals: 211 sources, 5,979 events (5,690 non-bot), 48 moments, 6 missing entries.

## Validation

`scripts/validate.py`: all 7 checks pass. Of the events, 31 have day precision (KEP revisions and meeting items), and 96 sources keep only their current version (issue and PR bodies).

Baseline `e298649b` (last master commit before the tracking issue opened) builds, and `pkg/controller/job` tests pass on go1.26.3 darwin/arm64. Codegen, integration and e2e were not run.

The script can't check these, so I checked them by hand:
- Every anchor resolves to an event of the intended kind.
- KEP stage and milestone history comes from `kep.yaml` revisions: stable target 1.27 → 1.29 (2023-01-19) → 1.30 (2023-10-20) → 1.31 (2024-06-11).
- Release placement was cross-checked against CHANGELOG extracts.

## Missing information

- **M01:** offline and Slack discussions, including the 1.25 code-freeze exception thread.
- **M02:** lost force-pushed revisions: #110959 (83), #111113 (130), #112360 (110), #115331 (85).
- **M03:** meeting recordings (not transcribed).
- **M04:** testgrid history for the November 2022 kind flakes.
- **M05:** measured adoption; the private user feedback referenced on 2023-06-02.
- **M06:** why GA wasn't attempted in 1.29 or 1.30.

## Limitations

- **Narrow scope.** This replay covers KEP-3329's own scope. Sibling KEPs that grew out of it (3939 pod replacement policy, 3850 backoff limit per index, 4443 granular failure reasons) appear only as backlog and follow-ups, not as full histories.
- **Follow-up selection is subjective.** The gate and condition names match hundreds of issues and PRs; I kept about 30. Cherry-picks were left out.
- **Inline reviews are partial.** They cover 12 of the 45+ PRs; smaller fix PRs have only top-level comments and reviews.
- **Large single-commit PRs.** #110959 and #111113 were squashed to one commit each before merge. Their evolution survives only in review comments and the lost force-pushes (M02).
- **Classification judgments that could reasonably go the other way:**
  - **T33:** the Pod-vs-Job placement challenge, marked not design-dependent.
  - **T37:** early pod replacement, marked a pre-existing behavior.
  - **T42:** a delay with cause unknown.

## Friction (input for HERB tooling)

All addressed in skill v0.4.0:

1. `collect.py drafts` assumed an unmerged KEP PR → now uses the PR's commit list.
2. Hand-built reference table → `collect.py refs <kep>`.
3. Noisy follow-up search (180+ hits) → `search` ranks by key/KEP mentions and hides known refs and cherry-picks; step 2 states keep/drop rules.
4. Manual meeting-date resolution → `collect.py meeting-dates <file> <regex>`.
5. Ad hoc `jq` reading of reviews → `scripts/digest.py`.
6. SIG Node notes copied by hand → `community_files` in `case.yaml`, fetched at a pinned community SHA.
7. Ambiguous anchors (`-pr-N` matching `-inline`) and guessed month prefixes → `timeline.py` warns; pitfalls in SCHEMA.md.
8. `baseline.verify.yaml` merged by hand → `baseline.py` updates `baseline.yaml` in place, `--also-before` finds alternative bases.
9. No manifest template / undefined `missing_kind` / repeated test `covered_by` rules → `assets/manifest.yaml`, `missing_kind` values validated, test snapshots covered automatically.

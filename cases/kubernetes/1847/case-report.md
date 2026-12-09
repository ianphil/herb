# Case report: KEP-1847, StatefulSet PVC auto-delete

## Problem
StatefulSets never delete the claims created from `volumeClaimTemplates`, which leaks storage and cost and breaks automation. Some users depend on that retention, so any change must be opt-in and must not harm them. The problem was open for 2.5 years (kubernetes#55045) before the enhancement started.

## Evidence collected (first pass)
- Origin issue #55045 (111 comments) and tracking issue enhancements#1847, full JSON.
- 3 revisions of the first KEP draft (PR 1915) and 16 revisions of the merged KEP.
- Design reviews: 92 inline comments on enhancements#1915 and 69 on #2440.
- Code reviews: kubernetes#99378 (API, 140 inline) and #99728 (controller, 116 inline), plus beta and GA PRs.
- 10 PR diffs, 9 follow-up issues and PRs, 6 docs PRs.
- Historical e2e and integration tests at the GA commit.
- Index: `history/sources.jsonl` (76 entries). Timeline: `history/timeline.jsonl` (39 events, 4 missing).

## Initial conditions
Base commit `e5d1dc95` (2020-06-06) is fetched with a shallow clone. `pkg/controller/statefulset` and `kube-controller-manager` build, and the statefulset unit tests pass on go1.26.3 (darwin/arm64), even though `go.mod` declares 1.13.

## Missing information
- M01: SIG meeting notes and recordings (Google Docs/YouTube).
- M02: the offline discussion behind the mutability decision (2021-02-09).
- M03: customer validation evidence for beta.
- M04: PR 1915 top-level review bodies were stored but not read in full.

## Limitations
- **Problem framing leaks slightly.** problem.md says "scale-down" and "deletion" as separate scenarios. That split was in user discussion before replay start (T03, T10), so it is allowed, but it nudges designs toward a two-scenario API.
- **Process-dependent pace.** Much of the human delay (missed 1.20/1.21/1.22) came from reviewer bandwidth, not engineering. Delivery comparisons must account for this.
- **E05 is conditional on mechanism.** It is released only if the replay solution writes ownerReferences, which requires a judge to inspect the design.
- **Evaluation harness is not API-neutral.** The historical tests bind to the human API. Each replay solution needs its scenarios F1–F13 mapped onto its own API.
- **Codegen and e2e unverified** at the base commit (API changes need `hack/update-codegen.sh`, possibly under the historical toolchain).
- Bot and release-team chatter is kept in the raw JSON and excluded from the timeline.

## Validation (step 9)
| Check | Result |
|---|---|
| Initial state builds | ✅ controller package and kube-controller-manager build; unit tests pass. ⚠ codegen/e2e not checked |
| Artifacts traceable | ✅ every timeline entry cites a file; files keep URL, author and timestamp |
| Events chronological | ✅ verified with jq |
| No leak | ✅ problem, constraints and events mention no ownerRefs, field names or GC. ⚠ E05/E06 name ownerReferences because they are the environment facts; E05 is gated on mechanism |
| Criteria admit alternatives | ✅ "Explicitly not required" section; mechanism-neutral pass conditions |
| Outcomes cite evidence | ✅ |
| Gaps documented | ✅ M01–M04 |

## Friction (input for HERB tooling)
1. `gh` returns everything as JSON, but not historical versions of issue bodies. The tracking issue description was edited up to GA (fog-of-war risk). Use the edit history API, or treat issue bodies as end-state.
2. KEPs move directories (`sig-storage` → `sig-apps`). `git log --follow` does not see revisions from unmerged PRs, so PR heads must be fetched separately.
3. Inline review comments need a separate paginated API call from PR reviews.
4. Deciding whether something is design-dependent took the most time. E05 shows that some external facts only matter for certain mechanisms, which suggests the schema needs a "conditional on design property" release field.
5. The search for follow-up defects was ad hoc (searching by field name and by author). The feature gate name was the best search key.
6. Choosing the base commit: "last commit before the tracking issue" is simple, but the effective start could be later (the KEP was written against code from 2020-10).
- Added `history/followups/` and `history/docs/` directories, which are not in the skill layout. Post-delivery defects and docs PRs did not fit the existing folders.
- **Leak risk in `events.jsonl`:** the `src` fields point into `history/`, which contains the human design. A replay harness must remove `src` and `timeline` before handing events to a team. Those fields are for auditors only.

# KEP-3017 narrative: Unhealthy Pod Eviction Policy for PDBs

Timeline IDs (`T##`) refer to `timeline.jsonl`. Feature gate: `PDBUnhealthyPodEvictionPolicy`. Field: `PodDisruptionBudget.spec.unhealthyPodEvictionPolicy` (`IfHealthyBudget` | `AlwaysAllow`).

## Problem

A PodDisruptionBudget (PDB) limits voluntary disruptions. The Eviction API refuses an eviction when the PDB's `disruptionsAllowed` is 0.

The disruption controller counts a pod as healthy only when it is Running *and* Ready. When an application's pods are crashlooping, none of them are Ready, so `disruptionsAllowed` drops to 0. The pods stay in the Running phase, so eviction keeps protecting them.

The result: `kubectl drain`, cluster-autoscaler and VPA all stalled on pods that were already broken (T01, T02). Operators reported:
- outages that could not heal themselves
- dev clusters blocked by broken workloads (T03).

There were two sides to the problem:
- **Not-ready pods count as already disrupted.** Since they aren't serving, evicting them costs the application nothing.
- **Not-ready pods may still hold data.** A pod can be not-ready while holding unreplicated state, so evicting it could lose data (T06). Some operators, such as Elasticsearch, deliberately program PDBs to protect that data.

The behavior belonged to a GA API, so changing it for everyone was off the table.

## Design evolution

**Incremental fixes inside the eviction code (2019–2020).** michaelgugino made two partial fixes:
- **Pending pods (T04).** Eviction was allowed for Pending pods (#83906).
- **Unhealthy pods with spare budget (T07).** Eviction was allowed for an unhealthy pod when enough healthy pods remained to satisfy the budget (#94381). A ResourceVersion check guards against the pod turning Ready mid-eviction. smarterclayton approved: "PDB should not block where the app is already unhealthy."

A client-side escape hatch also shipped: `drain --disable-eviction` (T05).

The remaining case was a budget already violated by crashlooping pods. Maintainers judged evicting there unsafe and left it to manual intervention. Users asked for an opt-in instead (T08).

**Behavior change rejected, opt-in requested (September–October 2021).** deads2k proposed always allowing eviction of not-ready pods (#105296). Reviewers split (T09):
- **liggitt agreed:** such pods are already disrupted.
- **michaelgugino disagreed:** readiness gates can be used to pre-disrupt an application, and the docs promise that a `maxUnavailable=0` PDB blocks drains.

smarterclayton put the PR on hold. Changing GA behavior is KEP territory, and he suggested the PDB itself could declare the behavior (T10). SIG Apps discussed it on 2021-10-04.

**First KEP: redefine "healthy" (October 2021–February 2022).** mortent's KEP added `podHealthyPolicy` (T11):
- `PodReady` (default): only Running and Ready pods count as healthy.
- `PodRunning`: any Running pod counts as healthy.

The setting would change both the disruption controller's healthy count and eviction. It merged for alpha in 1.24 (T12), and implementation began (T13).

**Review redirected the design (November 2022).** When the new owners' API PR reached review, liggitt pointed out that changing the controller's healthy count had no clear use case. The real need was only whether *eviction* may ignore the budget for unready pods, and neither `PodReady` nor `PodRunning` solved the original problem (T16).

The team redesigned within two days (T17):
- **One field, eviction only:** `unhealthyPodEvictionPolicy`.
- **Values:** `IfHealthyBudget` (the old behavior, default) and `AlwaysAllow`.
- **Controller untouched:** the disruption controller didn't change.
- **Name:** "Unhealthy" rather than "Unready", to leave room for future definitions of health.

The implementation PR was folded into the API PR. API review then asked for:
- a pointer field and an `+enum` marker
- documented values, and rules for clients that meet an unknown value
- a decision before beta on whether to make the default explicit (T19).

After the alpha shipped, the KEP was rewritten to match. The directory kept its old name so existing links still work (T21).

## Implementation

| Area | PRs | What review changed |
|---|---|---|
| Pre-KEP eviction fixes | #83906, #94381 (#81175 superseded) | Limited to Pending pods, then to unhealthy pods with spare budget; ResourceVersion guard |
| First implementation (abandoned) | #108233 | Feature-gate field clearing (T13); went idle |
| Alpha | #113375 (+#113376 folded in) | Redesigned to eviction-only `unhealthyPodEvictionPolicy` (T16, T17); API mechanics (T19) |
| Beta | #115363, #115861 warning event for unmanaged pods | (none) |
| GA | #123428 (with e2e tests), flake fix #125832 | (none) |

The change itself stayed small: one branch in `pkg/registry/core/pod/storage/eviction.go`. With `AlwaysAllow`, a running-but-not-ready pod can be evicted without using up a disruption.

## Delivery

| Stage | Date | Release | Delays (cause) |
|---|---|---|---|
| Alpha (planned) | missed | v1.24 | Implementation stalled and missed code freeze (T14, review bandwidth: the author had no time; new owners took over in July 2022) |
| Alpha | 2022-11-11 | v1.26 | Redesign landed after code freeze; exception granted (T18, release process) (T20) |
| Beta (on by default) | 2023-02-16 | v1.27 | On the replanned schedule (T23) |
| GA | 2024-06-26 | v1.31 | GA planned for 1.28 was not attempted; the 1.30 attempt missed code freeze (T24, engineering; reason not stated) (T25) |

## Outcomes

- **Shipped (measured):** an opt-in PDB field. With `AlwaysAllow`, running pods that aren't Ready can be evicted even when the budget is exhausted. The default, `IfHealthyBudget`, keeps the pre-existing behavior, which protects stateful operators. The disruption controller's definition of a healthy pod is unchanged.
- **Problem solved (measured):** the 2018 origin issue was closed in favor of the feature (T20), and the reporter confirmed the fix (T22).
- **Defects (measured):** only an e2e readiness flake after GA (T26). No defects in eviction behavior were found in follow-up searches (M03).
- **Process (inferred):** about three years passed from report to KEP. The final design came from a reviewer catching, at implementation time, that the approved KEP solved the wrong problem (T16). A design question settled in KEP review returned at API review.

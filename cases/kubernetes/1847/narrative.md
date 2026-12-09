# KEP-1847 narrative: StatefulSet PVC auto-delete

Timeline IDs (`T##`) refer to `timeline.jsonl`.

## Problem

A StatefulSet creates one PersistentVolumeClaim per replica from its `volumeClaimTemplates` and never deletes them, either when the StatefulSet is deleted or when it scales down (T01). Over 2.5 years the origin issue gathered several user positions:
- operators paying for orphaned volumes (T11)
- automation that couldn't release PVs (T06)
- applications that must not see stale data after scaling back up (T11, T12)
- users who **depend** on retention to reattach data (T08).

SIG Storage held that PVC lifetime is independent of pods by design (T02). SIG Apps had kept claims on scale-down on purpose, for fast scale-up (T03). Both required any change to be an explicit opt-in per workload (T09) and an alpha API field, not an annotation (T05). The disagreement was large enough that SIG Apps required a KEP (T13). Meanwhile users built workarounds: preStop hooks that deleted their own claim, and operators that set controller references (T14).

## Design evolution

1. **Early alternatives (2018–2020).**
   - A cluster-wide startup flag versus a per-StatefulSet marker (T04).
   - Owner references plus the garbage collector (T07), prototyped in kubernetes#75163 (T10) and never merged.
   - Cleanup by an external operator (T15).
   - Two independent settings, one for deletion and one for scale-down (T20).
2. **First KEP draft (kk-src, 2020-07, T17).** A single policy enum: `Retain` / `RemoveOnPodDeletion` / `RemoveOnStatefulSetDeletion`, implemented with owner references.
3. **Narrowing scope (T19).** A reviewer pointed out that generic ephemeral volumes already cover claims that live and die with a pod (T18). Deleting on any pod deletion was dropped; only scale-down and set deletion remained. Scale-down was defined to imply set deletion.
4. **Manual-delete hazard (T21).** With a pod owner reference, a manual `kubectl delete pod` would delete the claim. The fix was to add the pod reference only just before scale-down, after reading the controller code at `64f8bf24`.
5. **Pre-created claims (T22, T24).** Users may legitimately pre-create claims with matching names. The team rejected an annotation to tell them apart and chose to "treat all template PVCs uniformly by current state, not history".
6. **Immutable, then mutable (T25 → T28, T29).** Alpha first made the policy immutable. When mattcary took ownership and rewrote the KEP (T27), SIG Storage asked for mutability, by analogy with PV `reclaimPolicy`. The team made the field mutable, reconciled owner references on every sync, and used the `controller` field to mark references the controller had added. Part of this was decided offline (M02).
7. **API shape (T33 → T34 → T35 → T39).**
   - API review turned the enum into a struct for extensibility, then split it into `{OnScaleDown, OnSetDeletion}: Retain|Delete`.
   - The API approver challenged the novel `On*` naming, which led to `persistentVolumeClaimRetentionPolicy {whenDeleted, whenScaled}`.
8. **Observability (T41).** The team dropped new controller metrics in favour of kube-state-metrics.
9. **Respecting other controllers (T47 → T48).** Before GA, the team found that popular operators set their own controller references on StatefulSet claims, and that the feature never set the `controller` flag despite the KEP. The fix makes the feature respect foreign controllers and upgrade old references.

## Implementation

- **The split.** The work was split into an API PR (kubernetes#99378, T30; 3 commits, 29 force-pushes, 115 reviews) and a controller PR (kubernetes#99728, T31; 5 commits, 84 reviews).
- **What review changed.** The API shape and naming (T33, T35); gate handling through `dropDisabledFields`; optional pointer versus struct; fuzzer values.
- **Beta-era fixes.**
  - Informer-cache mutation, caught by API approver liggitt (T43). It went unnoticed because the gated e2e tests didn't run in presubmit with the cache mutation detector. Fixed in kubernetes#114870.
  - An integration test was added (kubernetes#110612).
- **Later fixes.**
  - Compatibility with the OwnerReferencesPermissionEnforcement admission plugin (T45, kubernetes#114116; RBAC follow-up kubernetes#126920, T50).
  - Respecting other controllers' references (kubernetes#122499, T48).
  - A related but separate fix: recreate a missing claim for a pending pod (kubernetes#113270).

## Delivery

| Stage | Date | Release | Delays (cause) |
|---|---|---|---|
| Effort start | 2020-06-06 | (none) | (none) |
| KEP implementable | 2021-02-09 | (none) | 1.20 missed (T26, review bandwidth) |
| API merged (T36) | 2021-06-30 | 1.22 (gated, no behavior) | 1.21 missed (T32, review bandwidth) |
| Alpha (T38) | 2021-11-18 | 1.23 | 1.22 missed (T37, review bandwidth: controller PR unreviewed for months) |
| Beta (T46) | 2023-03-14 | 1.27 | 1.25 attempt slipped (M06); 1.26 held (T44, engineering: cache mutation) |
| GA (T52) | 2024-11-07 | 1.32 | Stayed beta through 1.30/1.31 (T49, engineering: controller-ref fix) |

From effort start: about 17 months to alpha and about 4.4 years to GA. Through alpha, delays came from review bandwidth; after alpha, from engineering defects.

People: kk-src wrote the first draft; mattcary owned the KEP and all implementation from 2021. Reviewers were msau42, kow3ns, janetkuo, soltysh, wojtek-t, liggitt, smarterclayton, alculquicondor and pohly.

## Outcomes

- **Shipped (measured):** `spec.persistentVolumeClaimRetentionPolicy.{whenDeleted, whenScaled}` ∈ {Retain, Delete}, default Retain. Implemented with owner references to the StatefulSet (deletion) or to the pod being removed (scale-down), deleted by the garbage collector. GA in 1.32; feature gate removed 2025-08 (kubernetes#133684).
- **Tests (measured):** unit, integration (`TestAutodeleteOwnerRefs`) and e2e tests; see `sources/tests/{alpha,ga}/`. CI results reported in the KEP: 3/646 failures on 2022-06-15 and 0 failures on 2022-09-21 (M05).
- **Defects after release (measured):**

  | When | Defect | Timeline |
  |---|---|---|
  | 2022-01 | Blocked `Parallel` pod management | T40 |
  | 2022-10 | kube-controller-manager panic | T42 |
  | 2022-11 | Informer-cache mutation | T43 |
  | 2022-11 | Broken under the admission plugin | T45 |
  | 2023-12 | Controller-flag / operator contention | T47 |
  | 2024-08 | Missing RBAC | T50 |

  All of them depend on the design (owner-reference mechanism or controller loop).
- **Later feedback:** a request to also delete claims on eviction (T51), closed without action.
- **Inferred / unknown:** production adoption and the customer validation required for beta (M03).

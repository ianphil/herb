# Outcomes

## Delivered (measured)
- `spec.persistentVolumeClaimRetentionPolicy.{whenDeleted,whenScaled}` ∈ {Retain, Delete}, default Retain. GA in 1.32.
- Implemented with PVC ownerReferences (to the StatefulSet or the condemned Pod) and the garbage collector.
- Historical tests: `evaluation/tests/historical/`.

## Post-release defects (measured)
| Issue/PR | Date | Defect | Design-dependent? |
|---|---|---|---|
| #107487 | 2022-01 | Retention check blocked `Parallel` pod management | partly (controller loop structure) |
| #113319 | 2022-10 | kube-controller-manager panic | yes |
| PR 111300 / 114870 | 2022-11 | Informer cache mutation | yes (any design that updates PVCs) |
| #114115 / PR 114116 | 2022-11 | OwnerReferencesPermissionEnforcement blocks deletion | yes (ownerRefs) → event E05 |
| #122400 / PR 122499 | 2023-12 | Controller flag not set; contention with operators | partly → event E06 |
| #126919 / PR 126920 | 2024-08 | Missing RBAC for finalizers under admission plugin | yes |

## Later feedback
- #127994 (2024-10): request to delete on pod eviction; closed without action.

## Inferred / unknown
- Adoption and production customer validation: no public data (M03).

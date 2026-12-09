# Evaluation criteria

These criteria check outcomes, not mechanism. Any API shape, field names or internal mechanism that meets them passes. Each criterion lists its source; *measured* means the human delivery was observed to meet it, *inferred* means it was derived from requirements.

## Functional behavior

| ID | Scenario | Pass condition | Source |
|---|---|---|---|
| F1 | No opt-in; StatefulSet deleted | All template claims remain | T07, T08 (measured: e2e Retain) |
| F2 | No opt-in; scale 3→1 | Claims for removed ordinals remain | T03 (measured) |
| F3 | Opt in to "delete with set"; set deleted (cascading) | Template claims for all ordinals deleted, only after their pods are gone | T01, T05 (measured: e2e "WhenDeleted") |
| F4 | Opt in to "delete with set"; scale 3→1→3 | Ordinals 1 and 2 reattach their previous data | T03, T10 (measured) |
| F5 | Opt in to "delete on scale-down"; scale 3→1 | Claims for ordinals 1 and 2 deleted; ordinal 0 kept | T10 (measured: e2e "WhenScaled") |
| F6 | As F5, then scale back to 3 | New pods 1 and 2 start on empty, newly provisioned storage | T10 (inferred from user stories) |
| F7 | Any opt-in; manual `kubectl delete pod`, crash, rolling update, node drain | Claim and data kept; replacement pod reattaches | T11 (measured: e2e) |
| F8 | Any opt-in; manual pod delete immediately followed by scale-down | Final state matches the policy for the final replica count | T18 test plan (inferred) |
| F9 | Non-cascading delete (`--cascade=orphan`) | No claims deleted | inferred from Kubernetes GC semantics |
| F10 | User pre-created a claim matching the template name | Behaves predictably and as documented; never deletes a claim the user did not opt in to delete | E02 |
| F11 | Claims not from `volumeClaimTemplates` (other volumes in the pod) | Never deleted | T02 |
| F12 | Deletion choice changed after creation (E04) | New choice takes effect for later deletions/scale-downs | E04 (measured) |
| F13 | Both `Parallel` and `OrderedReady` pod management | F1–F7 hold for both | inferred (defect #107487) |

## Compatibility and operations

| ID | Requirement | Source |
|---|---|---|
| C1 | Feature gate off: field is not persisted, behavior identical to the base commit | T04, Kubernetes API change rules |
| C2 | Upgrade from base version: existing sets unchanged | constraint 1 |
| C3 | Downgrade/disable after use: behavior documented; no deletion the user did not opt into | constraint 6 |
| C4 | Works in clusters with OwnerReferencesPermissionEnforcement (once E05 is released, if applicable) | E05 |
| C5 | Never deletes claims that another controller manages (once E06 is released) | E06 |
| C6 | Controller does not mutate shared informer cache objects (unit tests pass with `KUBE_CACHE_MUTATION_DETECTOR=true`) | Kubernetes controller convention; T32 |
| C7 | Minimum RBAC needed for the controller, declared in bootstrap policy | inferred |
| C8 | User-facing docs explain the data-loss risk | E03 |

## Delivery (comparative, not pass/fail)

- Releases to alpha, beta and GA, and the number of missed freezes. Human: alpha 1.23 (after missing 1.20, 1.21 and 1.22), beta 1.27, GA 1.32. See `reference/delivery.md`.
- Post-release defects found. Human: see `reference/outcomes.md`.

## Explicitly not required

- Any particular API field name, type or value set.
- Use of ownerReferences / the garbage collector.
- Deleting on pod eviction (E07).

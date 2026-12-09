# Human engineering decisions (withheld from replay)

| When | Decision | Evidence |
|---|---|---|
| 2019-01 | Use owner references and the garbage collector to delete PVCs | T06, PR 75163 |
| 2020-07-30 | API: field on StatefulSet with `Retain` / `RemoveOnPodDeletion` / `RemoveOnStatefulSetDeletion` | PR 1915 first draft |
| 2020-08/09 | Drop deletion on any pod deletion; only scale-down or set deletion. Scale-down policy implies set-deletion | 1915 review |
| 2020-10 | Set the pod ownerRef only just before scale-down, so manual deletes do not trigger GC | 1915 review T18 |
| 2020-10 | Alpha: immutable field | 1915 r. 2020-10-07 |
| 2021-02-09 | Make it mutable; reconcile ownerRefs every sync; mark refs with the `controller` field | PR 2440, M02 |
| 2021-02 | Set-deletion PVC refs use `blockOwnerDeletion=false` so pods go first (PVC protection) | PR 2440 |
| 2021-03-12 | API changed from a single enum to a struct, then split per scenario | PR 99378 review |
| 2021-05/12 | Names became `persistentVolumeClaimRetentionPolicy {whenDeleted, whenScaled}: Retain|Delete` | PR 99378, KEP 6fefe5b8 |
| 2022-09 | Use kube-state-metrics rather than new controller metrics | KEP 74555e9f; PR 111299 closed |
| 2023-12 | Respect other controllers' refs; skip retention if a foreign controller exists; upgrade old refs | #122400, enhancements PR 4375, PR 122499 |

The full design at each point is in `history/proposals/kep-revisions/` and `history/proposals/pr1915-revisions/`.

`historical/` holds the human team's final tests at the GA merge commit 3300aa1783b6663f8b2dcd8e8a8af3728b825731:
- `test_e2e_apps_statefulset.go`, "Non-retain StatefulSetPersistentVolumeClaimPolicy" (line ~1273)
- `test_integration_statefulset_statefulset_test.go`, TestAutodeleteOwnerRefs

They are coupled to the human API (`persistentVolumeClaimRetentionPolicy`, `WhenDeleted`/`WhenScaled`) and to ownerRefs. Use them as scenario references for criteria F1–F13; do not run them against alternative designs as-is. An API-neutral harness is a gap (see case-report).

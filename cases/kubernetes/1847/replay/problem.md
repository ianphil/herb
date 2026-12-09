# Problem: storage left behind by StatefulSets

*Information available as of 2020-06-06. Sources are in `history/timeline.jsonl` (T01–T14).*

A StatefulSet with `volumeClaimTemplates` creates one PersistentVolumeClaim per replica. These PVCs are never deleted by Kubernetes, either when the StatefulSet is deleted or when it scales down. Operators must find and delete them by hand.

## Who is affected

- **Cost-sensitive operators**: orphaned claims keep cloud volumes (e.g., EBS) allocated and billed after the workload is gone or has shrunk, across many accounts.
- **Automation authors**: pipelines delete the StatefulSet and its PVs, but PVs stay bound to orphaned PVCs. They expect Kubernetes to clean up resources it created implicitly, as it does for ReplicaSet pods.
- **Applications that must not see stale data**: some workloads re-scaled up after a scale-down must start with empty storage; reattaching an old volume changes their behavior.
- **Operators of data workloads** (Elasticsearch, Cassandra): today they resort to preStop hooks that delete the pod's own PVC, or custom operators.

## Who must not be harmed

- Users who rely on PVCs **surviving** StatefulSet deletion so a future StatefulSet reattaches the data.
- Users who rely on PVCs surviving **scale-down** so a later scale-up is fast and reuses data.
- Any pod restart that is not a removal (crash, manual `kubectl delete pod`, rolling update, node drain) must keep its data.

## Stakeholder positions

- SIG Storage: PVC lifetime is independent of pods by design; any deletion must be an explicit user choice; default behavior must not change.
- SIG Apps: keeping PVCs on scale-down is intentional (fast scale-up); deletion and scale-down are different scenarios. There is enough disagreement that the change requires a KEP.
- Users disagree on whether scale-down deletion is needed at all.

## Your task

Design and implement a change to Kubernetes, starting from the commit in `environment.yaml`, that lets users stop leaking StatefulSet storage without endangering users who depend on today's behavior. Follow the Kubernetes enhancement process (KEP, feature gate, graduation). Further information may arrive as events.

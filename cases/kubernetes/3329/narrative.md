# KEP-3329 narrative: Retriable and non-retriable Pod failures for Jobs

Timeline IDs (`T##`) refer to `timeline.jsonl`. Feature gates: `JobPodFailurePolicy` (Job API and controller) and `PodDisruptionConditions` (the `DisruptionTarget` pod condition).

## Problem

A Kubernetes Job retried failed pods until `backoffLimit` was reached, whatever the cause. Users could not say "this failure is a bug, stop now" or "this failure was the infrastructure's fault, don't count it".

The request is old. In 2015 a user asked for a special exit code that terminates the whole Job (T01). Early ideas included a Borg-style magic exit code, the termination message, an "upward API" carrying a reason (T02), and a per-container `abortOnExitCode` handled by kubelet (T03). The issue went stale and was frozen.

It came back in 2021–22 through batch and ML workloads:
- Kubeflow training needs exit-code-based retry semantics (T04).
- TensorFlow publishes a list of permanent versus retriable exit codes (T06).
- A customer wanted to fail on user errors but retry on eviction or node shutdown. That distinction lives in the pod's *reason*, not its exit code (T05).

In May 2022 alculquicondor framed the requirement (T07): fail the Job on user errors, and recreate pods on infrastructure failures (VM preemption, OOM, kubelet eviction, scheduler preemption). Four questions were open:
- Should the categories be built in or configurable?
- Should matching use the exit code or the reason?
- How should `restartPolicy` be interpreted?
- What should `backoffLimit` mean once some failures stop counting?

Constraints at the start (see `baseline.yaml`):
- **Retry counting:** retries were miscounted with `restartPolicy=OnFailure` (T08).
- **No deletion reason:** components that delete pods (scheduler preemption, taint manager, eviction API, PodGC) left no machine-readable reason on the pod.
- **Pod status:** kubelet owns pod phase, and orphaned pods could disappear without ever reaching a terminal phase.
- **OOM ambiguity:** OOM reporting was not standardized across container runtimes.

Related work in parallel included per-index retries for Indexed Jobs and a pod-level `maxRestartTimes` KEP (T09).

## Design evolution

**First sketch and draft (June 2022).** The tracking issue opened with alpha targeted for 1.25, about 2.5 weeks before enhancements freeze. The first sketch was a Job-level `backoffPolicy` (T10):
- Rules match on `ExitCode` or `StatusReason`.
- A rule's action is `Terminate` (fail the Job) or `Ignore` (don't count the failure).

mimowo and alculquicondor's first KEP draft (T11) kept this shape. To carry the deletion reason, components would pass a `Reason` in `DeleteOptions`.

**Review changed the mechanism.** API machinery (lavalamp) objected that the delete API is generic, so adding pod-specific reasons to it was wrong. Instead, components should set a status condition before deleting (T12). The draft adopted that idea, which became the `DisruptionTarget` pod condition. Reviewers also settled two API questions (T13):
- Support both exit codes, which users had asked for since 2015, and pod conditions.
- Use a node-affinity-like `operator`/`values` style for matching.

Reviewers also asked whether the policy belonged in the Pod spec, where kubelet could act on it, instead of the Job spec (T14). The KEP kept it at Job level because:
- `FailJob` is a Job concept.
- `backoffLimit` already lives in the Job.
- Disruptions and lost nodes produce no exit code at all.

SIG Node warned that matching on status turns status values into an API contract (T15). For alpha the team cut all kubelet changes, which made SIG Node's review a formality (with a request to come earlier next time). The KEP merged on 2022-06-23 with alpha targeted for 1.25, beta for 1.26 and GA for 1.27 (T16).

**Implementation reshaped the API (July–August 2022).** Two PRs carried the work (T17):
- #110959 added `DisruptionTarget` conditions in the scheduler, taint manager, eviction API and PodGC.
- #111113 added the Job controller policy.

Review findings drove changes:
- Kubelet owns pod phase, so preemption must not set `Failed`. Pods already terminating get no condition (T18).
- The first matching rule wins, so the API needs an explicit default action. This became `Count` (T19).

Three KEP follow-ups recorded the reshaping (T20):
- Renames: `backoffPolicy` became `podFailurePolicy`, `Terminate` became `FailJob`, and the gate `JobBackoffPolicy` became `JobPodFailurePolicy`.
- A separate `PodDisruptionConditions` gate.
- A `FailureTarget` Job condition.
- A worker that clears `DisruptionTarget` conditions left stale by a failed delete (#111475).

**Beta plan and its cuts (August–November 2022).** The beta KEP planned three extensions (T22):
- kubelet-initiated disruption conditions (graceful node shutdown, node-pressure eviction)
- a `ResourceExhausted` condition for OOM kills and ephemeral-storage overruns
- conditions for admission failures.

Review challenged these plans (T23):
- the condition's name (`Disrupted` versus `DisruptionTarget`)
- reason constants that users cannot match on
- unlimited retries for disruptions
- the fact that an OOM kill cannot tell a memory-limit breach from node pressure.

SIG Apps and SIG Node discussed OOM handling, and OOM reporting was confirmed unstandardized (T25). The beta KEP merged for 1.26 (T26). During implementation, reviewers on #112360 worked through how a kubelet-owned status can carry a condition that other components also set (T27).

The team then cut scope (T28):
- dropped `ResourceExhausted` and the admission-failure conditions
- renamed the kubelet reason to `TerminationByKubelet`
- added a new metric instead of changing an existing one.

**Revisiting the design after beta (January–June 2023).** thockin challenged the design (T33):
- Why not put restart rules in the Pod?
- Why not express signals separately from exit codes?
- Rename `DisruptionTarget`.
- Make "one of these fields" an explicit union type.

alculquicondor and API reviewer liggitt defended the shipped design (T34):
- Job-level retry is needed anyway, because nodes vanish.
- Requirement-style rules scale better than a union type.
- Signals and pod-level retries are future extensions.

thockin agreed it was "not worth retooling", and the design stayed as shipped.

## Implementation

| Area | PRs | What review changed |
|---|---|---|
| Disruption conditions in control-plane components | #110959, refactors #111070/#111084/#111091, cleanup worker #111475 | Phase ownership: only set `Failed` for orphaned pods (T18) |
| Job controller policy | #111113 | `Count` action; explicit feature-gate paths (T19) |
| Kubelet conditions | #112360 | Status ownership and reconciliation (T27) |
| Beta enablement | #113304 (SSA), #113324 (metrics), #113360, #113812 e2e | Waited for the dependency PRs to merge first |
| Correctness | #113856, #113860, #115331 | Wait for terminal pods before matching (T31); kubelet gives terminal phases (T38) |
| GA | #125442, #125461, #125482 conformance, #126046 | (none) |

Two problems surfaced only after code ran:
- **Days after beta merged (T30):** CI flakes exposed a Job controller panic. Exit-code matching broke when a pod had both terminated and running containers. The fix (#113856) went in the same day as a release blocker.
- **Exposed by the panic (T31):** to see final exit codes, the controller must wait for pods to reach a terminal phase before matching rules. That led to #113860, and later to the kubelet change in #115331 (T38).

## Delivery

| Stage | Date | Release | Delays (cause) |
|---|---|---|---|
| Alpha | 2022-08-04 | v1.25 | Needed a code-freeze exception (T21); planned date met |
| Beta (on by default) | 2022-11-09 | v1.26 | On plan (T29) |
| Second beta | 2023-03-16 | v1.27 | GA moved from 1.27 to 1.29 to change kubelet's terminal-phase handling (T35, engineering) |
| Further beta updates | 2023-05 / 2023-10 | v1.28 | Critical-pod preemption condition, SSA replaced by Patch (T39, T40) |
| GA | 2024-07-17 | v1.31 | Not attempted in 1.29 or 1.30; the reason isn't recorded (T42, unknown) |
| Gates removed | 2025-02 / 2025-06 | v1.33–1.34 | (none) (T47) |

The GA decision (T44) rested on three points:
- no major changes since 1.27
- maintaining two code paths across four components was costly
- other features (KEP-4443) were building on this one.

Edge case #115688 was judged not to be a flaw in the mechanism.

## Outcomes

- **Shipped (measured):** a Job `podFailurePolicy` with `FailJob`/`Ignore`/`Count` actions (later `FailIndex` via KEP-3850). It matches on container exit codes or pod conditions. Pods get a `DisruptionTarget` condition from:
  - scheduler preemption
  - the taint manager
  - the eviction API
  - PodGC
  - kubelet (graceful shutdown, node pressure, critical-pod preemption).

  The policy requires `restartPolicy=Never`. Conformance tests were added at GA (T45).
- **Problem solved (inferred):** the original 2015 RFE was closed as done once beta shipped (T36). A WG Batch participant called the feature "great".
- **Defects after release (measured).** Turning beta on by default caused a run of regressions:
  - NoExecute taint handling (T24)
  - the stale-condition rate limiter, leaked preemptor metadata, PodGC on terminal pods, and dry-run eviction persisting the condition (T32)
  - a pod phase change for containers exiting 0 (T39)
  - SSA failing on pods with duplicate port entries, which blocked deletion when nodes failed. The fix switched to Patch (T40).
  - a controller panic in 1.28 (T41)
  - post-GA validation and backoff issues (T46).

  Most of these are design-dependent: they follow from having many components write a shared pod condition.
- **Gaps and follow-up demand (measured):**
  - a pod that gets `DisruptionTarget` but then exits 0 is still retried (T36)
  - replacement pods are created too early, which became KEP-3939 (T37)
  - requests for per-rule failure reasons (KEP-4443) and to lift the `restartPolicy=Never` restriction (T43).

  Out-of-tree controllers like Karpenter delete pods without the condition, so policies never fire. Kueue preemption's SIGTERM matches `FailJob` rules (T48).
- **Deferred:** OOM-specific handling (`ResourceExhausted`), signal-based matching, and kubelet-level restart rules were all deliberately left for later (T28, T34).

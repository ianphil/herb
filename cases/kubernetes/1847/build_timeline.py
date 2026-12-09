#!/usr/bin/env python3
"""Build timeline.jsonl: annotated moments resolved against events.jsonl.

Each anchor is (source substring, timestamp prefix, actor or None, kind or None).
Fails loudly if an anchor matches no event, so every moment is traceable.
shortcut: first-pass helper for case 1847.
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).parent
EV = [json.loads(l) for l in (ROOT / "events.jsonl").read_text().splitlines()]

def find(src, at, actor=None, kind=None):
    hits = [e for e in EV if src in e["source"] and e["at"].startswith(at)
            and (actor is None or e["actor"] == actor) and (kind is None or e["kind"] == kind)]
    if not hits:
        sys.exit(f"unresolved anchor: {src} {at} {actor} {kind}")
    return hits[0]

I55045, TRK = "k8s-issue-55045", "enhancements-issue-1847"
R1915, R2440 = "enhancements-pr-1915-inline", "enhancements-pr-2440-inline"
R99378 = "kubernetes-pr-99378-inline"

# (id, moment, class, design_dependent, basis, summary, anchors, extra)
M = [
 ("T01","problem_known","external",False,"User-reported behavior of existing system",
  "Bug report: PVCs from volumeClaimTemplates are not removed when the StatefulSet is deleted.",
  [(I55045,"2017-11-03T04","liqlin2015","issue_opened")],{}),
 ("T02","constraint_added","external",False,"Existing storage semantics",
  "SIG Storage: retention is intentional; PVC lifetime is independent of pods; data may be reused.",
  [(I55045,"2017-11-06T21","msau42")],{}),
 ("T03","constraint_added","external",False,"Existing controller behavior and rationale",
  "SIG Apps: PVCs kept on scale-down so scale-up is fast; scale-down is a distinct scenario from deletion.",
  [(I55045,"2018-10-25T20","enisoc")],{}),
 ("T04","constraint_added","external",False,"Project-wide API convention",
  "New behavior must be an alpha API field, not annotations.",
  [(I55045,"2018-10-29T21","msau42")],{}),
 ("T05","requirement_added","external",False,"Operator scenario",
  "Automation deletes set and PVs; PVs stay bound to orphaned PVCs. Expect k8s to delete what it created.",
  [(I55045,"2018-11-02T14:54","mingfang")],{}),
 ("T06","alternative_proposed","decision",True,"Names a mechanism",
  "Use owner/controller references so the garbage collector deletes PVCs.",
  [(I55045,"2019-01-17T06","k82cn"),(I55045,"2019-01-17T09","k82cn")],{}),
 ("T07","requirement_added","external",False,"Existing users' dependency",
  "Users rely on PVCs surviving set deletion to reattach data to a future set.",
  [(I55045,"2019-02-24T00","skleinjung")],{}),
 ("T08","implementation_began","decision",True,"Prototype of ownerRef mechanism",
  "Prototype PR 75163 adds OwnerReference to template PVCs (closed unmerged 2020-09-07).",
  [("kubernetes-pr-75163.json","2019-03-08T08","zhangxiaoyu-zidif","pr_opened"),
   ("kubernetes-pr-75163.json","2020-09-07",None,"pr_closed")],{"note":"prototype, not the delivered implementation"}),
 ("T09","requirement_added","external",False,"Safety requirement",
  "Deletion must be an explicit per-workload option, not just a feature gate; default change would lose data.",
  [(I55045,"2019-03-06T17:43","msau42")],{}),
 ("T10","requirement_added","external",False,"Stakeholder needs",
  "SIG Storage lead favors opt-in delete on set deletion, doubts scale-down need; users argue cost and stale-data reasons for scale-down deletion.",
  [(I55045,"2019-06-25","saad-ali"),(I55045,"2019-06-26T14","plumdog"),(I55045,"2019-07-25","pawelprazak")],{}),
 ("T11","requirement_added","external",False,"Behavioral requirement",
  "PVC should go when the pod should no longer exist, not on restart or rolling upgrade.",
  [(I55045,"2019-07-11T12","DaveWHarvey")],{}),
 ("T12","constraint_added","external",False,"Process",
  "SIG Apps: enough controversy to require a KEP.",
  [(I55045,"2020-01-27","dsu-igeek"),("sig-apps-meeting-notes","2020-01-27",None,"meeting_agenda_item")],{}),
 ("T13","evidence_obtained","external",False,"Observed workarounds",
  "Users work around with preStop hooks deleting own PVC and operators setting controller refs.",
  [(I55045,"2020-04-28T18","DavidWHarvey"),(I55045,"2021-04-22T08","mrpre")],{}),
 ("T14","problem_known","external",False,"Start of engineering effort",
  "Tracking issue enhancements#1847 opened; effort begins (with SIG Apps agenda item 2020-06-15).",
  [(TRK,"2020-06-06T05:44","kk-src","issue_opened"),("sig-apps-meeting-notes","2020-06-15",None,"meeting_agenda_item")],{}),
 ("T15","decision_made","decision",True,"Design",
  "First KEP draft: policy field Retain / RemoveOnPodDeletion / RemoveOnStatefulSetDeletion via ownerRefs.",
  [("enhancements-pr-1915.json","2020-07-30T15:55","kk-src","pr_opened")],{}),
 ("T16","evidence_obtained","external",False,"Fact about parallel k8s feature",
  "Reviewer: generic ephemeral inline volumes (KEP-1698) already give pod-lifetime PVCs.",
  [(R1915,"2020-08-03","pohly")],{}),
 ("T17","decision_revised","decision",True,"Design",
  "Drop delete-on-any-pod-deletion; options become Retain / RemoveOnScaledown / RemoveOnStatefulSetDeletion.",
  [(R1915,"2020-08-13","mattcary"),(R1915,"2020-09-01","mattcary")],{}),
 ("T18","review_finding","evidence",True,"Arises from pod-ownerRef mechanism",
  "Manual pod deletion with pod ownerRef would delete PVC; resolved by setting ref only just before scale-down.",
  [(R1915,"2020-09-10","kk-src"),(R1915,"2020-10-05","mattcary")],{}),
 ("T19","constraint_added","external",False,"Existing supported behavior",
  "Users may pre-create PVCs with the template naming scheme; this is supported.",
  [(R1915,"2020-10-05","msau42"),(R2440,"2021-02-08","msau42")],{}),
 ("T20","requirement_added","external",False,"Review/process requirements",
  "Reviewers require durability-risk discussion, volume-type applicability, feature gate, PRR.",
  [(R1915,"2020-10-06","kow3ns"),(R1915,"2020-10-07","msau42")],{}),
 ("T21","decision_made","decision",True,"Design",
  "Alpha field immutable after creation.",
  [(R1915,"2020-10-07","kk-src")],{}),
 ("T22","delay","outcome",False,"Process",
  "Missed 1.20 enhancements freeze; KEP not merged.",
  [(TRK,"2020-10-07T02","kikisdeliveryservice")],{"delay_cause":"review_bandwidth"}),
 ("T23","decision_revised","decision",True,"Design",
  "KEP rewritten by new owner (mattcary): DeleteOnScaledown / DeleteOnStatefulSetDeletion.",
  [("enhancements-pr-2440.json","2021-02-06T02","mattcary","pr_opened")],{}),
 ("T24","requirement_added","external",False,"User need, mechanism-independent",
  "Users need to change the policy after creation (repair/rollback), like PV reclaimPolicy.",
  [(R2440,"2021-02-08","msau42")],{}),
 ("T25","decision_revised","decision",True,"Design",
  "Policy mutable; ownerRefs reconciled every sync; controller field marks controller-added refs.",
  [(R2440,"2021-02-09","mattcary"),("enhancements-pr-2440.json","2021-02-09",None,"pr_merged")],{"note":"'As discussed offline': see missing M02"}),
 ("T26","implementation_began","decision",True,"Implementation",
  "API PR 99378 opened.",
  [("kubernetes-pr-99378.json","2021-02-23T21","mattcary","pr_opened")],{}),
 ("T27","implementation_began","decision",True,"Implementation",
  "Controller PR 99728 opened.",
  [("kubernetes-pr-99728.json","2021-03-03T21","mattcary","pr_opened")],{}),
 ("T28","delay","outcome",False,"Process",
  "Removed from 1.21 at code freeze; PRs not merged.",
  [(TRK,"2021-03-10T03","annajung")],{"delay_cause":"review_bandwidth"}),
 ("T29","review_finding","evidence",True,"About the chosen API shape",
  "API review: single enum should be a struct for extensibility, then split per scenario.",
  [(R99378,"2021-03-12","liggitt"),(R99378,"2021-03-12","alculquicondor")],{}),
 ("T30","decision_revised","decision",True,"Design",
  "API becomes PersistentVolumeClaimPolicy {OnScaleDown, OnSetDeletion}: Retain|Delete.",
  [("2021-04-27-c5b9e31f","2021-04-27",None,"kep_revision")],{}),
 ("T31","review_finding","evidence",True,"About naming of human API",
  "API approver challenges novel On* naming; leads to WhenScaled/WhenDeleted.",
  [(R99378,"2021-05-18","smarterclayton")],{}),
 ("T32","released_to_users","outcome",True,"Delivery",
  "API PR 99378 merged (field behind gate, no behavior).",
  [("kubernetes-pr-99378.json","2021-06-30",None,"pr_merged")],{}),
 ("T33","delay","outcome",False,"Process",
  "Removed from 1.22: controller PR 99728 unreviewed for months.",
  [(TRK,"2021-07-09T01","JamesLaverack"),(TRK,"2021-07-12T20","mattcary")],{"delay_cause":"review_bandwidth"}),
 ("T34","released_to_users","outcome",True,"Delivery",
  "Controller PR 99728 merged; alpha in 1.23.",
  [("kubernetes-pr-99728.json","2021-11-18",None,"pr_merged")],{"stage":"alpha","release":"1.23"}),
 ("T35","decision_revised","decision",True,"Naming",
  "KEP updated to shipped names persistentVolumeClaimRetentionPolicy / WhenDeleted / WhenScaled.",
  [(TRK,"2021-12-01T06","jonyhy96"),("2021-12-01-6fefe5b8","2021-12-01",None,"kep_revision")],{}),
 ("T36","feedback_received","outcome",True,"Defect in controller loop",
  "Bug: retention policy blocks podManagementPolicy Parallel.",
  [("k8s-issue-107487","2022-01-12",None,"issue_opened")],{}),
 ("T37","decision_made","decision",True,"Observability design",
  "Rely on kube-state-metrics instead of new controller metrics (PR 111299 closed).",
  [("2022-09-21-74555e9f","2022-09-21",None,"kep_revision"),("kubernetes-pr-111299","2022-07-21",None,"pr_opened")],{}),
 ("T38","feedback_received","outcome",True,"Defect",
  "Bug: kube-controller-manager panic with gate enabled.",
  [("k8s-issue-113319","2022-10-25",None,"issue_opened")],{}),
 ("T39","review_finding","evidence",True,"Implementation-specific",
  "Beta held: PVC from informer cache mutated without copy; e2e excluded from presubmit.",
  [("kubernetes-pr-111300","2022-11-10","liggitt")],{}),
 ("T40","delay","outcome",False,"Code defect found in review",
  "Beta slips from 1.26 to 1.27.",
  [("kubernetes-pr-111300","2022-11-11",None,"comment")],{"delay_cause":"engineering"}),
 ("T41","constraint_added","external",False,"Environment fact; relevance depends on mechanism",
  "Clusters may run OwnerReferencesPermissionEnforcement admission, which blocks the controller's ownerRef updates.",
  [("k8s-issue-114115","2022-11-24",None,"issue_opened"),("kubernetes-pr-114116","2022-11-24",None,"pr_opened")],{}),
 ("T42","released_to_users","outcome",True,"Delivery",
  "Beta (on by default) in 1.27.",
  [("kubernetes-pr-116501.json","2023-03-14",None,"pr_merged")],{"stage":"beta","release":"1.27"}),
 ("T43","constraint_added","external",False,"Ecosystem fact",
  "Operators (RabbitMQ, Crunchy Postgres, Neo4j) set their own controller refs on StatefulSet PVCs.",
  [("k8s-issue-122400","2023-12-19",None,"issue_opened")],{}),
 ("T44","decision_revised","decision",True,"Design",
  "Respect other controllers on PVCs; set controller flag; upgrade old refs. GA delayed.",
  [("enhancements-pr-4375","2023-12-21",None,"pr_opened"),("kubernetes-pr-122499","2023-12-27",None,"pr_opened")],{}),
 ("T45","delay","outcome",False,"Design defect",
  "GA held at beta for 1.30 while controller-ref fix lands.",
  [("sig-apps-meeting-notes","2024-03-04",None,"meeting_agenda_item")],{"delay_cause":"engineering"}),
 ("T46","feedback_received","outcome",True,"Defect",
  "Missing RBAC under OwnerReferencesPermissionEnforcement; fixed and backported.",
  [("k8s-issue-126919","2024-08-26",None,"issue_opened"),("kubernetes-pr-126920","2024-08-26",None,"pr_opened")],{}),
 ("T47","feedback_received","external",False,"New user request",
  "Request to also delete PVC on pod eviction (closed without action 2025-07-14).",
  [("k8s-issue-127994","2024-10-11",None,"issue_opened")],{}),
 ("T48","released_to_users","outcome",True,"Delivery",
  "GA in 1.32.",
  [("kubernetes-pr-128247.json","2024-11-07",None,"pr_merged")],{"stage":"ga","release":"1.32"}),
]

M += [
 ("A1","alternative_proposed","decision",True,"Mechanism options",
  "Two ways to opt in: a controller-manager startup flag (cluster-wide) vs a per-StatefulSet identifier or annotation.",
  [(I55045,"2018-10-29T06","warmchang"),(I55045,"2018-10-29T07","zhangxiaoyu-zidif")],{}),
 ("A2","alternative_proposed","decision",True,"Mechanism options",
  "Handle cleanup outside core: an operator that backs up and then removes PVCs.",
  [(I55045,"2020-04-28T19","sheerun")],{}),
 ("A3","alternative_proposed","decision",True,"API shape",
  "Two independent settings: one for set deletion, one for scale-down (the eventual shipped shape).",
  [(I55045,"2020-08-21","mkjpryor-stfc")],{}),
 ("A4","alternative_proposed","decision",True,"Mechanism options",
  "Mark controller-created PVCs with an annotation so pre-created PVCs can be told apart (not adopted).",
  [(R1915,"2020-10-06","mattcary")],{}),
]

MISSING = [
 ("M01","discussion","SIG Storage meeting notes 2020-2021 (Google Doc 1_hvq3... not exportable); SIG Apps recordings not transcribed.",
  "community repo grep, gdoc export, SIG Apps notes grep"),
 ("M02","decision_revised","Offline discussion behind the 2021-02-09 mutability decision.","PR 2440 threads, SIG Apps notes Feb 2021"),
 ("M03","evidence_obtained","Customer-workload validation required for beta.","KEP revisions, issue 1847, SIG notes"),
 ("M04","review_finding","Intermediate revisions of PR 99378 (29 force-pushes) are lost; only SHAs survive.","PR timeline API"),
 ("M05","evidence_obtained","Historical testgrid/CI results; only KEP-reported numbers (2022-06-15 3/646 failures, 2022-09-21 0 failures).","GCS ci logs, testgrid"),
 ("M06","delay","Why the 1.25 beta attempt (PR 111300, July 2022) slipped before the Nov 2022 hold.","PR 111300 comments"),
]

out = []
M.sort(key=lambda m: min(find(*a)["at"] for a in m[6]))
for n, (_, moment, cls, dd, basis, summary, anchors, extra) in enumerate(M, 1):
    tid = f"T{n:02d}"
    evs = [find(*a) for a in anchors]
    first = min(e["at"] for e in evs)
    out.append(dict(id=tid, occurred_at=first, knowable_at=first, moment=moment, **{"class": cls},
                    design_dependent=dd, basis=basis, summary=summary, events=[e["id"] for e in evs], **extra))
for mid, moment, what, searched in MISSING:
    out.append(dict(id=mid, moment="missing", missing_kind=moment, summary=what, searched=searched))
(ROOT / "timeline.jsonl").write_text("".join(json.dumps(o) + "\n" for o in out))
dated = [o["occurred_at"] for o in out if "occurred_at" in o]
print(len(out), "entries; chronological:", dated == sorted(dated))

---
name: herb-kubernetes
description: Reconstruct the engineering history of a Kubernetes enhancement (KEP) into a HERB human replay, a time-indexed record of issues, KEP revisions, design alternatives, PR reviews, commits, decisions, delays, releases, and defects. Use when selecting, collecting, building, or validating a HERB case from kubernetes/enhancements and kubernetes/kubernetes history.
compatibility: Requires uv, git, gh (authenticated), curl, go, and internet access to GitHub, Google Docs, and raw.githubusercontent.com.
metadata:
  version: "0.8.0"
---

# HERB: Kubernetes human replay

Reconstruct the complete engineering history of a Kubernetes feature as a **human replay**: a time-indexed record of what the human team knew, proposed, decided, built, and learned, with the human solution and outcomes stated openly.

This skill stops at the full replay. The separate, Operator-invoked [herb-distill skill](../herb-distill/SKILL.md) prepares a solution-free brief for a matched trial. Running and comparing workflows happen outside this repo.

Leading words:

- **Fog of war**: every moment records when its information first became knowable, read from the artifact's historical version (`collect.py` fetches issue and PR body edit histories for this). Downstream consumers rebuild the team's view at any instant from this, so a wrong `knowable_at` is a defect.
- **Fidelity**: originals are the record. Labels and prose sit beside originals and point to them.

Scripts do the mechanical work. Judgment (what matters, how to classify it, what it meant) is yours. Field definitions, folders, and moment kinds are in [references/SCHEMA.md](references/SCHEMA.md). Record every friction point in `case-report.md`.

Scripts run from the skill root via `uv` (`scripts/x.py --help` for usage). `$C` below is the case directory `cases/kubernetes/<kep>/`.

## Sources

kubernetes/kubernetes, kubernetes/enhancements, kubernetes/community, kubernetes/website, plus any public source they reference (SIG meeting notes and recordings, mailing lists, testgrid, CHANGELOGs, blogs).

## Steps

### 1. Select a case

`scripts/collect.py triage <kep> ...` tabulates candidates. Pick an enhancement whose history shows most of: a documented customer or operator problem, real engineering uncertainty, alternative designs discussed, multiple contributors, design and code reviews, multiple implementation changes, observable delivery outcomes, later feedback or requirements.

**Done when** you can name the problem, the starting point, and at least one alternative design from primary sources. Otherwise pick another.

### 2. Collect the historical record

Copy `assets/case.yaml` and `assets/manifest.yaml` to `$C/`. `scripts/collect.py refs <kep> --deep` tables every PR and issue linked from the tracking issue, the KEP README, and linked issues' threads (this is how origin issues and pre-KEP fixes surface); sort them into `case.yaml` folders (unmerged PRs usually go to `experiments`). Then run `scripts/collect.py $C`.

Iterate: read what arrived, find new references, add them to `case.yaml`, re-run (existing files are skipped). `scripts/collect.py search $C` ranks follow-up candidates by feature-gate, field, and KEP mentions; keep defects, requests, and design changes about this feature. Find SIG meeting notes via each SIG's README in kubernetes/community (Google Docs go under `meeting_docs`, archived markdown under `community_files`); `scripts/collect.py meeting-dates <file> <regex>` proposes dated `meetings` entries to check and paste.

Every artifact type needs artifacts or a documented absence: the `absences` step writes a `README.md` stub in each empty folder; replace its TODO with what you searched and where.

**Done when** every artifact type in references/SCHEMA.md has artifacts or a filled-in absence note, and following references from every collected artifact yields nothing new and relevant.

### 3. Build the event log

Run `scripts/events.py $C`. It writes `sources/sources.jsonl` and `events.jsonl`. Files it cannot attribute need a `covered_by` rule in `case.yaml`.

**Done when** it runs clean and `scripts/validate.py $C` passes `sources_covered`.

### 4. Annotate the timeline

Copy `assets/moments.yaml` to `$C/moments.yaml`. Read the sources (`scripts/digest.py $C <source>` prints a PR or issue as a timestamped stream ready to copy into anchors) and record each engineering-significant moment with its anchors, `class`, `design_dependent` and `basis`, and `delay_cause` for delays. Mark every moment kind where it happened: when the problem became known; each requirement or constraint; each alternative proposed; new evidence; each decision made or revised; when implementation began; each review finding; each release to users; later feedback; each delay. Record every gap under `missing` with what was searched. Set `knowable_at` when the team learned of something later than it occurred.

Run `scripts/timeline.py $C`; it fails on any unresolved anchor or invalid field.

**Done when** `timeline.py` runs clean and `validate.py` passes `timeline_events` and `moment_kinds`.

### 5. Establish the baseline

Choose the rule for the commit representing the code before implementation began (default: last commit before the tracking issue opened), set `baseline` in `case.yaml` (build `pkg/...` packages; `cmd/...` binaries often need codegen at older commits), and run `scripts/baseline.py $C --also-before <first-implementation-PR-date>`. It writes the verified facts into `$C/baseline.yaml` and keeps hand-written keys; fill its TODOs: alternative base commits with reasons, checks not run, relevant docs at the time, parallel features, and environmental constraints.

**Done when** `validate.py` passes `baseline_verified`, or the failure is explained in `case-report.md`.

### 6. Write the narrative

From `assets/narrative.md`, write `$C/narrative.md`: the human story told openly, citing timeline IDs: problem as the effort began; design evolution with alternatives and the reasons for each decision; implementation and what review changed; delivery with every delay's cause; outcomes labelled `measured` or `inferred`.

**Done when** `validate.py` passes `narrative_cites`.

### 7. Validate and report

Run `scripts/validate.py $C`. From `assets/case-report.md`, write `$C/case-report.md`: its coverage tables with a "where searched" note per artifact type, validation results plus what the script cannot check, missing information, limitations, friction. Update `$C/manifest.yaml`.

**Done when** every check passes or each failure is explained in `case-report.md`.

## Case layout

```
cases/kubernetes/<kep>/
├── case.yaml  moments.yaml  manifest.yaml  baseline.yaml   # hand-authored
├── narrative.md  case-report.md                            # hand-authored
├── events.jsonl  timeline.jsonl                            # generated
└── sources/  (sources.jsonl + one folder per artifact type)
```

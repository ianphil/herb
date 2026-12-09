---
name: herb-kubernetes
description: Reconstruct a Kubernetes enhancement (KEP) into a HERB human replay. Use when selecting, building, or validating a HERB case from Kubernetes history.
---

# HERB: Kubernetes human replay

Reconstruct the complete engineering history of a Kubernetes feature as a **human replay**: a time-indexed record of what the human team knew, proposed, decided, built, and learned, with the human solution and outcomes stated openly.

HERB's output is the replay. Distilling it into a solution-free problem, running software factories, and comparing their work with the human team's all happen downstream, outside this repo.

Leading words:

- **Fog of war**: every entry records when its information first became knowable, read from the artifact's historical version. Downstream consumers rebuild the team's view at any instant from this, so a wrong `knowable_at` is a defect.
- **Fidelity**: originals are the record. Summaries and labels sit beside originals and point to them.

Work by hand. Record every friction point in `case-report.md`; it shapes HERB's later tooling.

## Sources

- https://github.com/kubernetes/kubernetes
- https://github.com/kubernetes/enhancements
- https://github.com/kubernetes/community
- https://github.com/kubernetes/website

Follow references to any other public source carrying engineering information (mailing lists, SIG meeting notes and recordings, testgrid, CHANGELOGs, blogs).

## Steps

### 1. Select a case

Pick an enhancement whose history shows most of: a documented customer or operator problem, real engineering uncertainty, alternative designs discussed, multiple contributors, design and code reviews, multiple implementation changes, observable delivery outcomes, later feedback or requirements.

**Done when** you can name the problem, the starting point, and at least one alternative design from primary sources. Otherwise reject the case and pick another.

### 2. Collect the historical record

Collect every artifact of each type, into the matching folder under `sources/`:

| Artifact type | Folder |
|---|---|
| Original feature requests | `requests/` |
| Enhancement tracking issues | `tracking/` |
| KEPs and their revision histories, including unmerged drafts | `proposals/` |
| SIG discussions and meeting notes | `discussions/` |
| Design proposals and alternatives | `proposals/` |
| Backlog items and dependencies (including other KEPs the feature relied on) | `backlog/` |
| Experiments and prototypes (including closed, unmerged PRs) | `experiments/` |
| Pull requests and review comments (inline *and* top-level) | `reviews/` |
| Commits and patches (per-commit, not just squashed PR diffs) | `commits/` |
| Test plans and results (testgrid, CI history) | `tests/` |
| Release notes and documentation (CHANGELOG entries, docs PRs, blogs) | `docs/` |
| Subsequent defects and enhancements | `followups/` |

Follow references recursively. Store originals verbatim with timestamp, author, source URL, and commit ID. Index every file in `sources/sources.jsonl`. If an artifact only exists in its current, edited form (e.g., an issue description), mark it `current_version_only`.

**Done when** every type has artifacts or a documented, searched-for absence (what you searched, where), and following references from every collected artifact yields nothing new and relevant.

### 3. Build the event log

Write `events.jsonl`: one line per atomic historical event: each issue or PR opened, comment, review, review comment, commit, KEP revision, merge, release, docs change. Fields: `id`, `at` (exact timestamp), `actor`, `kind`, `source` (file + locator), `url`.

**Done when** every artifact in `sources/` is represented by at least one event, and no timestamp is a placeholder.

### 4. Build the annotated timeline

Write `timeline.jsonl`: the engineering-significant moments, each pointing to the events that evidence it. Fields:

- `id`, `occurred_at`, `knowable_at`
- `moment`: one of `problem_known`, `requirement_added`, `constraint_added`, `alternative_proposed`, `evidence_obtained`, `decision_made`, `decision_revised`, `implementation_began`, `review_finding`, `released_to_users`, `feedback_received`, `delay`
- `class`: `external` (customer needs, environment, independent facts), `decision`, `evidence`, or `outcome`
- `design_dependent`: `true`/`false`, plus `basis`: one line on why. (Example: a review finds a race condition inherent to the chosen mechanism → `true`.)
- `delay_cause` for `delay` moments: `engineering`, `review_bandwidth`, `release_process`, or `unknown`
- `summary`, `events`: list of event IDs

Every moment kind must be marked where it happened: when the problem became known; when each requirement or constraint became known; when alternatives were proposed; when new evidence arrived; when decisions were made or revised; when implementation began; when reviewers identified problems; when the feature reached users at each stage; when later feedback arrived. Record every gap as a `missing` entry with what was searched.

**Done when** every moment kind is present or has a `missing` entry, and every timeline entry cites events.

### 5. Establish the baseline

Identify the commit representing the code before implementation began. Write `baseline.yaml`: repositories and commits, how to fetch, build and test instructions, dependency and toolchain versions, relevant existing docs at that time, environmental constraints, verification results.

**Done when** you have checked out that commit and built it, run its relevant tests, and recorded the results (or exactly why each fails).

### 6. Write the narrative

Write `narrative.md`, the human story told openly and citing timeline IDs:

- **Problem**: as it stood when the effort began.
- **Design evolution**: each proposal, the alternatives considered, and why each decision was made or revised.
- **Implementation**: decomposition into PRs, review findings and what they changed.
- **Delivery**: dates per stage and the causes of every delay.
- **Outcomes**: shipped behavior, defects after release, feedback, later changes. Each is labelled `measured` or `inferred`.

**Done when** every `decision_*`, `review_finding`, `released_to_users`, and `delay` moment appears in the narrative.

### 7. Validate and report

Check each:

- Baseline builds and its tests run.
- Every source is indexed; every event cites a source; every timeline entry cites events.
- `events.jsonl` and `timeline.jsonl` are chronological.
- `knowable_at` uses historical versions; `current_version_only` artifacts are flagged where used.
- Every artifact type and moment kind is covered or has a documented absence.
- Narrative claims cite timeline IDs.

Write `case-report.md`: coverage table (artifact types × status), validation results, missing information, limitations, friction.

**Done when** all checks pass or each failure is in `case-report.md`.

## Case layout

```
cases/kubernetes/<kep-id>/
├── manifest.yaml        # case ID, KEP, SIGs, boundary dates, repos and key commits
├── baseline.yaml
├── events.jsonl         # atomic log
├── timeline.jsonl       # annotated moments
├── narrative.md
├── case-report.md
└── sources/
    ├── sources.jsonl
    ├── requests/  tracking/  proposals/  discussions/  backlog/  experiments/
    └── reviews/   commits/   tests/      docs/         followups/
```

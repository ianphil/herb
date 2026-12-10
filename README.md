# HERB: Historical Engineering Replay Benchmark

HERB reconstructs the engineering history of real software features into **human replays**: time-indexed, source-backed records of what a human team knew, proposed, decided, built, and learned.

A replay is the historical reference. For a matched 3x vs. SSSF trial, [`herb-distill`](.agents/skills/herb-distill/SKILL.md) distills one case into a solution-free brief for both builders and private evaluator and Operator run records. Trial packets go under `~/src/herb-trials/` by default, outside Git. Share only the brief with builders. Running the trial and comparing results happen downstream.

## Collect a replay

[`.agents/skills/herb-kubernetes`](.agents/skills/herb-kubernetes/SKILL.md) is an [Agent Skill](https://agentskills.io/specification) that reconstructs a Kubernetes Enhancement Proposal (KEP) into a replay. An agent follows its seven steps; scripts do the mechanical work and the agent supplies judgment.

| Step | Mechanical (script) | Judgment (agent) |
|---|---|---|
| 1. Select | `collect.py triage`: candidate table | Is the history rich enough? |
| 2. Collect | `collect.py refs` lists the tracking issue's links; `collect.py`: issues, PRs, inline reviews, force-push history, per-commit patches, KEP revisions and unmerged drafts, CHANGELOG extracts, SIG meeting notes, test snapshots | Which references to follow; pruning ranked `collect.py search` hits; confirming `meeting-dates` suggestions |
| 3. Event log | `events.py`: atomic, chronological event log | (none) |
| 4. Timeline | `digest.py` prints a PR or issue as a readable timeline; `timeline.py` resolves and checks annotations | Which moments matter; their classification |
| 5. Baseline | `baseline.py`: finds, fetches, builds and tests the starting commit | Which rule defines "before implementation" |
| 6. Narrative | (none) | The human story, citing the timeline |
| 7. Validate | `validate.py`: 7 structural checks plus coverage tables | Limitations and friction |

Leading principles:

- **Fog of war:** every moment records when it became knowable, read from the artifact's historical version.
- **Fidelity:** originals are the record; labels and prose point to them.

### Requirements

`uv`, `git`, `gh` (authenticated), `curl`, `go`, and network access to GitHub, Google Docs and raw.githubusercontent.com. Scripts declare their own Python dependencies and run with `uv`:

```bash
S=.agents/skills/herb-kubernetes/scripts
$S/collect.py triage 1287 3329           # compare candidates
mkdir -p cases/kubernetes/<kep>
cp .agents/skills/herb-kubernetes/assets/{case,moments,manifest}.yaml cases/kubernetes/<kep>/
$S/collect.py refs <kep>                  # links from the tracking issue
$S/collect.py cases/kubernetes/<kep>      # iterate: edit case.yaml, re-run
$S/events.py cases/kubernetes/<kep>
$S/digest.py cases/kubernetes/<kep> <pr>  # read while annotating moments.yaml
$S/timeline.py cases/kubernetes/<kep>
$S/baseline.py cases/kubernetes/<kep>
$S/validate.py cases/kubernetes/<kep>
```

Every script supports `--help`.

## Output: a replay case

```
cases/kubernetes/<kep>/
├── case.yaml        # collection inputs (hand)
├── moments.yaml     # timeline annotations (hand)
├── manifest.yaml    # identity, boundary dates, key commits (hand)
├── baseline.yaml    # starting commit, toolchain, build/test verification
├── sources/         # original artifacts, one folder per artifact type
│   └── sources.jsonl
├── events.jsonl     # every atomic event (generated)
├── timeline.jsonl   # annotated moments (generated)
├── narrative.md     # the human story, told openly
└── case-report.md   # coverage, validation, gaps, limitations, friction
```

### Sources

Raw artifacts are stored verbatim with authors, timestamps, URLs and commit IDs. Each type has its own folder: `requests`, `tracking`, `proposals`, `discussions`, `backlog`, `experiments`, `reviews`, `commits`, `tests`, `docs` and `followups`. A folder with nothing in it holds a note saying what was searched. Content that exists only in its latest edited form (such as issue bodies) is flagged.

### Event log (`events.jsonl`)

One line per atomic action, sorted by time:

- issues and PRs opened, merged or closed
- comments, reviews and inline review comments
- commits and force-pushes
- KEP revisions
- dated meeting-agenda items.

Bot activity is flagged.

### Timeline (`timeline.jsonl`)

The engineering-significant moments, each linked to the events that support it:

```json
{"id": "T21", "occurred_at": "...", "knowable_at": "...",
 "moment": "review_finding", "class": "evidence",
 "design_dependent": true, "basis": "Arises from the chosen mechanism",
 "summary": "...", "events": ["EV00201", "EV00244"]}
```

- **`moment`** is one of: problem known, requirement or constraint added, alternative proposed, evidence obtained, decision made or revised, implementation began, review finding, released to users, feedback received, delay. A delay also records its cause: engineering, review bandwidth, release process or unknown.
- **`class`** is external input, decision, evidence or outcome.
- **`design_dependent`** marks items that exist only because of the human team's particular design. Downstream distillation uses it to avoid holding other teams to problems their designs wouldn't have.
- **Gaps** are explicit `missing` entries, each recording what was searched.

### Narrative and report

- **`narrative.md`:** the problem as it stood when work began, how the design evolved and why, what review changed, delivery dates with delay causes, and outcomes and defects labelled measured or inferred.
- **`case-report.md`:** artifact and moment coverage, validation results, missing information, limitations of the reconstruction, and friction notes that feed back into HERB's tooling.

Full field definitions are in [`references/SCHEMA.md`](.agents/skills/herb-kubernetes/references/SCHEMA.md).

## Scope

HERB **does** produce and validate human replays and, on request, distill them for a matched trial.

HERB **does not** run engineering workflows, implement features, or score the trial.

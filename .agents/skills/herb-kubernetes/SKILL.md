---
name: herb-kubernetes
description: Reconstruct a Kubernetes enhancement (KEP) into a replayable HERB case. Use when selecting, building, or validating a HERB case from Kubernetes history.
---

# HERB: Kubernetes case reconstruction

Reconstruct a Kubernetes feature's engineering history into a **replay**: a dataset that lets any engineering method solve the same problem under the same historical conditions, then be compared with the original human team.

This skill's output is the dataset. Running methods (3x, SSSF), implementing the feature, and evaluating implementations belong to other skills.

Two leading words govern the whole job:

- **Fog of war**: a replay team sees only what the human team knew at that moment. Every artifact is read at its historical version, and information reaches the team only through events.
- **Leak**: any replay input that discloses the human solution, or future information. A leak invalidates the case.

Work by hand. This is the first pass; record every friction point in `case-report.md` so it can shape HERB's later scripts and schemas.

## Sources

- https://github.com/kubernetes/kubernetes
- https://github.com/kubernetes/enhancements
- https://github.com/kubernetes/community
- https://github.com/kubernetes/website

Follow references to any other public source carrying engineering information.

## Steps

### 1. Select a case

Pick an enhancement whose history shows most of: a documented customer or operator problem, real engineering uncertainty, alternative designs discussed, multiple contributors, design and code reviews, multiple implementation changes, observable delivery outcomes, later feedback or requirements.

**Done when** you can name the problem, the starting point, and at least one alternative design from primary sources. If you cannot, reject the case and pick another.

### 2. Collect the historical record

Gather every artifact: feature requests, tracking issues, KEPs and their revision history, SIG discussions and meeting notes, design proposals, backlog items and dependencies, experiments and prototypes, PRs and review comments, commits, test plans and results, release notes and docs, later defects and enhancements.

Follow references recursively. Store originals verbatim with timestamp, author, source URL, and commit ID; summaries sit beside originals, never in place of them.

**Done when** following references from every collected artifact yields nothing new and relevant.

### 3. Reconstruct the timeline

Order artifacts chronologically and mark when: the problem became known; each requirement or constraint appeared; alternatives were proposed; new evidence arrived; decisions were made or revised; implementation began; reviewers found problems; the feature reached users; later feedback arrived.

Use each artifact's historical version (fog of war). Record every gap as an explicit `missing` entry.

**Done when** every collected artifact has a place on the timeline and every gap is a `missing` entry.

### 4. Establish initial conditions

Identify the commit representing the code before implementation began. Record repositories and commits, build and test instructions, dependency and toolchain versions, relevant existing docs, environmental constraints, and what was known at the start.

**Done when** you have checked out that commit and built it (or recorded exactly why it fails).

### 5. Separate the problem from the solution

Classify every timeline item:

| Class | Contents | Goes to |
|---|---|---|
| External information | customer needs, business requirements, environmental constraints, independent facts | `replay/` |
| Engineering decisions | designs, alternatives, plans, backlog decomposition, technical choices | `reference/` |
| Engineering evidence | experiments, observations, test results, review findings | `replay/` only if design-independent, else `reference/` |
| Outcomes | delivered software, measured behavior, feedback, later changes | `reference/`, and `evaluation/` when design-independent |

The hard call is design-dependence: was this an independent input, or a consequence of the human team's design? Example: a review finds a race condition. A team choosing a design without that race should never be asked to fix it, so the finding stays in `reference/`. Replays must leave room for a fundamentally different solution.

**Done when** every item has a class, and every item routed to `replay/` has a one-line justification of why it is design-independent.

### 6. Construct the replay

Write `problem.md` from information available at the start only. Then write each later item of external information as an event: ID, historical timestamp, information released, source references, release condition. Use milestones or explicit conditions when elapsed time is a poor trigger.

**Done when** every `replay/`-routed item is in `problem.md`, `constraints.md`, or exactly one event.

### 7. Construct the evaluation

Define criteria that decide whether *any* implementation solves the original problem: functional behavior, customer and operator scenarios, compatibility, performance, reliability, security, operations, and later requirements. Recover historical tests and benchmarks. Require the original implementation only where it was itself an explicit requirement. Label each outcome `measured` or `inferred`.

**Done when** each criterion cites its source and could be met by a design different from the human one.

### 8. Produce the case

```
cases/kubernetes/<kep-id>/
├── manifest.yaml          # case ID, historical boundaries, repos, commits, events, criteria
├── history/
│   ├── sources.jsonl
│   ├── timeline.jsonl
│   ├── discussions/
│   ├── proposals/
│   ├── backlog/
│   ├── experiments/
│   ├── reviews/
│   └── commits/
├── replay/
│   ├── environment.yaml
│   ├── problem.md
│   ├── constraints.md
│   └── events.jsonl
├── evaluation/
│   ├── criteria.md
│   ├── tests/
│   └── benchmarks/
├── reference/
│   ├── decisions.md
│   ├── delivery.md
│   └── outcomes.md
└── case-report.md         # problem, evidence, missing information, limitations, friction
```

**Done when** every file exists and is populated or marks itself as empty with a reason.

### 9. Validate

Check each, and report any failure as a condition blocking a valid replay:

- Initial repository state builds from recorded instructions.
- Every artifact traces to a source.
- Events are chronological.
- No leak: replay inputs hold no future information and no human design.
- Evaluation criteria admit alternative designs.
- Reference outcomes cite evidence.
- Every gap is documented.

**Done when** all checks pass, or each failure is written into `case-report.md`. The case is complete when an independent team could rebuild the environment, receive the problem and events, build its own solution, and be judged by the criteria, with the human history intact for comparison.

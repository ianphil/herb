---
name: herb-distill
description: Distill one HERB case into two files for a matched 3x vs. SSSF trial, a solution-free brief for both builders and a private evaluator record. Use only when the Operator explicitly asks to distill a named HERB case; never while collecting or validating replays.
compatibility: Requires a completed herb-kubernetes case (cases/kubernetes/<kep>/). Reads case files only.
metadata:
  version: "0.9.0"
  invocation: operator-only
---

# Distill a HERB case

**Same problem, not the same solution.** Read one case's files and write two Markdown files from the templates in `assets/`:

- **`brief.md`**: solution-free, but complete enough to solve from. It gives both builders everything the human team knew at the time: the problem, the constraints they faced, and the starting code. It leaves out how the humans solved it.
- **`evaluator.md`**: private. It records where each brief claim came from, what was withheld, how to judge results, and the human reference.

Work only from the case files: `manifest.yaml`, `baseline.yaml`, `timeline.jsonl`, `events.jsonl`, `narrative.md`, `case-report.md` and `sources/`. Field meanings are in the [replay schema](../herb-kubernetes/references/SCHEMA.md). Use a neutral case ID (for example `P-07`) in the brief and in file paths, never the KEP number. Running the trial is out of scope.

## 1. Pick the cutoff and base commit

Choose an exclusive UTC cutoff: the point in history the builders start from. Everything dated before it is what the team knew; everything after is the human team's future. Pick the moment the problem and its constraints were known, before the human design direction appeared. A good default is just before the first public proposal of the approach the humans took. Only material dated strictly before the cutoff is knowable.

Take the base commit hash from `baseline.yaml` (`base_commit` or an entry in `alternative_bases`). It must be dated before the cutoff. If none qualifies, stop and ask for one to be added to the case.

**Done when** the cutoff timestamp and base hash are chosen, each with its source.

## 2. Sort what builders may know

Include a fact only if it passes both tests:

1. **Knowable before the cutoff.** The exact text is dated before it. Date issue and PR body text from its edit history (`*-edits.json`), not from the issue's creation date. When a timeline moment spans the cutoff, cite the individual events instead.
2. **Independent of the human design.** Keep everything a builder needs to solve it: needs, observable failures, stakeholder positions, existing behavior and contracts, compatibility and API rules, safety concerns, and environmental limits, phrased as outcomes. Withhold the human's proposals, chosen design, API or field names, review findings and later outcomes.

Err toward completeness on constraints. A brief missing a constraint the humans knew is an unfair problem, not a blinder one.

Sometimes the trial needs a requirement that history only stated after the cutoff. Include it, and mark it **study-defined** in `evaluator.md` with its pre-cutoff justification.

**Done when** every brief claim has a dated event ID, and everything withheld is listed with its reason.

## 3. Write the two files

**`brief.md`** uses the headings Problem, Deliverable, Success criteria (mandatory, preferences, open decisions) and Starting point. Three rules:
- **Describe current behavior exactly.** Give each rule's full conditions and its scope, and keep related concepts apart.
- **Rule out known bypasses by stating the property the result must keep.** Don't name the workaround.
- **Keep the criteria consistent.** No open decision may be settled by a mandatory criterion.

**`evaluator.md`** uses the headings Cutoff and base, Claim ledger, Withheld, Judging criteria, Human reference and Contamination risks. In Judging criteria, give each brief criterion an observable pass/fail condition at the same strength as the brief. Judge behavior, not the human mechanism. Include one condition that an allow-everything result fails and one that a block-everything result fails. Human reference lists timeline IDs for later comparison; it is not an answer key.

**Done when** a builder could solve the problem from the brief alone, the brief contains none of the human's names, numbers or design, and every brief criterion has a matching judging condition.

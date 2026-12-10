---
name: herb-distill
description: Distill one HERB case into a shared builder brief, a private evaluator record, and a private Operator run record for a matched 3x vs. SSSF trial. Use only when the Operator explicitly asks to distill a named case.
compatibility: Requires a completed herb-kubernetes case (cases/kubernetes/<kep>/). Documents only.
metadata:
  version: "0.10.0"
  invocation: operator-only
---

# Distill a HERB case

**Same problem, not the same solution.** Read one case and write three files from the templates below. Use a neutral case ID (for example `P-07`) in builder-visible text and paths. Default to `~/src/herb-trials/` for durable packet storage outside the repos. Create the root and private Operator directory with owner-only access. Use a different durable root only if the Operator requests one. Paths relative to the root:

- `builders/<id>/brief.md`: the only packet file both builders receive, byte-identical.
- `operator/<id>/evaluator.md` and `operator/<id>/run-record.md`: private; keep evaluator evidence here and out of Git. Hand builders only a copy of the brief, never the trial root. Separate folders and owner-only permissions do not isolate builders running as the same user.

Use `manifest.yaml`, `baseline.yaml`, `timeline.jsonl`, `events.jsonl`, `narrative.md`, `case-report.md` and `sources/` as case evidence. See the [replay schema](../herb-kubernetes/references/SCHEMA.md) for field meanings. Leave the replay unchanged. Do not stage the seed, run the harness, or launch either workflow.

## 1. Pick the cutoff and base commit

Choose an exclusive UTC cutoff when the problem and its constraints were actionable, before the human design direction appeared. A good default is just before the first public proposal of that approach. Only material shown to have been available strictly before the cutoff is eligible.

Take the base commit hash from `baseline.yaml` (`base_commit` or an entry in `alternative_bases`). It must be dated before the cutoff. If none qualifies, stop and ask for one to be added to the case.

**Done when** the cutoff timestamp and base hash are chosen, each with its source.

## 2. Sort what builders may know

Include a fact only if it passes both tests:

1. **Knowable before the cutoff.** The exact text is dated before it. Date issue and PR body text from its edit history (`*-edits.json`), not from the issue's creation date. When a timeline moment spans the cutoff, cite the individual events instead.
2. **Independent of the human design.** Keep everything a builder needs to solve it: needs, observable failures, stakeholder positions, existing behavior and contracts, compatibility and API rules, safety concerns, and environmental limits, phrased as outcomes. Withhold the human's proposals, chosen design, API or field names, review findings and later outcomes.

Err toward completeness on constraints. A brief missing a constraint the humans knew is an unfair problem, not a blinder one.

If the trial needs a requirement not established at kickoff, mark it **study-defined** in the evaluator record. Give the pre-cutoff justification or the study rationale, and mark approval pending.

**Done when** every historical claim has a dated event or exact versioned source, and each excluded item considered for the brief has a reason.

## 3. Write the packet

**[Brief](assets/brief.md):** State the problem, committed deliverable, numbered observable criteria, and starting point. Describe baseline behavior with its conditions and scope. Rule out bypasses by stating the property the result must preserve, without naming the workaround. Keep open decisions consistent with mandatory criteria. Keep workflow setup, held-out checks, and the human solution out.

**[Evaluator](assets/evaluator.md):** Map every mandatory criterion by number to a check with observable pass, fail, and inconclusive outcomes at the same strength as the brief. Judge behavior, not the human mechanism. Missing candidate evidence that the brief requires is a failure; a check the reviewer cannot execute because of the environment is inconclusive. Separate base controls (reproduce the problem and verify a case that should still work) from candidate-only checks. Name the reachable fixtures and expected results, including controls against trivial solutions where applicable. For compatibility claims, list the actual version or commit pairs and expected behavior; mark unresolved pairs `pending`. Reserve the human reference for after grading.

**[Run record](assets/run-record.md):** Prefill the neutral ID, base SHA, and SHA-256 of the exact draft brief. Mark unknown decisions and unverified preflight items `pending`. Leave run results unfilled. Keep matching rules and launch logistics here rather than in the brief.

**Done when** all three files exist, one solution-free brief can be shared verbatim with both builders, and each mandatory criterion has a matching evaluator check.

## 4. Hand off for review

Check builder-visible content and paths for solution clues, including upstream issue or PR identifiers, links, and filenames. Record residual risks privately. Report paths and pending items as **ready for Operator review**, not ready to launch.

**Done when** the handoff identifies every unresolved check. Only the Operator freezes the packet for launch after approving the brief, rubric and study-defined requirements and verifying the seeds, isolation, matched environments and evaluator harness.

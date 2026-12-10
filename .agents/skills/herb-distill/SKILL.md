---
name: herb-distill
description: Distill one HERB human replay into a shared, solution-free brief and a private evaluator record for a matched 3x vs. SSSF trial. Use only when the Operator explicitly asks to distill a named HERB case for a trial; never invoke it while collecting or validating replays.
compatibility: Requires a completed herb-kubernetes case (cases/kubernetes/<kep>/), git, and go to verify the base checkout.
metadata:
  version: "0.6.0"
  invocation: operator-only
---

# Distill a HERB case

**Same problem, not the same solution.** Prepare one explicitly chosen case at a time. Work as curator: you may see the full replay; the builders must not. Produce two Markdown files under separate access roots at destinations agreed with the Operator. Leave the replay unchanged. Stop at handoff; this skill does not launch or grade runs.

- **`brief.md`** — the only distillation document both workflows receive. Any supporting material must be vetted to the same standard and available to both.
- **`evaluator.md`** — private provenance, exclusions, review protocol, and human reference. Keep it, the full replay, and any held-out checks outside both run environments.

## 1. Fix the starting point

Read the selected case’s manifest, baseline, case report, and [replay schema](../herb-kubernetes/references/SCHEMA.md). Use the timeline, events, and original artifacts to establish when the problem was actionable. Pick a UTC kickoff cutoff before the human solution was adopted or implemented, with enough contemporary evidence to state the need. Record the rule, timestamp, and supporting events in `evaluator.md`.

Verify the recorded base SHA and toolchain against the baseline checks, and check the tree and history for pre-KEP fixes or prototypes that already solve part of the task. Use a base available at the cutoff. If the recorded base leaks the solution, choose and verify a justified earlier base that still supports the same task, or mark the case blocked. Record build and test commands, expected baseline failures, and checks not run. A passing build alone is not evidence of a clean starting point.

**Done when:** there is one supported cutoff and one verified, usable base for both workflows, or a documented blocker. Do not advance a blocked case.

## 2. Decide what each team may know

For every candidate fact, apply both tests independently:

1. **Knowable at kickoff:** the exact claim is supported by an artifact version accessible by the cutoff. Use `knowable_at` as a lead, not proof. If a claim depends on multiple facts, all must be knowable by then. An issue’s creation date does not date text in its current, edited body. When timing is ambiguous, withhold the claim unless another dated source supports it.
2. **Independent of the human design:** the fact still matters under another plausible design. Keep customer needs, required observable behavior, pre-existing contracts, and environmental constraints. Phrase them as outcomes, not mechanisms. Hold back human alternatives, chosen APIs or fields unless already required, implementation and review artifacts, design-specific findings, and later feedback or outcomes. A baseline limitation can be included if established independently at kickoff.

In `evaluator.md`, map each brief claim to a timeline or event ID and an exact source version and locator. Record withheld or uncertain material and the reason. Default to a static kickoff brief. If the study needs later external evidence, plan it privately before either run: release the same vetted text at the same predeclared milestone for both workflows. Keep any clarification factual, log it, and say when the record cannot answer. Never relay one workflow’s discovery, design, or output to the other.

**Done when:** each historical claim has a dated source and a reason it belongs, and unavailable evidence is not silently promoted into a requirement.

## 3. Write the shared brief and private review plan

Use these headings in `brief.md`:

- **Problem:** who is affected, what they are trying to do, and what fails today.
- **Deliverable:** what should be runnable or reviewable at handoff, stated without an implementation plan.
- **Success criteria:** numbered, observable user-facing behaviors and required regressions to avoid. Separate mandatory constraints from preferences and open decisions.
- **Starting checkout and evidence:** exact base SHA, toolchain and verification commands, known baseline limitations, and identical vetted inputs and access for both runs. Use a neutral case ID; keep upstream links or identifiers out if they lead to the answer. Preserve technical terms needed to do the work.

Use these headings in `evaluator.md`:

- **Cutoff and baseline:** rule, source evidence, base SHA, verification, gaps, and any departure from the HERB baseline.
- **Claim ledger:** brief claim or criterion → moment/event → source version and locator, with rationale for inclusion. List exclusions and planned evidence releases separately.
- **Review protocol:** for each criterion, a workflow-neutral task or check and explicit pass, fail, and inconclusive conditions. Label any study-defined delivery or evaluation rule separately from historical requirements. Keep held-out checks private; never require a match to the human patch. Cover observable quality separately from elapsed time, interventions, and spend. Agree on the same revision opportunity before either run and grade first and final candidates separately.
- **Human reference:** timeline IDs for discoveries, trade-offs, delivery, delays, and subsequent outcomes; distinguish measured from inferred. Use it to explain similarities and differences after grading, not as an answer key or randomized third arm.

**Done when:** the same brief can be handed verbatim to either workflow and every criterion can be assessed without requiring a particular implementation.

## 4. Check for leakage and freeze

Review all builder-visible material as a fresh participant, including filenames, links, checked-out code and Git history, attachments, search access, and any mounted folders or shared memory. Keep a controlled checkout that cannot browse later refs or either workflow’s work. Public history and model prior knowledge may still reveal the solution; record that limit rather than claiming perfect blinding. If a concrete leakage path cannot be removed without changing the task, ask the Operator whether to block the case or record an explicit design limitation before proceeding.

Have the Operator approve the cutoff, brief, baseline and private review protocol before either run. Record the brief revision or hash and base SHA in the private record. Hand off only the frozen brief, baseline and vetted evidence to both workflows. Do not silently revise the assignment after a run begins.

**Done when:** there is one approved packet for both workflows, a separate evaluator record, and an explicit account of contamination risks or blockers. Repeat from scratch for the next selected case.

*Method reference:* Wohlin et al., *Experimentation in Software Engineering* (2012), ch. 8, §8.8.3, on defining outcomes before translating them into measures. For running and comparing the trials, use 3x’s `docs/compare-runs.md` downstream.

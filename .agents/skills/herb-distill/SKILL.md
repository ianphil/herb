---
name: herb-distill
description: Distill one HERB human replay into a trial packet for a matched 3x vs. SSSF comparison — a shared, solution-free brief, a private evaluator record, a run-record template, and a seed-repo spec. Use only when the Operator explicitly asks to distill a named HERB case for a trial; never invoke it while collecting or validating replays.
compatibility: Requires a completed herb-kubernetes case (cases/kubernetes/<kep>/), git, and go to verify the base checkout.
metadata:
  version: "0.8.0"
  invocation: operator-only
---

# Distill a HERB case

**Same problem, not the same solution.** Prepare one explicitly chosen case at a time. Work as curator: you may see the full replay; the builders must not. Leave the replay unchanged. Stop at an Operator-approved packet; this skill writes documents and a seed spec — it does not run the evaluator harness, launch either workflow, or grade.

The packet, from the templates in `assets/`:

- **`brief.md`** — the only distillation document both workflows receive, byte-identical. Problem input only: no launch instructions, workflow steps, or study logistics.
- **`evaluator.md`** — private: cutoff and baseline, claim ledger, exclusions, review protocol, human reference, contamination risks.
- **`run-record.md`** — private Operator log for the trial, frozen fields filled at approval, per-arm fields filled during and after runs.
- **Seed spec** — in `evaluator.md`: how to stage each workflow's starting repo.

Store builder-visible and private material under separate access roots outside every repo, at Operator-agreed paths with neutral names (a case ID like `P-07`, never the KEP number). A sibling folder a builder can read is not separate.

## 1. Fix the starting point

Read the selected case's manifest, baseline, case report, and [replay schema](../herb-kubernetes/references/SCHEMA.md). Use the timeline, events, and original artifacts to establish when the problem was actionable. Pick a UTC kickoff cutoff before the human solution was adopted or implemented, with enough contemporary evidence to state the need. The cutoff is **exclusive**: only material dated strictly before it is knowable. A good default is just before the first public proposal of the design direction the humans took. Record the rule, timestamp, and supporting event IDs in `evaluator.md`.

Use a base commit from before the cutoff. The replay's `baseline.yaml` commit is often later (it marks when the tracking issue opened); if so, choose the last default-branch commit before the cutoff (`scripts/baseline.py --commit` / `--also-before` in herb-kubernetes help), verify it, and record the departure. Check the tree and history for pre-KEP fixes or prototypes: partial fixes already merged are starting state and belong in the brief; anything that solves the task means an earlier base or a blocked case. Grep the base for the human solution's symbols. A passing build alone is not evidence of a clean starting point.

Specify the **seed** for each workflow: a fresh local repository whose `main` points at the base SHA, one commit of history, and no remote. Each workflow gets its own copy; after staging, verify SHA, branch, and absence of any remote. A shallow clone of upstream is not a seed — it keeps `origin` and lets tools fetch later refs.

Pin the **run environment** both workflows will use — toolchain version, OS/architecture, flags such as `GOFLAGS=-mod=vendor GOTOOLCHAIN=local`, and provisioned dependencies — and record the smoke-test commands that must pass in each environment before a run. Historical toolchain versions (go.mod, build image) are context, not setup. Name the required test suites (unit, integration) and which are expected to pass at the base; record checks not run.

**Done when:** there is one exclusive cutoff, one verified base before it with a seed spec and pinned environment, or a documented blocker. Do not advance a blocked case.

## 2. Decide what each team may know

For every candidate fact, apply both tests independently:

1. **Knowable at kickoff:** the exact claim is supported by an artifact version dated before the cutoff. Use `knowable_at` as a lead, not proof. If a claim depends on multiple facts, all must be knowable by then. Date text in an issue or PR body from its version history (`<stem>-edits.json`, `body_edited` events), not from the issue's creation date. When timing is ambiguous, withhold the claim unless another dated source supports it.
2. **Independent of the human design:** the fact still matters under another plausible design. Keep customer needs, required observable behavior, pre-existing contracts, and environmental constraints. Phrase them as outcomes, not mechanisms. Hold back human alternatives, chosen APIs or fields unless already required, implementation and review artifacts, design-specific findings, and later feedback or outcomes. A baseline limitation can be included if established independently at kickoff.

Cite **events**, not moments, in the claim ledger whenever a moment's anchors straddle the cutoff — a moment can mix a pre-cutoff observation with a post-cutoff argument.

When the study needs a requirement the historical record only made explicit after the cutoff (for example, "no behavior change without opt-in" for a GA API), include it as a **study-defined requirement**: label it so in `evaluator.md`, justify it from pre-cutoff facts, and get Operator approval. Never present it as historical.

Record withheld or uncertain material and the reason. Default to a static kickoff brief. If the study needs later external evidence, plan it privately before either run: release the same vetted text at the same predeclared milestone for both workflows. Keep any clarification factual, log it in the run record, and say when the record cannot answer. Never relay one workflow's discovery, design, or output to the other.

**Done when:** each historical claim has a dated source and a reason it belongs, study-defined requirements are labeled and justified, and unavailable evidence is not silently promoted into a requirement.

## 3. Write the brief and evaluator record

Fill `assets/brief.md`:

- **Problem:** who is affected, what they are trying to do, and what fails today, including competing stakeholder needs.
- **Deliverable:** a committed candidate SHA on the seed's `main` (or a branch from it), tests, and a short operator-facing note: approach, how to opt in or use it, compatibility, and steps to try it. Patches are exports, not the deliverable. No upstream PR.
- **Success criteria:** numbered, observable behaviors and regressions to avoid, split into mandatory, preferences, and open decisions. Make them consistent: no open decision may be settled by a mandatory criterion, and qualify criteria so they agree with existing exemptions (e.g. "when otherwise subject to the budget"). Describe current behavior exactly, including every condition of special cases.
- **Starting checkout and environment:** neutral case ID, base SHA, pinned run environment, smoke-test and required test-suite commands with expected base results, known limitations, and identical vetted inputs for both runs. Label historical toolchain as context. Keep upstream links and identifiers out if they lead to the answer; preserve technical terms needed to do the work.

Fill `assets/evaluator.md`:

- **Cutoff and baseline:** rule, exclusive timestamp, event IDs, base SHA and its verification, departure from the HERB baseline, seed spec, pinned environment, checks not run.
- **Claim ledger:** brief claim or criterion → event ID (moment ID only if wholly pre-cutoff) → source file, version, and locator → rationale. Study-defined requirements, exclusions, and planned evidence releases listed separately.
- **Review protocol:** for each criterion, a workflow-neutral check with explicit pass, fail, and inconclusive conditions. Score behavior, not the historical mechanism: never require a particular field, flag, or implementation technique, and phrase outcomes (e.g. "eviction succeeds and the pod is deleted", not a status code). Include controls that a trivial solution fails (e.g. a protected case with positive allowance, so "block everything" cannot pass). Name version-skew and rollout combinations and the outcome expected for each. Use the candidate's own note for usage; if a reviewer cannot follow it, that is a deliverable failure, while an unavailable test environment is inconclusive. Record that the harness must reproduce the base behavior before any trial (status: pending until done). A non-builder reviewer grades fresh checkouts of the first review-ready and final SHAs, blind to workflow where practical, and distinguishes observed, reproduced, and skipped checks. Label study rules (one equal revision opportunity, separate first/final grades) apart from historical requirements. Keep observable quality separate from elapsed time, interventions, and spend.
- **Human reference:** timeline IDs for discoveries, trade-offs, delivery, delays, and outcomes; measured vs. inferred. For explaining differences after grading — not an answer key or third arm.
- **Contamination risks:** public history, this public HERB repo, model prior knowledge, paths, Git state; the verbatim human identifiers to watch for in transcripts.

**Done when:** the brief can be handed verbatim to either workflow, every criterion can be assessed without a particular implementation, and the protocol cannot be passed by a trivial or over-blocking solution.

## 4. Check for leakage and freeze

Review all builder-visible material as a fresh participant: filenames and parent paths, links, checked-out code and Git history and remotes, attachments, search and network access, mounted folders, shared memory or session state. Builders get isolated filesystems and sessions, no upstream or web access, and only the services the workflow needs. Public history and model prior knowledge may still reveal the solution; record that limit rather than claiming perfect blinding. If a concrete leakage path cannot be removed without changing the task, ask the Operator whether to block the case or record an explicit limitation.

Fill the frozen section of `assets/run-record.md`: brief hash, base SHA, seed verification, pinned environment, workflow revisions, model IDs and provider routes by equivalent role, tool and access limits, decision limits and revision rules. Have the Operator approve the cutoff, brief, seed and environment, review protocol, and any study-defined requirements. Hand off only the frozen brief and seed to each workflow. Do not silently revise the assignment after a run begins.

**Done when:** there is one approved packet, a separate evaluator record and run record, a harness-validation item that is either done or explicitly pending, and an explicit account of contamination risks or blockers. Repeat from scratch for the next selected case.

*Method reference:* Wohlin et al., *Experimentation in Software Engineering* (2012), ch. 8, §8.8.3, on defining outcomes before translating them into measures. For running and comparing the trials, use 3x's `docs/compare-runs.md` downstream.

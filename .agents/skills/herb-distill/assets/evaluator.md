# Evaluator: P-NN = <case_id>

PRIVATE. Keep away from builders.

## Cutoff and base
- Cutoff (exclusive): <UTC>, rule: <...>, events: <EV...>
- Base: `<hash>` from `baseline.yaml` <field>; reason for choosing it, known partial fixes, recorded verification and gaps. See `run-record.md` for launch checks.

## Claim ledger
| Brief claim | Event ID, if available | Source version and locator | Why it belongs |
|---|---|---|---|

Study-defined requirements:
| Requirement | Pre-cutoff justification or study rationale | Operator approval |
|---|---|---|
| | | pending |

## Withheld
| Item | Reason |
|---|---|

## Judging criteria
- Base controls: <fixture → expected result that reproduces the problem; fixture → expected allowed behavior>. Record harness validation in `run-record.md`.
- Candidate-only checks: <checks not meaningful on the base, such as opt-in or rollback>.
- Compatibility, if scored: <component version/commit pairs → expected outcomes for changed and unchanged behavior, or pending>.

| # | Check / fixture | Pass | Fail | Inconclusive |
|---|---|---|---|---|

Controls against trivial solutions, where applicable: allow-everything fails <#>; block-everything fails <#>.

A non-builder checks fresh first and final candidate SHAs using the same criteria and the candidate’s own instructions. Hide workflow identity where practical. Record observed, reproduced, and skipped checks separately.

## Human reference (after grading)
<!-- Timeline IDs: discoveries, trade-offs, delivery, outcomes. Distinguish measured from inferred. -->

## Contamination risks
<!-- Public history, model knowledge, human identifiers to watch for. -->

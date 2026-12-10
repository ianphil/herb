# HERB schema reference

## Case files

| File | Author | Contents |
|---|---|---|
| `case.yaml` | hand | Collection inputs: issues/PRs per folder, search keys, meeting docs and dated agenda items, `covered_by` rules, baseline spec |
| `moments.yaml` | hand | Annotated moments and missing entries (below) |
| `manifest.yaml` | hand, from `assets/manifest.yaml` | Case ID, KEP links, SIGs, boundary dates, key commits |
| `baseline.yaml` | `baseline.py` + hand | Script-owned: base commit, toolchain, fetch, `verification.{build,test}`. Hand: selection rule wording, alternative bases, `verification.not_run`, docs, parallel features, environment constraints |
| `narrative.md` | hand | Problem, design evolution, implementation, delivery, outcomes; cites `T##` |
| `case-report.md` | hand + `validate.py` tables | Coverage, validation, missing, limitations, friction |
| `sources/` | `collect.py` | Raw artifacts, one folder per artifact type |
| `sources/sources.jsonl` | `events.py` | Index of every source file |
| `events.jsonl` | `events.py` | Atomic event log |
| `timeline.jsonl` | `timeline.py` | Resolved moments |

## Artifact type → folder

| Artifact type | `sources/` folder |
|---|---|
| Original feature requests | `requests/` |
| Enhancement tracking issues | `tracking/` |
| KEPs and revision histories, including unmerged drafts | `proposals/` (`kep-revisions/`, `prN-revisions/`) |
| SIG discussions and meeting notes | `discussions/` |
| Design proposals and alternatives | `proposals/` |
| Backlog items and dependencies (incl. other KEPs relied on) | `backlog/` |
| Experiments and prototypes (incl. closed, unmerged PRs) | `experiments/` |
| PR review comments (inline `-inline.json`) and PR timelines (`-timeline.json`) | `reviews/` |
| Commits and patches (`pr-N/<sha12>.patch`, squashed `.diff`), implementation PR JSON | `commits/` |
| Test plans and results; test code snapshots `tests/<label>/` | `tests/` |
| Release notes (`changelog-<v>.txt`) and docs PRs | `docs/` |
| Subsequent defects and enhancements | `followups/` |

File stems: PRs `<repo>-pr-N.json`; issues `k8s-issue-N.json` (kubernetes/kubernetes) or `<repo>-issue-N.json`. An empty folder holds a `README.md` saying what was searched and where.

## `sources.jsonl`

`{file, type, kind, ...}`. `kind` ∈ `issue`, `pr`, `body_edits`, `review_comments`, `pr_timeline`, `patch`, `kep_revision`, `artifact`. Issues and PRs carry `number, title, url, author, created, current_version_only`. `current_version_only: ["body"]` means the JSON holds only the latest body and its history was not fetched; after `collect.py edits` it is `[]`, and edited bodies point to `body_versions: <stem>-edits.json` (GraphQL `userContentEdits`: every version's full text with `editedAt` and editor, newest first). Use these to date claims taken from a body. Artifacts without their own events carry `covered_by`.

## `events.jsonl`

`{id, at, actor, kind, source, locator, url, bot, ...}`, sorted by `(at, kind)`; `id` = `EV#####` in that order (regenerated; cite timeline IDs, not event IDs, in prose).

`kind` ∈ `issue_opened`, `issue_closed`, `pr_opened`, `pr_merged`, `pr_closed`, `comment`, `review_commented`, `review_approved`, `review_changes_requested`, `review_dismissed`, `review_comment` (inline), `commit`, `force_push`, `kep_revision`, `body_edited` (issue/PR body version; `locator` = the edits file), `meeting_agenda_item`. `precision: day` marks date-only timestamps.

## `moments.yaml`

```yaml
moments:
  - id: T17                     # stable; never renumber, append with next free ID
    moment: decision_made       # kind, below
    class: decision             # external | decision | evidence | outcome
    design_dependent: true      # is it a consequence of the human team's design?
    basis: Design               # one line: why that classification
    summary: First KEP draft: ...
    anchors:                    # each resolves to the first matching event
      - {source: enhancements-pr-1915.json, at: "2020-07-30T15:55", actor: kk-src, kind: pr_opened}
    knowable_at: "..."          # optional; defaults to earliest anchor
    delay_cause: review_bandwidth   # required for moment: delay
    # any extra keys (stage, release, note) pass through
missing:
  - {id: M01, missing_kind: discussion, summary: ..., searched: ...}
```

`missing_kind` is either a moment kind (a moment of that kind is known to exist but is not recoverable; this satisfies `validate.py moment_kinds`) or a gap kind: `discussion` (offline, Slack, unexportable notes), `recording` (meeting video), `revision` (force-pushed or edited history), `ci_history` (testgrid, GCS), `adoption` (usage, customer feedback), `delay_rationale` (why a slip happened), `validation` (customer or field validation), `other` (explain in summary).

Anchor fields: `source` = substring of event source path; `at` = timestamp prefix; `actor`, `kind` optional filters.

Anchor pitfalls:
- `kubernetes-pr-110959` also matches `kubernetes-pr-110959-inline.json`; use `kubernetes-pr-110959.json` or add `kind`/`actor`. `timeline.py` warns on ambiguous anchors.
- Copy `at` from the event (e.g. from `digest.py` output); a guessed prefix like `2025-01` fails when the merge landed later.
- Every source file whose name includes `-pr-N` carries `pr_opened`/`pr_merged`; prefer those for releases and decisions.

### Moment kinds

| Kind | Mark when |
|---|---|
| `problem_known` | the problem became known (origin issue; effort start) |
| `requirement_added` | a need or requirement became known |
| `constraint_added` | a constraint (existing semantics, convention, environment) became known |
| `alternative_proposed` | someone proposed a design option |
| `evidence_obtained` | new facts: experiments, observations, parallel features, workarounds |
| `decision_made` / `decision_revised` | a design or plan was chosen / changed |
| `implementation_began` | first code: prototypes and implementation PRs |
| `review_finding` | a reviewer identified a problem |
| `released_to_users` | each delivery stage (merge, alpha, beta, GA) |
| `feedback_received` | post-release defects, requests |
| `delay` | a slip; `delay_cause` ∈ `engineering`, `review_bandwidth`, `release_process`, `unknown` |

### Classification

- `external`: customer needs, environment, independent facts. Usually `design_dependent: false`.
- `decision`: designs, alternatives, plans, technical choices by the team.
- `evidence`: experiments, observations, test results, review findings.
- `outcome`: delivered software, measured behavior, feedback, later changes.

`design_dependent: true` when the item would not exist under a different design. Example: a review finds a race condition inherent to the chosen mechanism. Environment facts whose *relevance* depends on mechanism stay `false`; say so in `basis`.

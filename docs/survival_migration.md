# Survival Analysis Migration Log

Tracks the pivot from the balanced cited/not-cited logistic classification
pipeline to an explanatory Cox proportional-hazards design (time from
judgement to first legislative citation, right-censored). Records the *why*
behind each phase and open decisions; see each PR's diff for the *what*.

## Phase 0 - Cohort consistency fix (merged: fix/cohort-consistency)

Fixed a silent sample mismatch: `050`/`073` ran on 618 rows, `061`/`080` on
604, because only `060`'s inner join applied a text-eligibility filter.
Moved that filter to `040` (the single upstream source all four models read
from), via `src/text_eligibility.py`, so it's applied once and reported.

## Phase 1 - Citation event dates (branch: feat/citation-event-dates)

- `010_legislation_download.py` now also records each publication's own
  `dcterms:issued` date to `processed_data/010_legislation_dates.csv`.
  Verified against a live sample from repository.overheid.nl that this date
  is not present in the enriched/xml file `010` saves to `raw_data` - it
  only exists in the SRU response, so it has to be captured during `010`'s
  existing per-record loop rather than re-parsed later in `011`.
- `020_judgement_cited_download.py` now persists the ECLI -> citing
  publication_id(s) mapping (`sources` column) that was already computed in
  memory but previously discarded after the run.

## Phase 1 (continued) - Citation date computation (branch: feat/citation-event-computation)

- New `025_judgement_citation_dates.py` joins `020`'s `sources` column
  against `010`'s dates CSV and computes `first_citation_date` (the earliest
  citing publication's `issued_date`) per ECLI. Deliberately does *not*
  resolve the manual-ECLI gap below - those rows are left undated
  (`first_citation_date = null`, `n_total_sources = 0`), identifiable via
  `n_dated_sources`/`n_total_sources` for whoever picks that up next.
- Not yet done: joining this against judgement entry dates (`issued_date`
  from `021`/`033`) to produce actual `time`/`event` columns, and defining
  `STUDY_END_DATE` for censoring - that naturally belongs with the cohort
  table build (full-vs-case-cohort decision below), not this step.

## Phase 2 - Case-cohort subcohort sampling (branch: feat/case-cohort-sampling)

Resolved the full-vs-case-cohort question empirically instead of guessing:
`data.rechtspraak.nl`'s search API returns a total-result count per query
without needing to paginate (`Aantal gevonden ECLI's: N` in the Atom feed
subtitle), so a cheap single request per court (24 requests total, no bulk
scrape) gave a real population count: **~596,000 judgements** across the
target courts and 2013-2025 window, versus a few hundred citation events.
Full-text download + processing for the whole population is not a
reasonable default (hundreds of thousands of API calls, far beyond what
this pipeline currently does), so case-cohort is not just the documented
fallback - it's what "computationally feasible" concretely means here.

Asked the user for the subcohort size tradeoff (this is a statistical
power vs. compute cost call, not something to infer from the code); they
chose "medium" (3,000-5,000). Picked **4,000** as the midpoint, set as
`src/cohort_config.SUBCOHORT_SIZE` - a single shared constant rather than
duplicating it, given `DEFAULT_SEED`-style constant duplication across
scripts was already flagged as a maintainability issue in the original
audit.

- `031_judgement_not_cited_remove_overlap.py`: docstring only. Its existing
  computation (full population minus cited ECLIs) was already exactly the
  correct case-cohort subcohort sampling frame - cases are excluded from
  the random draw (rather than risking being drawn in and needing separate
  bookkeeping) because their full text already exists via `020`/`022`, and
  they're added back in at the cohort-table-build stage with their own
  case-cohort weight. Code unchanged; only the stated rationale was wrong.
- `032_judgement_not_cited_sample_random.py`: samples `SUBCOHORT_SIZE` from
  the population instead of matching the cited count 1:1. Dropped the now-
  unused `CITED_META`/polars read that only existed to compute the old
  target size.

### Open items

- **Manual-sourced ECLIs have no citation date.** ECLIs added via
  `020_judgement_manual_eclis.txt` get `sources = "manual"`, which has no
  `publication_id` to look up in `010_legislation_dates.csv`, so no citation
  date can be computed for them (`025`'s output flags these with
  `n_total_sources = 0`). Deferred - needs a decision (exclude from the
  survival cohort? date them by hand?) before the cohort table is
  finalized.
- **Cohort table build not yet done.** Need to join the subcohort (`032`-
  `034`) and cited (`020`-`022`, `025`) data into one table, compute
  `time`/`event` columns against `STUDY_END_DATE`
  (`src/cohort_config.STUDY_END_DATE`, currently `2025-12-31` - matches the
  window already used by `010`/`030`'s queries, not a new decision), and
  compute Barlow case-cohort weights (weight = 1 for all citation events;
  weight = 1 / sampling_fraction for subcohort non-events, where
  `sampling_fraction = SUBCOHORT_SIZE / len(031's cleaned population)`).
  This is the next phase.

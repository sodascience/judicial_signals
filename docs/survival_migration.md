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

### Open items

- **Manual-sourced ECLIs have no citation date.** ECLIs added via
  `020_judgement_manual_eclis.txt` get `sources = "manual"`, which has no
  `publication_id` to look up in `010_legislation_dates.csv`, so no citation
  date can be computed for them (`025`'s output flags these with
  `n_total_sources = 0`). Deferred - needs a decision (exclude from the
  survival cohort? date them by hand?) before the cohort table is
  finalized.
- **Full cohort vs case-cohort design** (see original audit) is still open -
  needs actual population counts from `030`'s full search output before
  deciding what's computationally feasible.

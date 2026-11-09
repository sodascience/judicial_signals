# Survival Analysis Migration Log

Tracks the pivot from the balanced cited/not-cited logistic classification
pipeline to an explanatory Cox proportional-hazards design (time from
judgement to first legislative citation, right-censored). Records the *why*
behind each phase and open decisions; see each PR's diff for the *what*.

> **Current status:** The entries below are historical, not instructions for
> the current pipeline. The former placeholder theory scripts and synthetic
> fixtures, and the legacy 040 dataset generator, have since been deleted.
> `052_cox_context_style_tfidf.R` uses context, style and TF-IDF; `090`
> summarizes the current `050`, `051` and `052` models. 
> The cohort and feature scripts have since been renumbered to `040`–`044`;
> older script and output numbers below refer to their historical names.
> See the README for current inputs and remaining legacy dependencies.

## Phase 0 - Cohort consistency fix (merged: fix/cohort-consistency)

Fixed a silent sample mismatch: `050`/`073` ran on 618 rows, `061`/`080` on
604, because only `060`'s inner join applied a text-eligibility filter.
Moved that filter to `040` (the single upstream source all four models read
from), via `src/text_eligibility.py`, so it's applied once and reported.

## Phase 1 - Citation event dates (branch: feat/citation-event-dates)

- `010_legislation_download.py` now also records each publication's own
  `dcterms:issued` date to `processed_data/010_legislation_download.csv`.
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

## Phase 2 (continued) - Cohort table build (branch: feat/survival-cohort-table)

New `042_build_survival_cohort.py` unions cited (`022`+`025`) and subcohort
(`034`) judgements into one table with `event`, `time_days`, and `weight`
columns, computed exactly as planned above.

Two correctness points that only showed up once this was actually written
out and tested against synthetic edge cases (not obvious from the plan
text alone):

- The manual-ECLI gap needed careful handling in the `time_days` logic, not
  just the `event` column. An early version computed `time_days` against
  `STUDY_END_DATE` for *any* row without a known citation date - which is
  wrong for a known-but-undated case (it wasn't censored, the date is just
  missing), only correct for an actual non-case. Fixed so `time_days` is
  null wherever `event` is null, not just where `first_citation_date` is
  null. Caught by testing the manual-ECLI row through the full expression
  before writing the final script, not by inspection.
- `has_usable_text` (from `040`/`060`'s eligibility fix) is included as a
  **column** on every row, not applied as a filter. Under the old balanced
  classification design this eligibility rule reasonably applied to
  every model, but the new cumulative model structure starts with a
  context-only model (court/subject, no text needed at all) - filtering the
  whole cohort table on text availability would have reintroduced a
  version of the Phase 0 bug (silently shrinking a model that doesn't need
  the excluded rows). Style/theory/lexical models should filter on this
  column themselves when they're built.

Also added: an explicit check that no ECLI appears in both the cited set
and the subcohort (should be structurally impossible given `031`'s
exclusion, but asserted rather than assumed), and a sanity check flagging
(not silently dropping) any row where the citation date precedes the
judgement's own issued date, which would indicate a data problem rather
than a real result.

Verified `build_survival_cohort` end-to-end against synthetic data covering
every case discussed above (normal case, undated case, non-case, a
corrupted negative-duration case, and the overlap check) before treating
the script as correct.

### Open items

- **Manual-sourced ECLIs have no citation date.** Still open (see Phase 1
  continued, above). `042`'s output keeps these rows but with
  `event`/`time_days = null`, so they're excluded from any weighted Cox fit
  by construction (filter on `event.is_not_null()`) without being lost from
  the table.

## Phase 3 - Model 1: context only (branch: feat/cox-context-model)

Tooling decision made: R `survival`/`glmnet`, not Python `lifelines` -
`glmnet`'s Cox family supports per-variable `penalty.factor` (needed to
leave context/style/theory unpenalized in the later elastic-net TF-IDF
model), which `lifelines` doesn't support as cleanly. `survival` ships with
base R (no install needed); `glmnet` was already a dependency via `072`.

This is the point in the plan where the old classification scripts start
getting retired rather than left alongside the new ones (per the original
plan: additive until the Cox models actually exist, destructive from here).
`050_meta_logistic.py` deleted; `050_context_cox.R` added in its place -
same pipeline slot, same "baseline/context model" role, completely
different implementation (language and methodology both changed), so this
was a plain delete+add rather than a `git mv`-tracked rename.

`050_context_cox.R`:
- Weighted Cox model, `Surv(time_days, event) ~ factor(creator) + factor(subject)`,
  weights from `042`'s `weight` column, `robust = TRUE` (sandwich variance) -
  the standard Barlow-style approximation for a case-cohort design fit via
  ordinary weighted partial likelihood, chosen specifically because it's
  the same weighting scheme `glmnet`'s penalized Cox will need later
  (`cch()`'s pseudo-likelihood estimators aren't available in penalized
  form), keeping the low-dimensional and elastic-net models consistent.
- No calendar year covariate, per the brief: survival analysis handles
  follow-up time directly, so year would only belong in the model to
  capture a secular trend, which hasn't been justified.
- `factor()` in the model formula has R pick a reference category per
  variable automatically - the dummy-variable-trap issue from the old
  Python pipeline's `to_dummies()` (flagged in the original audit) doesn't
  arise here structurally, nothing had to be specially handled.
- Rows with `event` unresolved (the manual-ECLI gap) are filtered out
  before fitting, with the excluded count printed.
- Outputs a tidy hazard-ratio table (term, HR, robust SE, 95% CI, p-value)
  and `cox.zph` PH diagnostics, both saved to CSV - not accuracy/F1.

Verified by actually running the script (not just reading it) against a
synthetic 300-row cohort with realistic court/subject/event/weight
variation, checked the printed model summary, HR table, and `cox.zph`
output were all sensible, and separately verified the `event == NA`
exclusion path triggers correctly by injecting one unresolved row.

### Consequence of retiring 050 now, not later

`090_confusion_matrix_summary.py` (still legacy, not yet replaced) reads
`050_meta_logistic_<seed>.csv` as its baseline input. That file can no
longer be regenerated, so running the old pipeline through `090` now fails
at that one input. This is expected during the migration, not a
regression - flagged in the README, and resolved when `090` itself is
replaced with a hazard-ratio/concordance summary in a later phase.

### Open items

- **Model 2 (context + style) not yet built.** Deprioritized by request in
  favor of theory-construct extraction (below) - the plan to build it is
  unchanged (needs `060`'s word-counting logic split into
  `src/stylistic_features.py` first, since `060` still serves the
  not-yet-retired legacy `080` pipeline and can't simply be repointed at
  `042`).
- Manual-sourced ECLIs still undated (see above) - unchanged.

## Phase 4 - Theory-construct annotations: placeholder (branch: feat/theory-construct-extraction)

Real theory-driven construct extraction (explicit calls for legislative
intervention, legislative gaps, ambiguity, inconsistency, unintended
consequences, signal strength, necessity language, systemic scope) needs a
validated annotation pipeline that doesn't exist yet and wasn't scoped by
this migration. Rather than block model 3's code from being built and
tested until that's designed, added `044_theory_constructs_placeholder.py`:
one random 0/1 `theory_*` presence flag per construct per ECLI, keyed to
`042`'s cohort. Explicitly and repeatedly labeled as fake in the script's
docstring, its print output, and here - these values carry no information
about the actual judgement text and must be replaced before any real
inference is drawn from model 3. Deterministic (fixed seed) only so
repeated runs are diffable during testing, not because reproducibility
makes the values meaningful.

Verified end-to-end against a synthetic 300-row cohort (same one used to
test `050_context_cox.R`): row count matches the input cohort 1:1, and
output is byte-identical across repeated runs with the same seed.

### Open items

- **Real annotation pipeline still unscoped.** When this gets designed
  (manual annotation? LLM-based extraction? some validation/reliability
  step against a gold subset?), `044` gets replaced outright, not extended
  - nothing downstream should be written to depend on `044`'s specific
    values, only on the `theory_*` column shape.
- Model 2 (context + style) and the manual-ECLI dating gap - both
  unchanged, see above.

## Phase 5 - Model 2: context + style (branch: feat/cox-context-style-model)

Built the Model 2 groundwork flagged as pending since Phase 3:

- Split `060_stylistic_extract.py`'s word-counting logic
  (`WORD_PATTERN`/`extract_stylistic_features`) into
  `src/stylistic_features.py`, mirroring how `text_eligibility.py` was
  split out in Phase 0. `060` now imports from it - verified byte-for-byte
  identical behavior on synthetic data before treating the refactor as
  safe, since `060` still serves the not-yet-retired legacy `080` pipeline
  and any behavior change there would be a silent regression, not a
  refactor.
- New `043_stylistic_extract_survival.py`: computes `length`/
  `avg_word_length` for every row in `042`'s cohort, including rows with no
  extractable text (which get `(0, 0.0)`, same as the shared function
  already returns for empty input) - not dropped, consistent with `042`'s
  `has_usable_text`-as-a-column design from Phase 2.
- New `051_context_style_cox.R`: Model 1's covariates plus `length` and
  `avg_word_length`, same weighted/robust Cox approach as `050`. Rows with
  no extractable text are excluded here, at the point that actually needs
  it - a style model needs text to have a style - rather than upstream.

### A real cross-language bug, caught by running the script, not reading it

Polars writes boolean columns as lowercase `true`/`false` strings. R's
`read.csv` does not recognize these as logical (R's own literals are
`TRUE`/`FALSE`) - it reads the column as plain character. Confirmed
directly: `class(df$has_usable_text)` was `"character"`, not `"logical"`,
after a plain `read.csv`. In this particular script the mistake wouldn't
have stayed silent for long - using a character vector with `&` in the row
filter throws `"operations are possible only for numeric, logical or
complex types"` immediately - so this specific bug would have surfaced the
first time anyone actually ran the script. It's flagged here anyway
because the fix (`df$has_usable_text <- df$has_usable_text == "true"`)
generalizes: a *numeric* or *count*-based column written the same way, or
a boolean used somewhere that doesn't error on a character vector (e.g.
`if` on a single value, or via implicit coercion elsewhere), could fail
silently instead. `050_context_cox.R` is unaffected (it never reads that
column), but any future R script reading a polars-written boolean column
should convert it explicitly rather than assume `read.csv` did it.

Also added a join-integrity guard: `051` errors out if merging `042` and
`043` on `ecli` changes the row count (every cohort ECLI should have a
style row from `043`, no more, no less) - verified this actually triggers
by deliberately dropping a row from the style CSV and confirming the
script halts with a clear message rather than silently modeling on a
mismatched join.

Verified `051` against a synthetic cohort with realistic text-length
variation (an earlier attempt reusing only 2 fixed text strings produced a
`coxph` quasi-separation warning - correctly diagnosed as a property of
that synthetic data, not the script, by re-testing with more natural
variation and getting a clean fit).

### Open items

- Manual-sourced ECLIs still undated - unchanged, see above.

## Phase 6 - Model 3: context + style + theory (branch: feat/cox-context-style-theory-model)

Extension of `051`'s pattern, as anticipated: new `052_context_style_theory_cox.R`
three-way joins `042` + `043` + `044` and adds `044`'s `theory_*` columns to
model 2's formula. Picked up dynamically via `grep("^theory_", names(df))`
rather than hardcoded, matching how `072_tfidf_lasso_glmnet.R` already
handles its `tfidf_` columns - so this script doesn't need editing if `044`
is ever replaced with a different set of named constructs.

**`theory_*` results from this model are not interpretable and must not be
reported** - `044`'s columns are still placeholder data (Phase 4). This
isn't just a docstring warning: running `052` against synthetic data
produced `theory_signal_strength` at p=0.01 and `theory_ambiguity` at
p=0.07, purely from random noise on 8 extra covariates - a concrete,
verified demonstration of exactly the misleading-result risk the Phase 4
warnings exist to prevent, not a hypothetical one. Because the console
warning is easy to miss once a table is copied out of a terminal, the
saved hazard-ratio CSV also carries a `placeholder` boolean column so the
artifact itself flags which rows are fake, not just the run that produced
it - verified this column is set correctly for all 8 `theory_*` rows and
only those rows.

Same join-integrity guard pattern as `051` (errors if either merge changes
the row count), verified to trigger on both the style and the theory join
by independently corrupting each input file.

### Open items

- Manual-sourced ECLIs still undated - unchanged.
- **Model 3 is code-complete but scientifically inert** until the real
  annotation pipeline (still unscoped, Phase 4) replaces `044`. The
  cumulative structure's models 1-3 all exist now; what's left of the
  low-dimensional plan is Model 4 (exploratory penalized lexical/TF-IDF,
  needs `glmnet(family="cox")` with `penalty.factor` to leave context/
  style/theory unpenalized) and the results-reporting phase (`090`
  replacement: HR tables, concordance, `cox.zph`, lexical stability -
  not accuracy/F1).

## Phase 7a - Model 4 groundwork: TF-IDF for the survival cohort (branch: feat/tfidf-survival-cohort)

Model 4 needs TF-IDF features computed on the survival cohort, not the
legacy balanced sample `070`/`071` compute theirs from. Split `070`'s
cleaning logic into `src/tfidf_preprocessing.py` (same pattern as Phases 0
and 5), verified byte-for-byte identical output from `070` afterward since
it still feeds the not-yet-retired `080`. New `045_tfidf_preprocess_survival.py`
and `046_tfidf_vectorize_survival.py` mirror `070`/`071` pointed at `042`,
same vectorizer settings (`max_features=1000, min_df=15, max_df=0.30`) kept
identical for now rather than retuned - no evidence-based reason yet to
change them.

**A genuinely confirmed risk, not just a caveat.** The docstring already
noted `min_df=15` is an absolute count calibrated against the old ~600-row
sample, and would behave differently on the larger survival cohort. Testing
this directly (not just reasoning about it) actually triggered it: an early
synthetic test corpus produced sklearn's `"After pruning, no terms remain"`
error - every word was either too rare or (after `legal_stopwords` removed
several of the intended common words) too common, leaving nothing in the
`[min_df, max_df]` band. Root-caused before assuming it was a script bug:
it traced to the *test data*, not the pipeline (digit-suffixed placeholder
words like `onderwerp7` all collapsed to the single word `onderwerp` once
`normalize_text` correctly stripped the digits, an artifact of lazy test
data, not a real failure). But since the failure mode itself is real and
plausible on actual data too, not just badly-designed test data, added a
clearer, actionable error message in `046` (wrapping sklearn's ValueError)
pointing at the two tunable parameters - verified it actually fires with a
deliberately-too-small corpus.

### Open items

- Manual-sourced ECLIs still undated - unchanged.

## Phase 7b - Model 4: elastic-net Cox with bootstrap lexical stability (branch: feat/elastic-net-cox-model)

New `053_elastic_net_cox.R`: `glmnet(family="cox")` on context+style+theory
(unpenalized, `penalty.factor=0`) plus TF-IDF (penalized, `penalty.factor=1`).
`glmnet` was not installed in this environment - installed it (v5.1) to
actually run and verify this script, same standard applied to every other
script in this migration.

Several deliberate choices, each verified rather than assumed:

- **`alpha = 0.5`** (elastic net, not pure LASSO or ridge) - TF-IDF
  features are highly correlated (co-occurring words); elastic net's ridge
  component handles that better than LASSO alone while still giving
  sparsity. Matches the brief's stated reasoning; the exact value is a
  judgement call, not tuned here.
- **`cox.ties = "efron"`, pinned explicitly.** `glmnet` 5.1 warned that its
  Cox tie-handling default is changing from `breslow` to `efron` in a
  future version - and `survival::coxph` (models 1-3) already defaults to
  Efron. Rather than silence the warning either way, pinned to match
  models 1-3, for consistency across all four models in the cumulative
  structure. Confirmed the warning disappears with the explicit setting
  and the fit is otherwise unchanged.
- **`lambda.1se`, not `lambda.min`** - the more conservative, sparser
  choice, matching the brief's framing of this model as exploratory, not
  confirmatory.
- **Coefficients/HRs at `lambda.1se` are reported directly - no p-values,
  no LASSO-then-refit.** This is the specific pattern (`072`/`073`) the
  brief said not to repeat for the lexical block.
- **Stability via stratified bootstrap**, not a plain one-pool bootstrap:
  cases and subcohort rows are resampled separately (same size as the
  original in each stratum), preserving the case-cohort design's structure
  rather than risking a resample with a degenerate case:subcohort ratio -
  cases are already a small fraction of rows (in test data, 29 of 194).
  Each of the `N_BOOTSTRAP` (100, adjustable) replicates refits `glmnet`
  at the *same* `lambda.1se` from the full-data fit, not re-tuned per
  replicate - a documented simplification (full Meinshausen-Buhlmann
  stability selection varies lambda too); tractable and still answers the
  question that matters here (how often does this word survive
  resampling, at a fixed sparsity level).
- `selection_frequency` (fraction of replicates with a nonzero
  coefficient) is the number to report for a lexical term, not the single-
  fit coefficient's size - made explicit in the script's own printed
  output, not just the header comment.

Runtime measured directly on the 194-row/29-feature synthetic test data:
under 1 second for the full script including all 100 bootstrap replicates
- real data will be roughly an order of magnitude larger on both rows and
TF-IDF features, but `glmnet`'s coordinate descent scales well; worth
re-timing once run on the real cohort, not assumed fine by extrapolation.

Same join-integrity guard pattern as `051`/`052` (now a three-way join:
cohort + style + theory + tfidf), verified to trigger on a corrupted
`046` input. `is_case` turned out to be a second polars-written boolean
column needing the same `== "true"` conversion as `has_usable_text`
(Phase 5's finding) - caught before it silently broke the stratified
bootstrap's case/subcohort split, not after.

### Open items

- Manual-sourced ECLIs still undated - unchanged.

## Phase 8 - Results-reporting phase, replacing 090 (branch: feat/survival-results-summary)

Deleted `090_confusion_matrix_summary.py`. New `090_survival_results_summary.R`
reads each model script's own saved outputs (refits nothing) and compiles
HR/CI (models 1-3), concordance (all 4), `cox.zph` diagnostics, and model
4's penalized coefficients + lexical stability - what the brief asks the
Results section to emphasize, not accuracy/precision/recall/F1.

Extended `050`/`051`/`052` to each save a small `*_summary_<seed>.csv`
(n, events, concordance) - they only printed concordance via `cat()`
before, nothing machine-readable. Each model script now owns persisting
its own summary stats (single source of truth), rather than `090`
re-deriving or re-fitting anything.

**A real, verified bug: `glmnet` Cox objects have no `$concordance` like
`coxph` does**, so model 4's concordance had to be computed manually via
`survival::concordance()` on the linear predictor. Cross-checked against
`coxph`'s own trusted concordance on an identical linear predictor before
trusting the manual approach at all - and the naive version was wrong:
`concordance(y ~ lp)` without `reverse=TRUE` returned 0.31 against a
known-correct 0.69 from `coxph$concordance` on the *same* predictor
(`concordance()`'s formula interface uses the opposite sign convention
from `coxph`'s internal calculation). Without this cross-check, model 4
would have been reported as substantially worse than random when it was
not - the single most consequential bug caught in this migration, and it
would not have been caught by reading the code, only by testing against a
known-correct reference. Fixed with `reverse=TRUE`, verified to match
`coxph`'s value exactly on the cross-check data.

A second, smaller correctness issue: combining all four models' HR tables
into one file (`090_hazard_ratios_combined`) doesn't actually work, and
more importantly *shouldn't* - `050`/`051`/`052` all have CI/p-value
columns (coxph fits), model 4 deliberately has neither (that absence is
the point of "exploratory penalized coefficients, not inferential ones").
An early draft tried to `rbind` all four into one schema and hit a real R
error (mismatched columns) before hitting the more important issue: even
with padding, forcing model 4's estimates into the same table as models
1-3's would misleadingly imply they're the same kind of number. Split into
two separate outputs instead - `090_hazard_ratios_combined` (models 1-3
only) and a dedicated console section + existing `053` files for model 4.

Also cross-references the placeholder flag into the PH diagnostics report,
not just the HR tables: running the full report on test data flagged
`theory_necessity_language` (Phase 4's fake data) as violating the PH
assumption at p=0.016 - a concrete instance of exactly the kind of false
alarm the placeholder warnings exist to prevent, caught by actually running
the combined report rather than assumed hypothetical. The violations table
now carries its own `placeholder` column and an explicit note when a
flagged term is fake data.

### Open items

- Manual-sourced ECLIs still undated - unchanged.
- **All four cumulative-structure models exist, are code-complete, and now
  have a working results-reporting layer.** Models 3-4's `theory_*` terms
  remain scientifically inert until the real annotation pipeline replaces
  `044` (still unscoped - the main substantive gap left). Secondary:
  eventually retiring the remaining legacy scripts (`040`, `060`-`061`,
  `070`-`073`, `080`) once the new pipeline is trusted to fully replace
  them - not urgent, since they're additive and don't block anything.

## Phase 9 - Committed synthetic test fixtures (branch: feat/sample-data)

Every phase in this migration generated its own throwaway synthetic data
to verify scripts, none of it committed. Formalized that into a real,
reusable fixture: `sample_data/` (4 CSV/TXT files + the generator that
produced them, `generate_sample_data.py`), covering the point where flat
tabular CSVs take over from live API scraping (`022`, `025`, `030`, `034`)
through to the end of the pipeline (`090`). Deliberately does not attempt
to fake `010`/`011`/`020`/`030`'s download/search loops or raw XML - those
need a live network connection and mocking them convincingly is a
different, larger undertaking than a data fixture.

The repo's `.gitignore` blanket-excludes `*.csv`/`*.txt` everywhere, which
would silently exclude the sample data too - verified this directly
(`git check-ignore -v`) before assuming a new directory would somehow be
exempt. Added an explicit negation (`!/sample_data/`, `!/sample_data/**`)
and re-verified it un-ignores the directory correctly.

ECLIs use an obviously-fake court code (`ECLI:NL:SAMPLE:...`) so they can
never be confused with a real case identifier. Dates are generated to be
internally consistent (citation always postdates judgement) - a clean
golden-path fixture, not a stress test; the edge cases (undated citations,
textless judgements, a corrupted negative-duration date) already got their
own targeted tests during each phase's development, documented above.

Verified by actually running the full chain against the committed files,
not just generating them and assuming they'd work: copied the four sample
files into `processed_data/` under their expected real filenames and ran
`042` through `090` end to end - every stage succeeded, including the
Cox/glmnet fits and the final report, with sensible increasing concordance
across models 1-4 (0.62 -> 0.65 -> 0.71 -> 0.71) and no unexpected warnings.
Also verified, since it wasn't obvious in advance: `022`/`034` are the same
two files `040_combine_dataset.py` (the legacy path) reads, so the same
fixture works for testing `040`/`060`/`070` too - confirmed by actually
running those three, not just by inspecting their input paths.

### Open items

- Manual-sourced ECLIs still undated - unchanged.
- Real theory-construct annotation pipeline still unscoped - unchanged,
  the main substantive gap remaining in this migration.

## Phase 10 - Switch context covariate from creator to court_type (branch: feat/cox-court-type)

Requested directly: all four Cox models should use `court_type` (coarse
court tier - Rechtbank/Gerechtshof/TypeHR/TypeRvS/etc, ~6 levels) instead
of `creator` (the specific court, ~24 levels). Worth noting: this actually
brings the model specification in line with the project's own stated
research question in the README ("...beyond contextual characteristics
such as court type and legal subfield") - the models had been using the
finer-grained `creator` instead, not `court_type`, until now.

Computed once in `042_build_survival_cohort.py` (single source of truth,
consumed by both Python and R downstream) via `src/courts.py`'s existing
`court_type("name")` lookup - the exact same mapping
`041_distribution_summary.py` already applies to `creator` for its own
descriptive table, so this isn't a new mapping, just a second consumer of
one that already existed. `creator` is kept alongside `court_type` in
042's output, not replaced - a future script can still use either.

Noted a real, if minor, inherited behavior rather than silently carrying
it forward unremarked: `court_type`'s `.replace().fill_null("UNKNOWN")`
pattern only maps a genuinely-null `creator` to "UNKNOWN" - a `creator`
value that's simply not a key in `src/courts.py`'s `COURTS` dict passes
through unchanged (verified directly with a small polars test before
relying on it). Not fixed here, since it's the same behavior
`041_distribution_summary.py` already has; flagged in `042`'s docstring
so it isn't rediscovered as a surprise later.

`050`-`053` all swapped `factor(creator)` -> `factor(court_type)` in their
model formulas, each with a short cross-reference to `050`'s header rather
than repeating the full rationale four times.

Verified by running the entire chain against the committed sample data
(`sample_data/`, Phase 9) end to end: confirmed the `court_type` column's
actual mapped values (`Rechtbank Amsterdam`/`Rechtbank Rotterdam` ->
`Rechtbank`, `Hoge Raad` -> `TypeHR`, etc.) before running any model, then
ran `042` through `090` and confirmed every model's printed formula and
saved HR table use `factor(court_type)`, not `factor(creator)` - the kind
of check that catches a copy-paste of the old term name surviving
somewhere it shouldn't.

### Open items

- Manual-sourced ECLIs still undated - unchanged.
- Real theory-construct annotation pipeline still unscoped - unchanged,
  the main substantive gap remaining in this migration.

## Data-collection reliability: 030's silent 403 handling (branch: fix/030-403-retry-and-log)

Not part of the classification -> survival pivot, but directly relevant to
Phase 2's sampling frame: `030_judgement_not_cited_search.py` used to
silently break out of a court's pagination on any 403 and move to the
next court, with `FAILED_LOG` defined but never written to - a rate-limit
on one court would leave that court's contribution to the population list
(the case-cohort subcohort's sampling frame) silently incomplete, no
warning, no log entry.

Now retries a 403 up to `MAX_RETRIES` (3) times with a delay before giving
up on that court, and logs the failure (court, URI, offset) to
`FAILED_LOG` when retries are exhausted, plus a summary count/list at the
end of the run. Other HTTP errors are unchanged (`raise_for_status()`
still propagates them - not in scope here, a separate, larger question
about whether the whole script should keep going after a non-403 failure).

Verified with a fully mocked session (no real network calls): confirmed
`fetch_page`'s retry count and delay timing on repeated 403s, confirmed it
returns immediately on success without retrying, confirmed it stops
retrying and returns a clear failure signal once `MAX_RETRIES` is
exhausted, and ran a full `search_and_save_eclis()` pass with one mocked
court succeeding and one always returning 403 - the successful court's
ECLIs were saved correctly and the blocked court was logged with a proper
header row, not silently dropped.

## Fix: judgement entry date was reading publication date, not decision date (branch: fix/judgment-decision-date)

The most consequential correctness bug found in this whole migration.
Surfaced from a real run: the user ran `042` against the actual downloaded
cohort and got a `WARNING: 32 row(s) with negative time_days`. Investigated
rather than assumed - fetched two of the flagged ECLIs directly from
data.rechtspraak.nl and found every judgement XML carries two distinct
date fields: `dcterms:date` (the actual decision date) and `dcterms:issued`
(the date it was published to the open-data feed, which can lag the
decision by months to years - one example, ECLI:NL:RBMNE:2021:6991,
was decided 2021-10-11 but not published until 2026-09-01). `src/xml_helpers.py`'s
`extract_issued_date()` was reading `dcterms:issued` - its own docstring
already said "publication date" - and that value was used everywhere
downstream as the judgement's entry time into the survival cohort
(`021`/`033`'s metadata, `042`'s `entry`, ultimately `time_days` in all
four Cox models). This wasn't just the 32 flagged rows: every judgement's
entry date has been systematically too late by however long its own
publication lag was, understating time-at-risk cohort-wide; the 32 were
only the cases where the lag happened to be long enough to cross
`STUDY_END_DATE` and get caught by the existing negative-duration check.

Good news confirmed directly against the live API: `030`'s search query
already filters on `dcterms:date` (decision date), not `dcterms:issued` -
every result in a live test query had its decision date inside the
intended 2013-2025 window. So cohort *membership* was never wrong, only
the *entry time value* used for survival analysis.

Fixed `extract_issued_date()` -> `extract_decision_date()`, reading
`dcterms:date` instead of `dcterms:issued`. Renamed the column
`issued_date` -> `decision_date` everywhere it appears (per explicit
request, to stop the misleading name from recurring) - `src/xml_helpers.py`,
`021`/`033`'s docstrings, `041`, `080` (including its derived
`issued_year` -> `decision_year`), `042` (including its docstring,
negative-duration diagnostic, and column order), and `sample_data/generate_sample_data.py`
plus the two committed sample CSVs that needed regenerating.

**Explicitly not touched**: `010_legislation_download.py` and
`025_judgement_citation_dates.py` also have an `issued_date`, but for
*legislation* publications, not judgements - a different document type
where `dcterms:issued` genuinely is the right field (verified live back
in Phase 1; legislation's publication date is its legal-effect date, not
a lagged registration artifact the way it is for judgements). Renaming
that one too would have been wrong, not just unnecessary.

Verified the fix itself against a synthetic XML matching the real schema
confirmed live (both `dcterms:date` and `dcterms:issued` present, with
different values) - `extract_decision_date()` returns the decision date,
not the publication date. Then ran the entire pipeline end to end against
the regenerated sample data: `042` through `090` (no negative-duration
warnings on this clean fixture, as expected), plus the legacy path
(`040`, `060`, `070`, `071`, `080`) to confirm the rename didn't silently
break any surviving legacy script. `041` hit an unrelated, pre-existing
gap in the Phase 9 sample data (population ECLIs use 6 colon-segments,
`ECLI:NL:SAMPLE:POP:<year>:<i>`, not the real 5-segment ECLI format `041`'s
population parser expects) - isolated and confirmed this is not caused by
today's rename (reran just the rename-affected logic directly, outside
`041`'s ECLI-parsing path, and it worked correctly), and left it as a
separate, flagged, not-yet-fixed gap rather than silently bundling an
unrelated fix into this change.

### Open items

- Manual-sourced ECLIs still undated - unchanged.
- Real theory-construct annotation pipeline still unscoped - unchanged,
  the main substantive gap remaining in this migration.
- **New**: `041_distribution_summary.py` can't be exercised against the
  committed sample data - its population ECLI format needs fixing to match
  real ECLIs (5 segments), not 6. Small, isolated fix; not done here.
- Real pipeline re-run needed: this fix changes `issued_date` ->
  `decision_date` for every judgement, which means any already-fit model
  results (from real downloaded data, not the sample fixture) were
  computed with the wrong entry dates and need `021`/`033` onward re-run
  to pick up corrected decision dates - cheap, since it's local
  re-extraction from already-downloaded XML, no new network calls needed.

## Fix: sample-data ECLI format, plus a real bug in 041 it had been masking (branch: fix/sample-data-ecli-format)

Picked up the Phase-10-adjacent item flagged but deliberately not fixed
then: `041_distribution_summary.py` couldn't run against the committed
sample data because its population ECLIs
(`sample_data/generate_sample_data.py`) used 6 colon-separated segments
(`ECLI:NL:SAMPLE:POP:<year>:<i>`) where real ECLIs - and `041`'s own
population parser - expect exactly 5. That extra `:POP:` segment had been
added only to keep the population and cited ECLI ID spaces from
colliding; switched to offsetting the case number instead
(`ECLI:NL:SAMPLE:<year>:<100000+i>`), which gets the same uniqueness
guarantee (cited uses 1000-1039) without the extra segment.

That fix immediately surfaced a second, independent, genuine bug in `041`
itself, not just in the fixture: `build_three_group_table()` built on top
of `build_two_group_table()`, which already fills `n_cited`/`n_sample`
nulls and computes their percentages - before the three-group function's
own join against the full population. Any category present only in the
full population (the sample data's synthetic court codes all map to
`"UNKNOWN"`, which exists only there, not in the cited/sample subsets)
gets introduced as a new row by that later join, with `n_cited`/`n_sample`
null again, past the point where they'd get filled - crashing `int()` on
`None` when the table gets printed. Plausible on real data too, not just
a sample-data artifact: any court or year value appearing in the full
population but absent from both the cited and sampled subsets would hit
the same crash. Rewrote `build_three_group_table()` to do all three joins
first, fill every count column's nulls, then compute every percentage -
not reusing `build_two_group_table()` anymore (mild duplication of the
count-computation lines, traded deliberately for correctness;
`build_two_group_table()` itself is unchanged and still correct for its
own standalone caller, the two-group subfield table).

Verified by actually running `041` against the regenerated sample data,
not just reading the fix: confirmed all 5,000 population ECLIs now have
exactly 5 segments, then ran `041` end to end and got a correct three-way
table including an `"UNKNOWN"` row (0 cited, 0 sample, 5,000 full
population, exactly as expected given the synthetic court codes) instead
of a crash. Re-verified `042` still builds correctly from the regenerated
population file (unaffected, since it never parses ECLI segments).
Updated the README's "Testing with synthetic data" section to include
`041` in the documented usage sequence, and verified that exact sequence
copy-pasted end to end, not just individual pieces in isolation.

### Open items

- Manual-sourced ECLIs still undated - unchanged.
- Real theory-construct annotation pipeline still unscoped - unchanged,
  the main substantive gap remaining in this migration.

## Mark legacy scripts explicitly (branch: chore/mark-legacy-scripts)

The original balanced-classification scripts (`040`, `060`, `061`, `070`,
`071`, `072`, `073`, `080`) had already been superseded by the Cox pipeline
(`042`-`053`, `090`) but still sat in the repo root under their original
numeric-prefix names, indistinguishable at a glance from the active
scripts. Renamed all eight with a `_legacy` suffix (`git mv`, history
preserved) so the filename itself signals not-for-current-use, without
waiting for a real annotation pipeline or other blocker to justify
deleting them outright:

- `040_combine_dataset.py` -> `040_combine_dataset_legacy.py`
- `060_stylistic_extract.py` -> `060_stylistic_extract_legacy.py`
- `061_stylistic_logistic.py` -> `061_stylistic_logistic_legacy.py`
- `070_tfidf_preprocess.py` -> `070_tfidf_preprocess_legacy.py`
- `071_tfidf_vectorize.py` -> `071_tfidf_vectorize_legacy.py`
- `072_tfidf_lasso_glmnet.R` -> `072_tfidf_lasso_glmnet_legacy.R`
- `073_tfidf_logistic.py` -> `073_tfidf_logistic_legacy.py`
- `080_combined_logistic.py` -> `080_combined_logistic_legacy.py`

Added a prominent "LEGACY SCRIPT" banner to the top of each, naming its
specific Cox-pipeline replacement and pointing back to this log. Fixed
every cross-reference to the old names found via grep: each script's own
internal error messages/self-reference comments, the one mention in a
currently-active script (`052_context_style_theory_cox.R`'s comment about
`072`'s dynamic-column-pickup pattern), the three shared `src/` modules
that name a legacy script as a consumer (`text_eligibility.py`,
`stylistic_features.py`, `tfidf_preprocessing.py`), and the README's
directory tree, dependency list, and per-stage tables. Deliberately left
every reference inside this log's own earlier, already-merged entries
(Phase 0, Phase 9, the decision_date fix) unchanged - those describe what
the files were called at the time, and rewriting past entries to match
today's names would make the log misleading about its own history.

Output filenames inside the renamed scripts (e.g. `080`'s own
`processed_data/080_combined_logistic_<seed>.csv`) were left as-is -
only the `.py`/`.R` script files themselves were renamed, not the CSV
naming convention they still produce under their original numeric
prefix, so no downstream path changed.

## Fix: Cox covariate factor levels (branch: fix/cox-factor-levels)

Running `050_context_cox.R` on the real cohort produced unusable output.
`factor(court_type)` took the alphabetically first level as the reference,
which was a 1-row court (`Europees Hof voor de Rechten van de Mens`), so every
court_type coefficient (about -7 to -9.5) was measured against a single case.
14 of the 29 `subject` levels had 0 events, so their coefficients were
infinite (complete separation): model-based SEs in the thousands, a Wald test
of 44,172 on 34 df, and `cox.zph` crashing with a singular matrix. Because
`source()` stopped there, `050`'s phtest and summary CSVs were never written.

New `src/cox_covariates.R::prepare_context_factors()`, called by `050`-`053`
after each model's own row exclusions: (1) subject levels with < 10 events
collapse to their top-level area (`Civiel recht; Goederenrecht` ->
`Civiel recht`); (2) any court_type/subject level still < 10 events pools into
`Other` (or into the reference level if the pooled group would have 0 events);
(3) the reference is the largest level (court_type prefers `Rechtbank`);
(4) the script stops if any level still has 0 events. The pooling is logged
on every run. The `factor(...)` wrappers were dropped, so term names are now
e.g. `court_typeTypeHR`, not `factor(court_type)TypeHR` (nothing downstream
parsed them).

Also found while testing `053`: `glmnet(family="cox")` rejects non-positive
times, and 2 censored rows have `time_days = 0` (decided on the study end
date), so `053` could not run on the real data. `053` now excludes and logs
such rows; `coxph` in `050`-`052` tolerates them and is unchanged.

Verified on the real cohort in a scratch directory (inputs copied, nothing
written to `processed_data/`): `050`-`053` and `090` all run. Model 1 now
gives a plausible fit (concordance 0.82) and a working `cox.zph`, which flags
non-proportional hazards for court_type (p = 0.0002) - a real finding to
report, not suppress.

### Open items

- Model 4 (`053`; run only on a scratch-regenerated placeholder `044`, see
  the later correction): unpenalized context coefficients look implausible next to
  the `coxph` fits (e.g. `court_typeGerechtshof` -19 vs about +0.5 in models
  1-3) and 0 of 1000 tfidf terms are nonzero at lambda.1se. Not diagnosed
  here; needs a separate look (weights scale, convergence, lambda choice).
- `src/courts.py` court types `TypeCBB`, `TypeCRvB`, `TypeHR`, `TypeRvS` look
  like placeholder labels rather than real tier names.
- Manual-sourced ECLIs still undated - unchanged.

## Feat: dated manual ECLIs (branch: feat/manual-ecli-sources)

A colleague repaired the ECLIs that failed in `020` (malformed codes in the
failed-download log) and recorded, for each, the citing Staatsblad
publication(s): 18 ECLIs, 19 ECLI-publication pairs. This closes the
"manual-sourced ECLIs have no citation date" gap for those 18, since `025`
only needs a publication id to look up a date.

- New list format `<ECLI> : <stb-id> [& <stb-id>]`, parsed by
  `src/manual_eclis.py` (raises on a malformed line instead of silently
  dropping a citation). A bare ECLI is still accepted and still gets the
  source `manual` (undated), so the old format keeps working.
- `020` now stores the given publication ids as the ECLI's `sources`, which
  `025` already turns into `first_citation_date`. Checked read-only against
  the real `010_legislation_download.csv`: all 14 publication ids exist and all
  18 ECLIs get a date (earliest of their citing publications).
- The list moved from `processed_data/` to a new tracked `manual_data/`
  folder. `processed_data/` is documented as safe to delete and regenerate;
  a hand-curated input does not belong there.
- Not in the list: failed-log entries `ECLI:NL:1983:AW9439` (stb-2023-511)
  and `ECLI:NL:TGCTG:2017:24` (stb-2019-198). Presumably not repairable, but
  worth confirming with the colleague.

To pick this up on real data: re-run `020` (skips already-downloaded XML),
then `021`, `022`, `025`, `042`, and the models. `event` will no longer be
null for these rows.

### Open items

- Any bare-ECLI (undated) manual entries added in future are still excluded
  from the models - unchanged behaviour.

## Fix: separation guard for levels with no censored rows (branch: fix/cox-separation-guard)

After the dated manual ECLIs went in (309 events), `050` showed
`court_typeOther` = 9.9 (HR about 19,900). The pooled group was one ECHR
judgement (`ECLI:NL:XX:2012:BX1155`): 1 row, 1 event, no censored rows, which
has an unbounded coefficient. `prepare_context_factors()` only checked that
a pooled group had more than 0 events, which was the wrong condition: a level
also needs censored rows. The same data showed `subjectUnknown` (10 old
cited judgements with no `subject` metadata, all events, no controls):
missing metadata there just means "is a case", so a level for it encodes the
outcome.

The helper now treats a level as rare if it has < 10 events **or** no
censored rows, pools rare levels into `Other` only if the pooled group has
both events and censored rows (else into the reference level), and stops if
any level still has 0 events or no censored rows. On the current cohort, in
`050`: the ECHR row folds into `Rechtbank` (1 row, logged) and
`Unknown`/`Internationaal publiekrecht` pool into `Other`. Concordance 0.82,
`cox.zph` works.

### Open items

- Model 4 (`053`) is unverified. There is no real `044` file (placeholder
  theory constructs are set aside), so every `053` run in the entries above
  used a `044` regenerated in a scratch directory: random flags that differ
  with the cohort, so the concordance change from 0.743 to 0.687 between two
  runs is not evidence of instability. The one observation that probably
  does not depend on the noise columns: `053`'s unpenalized context
  coefficients disagree with `coxph` on the same covariates (e.g.
  `court_typeGerechtshof` about -19 vs about +0.5). Not diagnosed; revisit
  once the real theory constructs exist.
- About 10 old cited judgements (pre-2013, 9 of them HR/RvS/Gerechtshof/CBB)
  have no `subject` in their XML; they currently pool into `Other`/reference.

## Change: 053 ignores the placeholder theory data (branch: fix/053-ignore-placeholder-theory)

`053` no longer reads `044` or includes any `theory_*` column: a
`use_theory <- FALSE` switch at the top gates the file, the join, the formula
and the file-existence check. Set it to `TRUE` only once `044` is replaced by
validated annotations. Models 1-3 are unchanged (`052` still carries the
flagged placeholder terms). The `placeholder` column in `053`'s HR table is
kept (all FALSE now) so `090` needs no change.

Run in a scratch directory with no `044` file present: `053` and `090` run.
This also settles the earlier open item's confound: with the theory columns
out, `053`'s unpenalized context coefficients still disagree with `coxph`
(e.g. `court_typeGerechtshof` about -11 vs about +0.5), so that mismatch is
real, not noise from the placeholder flags. Still not diagnosed. Concordance
was 0.749 in this run (cohort of 4,309 rows).

### Open items

- `053`: glmnet vs `coxph` disagreement on the unpenalized context
  coefficients (see above); needs a separate look (weights scale, how
  `penalty.factor = 0` columns are handled, lambda choice).

## Fix: 053 as a two-stage fit (branch: fix/053-two-stage-offset)

**Problem.** `053` fitted one `glmnet(family="cox")` with `penalty.factor = 0`
on the context/style block and 1 on TF-IDF. On this cohort glmnet does not fit
the unpenalized columns correctly: `court_typeGerechtshof` came out -11.5 vs
+0.5 in `coxph`, at every lambda, with or without the case-cohort weights
(unweighted gave 23.7 vs 0.64). Explicit lambda sequences, `nlambda`, and
disabling glmnet's deviance-based stopping did not change this; the cause
inside glmnet's Cox solver was not isolated. Giving the block a "tiny" penalty
does not work either: it is multiplied by lambda, so at `lambda.1se` the
context block shrinks to nothing (concordance 0.50 at a factor of 0.001, 0.82
vs 0.85 at 0.01). Every `053` result before this entry (coefficients, "0 of
1000 terms", the stability table) came from the broken fit.

**Fix.** Stage 1: weighted `coxph` (Efron) on the context/style(/theory) block
gives each row's linear predictor. Stage 2: `cv.glmnet` (alpha 0.5, Efron) on
the TF-IDF columns only, with that linear predictor as `offset`. The
context/style coefficients are therefore exactly `coxph`'s (concordance 0.8474
= model 2's).

**Trade-offs.** The context block is not re-estimated after TF-IDF enters (a
word correlated with a court type gets less credit - conservative for an
exploratory lexical model), and the full-data offset slightly flatters
cross-validation (a nested fit would fix that).

**Results (scratch run, real cohort, no theory).** At `lambda.1se` no TF-IDF
term is selected (so model 4's concordance equals model 2's); at `lambda.min`
48 terms enter but the CV deviance improves only 0.0116 -> 0.0112, about
3.5%. The lexical signal is weak.

**Stability step.** It now defaults to `stability_lambda <- "lambda.min"`
(switchable to `"lambda.1se"`): at `lambda.1se` every selection frequency
would be 0. Each replicate redoes stage 1, then fits a warm-started lambda
path ending at the chosen lambda. Found while testing: a single-lambda glmnet
fit from a cold start often failed to converge at the small `lambda.min` and
silently returned an empty model (3 of 12 replicates), which the old code
would have counted as "selected nothing", biasing frequencies down. Any
non-converged replicate is now skipped and reported (2 of 100 in the full
run). Top terms by selection frequency: richtlijn (1.00), toelichting (0.99),
wetgever (0.95), maatregelen (0.94), verboden (0.93). High stability at
`lambda.min` is not the same as predictive importance, given the 3.5% gain.

**Direction columns (added to the stability table).** `selection_frequency`
alone says nothing about sign or size. The table now also has `mean_coef`
(over all converged replicates, 0 where not selected),
`mean_coef_when_selected`, and `frac_positive_when_selected` (share of
selecting replicates with a positive coefficient, i.e. raises the hazard).
Coefficients are per full unit of TF-IDF weight, so they compare across words
only, not to the context terms' hazard ratios. Example from a 12-replicate
test: `ministers` was selected in all 12 but positive in only 25% (mean
-0.75), i.e. stably selected with an unstable sign, whereas `richtlijn`,
`toelichting` and `maatregelen` were selected and positive every time.

### Open items

- Real theory constructs still unscoped; `use_theory` stays FALSE.
- Nested cross-validation for the stage-1 offset, if the lexical result starts
  to matter.
- Re-run `053` and `090` in the real `processed_data/` (about 15-20 minutes).

## Fix: 090 treats model 3 (052) as optional (branch: fix/090-optional-052)

`090` stopped with "Missing model output(s): ...052..." whenever `052` had not
been run. `052` needs the placeholder `044` file, which is set aside (and
`053` already ignores it), so in a normal run `052` has no outputs. `090` now
skips `052` with a printed note if its summary/HR/PH files are absent, and
still fails clearly if `050`, `051` or `053` outputs are missing. If `052`
outputs do exist they are included as before (placeholder terms stay
flagged). Verified in a scratch directory with only `050`, `051` and `053`
outputs present.

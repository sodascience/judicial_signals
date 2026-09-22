# Cohort and outcome specification — version 1.0

This specification defines the future survival analysis. It does not change the
existing downloads, binary datasets, sampling, or logistic models. The dates
retain the current pipeline's 2013–2025 scope; they are design choices, not a
claim that the downloaded corpus has complete coverage.

## Objective and target population

Estimate associations between characteristics of eligible published Dutch court
judgments and time to their first explicit ECLI citation in an eligible
Staatsblad publication. This measures explicit citation, not all legislative
attention, amendment, or a causal effect of judicial signalling.

The unit is one judgment, uniquely identified by a canonical Dutch ECLI. Include
Rechtspraak.nl records of type `Uitspraak` with an actual judgment date from
2013-01-01 through 2025-12-31, inclusive, and a court code listed in
`cohort_spec.json`. Apply these criteria identically to cited and uncited records.
The target is published judgments in these courts, not all Dutch judgments.

The court list freezes the existing repository mapping except `PAHR` (Parket bij
de Hoge Raad). Advisory opinions/`Conclusie` are excluded regardless of citation
status. Legacy court codes remain eligible only for judgments inside the date
window. Unknown courts are held for review, not silently mapped to another court.
Missing full text or subject does not remove a judgment from the cohort index;
later analyses must report their own feature-related exclusions.

## Eligible citation publications and dates

Citation coverage is 2013-01-01 through 2025-12-31, inclusive. A qualifying event
is an explicit ECLI reference to the judgment in a Staatsblad publication,
including its accompanying explanatory material. Other publication series,
non-ECLI references, case-name mentions, and implicit references are outside this
primary outcome. Keep all qualifying publication types within Staatsblad; do not
require proof that the cited judgment prompted an amendment.

Use the official publication date of the citing document, not enactment,
commencement, download, or last-modified date. Use the actual judicial decision
date as the time origin, not its online publication date or the ECLI year.
Record the source document and exact metadata field used for each date.

The current extractor calls `dcterms:issued` `issued_date`, with an ambiguous
issued/publication-date description. Do not automatically rename that column to
`judgment_date`. Step 2 must verify field semantics and the relevant XML record
against source metadata before populating the new schema. Similarly, publication
IDs alone are insufficient to establish citation dates.

Deduplicate repeated occurrences within a publication. Across publications, use
the earliest qualifying date. If multiple publications share that date, retain
all links in the source citation table and use the lexicographically smallest
publication ID as the representative provenance in the judgment-level table.
Do not infer dates from IDs or assign missing dates to the cutoff.

## Follow-up and exceptional records

For each eligible judgment:

- `event = 1` when a qualifying citation is observed on or before the cutoff;
  `follow_up_days = first_citation_date - judgment_date` in elapsed calendar days.
- Otherwise `event = 0` and `follow_up_days = observation_end - judgment_date`.
  This means no qualifying citation observed by the cutoff, not never cited.
- `observation_end = 2025-12-31` for every judgment. Citations after this date
  remain in the source audit if collected but do not count as events here.
- Same-day citations and judgments on the cutoff are retained with zero elapsed
  days. Do not silently add one day, jitter dates, or discard them. A later model
  stage must state how its estimator handles these records.

Judgments before coverage begins are excluded from this primary inception cohort;
do not reset their time origin to 2013 or treat their first observed citation as
their first citation. A future extension would need a separate delayed-entry
design and an assessment of prior citations.

Missing/invalid judgment dates, unverified document types or court identities,
conflicting metadata, and citations preceding judgment require quarantine and
source review. An otherwise qualifying citation with a missing/ambiguous date
leaves the judgment's outcome unresolved: do not label it censored or select a
later dated citation as first until resolved. An impossible earlier citation
must not simply be discarded in favour of a later one. Exclusions and quarantines
must retain ECLI, available source IDs, and explicit reason codes in Step 2's
cohort-flow audit. Duplicate judgment rows must be reconciled before analysis.

The date cutoff alone does not establish complete outcome ascertainment. Step 2
must audit search pagination, the existing download cap, failed/missing downloads,
and date extraction before treating absent links as non-events. Failed collection
is not evidence of no citation. Early coverage uses explicit ECLI citations only;
alternative citation conventions are outside scope and should be acknowledged.

## Survival table contract

The machine-readable design is `cohort_spec.json`; executable validation is
`src/cohort_schema.py`. CSV dates use `YYYY-MM-DD`, nulls are empty strings, and
integer fields use decimal integers. One row per eligible, resolved judgment:

| Column | Requirement |
|---|---|
| `spec_version` | `1.0` |
| `ecli` | Unique canonical `ECLI:NL:...`, consistent with court code |
| `judgment_source` | `Rechtspraak.nl` |
| `judgment_type` | Verified `Uitspraak` |
| `court_code` | Member of the frozen eligible list |
| `judgment_date` | Verified decision date inside cohort window |
| `judgment_date_source` | Nonempty source document identifier/path and metadata field |
| `subject` | Original contextual subject; empty allowed, later coding deferred |
| `first_citation_date` | Earliest qualifying date; empty for censored rows |
| `first_citation_publication_id` | Representative earliest publication; empty if censored |
| `citation_date_source` | Source document and date field; empty if censored |
| `citation_series` | `Staatsblad` for events; empty if censored |
| `citation_method` | `explicit_ecli` for events; empty if censored |
| `observation_end` | Common administrative cutoff |
| `event` | `0` or `1`; unresolved records cannot enter this table |
| `follow_up_days` | Nonnegative integer, equal to the defined elapsed duration |

Additional provenance/feature columns are allowed. Sampling indicators and weights
are deferred to the sampling-design stage. This contract does not repurpose the
legacy `legislative_citation` outcome.

Validate a future table from the repository root:

```sh
python -m src.cohort_schema processed_data/cohort_survival.csv
python -m unittest discover -s tests -v
```

The validator fails on schema, eligibility, chronology, event/evidence, duration,
and uniqueness violations. It cannot establish source completeness, verify the
truth of provenance strings, or prove a date is the earliest citation without the
source links. Those are mandatory construction checks for Step 2. No real cohort
has been certified by adding this specification.

## Interpretation and next-stage acceptance

The explanatory estimand concerns conditional citation hazards. Full-cohort
coverage would remove sampling uncertainty about this finite historical corpus;
model-based intervals require a broader-process interpretation and do not
automatically incorporate citation measurement or model-selection uncertainty.

Before model changes, Step 2 must produce the full eligible index, dated citation
links, resolved survival table, and inclusion/exclusion/quarantine counts; audit
source coverage; and pass the validator. Do not infer a full cohort from the
current balanced case-control sample. Feature definitions, sampling estimators,
regression fitting, and diagnostics remain subsequent stages.

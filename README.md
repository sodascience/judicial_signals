# Judicial Signals

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=fff)
![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)

This project explores the relationship between judicial signals in Dutch court judgements and legislative amendments. The research question guiding the project is: 

To what extent are textual characteristics of Dutch court decisions associated with legislative uptake, beyond contextual characteristics such as court type and legal subfield?

The project downloads and processes Dutch legislation from Staatsblad, linked explanatory memoranda and court judgements from rechtspraak.nl. It uses Cox proportional-hazards models to study the time from a judgement to the earliest Staatsblad publication linked to a citation.

## Installation

1. Clone this repository
2. Download [uv](https://docs.astral.sh/uv/getting-started/installation/)
3. Run the following command in the root directory:

```sh
uv sync
```

Now you can start running the data pipelines!

## Pipeline settings

The subcohort size, study end date and default seed are configured in `src/pipeline_config.py`.

## Dependencies

Python (managed by `uv sync`, see `pyproject.toml`):
- [`polars`](https://pola.rs/) — fast dataframe processing
- [`requests`](https://docs.python-requests.org/) — HTTP downloads
- [`scikit-learn`](https://scikit-learn.org/) — TF-IDF preprocessing/vectorization
- [`statsmodels`](https://www.statsmodels.org/) — legacy logistic regression models (being phased out, see `docs/survival_migration.md`)

R (install separately - not managed by `uv sync`; scripts are run with `Rscript <file>.R`):
- [`survival`](https://cran.r-project.org/package=survival) — Cox models and PH diagnostics; usually included as a recommended R package, otherwise install with `install.packages("survival")`.
- [`glmnet`](https://glmnet.stanford.edu/) — elastic-net regularization (`072_tfidf_lasso_glmnet_legacy.R`, `052_cox_context_style_tfidf.R`; `install.packages("glmnet")`)
- `readr` — CSV I/O in `072_tfidf_lasso_glmnet_legacy.R` (`install.packages("readr")`)

## Directory Structure

```
judicial_signals/
├── raw_data/                           # Raw XML files
│   ├── 001_legislation_download/       # Staatsblad and memorandum XML downloaded by 001
│   ├── 02_judgement/                   # Court judgement XML downloaded by 020
│   └── 03_judgement/                   # Sampled court judgement XML downloaded by 032
├── manual_data/                        # Hand-curated inputs (tracked in git): 020_judgement_manual_eclis.txt
├── processed_data/                     # Intermediate and final CSVs
├── logs/                               # Download failure logs
├── src/                                # Utility modules
│   ├── courts.py                       # Dutch court URI → name/ECLI lookup; court_type() used by 040 and 041
│   ├── xml_helpers.py                  # XML parsing utilities for rechtspraak.nl
│   ├── evaluation_helpers.py           # Metrics and reporting for model evaluation
│   ├── statsmodels_helpers.py          # Shared helpers for statsmodels logistic models
│   ├── pipeline_config.py              # Shared pipeline settings (case-cohort constants, setting seed) for Python and R
│   ├── cox_covariates.R                # Shared court_type/subject prep for the Cox models (used by 050-052)
│   └── tfidf_preprocessing.py          # Shared text-cleaning rules for TF-IDF (used by 043, 070_legacy)
├── docs/
│   └── survival_migration.md           # Log of the classification -> Cox pivot, phase by phase
├── 001_legislation_download.py
├── 002_legislation_extract_ecli.py
├── 010_legislation_download_legacy.py
├── 011_legislation_find_ecli_legacy.py
├── 020_judgement_cited_download.py
├── 021_judgement_cited_meta.py
├── 022_judgement_cited_fulltext.py
├── 023_judgement_citation_dates.py
├── 030_judgement_not_cited_search.py
├── 031_judgement_not_cited_remove_overlap.py
├── 032_judgement_not_cited_sample_random.py
├── 033_judgement_not_cited_meta.py
├── 034_judgement_not_cited_fulltext.py
├── 040_distribution_summary.py
├── 041_build_survival_cohort.py
├── 042_stylistic_extract_survival.py
├── 043_tfidf_preprocess_survival.py
├── 044_tfidf_vectorize_survival.py
├── 050_cox_context.R
├── 051_cox_context_style.R
├── 052_cox_context_style_tfidf.R
├── 070_tfidf_preprocess_legacy.py
├── 071_tfidf_vectorize_legacy.py
├── 072_tfidf_lasso_glmnet_legacy.R
├── 073_tfidf_logistic_legacy.py
├── 080_combined_logistic_legacy.py
├── 090_survival_results_summary.R
├── pyproject.toml
├── uv.lock
├── LICENSE
└── README.md
```

## Data Pipeline

### Step 1: Legislation

Download and process Staatsblad legislation and linked explanatory memoranda.

| Script | Purpose |
|--------|---------|
| `001_legislation_download.py` | Lists Acts and AMvBs, links memoranda and downloads XML files |
| `002_legislation_extract_ecli.py` | Extracts ECLIs from Staatsblad and memorandum XML files, including document-level citation links |

### Step 2: Court judgements (cited)

Download court judgements cited in legislation or linked memoranda.

| Script | Purpose |
|--------|---------|
| `020_judgement_cited_download.py` | Downloads court judgements found by 002 plus the repaired ECLIs in `manual_data/020_judgement_manual_eclis.txt` (`<ECLI> : <stb-id> [& <stb-id>]`, so `023` can date them) |
| `021_judgement_cited_meta.py` | Extracts metadata (court, date, procedure, etc.) from cited judgements |
| `022_judgement_cited_fulltext.py` | Extracts full text from cited judgements |
| `023_judgement_citation_dates.py` | Computes each cited judgement's earliest linked Staatsblad date from 001 and 020; for a memorandum citation, uses the linked Act's date |

### Step 3: Court judgements (not_cited)

Download a comparison set of court judgements that are not cited in legislation.

| Script | Purpose |
|--------|---------|
| `030_judgement_not_cited_search.py` | Searches rechtspraak.nl API for ECLIs and saves to txt |
| `031_judgement_not_cited_remove_overlap.py` | Removes cited ECLIs from the not_cited pool, overwriting the 030 list to produce the sampling frame |
| `032_judgement_not_cited_sample_random.py` | Draws the case-cohort subcohort `src.pipeline_config.SUBCOHORT_SIZE`, and downloads it |
| `033_judgement_not_cited_meta.py` | Extracts metadata from the subcohort sample |
| `034_judgement_not_cited_fulltext.py` | Extracts full text from the subcohort sample |

### Step 4: Prepare the survival cohort

Build the case-cohort survival table and its stylistic and TF-IDF features. The distribution summary is an independent descriptive check.

| Script | Purpose |
|----------|----------|
| `040_distribution_summary.py` | Compares court type and year across cited, sampled and full not-cited groups; compares subject for cited and sampled judgments only |
| `041_build_survival_cohort.py` | Builds the case-cohort survival table: cited + subcohort judgements tagged with `event`/`time_days`/`weight` columns |
| `042_stylistic_extract_survival.py` | Computes `length`/`avg_word_length` for every row in the survival cohort (0 where `has_usable_text` is false; not dropped) |
| `043_tfidf_preprocess_survival.py` | Cleans judgement text for TF-IDF |
| `044_tfidf_vectorize_survival.py` | Fits TF-IDF (max 1000 features) for the survival cohort |

### Step 5: Cox models

| Script | Purpose |
|--------|----------|
| `050_cox_context.R` | Weighted Cox model using court type and legal subject; outputs hazard ratios and PH diagnostics |
| `051_cox_context_style.R` | Adds stylistic features to the context model; excludes judgements without usable text |
| `052_cox_context_style_tfidf.R` | Exploratory two-stage Cox model adding penalized TF-IDF features; outputs coefficients and bootstrap lexical stability |

For `052`, `selection_frequency` is the fraction of successful bootstrap replicates selecting each TF-IDF term. Stability uses `lambda.min` by default; the reported coefficients use `lambda.1se`. See `docs/survival_migration.md` for the modelling rationale.

### Step 6: Results summary

| Script | Purpose |
|--------|----------|
| `090_survival_results_summary.R` | Writes HR/CI and PH diagnostics for `050`/`051`, plus concordance comparisons for `050`/`051`/`052`. Prints `052` coefficients and lexical stability separately when available |

## Legacy scripts

These retained scripts are not part of the current survival pipeline:

- `010_legislation_download_legacy.py` and `011_legislation_find_ecli_legacy.py`: the previous legislation pipeline.
- `070_tfidf_preprocess_legacy.py`, `071_tfidf_vectorize_legacy.py`, `072_tfidf_lasso_glmnet_legacy.R`, and `073_tfidf_logistic_legacy.py`: TF-IDF preprocessing and logistic models.
- `080_combined_logistic_legacy.py`: combined logistic model.

Some require an existing `processed_data/040_combine_dataset_<seed>.csv` or other legacy outputs, including `060_stylistic_features_<seed>.csv`; their generators have been removed from the repository.

## Contact

This is a project by the [ODISSEI Social Data Science team](https://odissei-soda.nl/). Do you have questions, suggestions or remarks? Feel free to contact [Wendy Yan](https://github.com/xWendyyy)

<img src="https://odissei-soda.nl/images/logos/soda_logo.svg" alt="SoDa logo" width="250px"/>

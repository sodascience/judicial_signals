# Judicial Signals

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=fff)
![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)

This project explores the relationship between judicial signals in Dutch court judgements and legislative amendments. The research question guiding the project is: 

To what extent are textual characteristics of Dutch court decisions associated with legislative uptake, beyond contextual characteristics such as court type and legal subfield?

This project downloads and processes Dutch legislation (from Staatsblad) and court judgements (from rechtspraak.nl). The analysis is migrating from an early logistic-classification approach to an explanatory Cox proportional-hazards design (time from judgement to first legislative citation); see `docs/survival_migration.md` for the in-progress rationale and status.

## Installation

1. Clone this repository
2. Download [uv](https://docs.astral.sh/uv/getting-started/installation/)
3. Run the following command in the root directory:

```sh
uv sync
```

Now you can start running the data pipelines!

## Local-only snapshots of expensive outputs

`raw_data/` and `processed_data/` are both entirely gitignored by this repo - their contents are pipeline output, not source, and most of it is large and/or expensive to regenerate (everything in `raw_data/` came from an individual live API call; `processed_data/030_judgement_not_cited_all_eclis.txt` needs a long live search across every target court, 2013-2025). Losing either is expensive to recover from (hours of re-downloading or re-scraping), so both are worth protecting against an accidental `rm` the same way source code is: with git - just not *this* repo's git, and never pushed anywhere.

Each directory has its own separate, local-only git repository (`raw_data/.git`, `processed_data/.git`), each with no remote configured. Because they're separate repositories, this is invisible to `git status`/`git add` in the main repo and cannot be pushed to GitHub by any normal git command - there's nothing to push to.

This only lives on whoever's machine set it up - it is not shared via this repo and does not protect anyone else's copy. After cloning, each person who wants this protection sets it up themselves:

```sh
cd processed_data && git init
cd ../raw_data && git init
```

**To snapshot `processed_data/`** (from inside that directory): plain `git add -A && git commit -m "..."` works - nothing tracked by the main repo sits inside it except `.RData`/`.Rhistory`, so its own `.git/info/exclude` rules (everything except common junk like `.DS_Store`) apply cleanly.

**To snapshot `raw_data/`** (from inside that directory), you need `git add -f -A && git commit -m "..."` - the `-f` is required, not optional. `raw_data/.gitignore` (tracked by the *main* repo, a blanket `*` so nothing here is ever visible to it) physically sits inside this directory too, so this nested repo's own gitignore resolution reads it as well - and a tracked `.gitignore` beats rules in `.git/info/exclude` when they conflict (confirmed directly: a negation added there did nothing on its own). Editing `raw_data/.gitignore` itself is not an option either, since that would weaken the *main* repo's ignore rule too. `-f` forces past the ignore rule for this one `git add` without changing it for anyone else. **A plain `git add -A` here will silently stage nothing** - worth remembering, since it fails quietly rather than with an error.

Take a new snapshot after a run adds meaningful new data to either directory. To track only specific files rather than everything, edit that directory's `.git/info/exclude` (see the comments already in each for the full reasoning).

## Testing with synthetic data

`sample_data/` contains a small, committed, fully synthetic dataset for testing `041` and `042` onward (cohort assembly through modeling and reporting - the survival pipeline, plus the distribution-comparison script) without real data or network access. It does not cover `010`-`040` (legislation/judgement download and XML parsing), which need a live connection to rechtspraak.nl/officielebekendmakingen.nl and aren't practical to fake convincingly.

ECLIs in the sample data use an obviously-fake court code (`ECLI:NL:SAMPLE:...`) so they can never be confused with a real case. All dates are internally consistent (every citation postdates its judgement) - this is a clean golden-path fixture, not a stress test; edge cases (undated citations, textless judgements, a corrupted negative-duration date) are already exercised by each script's own development testing - see `docs/survival_migration.md`.

### Usage

Copy the four sample files into `processed_data/` under the filenames the pipeline expects, then run scripts `041` onward as normal:

```sh
cp sample_data/022_judgement_cited_fulltext_sample.csv processed_data/022_judgement_cited_fulltext.csv
cp sample_data/025_judgement_citation_dates_sample.csv processed_data/025_judgement_citation_dates.csv
cp sample_data/030_judgement_not_cited_all_eclis_sample.txt processed_data/030_judgement_not_cited_all_eclis.txt
cp sample_data/034_judgement_not_cited_fulltext_sample.csv processed_data/034_judgement_not_cited_fulltext_42.csv

# 041 reads 021/033's metadata-only filenames rather than 022/034's metadata+fulltext
# ones - same columns, so the same sample files work under either name.
cp sample_data/022_judgement_cited_fulltext_sample.csv processed_data/021_judgement_cited_meta.csv
cp sample_data/034_judgement_not_cited_fulltext_sample.csv processed_data/033_judgement_not_cited_meta_42.csv
uv run python3 041_distribution_summary.py

uv run python3 042_build_survival_cohort.py
uv run python3 043_stylistic_extract_survival.py
uv run python3 044_theory_constructs_placeholder.py
uv run python3 045_tfidf_preprocess_survival.py
uv run python3 046_tfidf_vectorize_survival.py

Rscript 050_context_cox.R
Rscript 051_context_style_cox.R
Rscript 052_context_style_theory_cox.R
Rscript 053_elastic_net_cox.R
Rscript 090_survival_results_summary.R
```

Everything these scripts write goes to `processed_data/`, which is gitignored except for the tracked `.RData`/`.Rhistory` files (leave those alone) - safe to delete and regenerate at any time.

The same two files (`022`, `034`) also feed the legacy classification pipeline's `040_combine_dataset_legacy.py`, and from there `060`/`070` (verified directly) - the sample data works for both tracks, since `042` and `040` are just two different downstream uses of the same underlying judgement data.

### Regenerating or extending the sample data

`sample_data/generate_sample_data.py` produced the committed files and documents exactly how (courts, subjects, vocabulary, sizes, date ranges). Edit the constants at the top of the script (`N_CITED`, `N_SUBCOHORT`, `N_POPULATION`, etc.) and re-run it to regenerate:

```sh
uv run python3 sample_data/generate_sample_data.py
```

## Dependencies

Python (managed by `uv sync`, see `pyproject.toml`):
- [`polars`](https://pola.rs/) — fast dataframe processing
- [`requests`](https://docs.python-requests.org/) — HTTP downloads
- [`scikit-learn`](https://scikit-learn.org/) — TF-IDF preprocessing/vectorization
- [`statsmodels`](https://www.statsmodels.org/) — legacy logistic regression models (being phased out, see `docs/survival_migration.md`)

R (install separately - not managed by `uv sync`; scripts are run with `Rscript <file>.R`):
- `survival` — ships with base R, no install needed. Cox models (`050_context_cox.R`) and PH diagnostics.
- [`glmnet`](https://glmnet.stanford.edu/) — elastic-net regularization (`072_tfidf_lasso_glmnet_legacy.R`, `053_elastic_net_cox.R`; `install.packages("glmnet")`)
- `readr` — CSV I/O in `072_tfidf_lasso_glmnet_legacy.R` (`install.packages("readr")`)

## Directory Structure

```
judicial_signals/
├── raw_data/                           # Raw XML files
│   ├── 01_legislation/                 # Staatsblad XML downloaded by 010
│   ├── 02_judgement/                   # Court judgement XML downloaded by 020
│   └── 03_judgement/                   # Court judgement XML downloaded by 030
├── manual_data/                        # Hand-curated inputs (tracked in git): 020_judgement_manual_eclis.txt
├── processed_data/                     # Intermediate and final CSVs
├── sample_data/                        # Committed synthetic fixtures - see "Testing with synthetic data"
├── logs/                               # Download failure logs
├── src/                                # Utility modules
│   ├── courts.py                       # Dutch court URI → name/ECLI lookup; court_type() used by 041 and 042
│   ├── xml_helpers.py                  # XML parsing utilities for rechtspraak.nl
│   ├── evaluation_helpers.py           # Metrics and reporting for model evaluation
│   ├── statsmodels_helpers.py          # Shared helpers for statsmodels logistic models
│   ├── text_eligibility.py             # Shared "has extractable text" check (used by 040_legacy, 042)
│   ├── cohort_config.py                # Shared case-cohort constants (SUBCOHORT_SIZE, STUDY_END_DATE)
│   ├── manual_eclis.py                 # Parser for manual_data/020_judgement_manual_eclis.txt
│   ├── cox_covariates.R                # Shared court_type/subject prep for the Cox models (pools rare levels, sets reference level; used by 050-053)
│   ├── stylistic_features.py           # Shared word-count/avg-word-length extraction (used by 043, 060_legacy)
│   └── tfidf_preprocessing.py          # Shared text-cleaning rules for TF-IDF (used by 045, 070_legacy)
├── docs/
│   └── survival_migration.md           # Log of the classification -> Cox pivot, phase by phase
├── 010_legislation_download.py
├── 011_legislation_find_ecli.py
├── 020_judgement_cited_download.py
├── 021_judgement_cited_meta.py
├── 022_judgement_cited_fulltext.py
├── 025_judgement_citation_dates.py
├── 030_judgement_not_cited_search.py
├── 031_judgement_not_cited_remove_overlap.py
├── 032_judgement_not_cited_sample_random.py
├── 033_judgement_not_cited_meta.py
├── 034_judgement_not_cited_fulltext.py
├── 040_combine_dataset_legacy.py
├── 041_distribution_summary.py
├── 042_build_survival_cohort.py
├── 043_stylistic_extract_survival.py
├── 044_theory_constructs_placeholder.py
├── 045_tfidf_preprocess_survival.py
├── 046_tfidf_vectorize_survival.py
├── 050_context_cox.R
├── 051_context_style_cox.R
├── 052_context_style_theory_cox.R
├── 053_elastic_net_cox.R
├── 060_stylistic_extract_legacy.py
├── 061_stylistic_logistic_legacy.py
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

Download and process Dutch Staatsblad (Officiële bekendmakingen) legislation XML files.

| Script | Purpose |
|--------|---------|
| `010_legislation_download.py` | Downloads legislation XML files from officielebekendmakingen.nl |
| `011_legislation_find_ecli.py` | Finds and saves ECLI court case reference numbers from legislation XMLs |

### Step 2: Court judgements (cited)

Download court judgements that are explicitly cited in legislation.

| Script | Purpose |
|--------|---------|
| `020_judgement_cited_download.py` | Downloads court judgements found by 011 - cited judgements - plus the repaired ECLIs in `manual_data/020_judgement_manual_eclis.txt` (`<ECLI> : <stb-id> [& <stb-id>]`, so `025` can date them) |
| `021_judgement_cited_meta.py` | Extracts metadata (court, date, procedure, etc.) from cited judgements |
| `022_judgement_cited_fulltext.py` | Extracts full text from cited judgements |
| `025_judgement_citation_dates.py` | Computes each cited judgement's first legislative citation date, from 010 and 020 output |

### Step 3: Court judgements (not_cited)

Download a comparison set of court judgements that are not cited in legislation.

| Script | Purpose |
|--------|---------|
| `030_judgement_not_cited_search.py` | Searches rechtspraak.nl API for ECLIs and saves to txt |
| `031_judgement_not_cited_remove_overlap.py` | Removes cited ECLIs from the not_cited pool, producing the case-cohort subcohort sampling frame |
| `032_judgement_not_cited_sample_random.py` | Draws the case-cohort subcohort (`src.cohort_config.SUBCOHORT_SIZE`, not matched 1:1 to cited count) and downloads it |
| `033_judgement_not_cited_meta.py` | Extracts metadata from the subcohort sample |
| `034_judgement_not_cited_fulltext.py` | Extracts full text from the subcohort sample |

### Step 4: Combine and summarize

Two parallel outputs currently exist during the survival-analysis migration (see `docs/survival_migration.md`): the original balanced classification dataset (`040`), kept until the Cox models fully replace the logistic ones, and the new case-cohort survival table (`042`).

| Script | Purpose |
|----------|----------|
| `040_combine_dataset_legacy.py` | *(legacy)* Combines cited and not_cited metadata + full text into one balanced binary classification dataset |
| `041_distribution_summary.py` | Compares cited, sampled not-cited and full not-cited population based upon court type, year and subfield of law |
| `042_build_survival_cohort.py` | Builds the case-cohort survival table: cited + subcohort judgements tagged with `event`/`time_days`/`weight` columns |
| `043_stylistic_extract_survival.py` | Computes `length`/`avg_word_length` for every row in the survival cohort (0 where `has_usable_text` is false; not dropped) |
| `044_theory_constructs_placeholder.py` | *(placeholder, not real)* Generates random `theory_*` presence flags per ECLI so model 3 (context + style + theory) can be built and tested before a validated annotation pipeline exists. See script docstring. |
| `045_tfidf_preprocess_survival.py` | Cleans judgement text for the survival cohort (same rules as legacy `070_tfidf_preprocess_legacy.py`, shared via `src/tfidf_preprocessing.py`) |
| `046_tfidf_vectorize_survival.py` | Fits TF-IDF (max 1000 features) for the survival cohort; feeds model 4's elastic-net Cox fit |


### Step 5: Context model (Cox model 1 of the cumulative structure)

`050_meta_logistic.py` (legacy logistic baseline) has been retired and replaced. Run with `Rscript 050_context_cox.R`.

| Script | Purpose |
|--------|----------|
| `050_context_cox.R` | Weighted Cox model (court type, legal subject only) on the case-cohort survival table; outputs a hazard ratio table and `cox.zph` PH diagnostics |

### Step 5b: Context + style model (Cox model 2)

| Script | Purpose |
|--------|----------|
| `051_context_style_cox.R` | Weighted Cox model adding `043`'s stylistic features on top of model 1's covariates; excludes rows with no extractable text (a style model needs text to have a style) |

### Step 5c: Context + style + theory model (Cox model 3)

`theory_*` covariates are currently placeholder data (see `044`) - this model's coefficients for those terms are not interpretable until a real annotation pipeline replaces `044`. The saved hazard-ratio table flags which rows are placeholders.

| Script | Purpose |
|--------|----------|
| `052_context_style_theory_cox.R` | Weighted Cox model adding `044`'s (placeholder) theory-construct columns on top of model 2's covariates, picked up dynamically by the `theory_` column prefix |

### Step 6: Stylistic model *(legacy)*

`060_stylistic_extract_legacy.py` still serves the not-yet-retired legacy `080_combined_logistic_legacy.py` path; its word-counting logic is now shared with `043` via `src/stylistic_features.py` rather than duplicated.

| Script | Purpose |
|--------|----------|
| `060_stylistic_extract_legacy.py` | Extracts stylistic features from judgement text |
| `061_stylistic_logistic_legacy.py` | Fit logistic regression on stylistic features only |

### Step 7: TF-IDF model *(legacy)*

`070`'s text-cleaning logic is now shared with `045` via `src/tfidf_preprocessing.py` rather than duplicated. The LASSO-then-refit approach in `072`/`073` below (select features via LASSO, then report ordinary-regression p-values on the same data) is exactly what model 4 (Step 7b) does *not* do.

| Script | Purpose |
|--------|----------|
| `070_tfidf_preprocess_legacy.py` | Cleans and preprocesses judgement texts (lowercasing, punctuation removal, etc.) |
| `071_tfidf_vectorize_legacy.py` | Fits a TF-IDF vectorizer (1000 features) and saves the document-term matrix |
| `072_tfidf_lasso_glmnet_legacy.R` | LASSO logistic model on TF-IDF features |
| `073_tfidf_logistic_legacy.py` | Fit logistic regression on TF-IDF features kept by LASSO |

### Step 7b: Exploratory penalized lexical model (Cox model 4)

This model currently ignores the `theory_*` placeholder data (`use_theory <- FALSE` at the top of `053`; `044` is not read or required) - flip it only once `044` is replaced by validated annotations. `tfidf_*` coefficients from the single lambda.1se fit are not the primary result: **`selection_frequency` in the stability table is** - the fraction of stratified bootstrap replicates where each term was selected, reported instead of p-values (with `mean_coef`, `mean_coef_when_selected` and `frac_positive_when_selected` columns for direction: a term selected every time but with a flipping sign is not a reliable signal) (per the brief, exploratory lexical results get stability, not conventional inference).

| Script | Purpose |
|--------|----------|
| `053_elastic_net_cox.R` | Two-stage elastic-net Cox: `coxph` fits context/style (and theory, if enabled) unpenalized, then `glmnet family="cox"` fits only the TF-IDF terms with that linear predictor as an offset (glmnet's `penalty.factor=0` is unreliable here - see `docs/survival_migration.md`); outputs a coefficient/HR table and a bootstrap-based lexical stability table |

### Step 8: Combined model

| Script | Purpose |
|--------|----------|
| `080_combined_logistic_legacy.py` | Fit logistic regression combining metadata, stylistic, and TF-IDF features |

### Step 9: Summary

`090_confusion_matrix_summary.py` has been retired - accuracy/precision/recall/F1 are the wrong lens for an explanatory survival design. Its replacement reads each model script's own saved outputs (nothing is refit) and reports what the brief asks for instead: hazard ratios + 95% CI for models 1-3, concordance for all four, `cox.zph` PH diagnostics (flagging any placeholder/`theory_*` term separately, since a PH "violation" there isn't a real finding), and model 4's penalized coefficients + bootstrap lexical stability - deliberately kept in a separate table from models 1-3's HR/CI table rather than merged, since it has no CI or p-value at all (that absence is the point of the exploratory/penalized framing, not a gap to paper over).

| Script | Purpose |
|--------|----------|
| `090_survival_results_summary.R` | Compiles HR/CI (models 1-3), concordance (all 4), PH diagnostics, and model 4's penalized coefficients + lexical stability into `processed_data/090_*.csv`. Model 3 (`052`, placeholder theory) is optional: skipped with a note if its outputs are absent |

## Contact

This is a project by the [ODISSEI Social Data Science team](https://odissei-soda.nl/). Do you have questions, suggestions or remarks? Feel free to contact [Wendy Yan](https://github.com/xWendyyy)

<img src="https://odissei-soda.nl/images/logos/soda_logo.svg" alt="SoDa logo" width="250px"/>

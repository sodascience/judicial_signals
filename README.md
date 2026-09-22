# Judicial Signals

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=fff)
![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)

This project explores the relationship between judicial signals in Dutch court judgements and legislative amendments. The research question guiding the project is: 

To what extent are textual characteristics of Dutch court decisions associated with legislative uptake, beyond contextual characteristics such as court type and legal subfield?

This project downloads and processes Dutch legislation (from Staatsblad) and court judgements (from rechtspraak.nl), then fits logistic regression models to estimate those associations.

## Planned survival analysis

The [cohort and outcome specification](analysis/cohort_and_outcome.md) defines
eligibility, first explicit legislative citation, follow-up, censoring, and date
exceptions for the planned survival analysis. Its versioned design is stored in
[cohort_spec.json](analysis/cohort_spec.json), with an executable CSV contract in
[src/cohort_schema.py](src/cohort_schema.py). This is Step 1 of the transition;
the existing pipeline below still builds binary datasets and logistic models.

Validate a future survival table with
`python -m src.cohort_schema processed_data/cohort_survival.csv`.
Run the contract tests with `python -m unittest discover -s tests -v`.

## Installation

1. Clone this repository
2. Download [uv](https://docs.astral.sh/uv/getting-started/installation/)
3. Run the following command in the root directory:

```sh
uv sync
```

Now you can start running the data pipelines!

## Dependencies

- [`polars`](https://pola.rs/) — fast dataframe processing
- [`requests`](https://docs.python-requests.org/) — HTTP downloads
- [`scikit-learn`](https://scikit-learn.org/) — TF-IDF preprocessing/vectorization
- [`statsmodels`](https://www.statsmodels.org/) — logistic regression models

## Directory Structure

```
judicial_signals/
├── raw_data/                           # Raw XML files
│   ├── 01_legislation/                 # Staatsblad XML downloaded by 010
│   ├── 02_judgement/                   # Court judgement XML downloaded by 020
│   └── 03_judgement/                   # Court judgement XML downloaded by 030
├── processed_data/                     # Intermediate and final CSVs
├── logs/                               # Download failure logs
├── src/                                # Utility modules
│   ├── courts.py                       # Dutch court URI → name/ECLI lookup
│   ├── xml_helpers.py                  # XML parsing utilities for rechtspraak.nl
│   ├── evaluation_helpers.py           # Metrics and reporting for model evaluation
│   └── statsmodels_helpers.py          # Shared helpers for statsmodels logistic models
├── 010_legislation_download.py
├── 011_legislation_find_ecli.py
├── 020_judgement_cited_download.py
├── 021_judgement_cited_meta.py
├── 022_judgement_cited_fulltext.py
├── 030_judgement_not_cited_search.py
├── 031_judgement_not_cited_remove_overlap.py
├── 032_judgement_not_cited_sample_random.py
├── 033_judgement_not_cited_meta.py
├── 034_judgement_not_cited_fulltext.py
├── 040_combine_dataset.py
├── 041_distribution_summary.py
├── 050_meta_logistic.py
├── 060_stylistic_extract.py
├── 061_stylistic_logistic.py
├── 070_tfidf_preprocess.py
├── 071_tfidf_vectorize.py
├── 072_tfidf_lasso_glmnet.R
├── 073_tfidf_logistic.py
├── 080_combined_logistic.py
├── 090_confusion_matrix_summary.py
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
| `020_judgement_cited_download.py` | Downloads court judgements found by 011 - cited judgements |
| `021_judgement_cited_meta.py` | Extracts metadata (court, date, procedure, etc.) from cited judgements |
| `022_judgement_cited_fulltext.py` | Extracts full text from cited judgements |

### Step 3: Court judgements (not_cited)

Download a comparison set of court judgements that are not cited in legislation.

| Script | Purpose |
|--------|---------|
| `030_judgement_not_cited_search.py` | Searches rechtspraak.nl API for ECLIs and saves to txt |
| `031_judgement_not_cited_remove_overlap.py` | Removes judgements that appear in both cited and not_cited datasets (conflicting labels), raw data untouched |
| `032_judgement_not_cited_sample_random.py` | Creates/downloads a uniform random seed-based not_cited sample |
| `033_judgement_not_cited_meta.py` | Extracts metadata from the seed-based not_cited sample |
| `034_judgement_not_cited_fulltext.py` | Extracts full text from the seed-based not_cited sample |

### Step 4: Combine and summarize

Build a binary labelled dataset (legislative_citation = 1 for cited, 0 for not_cited) and prepare text features.

| Script | Purpose |
|----------|----------|
| `040_combine_dataset.py` | Combines cited and not_cited metadata + full text into one binary dataset |
| `041_distribution_summary.py` | Compares cited, sampled not-cited and full not-cited population based upon court type, year and subfield of law |


### Step 5: Baseline model

| Script | Purpose |
|--------|----------|
| `050_meta_logistic.py` | Fit baseline logistic regression on metadata features only (court, subject, year) |

### Step 6: Stylistic model

| Script | Purpose |
|--------|----------|
| `060_stylistic_extract.py` | Extracts stylistic features from judgement text |
| `061_stylistic_logistic.py` | Fit logistic regression on stylistic features only |

### Step 7: TF-IDF model

| Script | Purpose |
|--------|----------|
| `070_tfidf_preprocess.py` | Cleans and preprocesses judgement texts (lowercasing, punctuation removal, etc.) |
| `071_tfidf_vectorize.py` | Fits a TF-IDF vectorizer (1000 features) and saves the document-term matrix |
| `072_tfidf_lasso_glmnet.R` | LASSO logistic model on TF-IDF features |
| `073_tfidf_logistic.py` | Fit logistic regression on TF-IDF features kept by LASSO |

### Step 8: Combined model

| Script | Purpose |
|--------|----------|
| `080_combined_logistic.py` | Fit logistic regression combining metadata, stylistic, and TF-IDF features |

### Step 9: Summary

| Script | Purpose |
|--------|----------|
| `090_confusion_matrix_summary.py` | Compiles confusion matrices and metrics summary for all models |

## Contact

This is a project by the [ODISSEI Social Data Science team](https://odissei-soda.nl/). Do you have questions, suggestions or remarks? Feel free to contact [Wendy Yan](https://github.com/xWendyyy)

<img src="https://odissei-soda.nl/images/logos/soda_logo.svg" alt="SoDa logo" width="250px"/>

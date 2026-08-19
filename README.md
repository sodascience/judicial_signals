# Judicial Signals

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=fff)
![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)

How do judicial signals lead to changes in Dutch legislation? This project explores the relationship between Dutch court judgements where a legislative flaw is 'signalled'  

Which characteristics of judicial signals about legislative flaws in Dutch court rulings increase or decrease the likelihood probability of legislative responsiveness

This project explores the relationship between judicial signals in Dutch court judgements and legislative amendments. It downloads and processes Dutch legislation (from Staatsblad) and court judgements (from rechtspraak.nl), then fits logistic regression models to estimate associations between case features and legislation linkage.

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
- [`scikit-learn`](https://scikit-learn.org/) — TF-IDF vectorization and logistic regression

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
│   ├── combine_helpers.py              # Helpers for linking legislation to judgements
│   └── evaluation_helpers.py           # Metrics and reporting for model evaluation
├── 010_legislation_download.py
├── 011_legislation_find_ecli.py
├── 020_judgement_cited_download.py
├── 021_judgement_cited_meta.py
├── 022_judgement_cited_fulltext.py
├── 030_judgement_not_cited_search.py
├── 031_judgement_not_cited_remove_overlap.py
├── 032_judgement_not_cited_sample_download.py
├── 033_judgement_not_cited_meta.py
├── 034_judgement_not_cited_fulltext.py
├── 035_judgement_not_cited_statistics.py
├── 040_combine_meta.py
├── 041_combine_fulltext.py
├── 050_logistic_meta.py
├── 060_stylistic_extract.py
├── 061_logistic_stylistic.py
├── 070_tfidf_preprocess.py
├── 071_tfidf_vectorize.py
├── 072_logistic_tfidf.py
├── 080_logistic_combined.py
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
| `032_judgement_not_cited_sample_download.py` | Downloads a seed-based sample of not_cited judgement XMLs |
| `033_judgement_not_cited_meta.py` | Extracts metadata from the seed-based not_cited sample |
| `034_judgement_not_cited_fulltext.py` | Extracts full text from the seed-based not_cited sample |
| `035_judgement_not_cited_statistics.py` | Descriptive statistics for the seed-based not_cited sample |

### Step 4: Combine and preprocess

Build a binary labelled dataset (legislative_citation = 1 for cited, 0 for not_cited) and prepare text features.

| Script | Purpose |
|----------|----------|
| `040_combine_meta.py` | Combines cited and not_cited metadata + full text into one binary dataset |
| `041_combine_fulltext.py` | Deprecated compatibility wrapper for the unified combine output |

### Step 5: Metadata model

| Script | Purpose |
|--------|----------|
| `050_logistic_meta.py` | Fit logistic regression on metadata features only (court, subject, year) |

### Step 6: Stylistic model

| Script | Purpose |
|--------|----------|
| `060_stylistic_extract.py` | Extracts stylistic features (length, complexity) from judgement text — placeholder |
| `061_logistic_stylistic.py` | Fit logistic regression on stylistic features — placeholder |

### Step 7: TF-IDF model

| Script | Purpose |
|--------|----------|
| `070_tfidf_preprocess.py` | Cleans and preprocesses judgement texts (lowercasing, punctuation removal, etc.) |
| `071_tfidf_vectorize.py` | Fits a TF-IDF vectorizer (1000 features) and saves the document-term matrix |
| `072_logistic_tfidf.py` | Fit logistic regression on TF-IDF text features only |

### Step 8: Combined model

| Script | Purpose |
|--------|----------|
| `080_logistic_combined.py` | Fit logistic regression combining metadata, stylistic, and TF-IDF features |

### Step 9: Summary

| Script | Purpose |
|--------|----------|
| `090_confusion_matrix_summary.py` | Compiles metrics and coefficients summary for all models |

## Contact

This is a project by the [ODISSEI Social Data Science team](https://odissei-soda.nl/). Do you have questions, suggestions or remarks? Feel free to contact [Wendy Yan](https://github.com/xWendyyy)

<img src="https://odissei-soda.nl/images/logos/soda_logo.svg" alt="SoDa logo" width="250px"/>

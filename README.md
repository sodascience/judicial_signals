# Judicial Signals

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=fff)
![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)

How do judicial signals lead to changes in Dutch legislation? This project explores the relationship between judicial signals in Dutch court judgements and legislative amendments. It downloads and processes Dutch legislation (Staatsblad) and court judgements (rechtspraak.nl), then trains logistic regression models to predict which court judgements are linked to legislative changes.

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
- [`numpy`](https://numpy.org/) — numerical operations
- [`scikit-learn`](https://scikit-learn.org/) — TF-IDF vectorization and logistic regression
- [`nltk`](https://www.nltk.org/) — text preprocessing and stopword filtering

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
│   └── combine_helpers.py              # Helpers for linking legislation to judgements
├── 010_legislation_download.py
├── 011_legislation_find_ecli.py
├── 012_legislation_wijzig.py
├── 013_legislation_fulltext.py
├── 020_judgement_linked_download.py
├── 021_judgement_linked_meta.py
├── 022_judgement_linked_fulltext.py
├── 030_judgement_notlinked_search.py
├── 031_judgement_notlinked_remove_overlap.py
├── 032_judgement_notlinked_sample_download.py
├── 033_judgement_notlinked_meta.py
├── 034_judgement_notlinked_fulltext.py
├── 035_judgement_notlinked_statistics.py
├── 040_combine_meta.py
├── 041_combine_fulltext.py
├── 050_tfidf_preprocess.py
├── 051_tfidf_vectorize.py
├── 060_logistic_meta.py
├── 061_logistic_tfidf.py
├── 070_logistic_combinemetatfidf.py
├── 080_confusion_matrix_summary.py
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
| `012_legislation_wijzig.py` | Extracts `wijzig=goed` entries from legislation XML |
| `013_legislation_fulltext.py` | Extracts full text from legislation XML |

### Step 2: Court judgements (linked)

Download court judgements that are explicitly cited in legislation.

| Script | Purpose |
|--------|---------|
| `020_judgement_linked_download.py` | Downloads court judgements found by 011 - linked judgements |
| `021_judgement_linked_meta.py` | Extracts metadata (court, date, procedure, etc.) from linked judgements |
| `022_judgement_linked_fulltext.py` | Extracts full text from linked judgements |

### Step 3: Court judgements (not linked)

Download a comparison set of court judgements that are not cited in legislation.

| Script | Purpose |
|--------|---------|
| `030_judgement_notlinked_search.py` | Searches rechtspraak.nl API for ECLIs and saves to txt |
| `031_judgement_notlinked_remove_overlap.py` | Removes judgements that appear in both linked and not-linked datasets (conflicting labels), raw data untouched |
| `032_judgement_notlinked_sample_download.py` | Downloads a seed-based sample of not-linked judgement XMLs |
| `033_judgement_notlinked_meta.py` | Extracts metadata from the seed-based not-linked sample |
| `034_judgement_notlinked_fulltext.py` | Extracts full text from the seed-based not-linked sample |
| `035_judgement_notlinked_statistics.py` | Descriptive statistics for the seed-based not-linked sample |

### Step 4: Combine and preprocess

Build a binary labelled dataset (linked = 1, not linked = 0) and prepare text features.

| Script | Purpose |
|--------|---------|
| `040_combine_meta.py` | Combines linked and not linked metadata into a single binary training dataset |
| `041_combine_fulltext.py` | Combines linked and not linked full texts into a binary training dataset |
| `050_tfidf_preprocess.py` | Cleans and preprocesses judgement texts (lowercasing, stopword removal, etc.) |
| `051_tfidf_vectorize.py` | Fits a TF-IDF vectorizer (1000 features) and saves the document-term matrix |

### Step 5: Logistic regression models

Train and evaluate three logistic regression classifiers.

| Script | Purpose |
|--------|---------|
| `060_logistic_meta.py` | Logistic regression on metadata features only (court, subject, year) |
| `061_logistic_tfidf.py` | Logistic regression on TF-IDF text features only |
| `070_logistic_combinemetatfidf.py` | Logistic regression combining metadata and TF-IDF features |
| `080_confusion_matrix_summary.py` | Compiles confusion matrix values and evaluation metrics for all three models |

## Contact

This is a project by the [ODISSEI Social Data Science team](https://odissei-soda.nl/). Do you have questions, suggestions or remarks? Feel free to contact [Wendy Yan](https://github.com/xWendyyy)

<img src="https://odissei-soda.nl/images/logos/soda_logo.svg" alt="SoDa logo" width="250px"/>

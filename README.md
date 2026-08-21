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
│   └── evaluation_helpers.py           # Metrics and reporting for model evaluation
├── 010_legislation_download.py
├── 011_legislation_find_ecli.py
├── 020_judgement_cited_download.py
├── 021_judgement_cited_meta.py
├── 022_judgement_cited_fulltext.py
├── 030_judgement_not_cited_search.py
├── 031_judgement_not_cited_remove_overlap.py
├── 032_judgement_not_cited_sample_strat.py
├── 032_judgement_not_cited_sample_random.py
├── 033_judgement_not_cited_meta.py
├── 034_judgement_not_cited_fulltext.py
├── 041_distribution_summary.py
├── 040_combine_dataset.py
├── 050_logistic_baseline.py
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
| `032_judgement_not_cited_sample_strat.py` | Creates/downloads a stratified seed-based not_cited sample |
| `032_judgement_not_cited_sample_random.py` | Creates/downloads a uniform random seed-based not_cited sample |
| `033_judgement_not_cited_meta.py` | Extracts metadata from the seed-based not_cited sample |
| `034_judgement_not_cited_fulltext.py` | Extracts full text from the seed-based not_cited sample |
| `041_distribution_summary.py` | Distribution summaries for court_type, year, and subfield across cited/sample/full populations |

### Step 4: Combine and preprocess

Build a binary labelled dataset (legislative_citation = 1 for cited, 0 for not_cited) and prepare text features.

| Script | Purpose |
|----------|----------|
| `040_combine_dataset.py` | Combines cited and not_cited metadata + full text into one binary dataset |

### Step 5: Baseline model

| Script | Purpose |
|--------|----------|
| `050_logistic_baseline.py` | Fit baseline logistic regression on metadata features only (court, subject, year) |

### Step 6: Stylistic model

| Script | Purpose |
|--------|----------|
| `060_stylistic_extract.py` | Extracts stylistic features from judgement text |
| `061_logistic_stylistic.py` | Fit logistic regression on stylistic features only |

## Pipeline branches (important)

The project now has three practical branches:

1. **Fixed cited branch** (always the same source)
	- `020` → `021` → `022`
	- Outputs: `021_judgement_cited_meta.csv`, `022_judgement_cited_fulltext.csv`

2. **Not-cited stratified branch** (kept for comparison)
	- `032_judgement_not_cited_sample_strat.py` (+ optional downstream runs you explicitly point to strat files)
	- Outputs are tagged with `_strat_<seed>`

3. **Not-cited random branch** (current modeling branch)
	- `032_judgement_not_cited_sample_random.py` → `033` → `034` → `041` → `040` → `050/060/061/070/071/072/080/090`
	- Outputs are tagged with `_random_<seed>` and are the files consumed by current model scripts.

If scripts appear mixed, that is usually because old non-random CSVs are still present in `processed_data/`.

## Archive old non-random outputs

Use this to move legacy not-cited/model outputs (without `_random_`/`_strat_`) into an archive folder.

```zsh
mkdir -p processed_data/archive_legacy
for f in processed_data/{033,034,035,040,041,050,060,061,070,071,072,080,090}_*.csv; do
  [[ -e "$f" ]] || continue
  [[ "$f" == *_random_* || "$f" == *_strat_* ]] && continue
  mv "$f" processed_data/archive_legacy/
done
```

Preview first (no move):

```zsh
for f in processed_data/{033,034,035,040,041,050,060,061,070,071,072,080,090}_*.csv; do
  [[ -e "$f" ]] || continue
  [[ "$f" == *_random_* || "$f" == *_strat_* ]] && continue
  echo "$f"
done
```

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

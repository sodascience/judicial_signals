# Judicial Signals

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=fff)
![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json) 

How do judicial signals lead to changes in Dutch legislation? This project explores the relationship between judicial signals in Dutch court judgements and legislative amendments.

_This repository is currently under development._

## Installation

1. Clone this repository
2. Download [uv](https://docs.astral.sh/uv/getting-started/installation/)
3. Run the following command in the root directory 

```sh
uv sync
```

Now you can start running the data pipelines!

## Directory Structure

```
judicial_signals/
├── raw_data/                           # Raw XML files 
│   ├── 01_legislation/                 # Staatsblad XML downloaded by 010 
│   ├── 02_judgements/                  # Court judgements XML downloaded by 020 
│   └── 03_judgements/                  # Court judgements XML downloaded by 030 
├── processed_data/                     # CSVs combining all data
├── logs/                               # If any: failure downloading raw data logs
├── src/                                # Utility modules
│   ├── courts.py
│   ├── xml_helpers.py
│   ├── combine_helpers.py
├── 010_legislation_download.py         # Download legislation XML
├── 011_legislation_find_ecli.py        # Extract ECLI/LJN codes
├── 012_legislation_wijzig.py           # Extract wijzig-artikel from legislation XML
├── 013_legislation_fulltext.py         # Extract full text from legislation XML
├── 020_judgements_linked_download.py   # Download linked judgements
├── 021_judgement_linked_meta.py        # Extract linked metadata
├── 022_judgement_linked_fulltext.py    # Extract linked fulltext
├── 030_judgement_notlinked_download.py  # Download 'random' judgements
├── 031_judgement_notlinked_meta.py      # Extract notlinked court judgements' metadata
├── 032_judgement_notlinked_fulltext.py  # Extract notlinked court judgements' fulltext
├── 040 combine meta data
├── 041 combine fulltext data
├── 050 logistic regression 1
├── 060 logistic regression2
├── pyproject.toml
├── LICENSE
└── README.md
```

## Data Pipeline

Step 1: dowload and process data 

Legislation 

| Script | Purpose | Status |
|--------|---------|--------|
| `010_legislation_download.py` |Downloading legislation XML files from officielepublicaties.nl | Finished |
| `011_legislation_find_ecli.py` | Finds and saves ECLI and LJN court case reference numbers from legislation XMLs | Finished |
| `012_legislation_wijzig.py` | Extract wijzig=goed from legislation XML | Finished |
| `013_legislation_fulltext.py` | Extract full text from legislation XML | Finished |

| Script | Purpose | Status |
|--------|---------|--------|
| `020_judgement_linked_download.py` | Download linked court judgement | Finished |
| `021_judgement_linked_meta.py` | Add metadata | Finished |
| `022_judgement_linked_fulltext.py` | Add full text | Finished |

Court judgements notlinked

| Script | Purpose | Status |
|--------|---------|--------|
| `030_judgement_notlinked_download.py` | Download  notlinked court judgement | Finished |
| `031_judgement_notlinked_meta.py` | Add metadata | Finished |
| `032_judgement_notlinked_fulltext.py` | Add full text | Finished |

Combine data and preprocess

| Script | Purpose | Status |
|--------|---------|--------|
| `040_combine_meta.py` | Combines metadata by 010, 020, 030 | Finished | 
| `041_combine_fulltext.py` | Combines fulldata by 010, 020, 030 | Finished | 
| `042_tfidf_preprocess.py` | Finished |
| `043_tdidf_vectorize.py` | Finished |

Logistic analyses 

| Script | Purpose | Status |
|--------|---------|--------| 
| `050_logistic_meta.py` | Logistic meta regession only | Started | 
| `060_logistic_tfidf.py` | TFIDF pipeline | Started | 
| `070_logistic_combinemetatfidf.py` | Logistic regression including TF-IDF| Started | 

Summary

| Script | Purpose | Status |
|--------|---------|--------| 
| `080.py`

## Contact

This is a project by the [ODISSEI Social Data Science team](https://odissei-soda.nl/). Do you have questions, suggestions or remarks? Feel free to contact [Wendy Yan](https://github.com/xWendyyy)

<img src="https://odissei-soda.nl/images/logos/soda_logo.svg" alt="SoDa logo" width="250px"/> 
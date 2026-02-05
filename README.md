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
│   ├── ml_models.py
├── 010_legislation_download.py         # Download legislation XML
├── 011_legislation_find_ecli.py        # Extract ECLI/LJN codes
├── 012_legislation_fulltext.py         # Extract legislation text
├── 013_legislation_wijzig.py           # Identify amendments and creates CSV
├── 020_judgements_linked_download.py   # Download linked judgements
├── 021_judgement_linked_meta.py        # Extract linked metadata
├── 022_judgement_linked_fulltext.py    # Extract linked fulltext
├── 030_judgement_unlinked_download.py  # Download 'random' judgements
├── 031_judgement_unlinked_meta.py      # Extract unlinked court judgements' metadata
├── 032_judgement_unlinked_fulltext.py  # Extract unlinked court judgements' fulltext
├── 040 combine data
├── 050 log 1
├── 060 log 2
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
| `012_legislation_fulltext.py` | Add full text column to legislation CSV | Finished | 
| `013_legislation_wijzig.py` | Check for 'wijzig-artikel' and outputs CSV | Finished |

Court judgements unlinked

| Script | Purpose | Status |
|--------|---------|--------|
| `020_judgement_linked_download.py` | Download linked court judgement | Finished |
| `021_judgement_linked_meta.py` | Add metadata | Finished |
| `022_judgement_linked_fulltext.py` | Add full text | Finished |

Court judgements unlinked

| Script | Purpose | Status |
|--------|---------|--------|
| `030_judgement_unlinked_download.py` | Download  unlinked court judgement | Finished |
| `031_judgement_unlinked_meta.py` | Add metadata | Finished |
| `032_judgement_unlinked_fulltext.py` | Add full text | Finished |

Combine data 

| Script | Purpose | Status |
|--------|---------|--------|
| `040_combine_metadata.py` |
| `041_combine_fulltext.py` |

Logistic regression 1 

| Script | Purpose | Status |
|--------|---------|--------|

050 logistic regession only 

Logistic regression including TF-IDF 

| Script | Purpose | Status |
|--------|---------|--------|

060 - building TFIDF pipeline
061 - logistic regression including TF-IDF 

## Contact

This is a project by the [ODISSEI Social Data Science team](https://odissei-soda.nl/). Do you have questions, suggestions or remarks? Feel free to contact [Wendy Yan](https://github.com/xWendyyy)

<img src="https://odissei-soda.nl/images/logos/soda_logo.svg" alt="SoDa logo" width="250px"/> 
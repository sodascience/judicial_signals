# Judicial signals

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=fff)
![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json) 

This project 

How do judicial signals lead to changes in Dutch legislation? This project explores the relationship between judicial signals in Dutch court judgements and legislative amendments.

_This repository is currently under development._

## Installation

1. Clone this repository
2. Download [uv](https://docs.astral.sh/uv/getting-started/installation/)
3. Run the following command in the root directory 

```sh
uv syc
```

Now you can start running the data pipelines!

## Directory Structure

```
judicial_signals/
├── raw_data/                       # All raw data files
│   ├── court_judgements            # Raw court judgements XML
│       └── 050_test/               # Court judgements from 050
│   └── legislation/                # Raw legislation XML from repository.overheid.nl with explicit court reference
├── processed_data/                 # All processed/cleaned data
│   ├── court_judgements/           # EMPYY
│   └── legislation/                # Filtered legislation (wijzig-artikel[@status='goed'])
│      └── main_legislation_dataframe.csv  # Extracted metadata (172 records)
├── logs/                           # failed logs and personal logbook 
├── src                             # Shared dependencies
│   ├──courts.py                    # Shared court mappings
│   ├── xml_helpers.py              # Shared XML parsing utilities
├── 010_download_judgements.py      # Download from rechtspraak.nl API
├── 011_process_judgements.py       # EMPTY
├── 020_download_legislation.py     # Download from overheid.nl API
├── 021_process_legislation.py      # Filter wijzig-artikel[@status='goed']
├── 022_create_dataframe.py         # Extract metadata and create CSV
├── 030_create_combined_dataframe.py# EMPTY
├── 050_download_test_judgements.py # Download test judgements from CSV
├── pyproject.toml                  # Project configuration and dependencies
└── README.md                       # This file
```

## Scripts

| Script | Purpose | Status |
|--------|---------|--------|
| `010_download_judgements.py` | Download from rechtspraak.nl API (4 courts) | Finished |
| `011_process_judgements.py` | Process court judgements | Not started |
| `020_download_legislation.py` | Download from SRU API (Staatsblad) | Finished |
| `021_process_legislation.py` | Filter wijzig-artikel[@status='goed'] | Finished |
| `022_create_dataframe.py` | Extract metadata to CSV (172 records) | Finished |
| `030_create_combined_dataframe.py` | Combining dataframes | Not started |
| `050_download_test_judgements.py` | Download court judgements from legislation CSV (28 files) | Finished |
| `courts.py` | Court identifier mappings | Finished |
| `xml_helpers.py` | XML parsing utilities | Finished |

## Contact

This is a project by the [ODISSEI Social Data Science team](https://odissei-soda.nl/). Do you have questions, suggestions or remarks? Feel free to contact [Wendy Yan](https://github.com/xWendyyy)

<img src="https://odissei-soda.nl/images/logos/soda_logo.svg" alt="SoDa logo" width="250px"/> 
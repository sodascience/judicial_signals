"""
PLACEHOLDER — not yet implemented.

Extract stylistic features from court judgement full text.

Stylistic features to include (TBD):
    - Text length (words/characters)
    - Sentence/word complexity

Output:
    processed_data/060_stylistic_extract_<seed>.csv
"""

from pathlib import Path
import polars as pl

DEFAULT_SEED = 42

INPUT_CSV = Path("processed_data", f"041_combine_fulltext_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"060_stylistic_extract_{DEFAULT_SEED}.csv")

# TODO: Step 1 - Extract stylistic features (length, complexity) from judgement text

# TODO: Step 2 - Save to CSV

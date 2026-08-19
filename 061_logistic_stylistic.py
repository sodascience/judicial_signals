"""
PLACEHOLDER — not yet implemented.

Fit logistic regression model to estimate the association between stylistic
elements of court judgements and legislative citation.

Reads stylistic features produced by 060_stylistic_extract.py.

Output:
    processed_data/061_logistic_stylistic_<seed>.csv
"""

from pathlib import Path
import polars as pl
from sklearn.linear_model import LogisticRegression
from src.evaluation_helpers import binary_classification_metrics, print_confusion_and_metrics

DEFAULT_SEED = 42

INPUT_CSV = Path("processed_data", f"060_stylistic_extract_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"061_logistic_stylistic_{DEFAULT_SEED}.csv")

# TODO: Step 1 - Load stylistic features and fit logistic regression model

# TODO: Step 2 - Save predictions to CSV

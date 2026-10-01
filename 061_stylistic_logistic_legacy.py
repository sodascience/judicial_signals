"""
*** LEGACY SCRIPT - superseded by the survival/Cox pipeline (051_context_
*** style_cox.R). Part of the original balanced-classification design,
*** kept for reference/comparison only - not part of the active pipeline.
*** See docs/survival_migration.md for the full migration history.

Fit logistic regression on stylistic features only.

The model uses stylistic features from `060_stylistic_features.csv`, which are
extracted from raw `uitspraak` text.

Output:
    processed_data/061_stylistic_logistic_42.csv
"""

from pathlib import Path
import polars as pl
from src.evaluation_helpers import binary_classification_metrics, print_confusion_and_metrics
from src.statsmodels_helpers import (
    fit_statsmodels_logistic,
    predict_statsmodels_probabilities,
    predict_binary_labels,
    standardize_features,
)

DEFAULT_SEED = 42

META_CSV = Path("processed_data", f"040_combine_dataset_{DEFAULT_SEED}.csv")
STYLISTIC_CSV = Path("processed_data", f"060_stylistic_features_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"061_stylistic_logistic_{DEFAULT_SEED}.csv")

def main() -> None:
    """Join labels to stylistic features and fit the logistic model."""
    if not META_CSV.exists():
        print(f"ERROR: {META_CSV} not found. Run 040_combine_dataset_legacy.py first.")
        return

    if not STYLISTIC_CSV.exists():
        print(f"ERROR: {STYLISTIC_CSV} not found. Run 060_stylistic_extract_legacy.py first.")
        return

    df_labels = pl.read_csv(META_CSV).select(["ecli", "legislative_citation"])

    df_stylistic = pl.read_csv(STYLISTIC_CSV)
    stylistic_cols = [col for col in df_stylistic.columns if col != "ecli"]
    stylistic_rename_map = {col: f"stylistic_{col}" for col in stylistic_cols}
    df_stylistic = df_stylistic.rename(stylistic_rename_map)

    df = df_labels.join(df_stylistic, on="ecli", how="inner")

    print(f"Rows before join: {len(df_labels)} (labels), {len(df_stylistic)} (stylistic) → after join: {len(df)}")

    label_col = "legislative_citation"
    labels = df[label_col].to_numpy()
    drop_cols = [label_col, "ecli"]
    features = df.drop([col for col in drop_cols if col in df.columns]).to_numpy()
    features = standardize_features(features)
    fitted_model = fit_statsmodels_logistic(features, labels, maxiter=5000)
    probabilities = predict_statsmodels_probabilities(fitted_model, features)
    predictions = predict_binary_labels(probabilities)

    df_output = df.with_columns(
        [
            pl.Series("prob_linked", probabilities),
            pl.Series("prediction", predictions),
        ]
    )
    df_output.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(df_output)} predictions to {OUTPUT_CSV}\n")

    metrics = binary_classification_metrics(labels, predictions)
    print_confusion_and_metrics(metrics)


if __name__ == "__main__":
    main()

"""
*** LEGACY SCRIPT - superseded by the survival/Cox pipeline
*** (052_cox_context_style_tfidf.R). Part of the original balanced-classification
*** design, kept for reference/comparison only - not part of the active
*** pipeline. See docs/survival_migration.md for the full migration
*** history.

Fit a TF-IDF-only statsmodels logistic model.

Input:
    processed_data/072_tfidf_lasso_glmnet_42.csv

Output:
    processed_data/073_tfidf_logistic_42.csv
"""

from pathlib import Path

import numpy as np
import polars as pl

from src.evaluation_helpers import binary_classification_metrics, print_confusion_and_metrics
from src.statsmodels_helpers import (
    fit_statsmodels_logistic,
    predict_statsmodels_probabilities,
    predict_binary_labels,
)

DEFAULT_SEED = 42

INPUT_CSV = Path("processed_data", f"072_tfidf_lasso_glmnet_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"073_tfidf_logistic_{DEFAULT_SEED}.csv")


def print_top_words(coefficients: np.ndarray, feature_names: list[str], top_n: int = 10) -> None:
    """Print the strongest positive and negative TF-IDF coefficients."""
    ranked = sorted(enumerate(coefficients), key=lambda item: item[1])
    top_negative = ranked[:top_n]
    top_positive = ranked[-top_n:][::-1]

    print("\nTOP PREDICTIVE WORDS")
    print("-" * 50)
    print("CITED IN LEGISLATION:")
    for rank, (index, value) in enumerate(top_positive, start=1):
        word = feature_names[index].removeprefix("tfidf_")
        print(f"  {rank:2d}. {word:20s} {value:+.4f}")

    print("\nNOT CITED IN LEGISLATION:")
    for rank, (index, value) in enumerate(top_negative, start=1):
        word = feature_names[index].removeprefix("tfidf_")
        print(f"  {rank:2d}. {word:20s} {value:+.4f}")


def main() -> None:
    """Train, evaluate, and save TF-IDF logistic predictions."""
    df = pl.read_csv(INPUT_CSV, infer_schema_length=10000)

    feature_names = [col for col in df.columns if col.startswith("tfidf_")]
    if not feature_names:
        raise ValueError(f"No TF-IDF columns found in {INPUT_CSV}")

    labels = df["legislative_citation"].to_numpy()
    features = df.select(feature_names).to_numpy()

    fitted_model = fit_statsmodels_logistic(features, labels, maxiter=1000)
    probabilities = predict_statsmodels_probabilities(fitted_model, features)
    predictions = predict_binary_labels(probabilities)

    df_output = df.with_columns([
        pl.Series("prob_linked", probabilities),
        pl.Series("prediction", predictions),
    ])
    df_output.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(df_output)} predictions to {OUTPUT_CSV}\n")

    metrics = binary_classification_metrics(labels, predictions)
    print_confusion_and_metrics(metrics)

    coefficients = np.asarray(fitted_model.params)[1:]
    print_top_words(coefficients, feature_names)


if __name__ == "__main__":
    main()

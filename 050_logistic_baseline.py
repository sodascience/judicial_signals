"""
Fit baseline logistic regression model for legislation linkage.

This baseline model uses only metadata variables (creator, subject, year).

Output:
    processed_data/050_logistic_baseline_random_<seed>.csv
"""

from pathlib import Path
import polars as pl
from src.evaluation_helpers import binary_classification_metrics, print_confusion_and_metrics
from src.statsmodels_helpers import (
    fit_statsmodels_logistic,
    predict_statsmodels_probabilities,
    predict_binary_labels,
)

DEFAULT_SEED = 42

INPUT_CSV = Path("processed_data", f"040_combine_dataset_random_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"050_logistic_baseline_random_{DEFAULT_SEED}.csv")

# Main function

def main() -> None:
    """Fit baseline logistic regression on metadata features and save predictions."""
    df = pl.read_csv(INPUT_CSV)
    df = df.to_dummies(columns=["creator", "subject"])
    df = df.with_columns(
        pl.col("issued_date").str.strptime(pl.Date, "%Y-%m-%d").dt.year().alias("issued_year")
    )
    labels = df["legislative_citation"].to_numpy()
    drop_cols = [
        "legislative_citation", "ecli", "references", "procedure", "spatial", "issued_date",
        "rdf_metadata", "inhoudsindicatie", "uitspraak",
    ]
    features = df.drop([col for col in drop_cols if col in df.columns]).to_numpy()
    fitted_model = fit_statsmodels_logistic(features, labels, maxiter=1000)
    probabilities = predict_statsmodels_probabilities(fitted_model, features)
    predictions = predict_binary_labels(probabilities)

    df_output = df.with_columns([
        pl.Series("prob_linked", probabilities),
        pl.Series("prediction", predictions)
    ])
    df_output.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(df_output)} predictions to {OUTPUT_CSV}\n")

    metrics = binary_classification_metrics(labels, predictions)
    print_confusion_and_metrics(metrics)


if __name__ == "__main__":
    main()
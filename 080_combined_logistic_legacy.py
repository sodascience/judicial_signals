"""
*** LEGACY SCRIPT - superseded by the survival/Cox pipeline (the cumulative
*** structure 050/051/052/053_*.R now covers context, style, theory, and
*** lexical features together). Part of the original balanced-
*** classification design, kept for reference/comparison only - not part
*** of the active pipeline. See docs/survival_migration.md for the full
*** migration history.

Fit logistic regression model to estimate the association between combined features and legislation linkage.
Combines metadata, stylistic elements and TF-IDF text features.

Output:
    processed_data/080_combined_logistic_<seed>.csv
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

META_CSV = Path("processed_data", f"040_combine_dataset_{DEFAULT_SEED}.csv")
STYLISTIC_CSV = Path("processed_data", f"060_stylistic_features_{DEFAULT_SEED}.csv")
TFIDF_CSV = Path("processed_data", f"071_tfidf_vectorize_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"080_combined_logistic_{DEFAULT_SEED}.csv")


def main() -> None:
    """Join metadata, stylistic, and TF-IDF features and fit the combined logistic model."""
    df_meta = pl.read_csv(META_CSV)
    df_meta = df_meta.to_dummies(columns=["creator", "subject"])
    df_meta = df_meta.with_columns(
        pl.col("decision_date").str.strptime(pl.Date, "%Y-%m-%d").dt.year().alias("decision_year")
    )
    meta_cols = [
        col for col in df_meta.columns
        if col not in ["references", "procedure", "spatial", "decision_date", "rdf_metadata", "inhoudsindicatie", "uitspraak"]
    ]

    df_stylistic = pl.read_csv(STYLISTIC_CSV)
    stylistic_cols = ['ecli'] + [col for col in df_stylistic.columns if col != 'ecli']

    df_tfidf = pl.read_csv(TFIDF_CSV)
    tfidf_cols = ['ecli'] + [col for col in df_tfidf.columns if col.startswith('tfidf_')]

    df = (
        df_meta.select(meta_cols)
        .join(df_stylistic.select(stylistic_cols), on='ecli', how='inner')
        .join(df_tfidf.select(tfidf_cols), on='ecli', how='inner')
    )
    print(f"Rows: meta={len(df_meta)}, stylistic={len(df_stylistic)}, tfidf={len(df_tfidf)} → after joins: {len(df)}")

    labels = df["legislative_citation"].to_numpy()
    features = df.drop(["legislative_citation", "ecli"]).to_numpy()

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
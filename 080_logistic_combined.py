"""
Fit logistic regression model to estimate the association between combined features and legislation linkage.
Combines metadata, stylistic elements and TF-IDF text features.

Output:
    processed_data/080_logistic_combined_<seed>.csv
"""

from pathlib import Path
import polars as pl
from sklearn.linear_model import LogisticRegression
from src.evaluation_helpers import binary_classification_metrics, print_confusion_and_metrics

DEFAULT_SEED = 42

META_CSV = Path("processed_data", f"040_combine_dataset_random_{DEFAULT_SEED}.csv")
STYLISTIC_CSV = Path("processed_data", f"060_stylistic_features_random_{DEFAULT_SEED}.csv")
TFIDF_CSV = Path("processed_data", f"071_tfidf_vectorize_random_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"080_logistic_combined_random_{DEFAULT_SEED}.csv")


def main() -> None:
    """Join metadata, stylistic, and TF-IDF features and fit the combined logistic model."""
    df_meta = pl.read_csv(META_CSV)
    df_meta = df_meta.to_dummies(columns=["creator", "subject"])
    df_meta = df_meta.with_columns(
        pl.col("issued_date").str.strptime(pl.Date, "%Y-%m-%d").dt.year().alias("issued_year")
    )
    meta_cols = [
        col for col in df_meta.columns
        if col not in ["references", "procedure", "spatial", "issued_date", "rdf_metadata", "inhoudsindicatie", "uitspraak"]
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

    Y = df["legislative_citation"].to_numpy()
    X = df.drop(["legislative_citation", "ecli"]).to_numpy()

    model = LogisticRegression(max_iter=1000)
    model.fit(X, Y)

    probs = model.predict_proba(X)
    preds = model.predict(X)

    df_output = df.with_columns([
        pl.Series("prob_linked", probs[:, 1]),
        pl.Series("prediction", preds)
    ])
    df_output.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(df_output)} predictions to {OUTPUT_CSV}\n")

    metrics = binary_classification_metrics(Y, preds)
    print_confusion_and_metrics(metrics)


if __name__ == "__main__":
    main()
"""
Fit logistic regression model to estimate the association between metadata variables and legislation linkage.
Uses only metadata variables (creator, subject, year).

Output:
    processed_data/050_logistic_meta_<seed>.csv
"""

from pathlib import Path
import polars as pl
from sklearn.linear_model import LogisticRegression
from src.evaluation_helpers import binary_classification_metrics, print_confusion_and_metrics

DEFAULT_SEED = 42

INPUT_CSV = Path("processed_data", f"040_combine_dataset_random_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"050_logistic_meta_random_{DEFAULT_SEED}.csv")

# Main function

def main() -> None:
    """Fit logistic regression on metadata features and save predictions."""
    df = pl.read_csv(INPUT_CSV)
    df = df.to_dummies(columns=["creator", "subject"])
    df = df.with_columns(
        pl.col("issued_date").str.strptime(pl.Date, "%Y-%m-%d").dt.year().alias("issued_year")
    )
    Y = df["legislative_citation"].to_numpy()
    drop_cols = [
        "legislative_citation", "ecli", "references", "procedure", "spatial", "issued_date",
        "rdf_metadata", "inhoudsindicatie", "uitspraak",
    ]
    X = df.drop([col for col in drop_cols if col in df.columns]).to_numpy()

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
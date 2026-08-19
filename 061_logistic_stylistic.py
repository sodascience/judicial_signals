"""
Fit logistic regression on stylistic features plus baseline controls.

The model uses stylistic features from `060_stylistic_features.csv` together
with court type (`creator`), domain (`subject`), and year derived from
`issued_date`.

Output:
    processed_data/061_logistic_stylistic_42.csv
"""

from pathlib import Path
import polars as pl
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from src.evaluation_helpers import binary_classification_metrics, print_confusion_and_metrics

DEFAULT_SEED = 42

META_CSV = Path("processed_data", f"040_combine_dataset_{DEFAULT_SEED}.csv")
STYLISTIC_CSV = Path("processed_data", "060_stylistic_features.csv")
OUTPUT_CSV = Path("processed_data", f"061_logistic_stylistic_{DEFAULT_SEED}.csv")

def main() -> None:
    """Join stylistic features to metadata and fit the logistic model."""
    if not META_CSV.exists():
        print(f"ERROR: {META_CSV} not found. Run 040_combine_meta.py first.")
        return

    if not STYLISTIC_CSV.exists():
        print(f"ERROR: {STYLISTIC_CSV} not found. Run 060_stylistic_extract.py first.")
        return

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
    stylistic_cols = [col for col in df_stylistic.columns if col != "ecli"]
    stylistic_rename_map = {col: f"stylistic_{col}" for col in stylistic_cols}
    df_stylistic = df_stylistic.rename(stylistic_rename_map)

    df = df_meta.select(meta_cols).join(df_stylistic, on="ecli", how="inner")

    print(f"Rows before join: {len(df_meta)} (meta), {len(df_stylistic)} (stylistic) → after join: {len(df)}")

    label_col = "legislative_citation"
    Y = df[label_col].to_numpy()
    drop_cols = [label_col, "ecli"]
    X = df.drop([col for col in drop_cols if col in df.columns]).to_numpy()
    X = StandardScaler().fit_transform(X)

    model = LogisticRegression(max_iter=5000)
    model.fit(X, Y)

    probs = model.predict_proba(X)
    preds = model.predict(X)

    df_output = df.with_columns(
        [
            pl.Series("prob_linked", probs[:, 1]),
            pl.Series("prediction", preds),
        ]
    )
    df_output.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(df_output)} predictions to {OUTPUT_CSV}\n")

    metrics = binary_classification_metrics(Y, preds)
    print_confusion_and_metrics(metrics)


if __name__ == "__main__":
    main()

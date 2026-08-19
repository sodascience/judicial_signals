"""
Fit logistic regression model to estimate the association between combined features and legislation linkage.
Combines metadata, stylistic elements and TF-IDF text features.

Output:
    processed_data/080_logistic_combined_<seed>.csv
"""

from pathlib import Path
import polars as pl
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from src.evaluation_helpers import binary_classification_metrics, print_confusion_and_metrics

DEFAULT_SEED = 42

META_CSV = Path("processed_data", f"040_combine_meta_{DEFAULT_SEED}.csv")
STYLISTIC_CSV = Path("processed_data", f"061_logistic_stylistic_{DEFAULT_SEED}.csv")
TFIDF_CSV = Path("processed_data", f"071_tfidf_vectorize_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"080_logistic_combined_{DEFAULT_SEED}.csv")


def _normalize_target_column(df: pl.DataFrame) -> pl.DataFrame:
    """Ensure the target column is named `legislative_citation`."""
    if "legislative_citation" in df.columns:
        return df
    if "legislative_uptake" in df.columns:
        return df.rename({"legislative_uptake": "legislative_citation"})
    raise ValueError("Could not find `legislative_citation` or `legislative_uptake` in metadata input.")

# Step 1: Load and prepare features

df_meta = _normalize_target_column(pl.read_csv(META_CSV))
df_meta = df_meta.to_dummies(columns=["creator", "subject"])
df_meta = df_meta.with_columns(
    pl.col("issued_date").str.strptime(pl.Date, "%Y-%m-%d").dt.year().alias("issued_year")
)
meta_cols = [col for col in df_meta.columns if col not in ["references", "procedure", "spatial", "issued_date"]]

df_stylistic = pl.read_csv(STYLISTIC_CSV)
stylistic_cols = ['ecli'] + [col for col in df_stylistic.columns if col.startswith('stylistic_')]

df_tfidf = pl.read_csv(TFIDF_CSV)
tfidf_cols = ['ecli'] + [col for col in df_tfidf.columns if col.startswith('tfidf_')]

df = df_meta.select(meta_cols).join(df_stylistic.select(stylistic_cols), on='ecli').join(df_tfidf.select(tfidf_cols), on='ecli')
Y = df["legislative_citation"].to_numpy()
X = df.drop(["legislative_citation", "ecli"]).to_numpy()
X = StandardScaler().fit_transform(X)

# Step 2: Fit logistic regression model

model = LogisticRegression(max_iter=1000)
model.fit(X, Y)

probs = model.predict_proba(X)
preds = model.predict(X)

# Step 3: Save predictions to CSV

df_output = df.with_columns([
    pl.Series("prob_linked", probs[:, 1]),
    pl.Series("prediction", preds)
])
df_output.write_csv(OUTPUT_CSV)
print(f"✓ Saved {len(df_output)} predictions to {OUTPUT_CSV}\n")

# Step 4: Display confusion matrix and evaluation metrics

metrics = binary_classification_metrics(Y, preds)
print_confusion_and_metrics(metrics)

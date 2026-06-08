"""
Fit logistic regression model to estimate the association between combined features and legislation linkage.
Combines metadata variables and TF-IDF text features.

Output:
    processed_data/062_logistic_combinemetatfidf_<seed>.csv
"""

from pathlib import Path
import polars as pl
from sklearn.linear_model import LogisticRegression
from src.evaluation_helpers import binary_classification_metrics, print_confusion_and_metrics

DEFAULT_SEED = 42

META_CSV = Path("processed_data", f"040_combine_meta_{DEFAULT_SEED}.csv")
TFIDF_CSV = Path("processed_data", f"051_tfidf_vectorize_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"062_logistic_combinemetatfidf_{DEFAULT_SEED}.csv")

# Step 1: Load and prepare features

df_meta = pl.read_csv(META_CSV)
df_meta = df_meta.to_dummies(columns=["creator", "subject"])
df_meta = df_meta.with_columns(
    pl.col("issued_date").str.strptime(pl.Date, "%Y-%m-%d").dt.year().alias("issued_year")
)
meta_cols = [col for col in df_meta.columns if col not in ["references", "procedure", "spatial", "issued_date"]]

df_tfidf = pl.read_csv(TFIDF_CSV)
tfidf_cols = ['ecli'] + [col for col in df_tfidf.columns if col.startswith('tfidf_')]

df = df_meta.select(meta_cols).join(df_tfidf.select(tfidf_cols), on='ecli')
Y = df["linked_to_legislation"].to_numpy()
X = df.drop(["linked_to_legislation", "ecli"]).to_numpy()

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

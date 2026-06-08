"""
Fit logistic regression model to estimate the association between metadata variables and legislation linkage.
Uses only metadata variables (creator, subject, year).

Output:
    processed_data/060_logistic_meta_<seed>.csv
"""

from pathlib import Path
import polars as pl
from sklearn.linear_model import LogisticRegression
from src.evaluation_helpers import binary_classification_metrics, print_confusion_and_metrics

DEFAULT_SEED = 42

INPUT_CSV = Path("processed_data", f"040_combine_meta_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"060_logistic_meta_{DEFAULT_SEED}.csv")

# Step 1: Load and prepare features

df = pl.read_csv(INPUT_CSV)
df = df.to_dummies(columns=["creator", "subject"])
df = df.with_columns(
    pl.col("issued_date").str.strptime(pl.Date, "%Y-%m-%d").dt.year().alias("issued_year")
)
Y = df["linked_to_legislation"].to_numpy()
X = df.drop(["linked_to_legislation", "ecli", "references", "procedure", "spatial", "issued_date"]).to_numpy()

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
"""
Performs logistic regression to predict if judgement is linked to legislation.
Combines metadata and TF-IDF text features from 040_combine_meta.csv and 061_tfidf_features.csv.
"""

# step 0: import libraries and data 

from pathlib import Path
import polars as pl
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score, f1_score

META_CSV = Path("processed_data", "040_combine_meta.csv")
TFIDF_CSV = Path("processed_data", "062_logistic_tfidf.csv")
OUTPUT_CSV = Path("processed_data", "070_logistic_combined.csv")

# Step 1: load variables 

df_meta = pl.read_csv(META_CSV)
df_meta = df_meta.to_dummies(columns=["creator", "subject"])
df_meta = df_meta.with_columns(
    pl.col("issued_date")
    .str.strptime(pl.Date, "%Y-%m-%d")
    .dt.year()
    .alias("issued_year")
)

df_tfidf = pl.read_csv(TFIDF_CSV)
tfidf_cols = ['ecli'] + [col for col in df_tfidf.columns if col.startswith('tfidf_')]
meta_cols = [col for col in df_meta.columns if col != 'references' and col != 'procedure' and col != 'spatial']

df = df_meta.select(meta_cols).join(df_tfidf.select(tfidf_cols), on='ecli')

Y = df["linked_to_legislation"].to_numpy()
X = df.drop(["linked_to_legislation", "ecli", "issued_date"]).to_numpy()

# step 2 : Fit logistic regression
model = LogisticRegression(max_iter=1000)
model.fit(X, Y)

probs = model.predict_proba(X)
preds = model.predict(X)

# step 3: save to csv

df_full = df.with_columns([
    pl.Series("prob_1", probs[:, 1]),
    pl.Series("prediction", preds)
])
df_full.write_csv(OUTPUT_CSV)
print(f"✓ Saved {len(df_full)} predictions to {OUTPUT_CSV}\n")

# step 4: confusion matrix and metrics
print("\nCONFUSION MATRIX")
print("-" * 50)

cm = confusion_matrix(Y, preds)

tn, fp, fn, tp = cm[0,0], cm[0,1], cm[1,0], cm[1,1]

print(f"{'':20} {'Predicted Neg':>15} {'Predicted Pos':>15}")
print(f"{'Actual Neg':20} {tn:>15} {fp:>15}")
print(f"{'Actual Pos':20} {fn:>15} {tp:>15}")
print("-" * 50)

accuracy = accuracy_score(Y, preds)
precision = precision_score(Y, preds, zero_division=0)
recall = recall_score(Y, preds, zero_division=0)
f1 = f1_score(Y, preds, zero_division=0)

print(f"\nMetrics:")
print(f"  Accuracy:  {accuracy:.4f}")
print(f"  Precision: {precision:.4f}")
print(f"  Recall:    {recall:.4f}")
print(f"  F1-Score:  {f1:.4f}")
print("-" * 50)

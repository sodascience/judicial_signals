"""
Performs logistic regression to predict if judgement is linked to legislation.
Uses TF-IDF text features from 061_tfidf_features.csv instead of metadata.
"""

# step 0: import libraries and data 

from pathlib import Path
import polars as pl
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score, f1_score

INPUT_CSV = Path("processed_data", "061_tfidf_vectorize.csv")
OUTPUT_CSV = Path("processed_data", "062_logistic_tfidf.csv")

# Step 1: load variables 

df = pl.read_csv(INPUT_CSV)

Y = df["linked_to_legislation"].to_numpy()
X = df.drop(["linked_to_legislation", "ecli"]).to_numpy()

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

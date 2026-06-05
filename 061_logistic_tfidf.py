"""
Performs logistic regression to predict if judgement is linked to legislation.
Uses only TF-IDF text features from judgment text.

Output:
    processed_data/061_logistic_tfidf_<seed>.csv
"""

from pathlib import Path
import polars as pl
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score, f1_score

DEFAULT_SEED = 42

INPUT_CSV = Path("processed_data", f"051_tfidf_vectorize_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"061_logistic_tfidf_{DEFAULT_SEED}.csv")

# Step 1: Load and prepare features

df = pl.read_csv(INPUT_CSV)
Y = df["linked_to_legislation"].to_numpy()
X = df.drop(["linked_to_legislation", "ecli"]).to_numpy()
tfidf_feature_cols = [col for col in df.columns if col.startswith("tfidf_")]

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

print(f"  Accuracy:  {accuracy:.4f}")
print(f"  Precision: {precision:.4f}")
print(f"  Recall:    {recall:.4f}")
print(f"  F1-Score:  {f1:.4f}")
print("-" * 50)

# Step 5: Extract and display top 10 most predictive words

coefficients = model.coef_[0]
top_linked_idx = np.argsort(coefficients)[-10:][::-1]
top_notlinked_idx = np.argsort(coefficients)[:10]

print("\nTOP PREDICTIVE WORDS:")
print("-" * 50)
print("LINKED TO LEGISLATION:")
for i, idx in enumerate(top_linked_idx, 1):
    word = tfidf_feature_cols[idx] if idx < len(tfidf_feature_cols) else f"feature_{idx}"
    word_display = word.removeprefix("tfidf_")
    print(f"  {i:2d}. {word_display:20s} {coefficients[idx]:+.4f}")

print("\nNOT LINKED:")
for i, idx in enumerate(top_notlinked_idx, 1):
    word = tfidf_feature_cols[idx] if idx < len(tfidf_feature_cols) else f"feature_{idx}"
    word_display = word.removeprefix("tfidf_")
    print(f"  {i:2d}. {word_display:20s} {coefficients[idx]:+.4f}")

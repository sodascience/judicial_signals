"""
Fit logistic regression model to estimate the association between text features and legislation linkage.
Uses only TF-IDF text features from judgment text.

Output:
    processed_data/072_logistic_tfidf_<seed>.csv
"""

from pathlib import Path
import polars as pl
from sklearn.linear_model import LogisticRegression
from src.evaluation_helpers import binary_classification_metrics, print_confusion_and_metrics

DEFAULT_SEED = 42

INPUT_CSV = Path("processed_data", f"071_tfidf_vectorize_random_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"072_logistic_tfidf_random_{DEFAULT_SEED}.csv")

# Step 1: Load and prepare features

df = pl.read_csv(INPUT_CSV)
Y = df["legislative_citation"].to_numpy()
X = df.drop(["legislative_citation", "ecli"]).to_numpy()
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

metrics = binary_classification_metrics(Y, preds)
print_confusion_and_metrics(metrics)

# Step 5: Extract and display top 10 most predictive words

coefficients = model.coef_[0]
indexed_coeffs = list(enumerate(coefficients))
sorted_by_coeff = sorted(indexed_coeffs, key=lambda x: x[1])
top_linked_idx = [idx for idx, _ in sorted_by_coeff[-10:][::-1]]
top_not_cited_idx = [idx for idx, _ in sorted_by_coeff[:10]]

print("\nTOP PREDICTIVE WORDS:")
print("-" * 50)
print("CITED IN LEGISLATION:")
for i, idx in enumerate(top_linked_idx, 1):
    word = tfidf_feature_cols[idx] if idx < len(tfidf_feature_cols) else f"feature_{idx}"
    word_display = word.removeprefix("tfidf_")
    print(f"  {i:2d}. {word_display:20s} {coefficients[idx]:+.4f}")

print("\nNOT CITED IN LEGISLATION:")
for i, idx in enumerate(top_not_cited_idx, 1):
    word = tfidf_feature_cols[idx] if idx < len(tfidf_feature_cols) else f"feature_{idx}"
    word_display = word.removeprefix("tfidf_")
    print(f"  {i:2d}. {word_display:20s} {coefficients[idx]:+.4f}")

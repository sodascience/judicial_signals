"""
Performs logistic regression to predict if judgement is linked to legislation.
Adds prediction score (0.0-1.0) to 040 in 050_combine_all_meta.csv
"""

# step 0: import libraries and data 

from pathlib import Path
import polars as pl
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score, f1_score

INPUT_CSV = Path("processed_data", "040_combine_meta.csv")
OUTPUT_CSV = Path("processed_data", "050_logistic_meta.csv")

# Step 1: load variables 

df = pl.read_csv(INPUT_CSV)

df = df.to_dummies(columns=["creator", "subject"]) # converts categorial columns to dummies 

df = df.with_columns( # converting date to numeric year , apparently switch to dummy variables would be a better predictor 
    pl.col("issued_date")
    .str.strptime(pl.Date, "%Y-%m-%d") 
    .dt.year()
    .alias("issued_year")
)
Y = df["linked_to_legislation"].to_numpy()
X = df.drop(["linked_to_legislation", "ecli", "references", "procedure", "spatial", "issued_date"]).to_numpy()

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
print(f"  Accuracy:  {accuracy:.4f}") # if all is guessed at not linked (0), then still 94.9 % acurracy. So it's not great
print(f"  Precision: {precision:.4f}") # if linked, then its correct, but conservative
print(f"  Recall:    {recall:.4f}") #only 1 in 5 linked are found
print(f"  F1-Score:  {f1:.4f}") # balance 
print("-" * 50)

# Tried to look at the predictive power of each of the X variables, but that gave me one big mess since CRAATOR and SUBJECT are dummy variables, but YEAR is oridnal. 
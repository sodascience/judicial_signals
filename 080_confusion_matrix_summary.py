"""
Compile confusion matrices from all three models (050, 060, 070) into one summary CSV.

Output:
    processed_data/080_confusion_matrix_summary.csv
"""

# step 0: import libraries and data 

from pathlib import Path
import polars as pl
from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score, f1_score

# Define input files
META_CSV = Path("processed_data", "040_combine_meta.csv")
TFIDF_CSV = Path("processed_data", "043_tfidf_vectorize.csv")
META_PRED = Path("processed_data", "050_logistic_meta.csv")
TFIDF_PRED = Path("processed_data", "060_logistic_tfidf.csv")
COMBINED_PRED = Path("processed_data", "070_logistic_combinemetatfidf.csv")
OUTPUT_CSV = Path("processed_data", "080_confusion_matrix_summary.csv")

# Step 1: Load all predictions and true labels

df_meta_input = pl.read_csv(META_CSV)
df_meta_pred = pl.read_csv(META_PRED)
Y_meta = df_meta_input["linked_to_legislation"].to_numpy()
preds_050 = df_meta_pred["prediction"].to_numpy()

df_tfidf = pl.read_csv(TFIDF_CSV)
df_tfidf_pred = pl.read_csv(TFIDF_PRED)
Y_tfidf = df_tfidf["linked_to_legislation"].to_numpy()
preds_060 = df_tfidf_pred["prediction"].to_numpy()

df_combined = pl.read_csv(COMBINED_PRED)
Y_combined = df_combined["linked_to_legislation"].to_numpy()
preds_070 = df_combined["prediction"].to_numpy()

# Step 2: Calculate metrics for all models

models = {
    "050_metadata": (Y_meta, preds_050),
    "060_tfidf": (Y_tfidf, preds_060),
    "070_combinemetatfidf": (Y_combined, preds_070)
}

results = []

for model_name, (Y, preds) in models.items():
    cm = confusion_matrix(Y, preds)
    tn, fp, fn, tp = cm[0,0], cm[0,1], cm[1,0], cm[1,1]
    
    accuracy = accuracy_score(Y, preds)
    precision = precision_score(Y, preds, zero_division=0)
    recall = recall_score(Y, preds, zero_division=0)
    f1 = f1_score(Y, preds, zero_division=0)
    
    results.append({
        "model": model_name,
        "True Negative": tn,
        "False Positive": fp,
        "False Negative": fn,
        "True Positive": tp,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1_score": f1
    })

# Step 3: Save to CSV and display

output_df = pl.DataFrame(results)
output_df.write_csv(OUTPUT_CSV)
print(f"✓ Saved confusion matrix summary to {OUTPUT_CSV}\n")

import os
os.environ['POLARS_FMT_MAX_COLS'] = '20'
print(output_df)

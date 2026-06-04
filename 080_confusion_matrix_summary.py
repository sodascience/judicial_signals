"""
Compile confusion matrices from all three models (050, 060, 070) into one summary CSV.

Output:
    processed_data/080_confusion_matrix_summary_<seed>.csv
"""

# step 0: import libraries and data 

from pathlib import Path
import polars as pl
from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score, f1_score

# Define input files
DEFAULT_SEED = 42

META_CSV = Path("processed_data", f"040_combine_meta_{DEFAULT_SEED}.csv")
META_PRED = Path("processed_data", f"060_logistic_meta_{DEFAULT_SEED}.csv")
TFIDF_PRED = Path("processed_data", f"061_logistic_tfidf_{DEFAULT_SEED}.csv")
COMBINED_PRED = Path("processed_data", f"070_logistic_combinemetatfidf_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"080_confusion_matrix_summary_{DEFAULT_SEED}.csv")

# Step 1: Load all predictions and true labels

df_meta_input = pl.read_csv(META_CSV)
df_meta_pred = pl.read_csv(META_PRED)
Y_meta = df_meta_input["linked_to_legislation"].to_numpy()
preds_050 = df_meta_pred["prediction"].to_numpy()

df_tfidf_pred = pl.read_csv(TFIDF_PRED)
Y_tfidf = df_tfidf_pred["linked_to_legislation"].to_numpy()
preds_060 = df_tfidf_pred["prediction"].to_numpy()

df_combined = pl.read_csv(COMBINED_PRED)
Y_combined = df_combined["linked_to_legislation"].to_numpy()
preds_070 = df_combined["prediction"].to_numpy()

# Step 2: Calculate metrics for all models

models = {
    "060_metadata": (Y_meta, preds_050),
    "061_tfidf": (Y_tfidf, preds_060),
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

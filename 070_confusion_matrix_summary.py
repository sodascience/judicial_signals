"""
Compile confusion matrices from all models (060, 061, 062, 063) into one summary CSV.

Output:
    processed_data/070_confusion_matrix_summary_<seed>.csv
"""

from pathlib import Path
import polars as pl
from src.evaluation_helpers import binary_classification_metrics

DEFAULT_SEED = 42

META_CSV = Path("processed_data", f"040_combine_meta_{DEFAULT_SEED}.csv")
META_PRED = Path("processed_data", f"060_logistic_meta_{DEFAULT_SEED}.csv")
STYLISTIC_PRED = Path("processed_data", f"061_logistic_stylistic_{DEFAULT_SEED}.csv")
TFIDF_PRED = Path("processed_data", f"062_logistic_tfidf_{DEFAULT_SEED}.csv")
COMBINED_PRED = Path("processed_data", f"063_logistic_combinemetatfidf_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"070_confusion_matrix_summary_{DEFAULT_SEED}.csv")

# Step 1: Load all predictions and true labels

df_meta_input = pl.read_csv(META_CSV)
df_meta_pred = pl.read_csv(META_PRED)
Y_meta = df_meta_input["legislative_citation"].to_numpy()
preds_meta = df_meta_pred["prediction"].to_numpy()

df_stylistic_pred = pl.read_csv(STYLISTIC_PRED)
Y_stylistic = df_stylistic_pred["legislative_citation"].to_numpy()
preds_stylistic = df_stylistic_pred["prediction"].to_numpy()

df_tfidf_pred = pl.read_csv(TFIDF_PRED)
Y_tfidf = df_tfidf_pred["legislative_citation"].to_numpy()
preds_tfidf = df_tfidf_pred["prediction"].to_numpy()

df_combined = pl.read_csv(COMBINED_PRED)
Y_combined = df_combined["legislative_citation"].to_numpy()
preds_combined = df_combined["prediction"].to_numpy()

# Step 2: Calculate metrics for all models

models = {
    "060_meta": (Y_meta, preds_meta),
    "061_stylistic": (Y_stylistic, preds_stylistic),
    "062_tfidf": (Y_tfidf, preds_tfidf),
    "063_combined": (Y_combined, preds_combined)
}

results = []

for model_name, (Y, preds) in models.items():
    metrics = binary_classification_metrics(Y, preds)
    results.append({
        "model": model_name,
        "True Negative": metrics["tn"],
        "False Positive": metrics["fp"],
        "False Negative": metrics["fn"],
        "True Positive": metrics["tp"],
        "Accuracy": metrics["accuracy"],
        "Precision": metrics["precision"],
        "Recall": metrics["recall"],
        "F1": metrics["f1"],
    })

# Step 3: Save to CSV and display

output_df = pl.DataFrame(results)
output_df.write_csv(OUTPUT_CSV, separator=";", float_scientific=False)
csv_text = OUTPUT_CSV.read_text()
csv_text = csv_text.replace(".", ",")
OUTPUT_CSV.write_text(csv_text)

print(f"Saved: {OUTPUT_CSV}\n")
print(output_df)

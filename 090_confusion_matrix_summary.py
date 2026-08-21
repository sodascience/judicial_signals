"""
Compile confusion matrices from all models (050, 061, 072, 080) into one summary CSV.

Output:
    processed_data/090_confusion_matrix_summary_<seed>.csv
"""

from pathlib import Path
import polars as pl
from src.evaluation_helpers import binary_classification_metrics

DEFAULT_SEED = 42

BASELINE_INPUT_CSV = Path("processed_data", f"040_combine_dataset_random_{DEFAULT_SEED}.csv")
BASELINE_PRED = Path("processed_data", f"050_logistic_baseline_random_{DEFAULT_SEED}.csv")
STYLISTIC_PRED = Path("processed_data", f"061_logistic_stylistic_random_{DEFAULT_SEED}.csv")
TFIDF_PRED = Path("processed_data", f"072_logistic_tfidf_random_{DEFAULT_SEED}.csv")
COMBINED_PRED = Path("processed_data", f"080_logistic_combined_random_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"090_confusion_matrix_summary_random_{DEFAULT_SEED}.csv")


def _normalize_target_column(df: pl.DataFrame) -> pl.DataFrame:
    """Ensure the target column is named `legislative_citation`."""
    if "legislative_citation" in df.columns:
        return df
    if "legislative_uptake" in df.columns:
        return df.rename({"legislative_uptake": "legislative_citation"})
    raise ValueError("Could not find `legislative_citation` or `legislative_uptake` in metadata input.")

# Step 1: Load all predictions and true labels

df_baseline_input = _normalize_target_column(pl.read_csv(BASELINE_INPUT_CSV))
df_baseline_pred = _normalize_target_column(pl.read_csv(BASELINE_PRED))
Y_baseline = df_baseline_input["legislative_citation"].to_numpy()
preds_baseline = df_baseline_pred["prediction"].to_numpy()

df_stylistic_pred = _normalize_target_column(pl.read_csv(STYLISTIC_PRED))
Y_stylistic = df_stylistic_pred["legislative_citation"].to_numpy()
preds_stylistic = df_stylistic_pred["prediction"].to_numpy()

df_tfidf_pred = _normalize_target_column(pl.read_csv(TFIDF_PRED))
Y_tfidf = df_tfidf_pred["legislative_citation"].to_numpy()
preds_tfidf = df_tfidf_pred["prediction"].to_numpy()

df_combined = _normalize_target_column(pl.read_csv(COMBINED_PRED))
Y_combined = df_combined["legislative_citation"].to_numpy()
preds_combined = df_combined["prediction"].to_numpy()

# Step 2: Calculate metrics for all models

models = {
    "050_baseline": (Y_baseline, preds_baseline),
    "061_stylistic": (Y_stylistic, preds_stylistic),
    "072_tfidf": (Y_tfidf, preds_tfidf),
    "080_combined": (Y_combined, preds_combined)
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

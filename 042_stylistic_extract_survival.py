"""
Extract stylistic features for the survival cohort.

Computes word count and average word length for each judgement.
Judgements without extractable words are kept with values 0 and 0.0.

Input:
    processed_data/041_build_survival_cohort_<seed>.csv

Output:
    processed_data/042_stylistic_extract_survival_<seed>.csv
        (ecli, length, avg_word_length)
"""

# step 0: set up libraries and directories

import re
from pathlib import Path
import polars as pl

from src.pipeline_config import DEFAULT_SEED

INPUT_CSV = Path("processed_data", f"041_build_survival_cohort_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"042_stylistic_extract_survival_{DEFAULT_SEED}.csv")
WORD_PATTERN = re.compile(r"[^\W_]+(?:[-'][^\W_]+)*", flags=re.UNICODE)

# step 1: main function 

def main():
    if not INPUT_CSV.exists():
        print(f"ERROR: {INPUT_CSV} not found. Run 041_build_survival_cohort.py first.")
        return

    # Step 1.1 Read the cohort
    cohort = pl.read_csv(INPUT_CSV)

    # Step 1.2 extract stylistic features for each judgement
    eclis = cohort["ecli"].to_list()
    texts = cohort["uitspraak"].to_list()

    rows = []
    for ecli, text in zip(eclis, texts):
        normalized_text = re.sub(r"\s+", " ", text or "").strip()
        words = WORD_PATTERN.findall(normalized_text)
        length = len(words)
        avg_word_length = sum(len(word) for word in words) / length if length else 0.0
        rows.append({"ecli": ecli, "length": length, "avg_word_length": avg_word_length})

    features = pl.DataFrame(
        rows,
        schema={"ecli": pl.String, "length": pl.Int64, "avg_word_length": pl.Float64},
    )

    # step 1.3 : save the results
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    features.write_csv(OUTPUT_CSV)

    n_no_text = features.filter(pl.col("length") == 0).height
    print(f"Computed stylistic features for {len(features)} rows ({n_no_text} with no extractable text -> 0)")
    print(f"Saved to {OUTPUT_CSV}")


# step 2: run the script
if __name__ == "__main__":
    main()

"""
Extract stylistic features for the survival cohort.

Unlike 060 (legacy classification pipeline), this computes length and
avg_word_length for EVERY row in the cohort, including those with no
extractable text (has_usable_text == False in 041's output) - those simply
get (0, 0.0), same as extract_stylistic_features already returns for empty
text. Rows are not dropped here; 041 already carries has_usable_text as a
column precisely so no downstream step has to silently shrink the cohort
again (see docs/survival_migration.md, Phase 2 continued). Whether a
style-dependent model should filter on has_usable_text is a modeling
decision made when that model is fit (051), not here.

Input:
    processed_data/041_survival_cohort_<seed>.csv

Output:
    processed_data/042_stylistic_features_survival_<seed>.csv
        (ecli, length, avg_word_length)
"""

from pathlib import Path

import polars as pl

from src.stylistic_features import extract_stylistic_features

DEFAULT_SEED = 42

INPUT_CSV = Path("processed_data", f"041_survival_cohort_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"042_stylistic_features_survival_{DEFAULT_SEED}.csv")


def build_stylistic_features(cohort: pl.DataFrame) -> pl.DataFrame:
    eclis = cohort["ecli"].to_list()
    texts = cohort["uitspraak"].to_list()

    rows = []
    for ecli, text in zip(eclis, texts):
        length, avg_word_length = extract_stylistic_features(text or "")
        rows.append({"ecli": ecli, "length": length, "avg_word_length": avg_word_length})

    return pl.DataFrame(
        rows,
        schema={"ecli": pl.String, "length": pl.Int64, "avg_word_length": pl.Float64},
    )


def main():
    if not INPUT_CSV.exists():
        print(f"ERROR: {INPUT_CSV} not found. Run 041_build_survival_cohort.py first.")
        return

    cohort = pl.read_csv(INPUT_CSV)
    features = build_stylistic_features(cohort)

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    features.write_csv(OUTPUT_CSV)

    n_no_text = features.filter(pl.col("length") == 0).height
    print(f"Computed stylistic features for {len(features)} rows ({n_no_text} with no extractable text -> 0)")
    print(f"Saved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

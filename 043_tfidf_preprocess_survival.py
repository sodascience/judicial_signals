"""
Preprocess court judgement text for TF-IDF analysis, for the survival cohort.

Same cleaning as 070 (legacy classification pipeline) - lowercase, strip
punctuation/numbers, drop short words and legal/calendar stopwords - via
the shared src/tfidf_preprocessing module. Every row in 041 is kept,
including textless ones (which just clean to an empty string); 044
(vectorization) and any model built on top decide whether/how to handle
those, consistent with 041's has_usable_text-as-a-column design.

Input:
    processed_data/041_build_survival_cohort_<seed>.csv

Output:
    processed_data/043_tfidf_preprocess_survival_<seed>.csv
        (ecli, cleaned_uitspraak)
"""

from pathlib import Path

import polars as pl

from src.pipeline_config import DEFAULT_SEED
from src.tfidf_preprocessing import clean_text, normalize_text

INPUT_CSV = Path("processed_data", f"041_build_survival_cohort_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"043_tfidf_preprocess_survival_{DEFAULT_SEED}.csv")


def main():
    if not INPUT_CSV.exists():
        print(f"ERROR: {INPUT_CSV} not found. Run 041_build_survival_cohort.py first.")
        return

    df = pl.read_csv(INPUT_CSV)

    texts = [normalize_text(text) if isinstance(text, str) else '' for text in df['uitspraak']]
    cleaned = [clean_text(text) for text in texts]

    output_df = df.select(['ecli']).with_columns(pl.Series('cleaned_uitspraak', cleaned))
    output_df.write_csv(OUTPUT_CSV)

    print(f"Preprocessed {len(output_df)} rows")
    print(f"Saved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

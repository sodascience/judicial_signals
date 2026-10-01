"""
*** LEGACY SCRIPT - superseded by the survival/Cox pipeline (TF-IDF now via
*** 045_tfidf_preprocess_survival.py / 046_tfidf_vectorize_survival.py).
*** Part of the original balanced-classification design, kept for
*** reference/comparison only - not part of the active pipeline.
*** See docs/survival_migration.md for the full migration history.

Preprocess court judgement text for TF-IDF analysis.

Reads the combined fulltext CSV and applies the following cleaning steps:
    1. Lowercase and remove punctuation/numbers
    2. Remove short words (< 4 characters)
    3. Remove legal and calendar stopwords

Document-frequency filtering (`min_df` / `max_df`) is applied in
`071_tfidf_vectorize_legacy.py`.

Stemming (SnowballStemmer) is not applied yet.

Input:
    processed_data/040_combine_dataset_<seed>.csv

Output:
    processed_data/070_tfidf_preprocessed_<seed>.csv
"""

# Step 0 import libraries and set up directories

from pathlib import Path
import polars as pl
# from nltk.stem.snowball import SnowballStemmer

from src.tfidf_preprocessing import clean_text, normalize_text

DEFAULT_SEED = 42

INPUT_CSV = Path("processed_data", f"040_combine_dataset_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"070_tfidf_preprocessed_{DEFAULT_SEED}.csv")

# stemmer = SnowballStemmer("dutch")


def main():
    df = pl.read_csv(INPUT_CSV)

    texts = [normalize_text(text) if isinstance(text, str) else '' for text in df['uitspraak']]
    cleaned = [clean_text(text) for text in texts] # above function
    
    output_df = df.select(['ecli', 'legislative_citation']).with_columns(
        pl.Series('cleaned_uitspraak', cleaned)
    )
    
    output_df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

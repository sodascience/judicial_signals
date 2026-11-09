"""
Fit TF-IDF vectorization for the survival cohort.

Same vectorizer settings as 071 (legacy classification pipeline):
max_features=1000, min_df=15, max_df=0.30, unigrams only. Kept identical
for now rather than retuned, since there's no evidence-based reason yet to
change them - but note these were originally chosen against the old
~600-row balanced sample; the survival cohort is roughly an order of
magnitude larger (subcohort + cases), so min_df=15 as an absolute count is
proportionally far stricter here. Worth revisiting once real data volumes
are known; not changed speculatively.

Input:
    processed_data/043_tfidf_preprocessed_survival_<seed>.csv

Output:
    processed_data/044_tfidf_vectorize_survival_<seed>.csv
        (ecli, tfidf_<word>...)
"""

from pathlib import Path

import polars as pl
from sklearn.feature_extraction.text import TfidfVectorizer

from src.pipeline_config import DEFAULT_SEED
INPUT_CSV = Path("processed_data", f"043_tfidf_preprocessed_survival_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"044_tfidf_vectorize_survival_{DEFAULT_SEED}.csv")


def main():
    if not INPUT_CSV.exists():
        print(f"ERROR: {INPUT_CSV} not found. Run 043_tfidf_preprocess_survival.py first.")
        return

    df = pl.read_csv(INPUT_CSV)
    print(f"Loaded {len(df)} judgements\n")

    texts = df['cleaned_uitspraak'].to_list()
    eclis = df['ecli'].to_list()

    print("Fitting TF-IDF vectorizer...")
    vectorizer = TfidfVectorizer(
        max_features=1000,
        min_df=15,
        max_df=0.30,
        ngram_range=(1, 1),
    )
    try:
        tfidf_matrix = vectorizer.fit_transform(texts)
    except ValueError as e:
        raise ValueError(
            f"{e} This is a real, confirmed-possible failure mode (not just "
            "theoretical, see docstring/docs/survival_migration.md): no word "
            "survives both the min_df=15 and max_df=0.30 thresholds for this "
            "corpus. Lower min_df and/or raise max_df above, or accept fewer "
            "than 1000 features."
        ) from e
    print(f"Shape: {tfidf_matrix.shape}")

    feature_names = vectorizer.get_feature_names_out()
    dense = tfidf_matrix.toarray()

    data = {'ecli': eclis}
    for i, name in enumerate(feature_names):
        data[f'tfidf_{name}'] = dense[:, i]

    output_df = pl.DataFrame(data)
    output_df.write_csv(OUTPUT_CSV)

    print(f"Saved to {OUTPUT_CSV}")
    print(f"Features: {len(feature_names)}")


if __name__ == "__main__":
    main()

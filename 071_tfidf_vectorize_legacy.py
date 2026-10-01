"""
*** LEGACY SCRIPT - superseded by the survival/Cox pipeline (TF-IDF now via
*** 045_tfidf_preprocess_survival.py / 046_tfidf_vectorize_survival.py).
*** Part of the original balanced-classification design, kept for
*** reference/comparison only - not part of the active pipeline.
*** See docs/survival_migration.md for the full migration history.

WORK IN PROCESS
Apply TF-IDF vectorization.
Reads cleaned texts, fits TF-IDF with 1000 features, saves output.

Output:
    processed_data/071_tfidf_vectorize_<seed>.csv
"""

# step 0 import libraries and set-up directories

from pathlib import Path
import polars as pl
from sklearn.feature_extraction.text import TfidfVectorizer

DEFAULT_SEED = 42
INPUT_CSV = Path("processed_data", f"070_tfidf_preprocessed_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"071_tfidf_vectorize_{DEFAULT_SEED}.csv")

# step 1:  Vectorize texts using TF-IDF.

def main():
    df = pl.read_csv(INPUT_CSV)
    print(f"Loaded {len(df)} judgements\n")
    
    texts = df['cleaned_uitspraak'].to_list()
    eclis = df['ecli'].to_list()
    targets = df['legislative_citation'].to_list()
    
    print("Fitting TF-IDF vectorizer...")
    vectorizer = TfidfVectorizer(
        max_features=1000,
        min_df=15,
        max_df=0.30,
        ngram_range=(1, 1),
    )
    tfidf_matrix = vectorizer.fit_transform(texts)
    print(f"✓ Shape: {tfidf_matrix.shape}")
    
    feature_names = vectorizer.get_feature_names_out()
    dense = tfidf_matrix.toarray()
    
    data = {'ecli': eclis, 'legislative_citation': targets}
    for i, name in enumerate(feature_names):
        data[f'tfidf_{name}'] = dense[:, i]
    
    output_df = pl.DataFrame(data)
    output_df.write_csv(OUTPUT_CSV)
    
    print(f"✓ Saved to {OUTPUT_CSV}")
    print(f"  Features: {len(feature_names)}")


if __name__ == "__main__":
    main()

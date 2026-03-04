"""Apply TF-IDF vectorization - simple version.

Reads cleaned texts, fits TF-IDF with 500 features, saves output.
"""

from pathlib import Path
import polars as pl
from sklearn.feature_extraction.text import TfidfVectorizer

INPUT_CSV = Path("processed_data", "060_tfidf_preprocessed.csv")
OUTPUT_CSV = Path("processed_data", "061_tfidf_features.csv")


def main():
    """Vectorize texts using TF-IDF."""
    print("Reading preprocessed texts...")
    df = pl.read_csv(INPUT_CSV)
    print(f"Loaded {len(df)} judgements\n")
    
    texts = df['cleaned_uitspraak'].to_list()
    eclis = df['ecli'].to_list()
    targets = df['linked_to_legislation'].to_list()
    
    print("Fitting TF-IDF vectorizer...")
    vectorizer = TfidfVectorizer(max_features=1000, min_df=2, max_df=0.8) # balancing due to add class weighting to penalize false negatives
    tfidf_matrix = vectorizer.fit_transform(texts)
    print(f"✓ Shape: {tfidf_matrix.shape}")
    
    feature_names = vectorizer.get_feature_names_out()
    dense = tfidf_matrix.toarray()
    
    data = {'ecli': eclis, 'linked_to_legislation': targets}
    for i, name in enumerate(feature_names):
        data[f'tfidf_{i}'] = dense[:, i]
    
    output_df = pl.DataFrame(data)
    output_df.write_csv(OUTPUT_CSV)
    
    print(f"✓ Saved to {OUTPUT_CSV}")
    print(f"  Features: {len(feature_names)}")


if __name__ == "__main__":
    main()

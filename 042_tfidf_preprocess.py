"""Preprocess court judgements for TF-IDF.

Cleans 'uitspraak': lowercase, remove punctuation, lemmatize.

# TO DO: need to filter out types of procedures, e.g. wraking
"""

import re
from pathlib import Path
import polars as pl
from nltk.stem.snowball import SnowballStemmer

INPUT_CSV = Path("processed_data", "041_combine_fulltext.csv")
OUTPUT_CSV = Path("processed_data", "042_tfidf_preprocessed.csv")

# Dutch stemmer (simpler than lemmatization)
stemmer = SnowballStemmer("dutch")


def clean_text(text: str) -> str:
    """Lowercase, remove non-letters, stem words."""
    if not isinstance(text, str):
        return ""
    
    text = text.lower()
    text = re.sub(r'[^a-z\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    
    # Stem each word
    words = text.split()
    stemmed = [stemmer.stem(word) for word in words if len(word) > 2]
    
    return ' '.join(stemmed)


def main():
    """Clean texts and save."""
    print("Reading combined fulltext CSV...")
    df = pl.read_csv(INPUT_CSV)
    print(f"Loaded {len(df)} judgements\n")
    
    print("Cleaning uitspraak texts...")
    cleaned = [clean_text(row.get('uitspraak', '')) for row in df.iter_rows(named=True)]
    
    output_df = df.select(['ecli', 'linked_to_legislation']).with_columns(
        pl.Series('cleaned_uitspraak', cleaned)
    )
    
    output_df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

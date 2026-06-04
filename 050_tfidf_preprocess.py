"""
Preprocess court judgement text for TF-IDF analysis.

Reads the combined fulltext CSV and applies the following cleaning steps:
    1. Lowercase and remove punctuation/numbers
    2. Remove short words (< 4 characters)
    3. Remove legal and calendar stopwords

Document-frequency filtering (`min_df` / `max_df`) is applied in
`051_tfidf_vectorize.py`.

Stemming (SnowballStemmer) is not applied yet. 

Input:
    processed_data/041_combine_fulltext_<seed>.csv

Output:
    processed_data/050_tfidf_preprocessed_<seed>.csv
"""

# Step 0 import libraries and set up directories

import re
from pathlib import Path
import polars as pl
# from nltk.stem.snowball import SnowballStemmer

DEFAULT_SEED = 42

INPUT_CSV = Path("processed_data", f"041_combine_fulltext_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"050_tfidf_preprocessed_{DEFAULT_SEED}.csv")

# stemmer = SnowballStemmer("dutch")


# Legal stopwords
legal_stopwords = {
    # Courts/institutions
    "rechtbank", "hof", "instantie",
    # Procedure
    "procedure", "zaak", "vonnis", "uitspraak", "artikel",
    # months
    "januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december",
}
# These stopwords are domain-specific and complementary to TF-IDF filtering.

def clean_text(text: str) -> str:
    words = text.split()
    filtered = []
    
    for word in words:
        if len(word) < 4: # Skip short words: van, het, een, art 
            continue
        
        if word in legal_stopwords:
            continue
        
        if word.isdigit(): # Skip numbers: ID's, years, articles
            continue
        
        filtered.append(word)  # Keep original word (no stemming)
    
    return ' '.join(filtered)


def main():
    df = pl.read_csv(INPUT_CSV)
    
    texts = [text.lower() if isinstance(text, str) else '' for text in df['uitspraak']] # lowercase 
    texts = [re.sub(r'\s+', ' ', re.sub(r'[^a-z\s]', ' ', text)).strip() for text in texts] # puntualization
    cleaned = [clean_text(text) for text in texts] # above function
    
    output_df = df.select(['ecli', 'linked_to_legislation']).with_columns(
        pl.Series('cleaned_uitspraak', cleaned)
    )
    
    output_df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

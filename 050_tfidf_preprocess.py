"""
Preprocess court judgement text for TF-IDF analysis.

Reads the combined fulltext CSV and applies the following cleaning steps:
    1. Lowercase and remove punctuation/numbers
    2. Remove short words (< 4 characters)
    3. Remove legal and calendar stopwords
    4. Remove words appearing in fewer than 3 documents (min_freq)
       or in more than 95% of documents (max_freq)

Stemming (SnowballStemmer) is not applied yet. 

Input:
    processed_data/041_combine_fulltext.csv

Output:
    processed_data/050_tfidf_preprocessed.csv
"""

# Step 0 import libraries and set up directories

import re
from pathlib import Path
import polars as pl
# from nltk.stem.snowball import SnowballStemmer

INPUT_CSV = Path("processed_data", "041_combine_fulltext.csv")
OUTPUT_CSV = Path("processed_data", "050_tfidf_preprocessed.csv")

# stemmer = SnowballStemmer("dutch")


# Legal stopwords
legal_stopwords = {
    # Courts/institutions
    "rechtbank", "gerechtshof", "instantie",
    # Procedure
    "procedure", "zaak", "vonnis", "uitspraak", "artikel",
    # months
    "januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december",
}
# do I need to filter this if I already have min_ & max _frequency?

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
     
    word_freq = {} # only include words with frequency 
    for text in cleaned:
        for word in set(text.split()):
            word_freq[word] = word_freq.get(word, 0) + 1
    
    min_freq = 3                    # word must appear in at least 3 documents 
    max_freq = len(df) * 0.95       # word can appear in at most X% of documents
    
    filtered_cleaned = []
    for text in cleaned:
        words = [w for w in text.split() if min_freq <= word_freq.get(w, 0) <= max_freq]
        filtered_cleaned.append(' '.join(words))
    
    output_df = df.select(['ecli', 'linked_to_legislation']).with_columns(
        pl.Series('cleaned_uitspraak', filtered_cleaned)
    )
    
    output_df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

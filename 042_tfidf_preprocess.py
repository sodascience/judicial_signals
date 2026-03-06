""""
Preprocess court judgements for TF-IDF (020,030)

THIS IS A WORK IN PROGRESS 

NLTK might not give the best results
but SPACY was tooooo SLOWW

Already included: 
- lowercase
- remove punctuation
- lemmatize 

# TO DO in 030 need to filter out types of procedures, e.g. wraking
"""

# Step 0 import libraries and set up directories

import re
from pathlib import Path
import polars as pl
from nltk.stem.snowball import SnowballStemmer

INPUT_CSV = Path("processed_data", "041_combine_fulltext.csv")
OUTPUT_CSV = Path("processed_data", "042_tfidf_preprocessed.csv")

stemmer = SnowballStemmer("dutch")

# Filtering out common words in court decisions that do not distinguish linked vs non-linked cases
legal_stopwords = {
    "rechtbank",    
    "gerechtshof",  
    "eiser", 
    "meervoud"    
    "verweerder",   
    "gedaagde",      
    "vordering",     
    "procedure",
    "zaak",       
    "artikel",
    "art"  
    "lid",                 
    "instantie",   
    "vonnis",       
    "uitspraak",   
    "partij",         
    "recht",               
}

def clean_text(text: str) -> str:
    words = text.split()
    filtered = []
    
    for word in words:
        if len(word) < 4: # Skip short words: van, het, een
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
     
    word_freq = {} # only include words with feequency 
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

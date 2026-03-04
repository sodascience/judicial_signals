"""
Add full text column to notlinked judgement metadata CSV.

Reads 031_judgement_notlinked_meta.csv (without fulltext), adds fulltext from XML files,
outputs 032_judgement_notlinked_fulltext.csv with all columns including full text.
Similar to 022_judgement_linked_fulltext.py but for judgements from 031_judgement_notlinked_meta.py
"""

import polars as pl
from pathlib import Path
from src.xml_helpers import extract_full_text

JUDGEMENTS_DIR = Path("raw_data", "03_judgement")
INPUT_CSV = Path("processed_data", "031_judgement_notlinked_meta.csv")
OUTPUT_CSV = Path("processed_data", "032_judgement_notlinked_fulltext.csv")


def main():
    print(f"Adding fulltext to unlinked judgement metadata...")
    
    if not INPUT_CSV.exists():
        print(f"ERROR: {INPUT_CSV} not found. Run 031_judgement_unlinked_metadata.py first.")
        return
    
    df = pl.read_csv(INPUT_CSV)
    print(f"Loaded {len(df)} judgements from {INPUT_CSV}")
    
    # Add fulltext column by reading from XML files
    fulltext_list = []
    for i, row in enumerate(df.iter_rows(named=True), 1):
        ecli = row['ecli']
        if not ecli:
            fulltext_list.append("")
            continue
        
        # Find corresponding XML file
        ecli_normalized = ecli.replace(" ", "")
        xml_path = JUDGEMENTS_DIR / (ecli_normalized.replace(':', '_') + '.xml')
        
        if xml_path.exists():
            fulltext = extract_full_text(xml_path)
            fulltext_list.append(fulltext or "")
            if i % 10 == 0:
                print(f"[{i}/{len(df)}] Processed {ecli}")
        else:
            print(f"Warning: XML not found for {ecli}")
            fulltext_list.append("")
    
    # Add fulltext column
    df = df.with_columns(pl.Series("full_text", fulltext_list))
    
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(df)} judgements with fulltext to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

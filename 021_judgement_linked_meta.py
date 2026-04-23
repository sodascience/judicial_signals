"""
Extract judgement metadata from downloaded XML files and save to CSV.

Reads XML files from raw_data/02_judgements/, extracts metadata using the
metadata_extractor helper module (fulltext added by 022_judgement_linked_fulltext.py).

Output:
    processed_data/021_judgement_linked_meta.csv
"""

# step 0: import libraries and set up directories

from pathlib import Path
import polars as pl
from src.xml_helpers import extract_judgement_metadata

JUDGEMENTS_DIR = Path("raw_data", "02_judgement")
OUTPUT_CSV = Path("processed_data", "021_judgement_linked_meta.csv")


# step 1: build dataframe

def build_judgement_dataframe(judgement_xml_dir: Path) -> pl.DataFrame:
    """
    Extract metadata from all judgement XMLs and create dataframe.
    Returns dataframe with columns: ecli, creator, issued_date, procedure, spatial, subject, references
    """
    rows = []
    
    xml_files = list(judgement_xml_dir.glob('*.xml'))
    
    for xml_file in xml_files:
        metadata = extract_judgement_metadata(xml_file)
        if metadata['ecli']:  # Only include if ECLI found
            rows.append(metadata)
    
    df = pl.DataFrame(rows)
    return df


# step 2: main function

def main():
    print(f"Extracting judgement metadata from {JUDGEMENTS_DIR}...")
    if not JUDGEMENTS_DIR.exists():
        print(f"ERROR: {JUDGEMENTS_DIR} not found. Run 020_judgements_linked_download.py first.")
        return
    
    xml_files = list(JUDGEMENTS_DIR.glob('*.xml'))
    if not xml_files:
        print(f"No XML files found in {JUDGEMENTS_DIR}")
        return
    
    print(f"Found {len(xml_files)} judgement XML files")
    
    df = build_judgement_dataframe(JUDGEMENTS_DIR)
    
    if df.is_empty():
        print("No metadata extracted from XML files.")
        return
    
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(df)} judgements to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

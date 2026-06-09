"""
Extract judgement metadata from downloaded XML files and save to CSV.

Reads linked ECLI references from 020 output CSV and corresponding XML files
from raw_data/02_judgement/, extracts metadata using the
metadata_extractor helper module (fulltext added by 022_judgement_linked_fulltext.py).

Output:
    processed_data/021_judgement_linked_meta.csv
"""

# step 0: import libraries and set up directories

from pathlib import Path
import polars as pl
from src.xml_helpers import extract_judgement_metadata

JUDGEMENTS_DIR = Path("raw_data", "02_judgement")
INPUT_CSV = Path("processed_data", "020_judgement_linked_eclis.csv")
OUTPUT_CSV = Path("processed_data", "021_judgement_linked_meta.csv")


# step 1: build dataframe

def build_judgement_dataframe(input_eclis: pl.DataFrame, judgement_xml_dir: Path) -> pl.DataFrame:
    """
    Extract metadata from judgement XMLs listed in input CSV and create dataframe.
    Returns dataframe with columns: ecli, creator, issued_date, procedure, spatial, subject, references
    """
    rows = []

    for ecli in input_eclis["ecli"].to_list():
        if not isinstance(ecli, str) or not ecli.strip():
            continue
        xml_file = judgement_xml_dir / (ecli.replace(" ", "").replace(':', '_') + '.xml')
        if not xml_file.exists():
            print(f"Warning: XML not found for {ecli}")
            continue
        metadata = extract_judgement_metadata(xml_file)
        if metadata['ecli']:  # Only include if ECLI found
            rows.append(metadata)
    
    df = pl.DataFrame(rows)
    return df


# step 2: main function

def main():
    print(f"Extracting judgement metadata from {INPUT_CSV}...")
    if not INPUT_CSV.exists():
        print(f"ERROR: {INPUT_CSV} not found. Run 020_judgement_linked_download.py first.")
        return

    if not JUDGEMENTS_DIR.exists():
        print(f"ERROR: {JUDGEMENTS_DIR} not found. Run 020_judgement_linked_download.py first.")
        return

    input_df = pl.read_csv(INPUT_CSV)
    if "ecli" not in input_df.columns:
        print(f"ERROR: Column 'ecli' not found in {INPUT_CSV}")
        return
    if input_df.is_empty():
        print(f"No ECLI rows found in {INPUT_CSV}")
        return

    print(f"Loaded {len(input_df)} linked ECLI rows")

    df = build_judgement_dataframe(input_df, JUDGEMENTS_DIR)
    
    if df.is_empty():
        print("No metadata extracted from XML files.")
        return
    
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(df)} judgements to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

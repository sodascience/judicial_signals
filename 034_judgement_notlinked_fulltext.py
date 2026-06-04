"""
Extract three separate text columns from judgement XML files (notlinked).

Reads 033_judgement_notlinked_meta.csv, adds three columns from XML files:
- rdf_metadata: RDF metadata section
- inhoudsindicatie: case summary
- uitspraak: full judgment text

Output:
    processed_data/034_judgement_notlinked_fulltext_<seed>.csv
"""

# step 0: import libraries and set up directories

import polars as pl
from pathlib import Path
from src.xml_helpers import extract_rdf_metadata, extract_inhoudsindicatie, extract_uitspraak

DEFAULT_SEED = 42


def judgements_dir_path(seed: int) -> Path:
    return Path("raw_data", "03_judgement", f"sample_{seed}")


def input_csv_path(seed: int) -> Path:
    return Path("processed_data", f"033_judgement_notlinked_meta_{seed}.csv")


def output_csv_path(seed: int) -> Path:
    return Path("processed_data", f"034_judgement_notlinked_fulltext_{seed}.csv")


def main():
    seed = DEFAULT_SEED
    JUDGEMENTS_DIR = judgements_dir_path(seed)
    INPUT_CSV      = input_csv_path(seed)
    OUTPUT_CSV     = output_csv_path(seed)
    print(f"Extracting text sections from judgement XML files...")
    
    if not INPUT_CSV.exists():
        print(f"ERROR: {INPUT_CSV} not found. Run 033_judgement_notlinked_meta.py first.")
        return
    
    df = pl.read_csv(INPUT_CSV)
    print(f"Loaded {len(df)} judgements from {INPUT_CSV}")
    
    # Extract three separate text columns
    rdf_list = []
    inhoud_list = []
    uitspraak_list = []
    
    for i, row in enumerate(df.iter_rows(named=True), 1):
        ecli = row['ecli']
        if not ecli:
            rdf_list.append("")
            inhoud_list.append("")
            uitspraak_list.append("")
            continue
        
        # Find corresponding XML file
        ecli_normalized = ecli.replace(" ", "")
        xml_path = JUDGEMENTS_DIR / (ecli_normalized.replace(':', '_') + '.xml')
        
        if xml_path.exists():
            rdf = extract_rdf_metadata(xml_path)
            inhoud = extract_inhoudsindicatie(xml_path)
            uitspraak = extract_uitspraak(xml_path)
            
            rdf_list.append(rdf or "")
            inhoud_list.append(inhoud or "")
            uitspraak_list.append(uitspraak or "")
            
            if i % 10 == 0:
                print(f"[{i}/{len(df)}] Processed {ecli}")
        else:
            print(f"Warning: XML not found for {ecli}")
            rdf_list.append("")
            inhoud_list.append("")
            uitspraak_list.append("")
    
    # Add three text columns
    df = df.with_columns([
        pl.Series("rdf_metadata", rdf_list),
        pl.Series("inhoudsindicatie", inhoud_list),
        pl.Series("uitspraak", uitspraak_list)
    ])
    
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(df)} judgements with text sections to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

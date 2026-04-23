"""
Extract metadata from legislation XML files.

Loads legislation ECLIs from processed CSV, reads XML files,
extracts metadata (wijzig-artikel status).

Output:
    processed_data/012_legislation_wijzig.csv
"""

# step 0: set up libraries and directories

from pathlib import Path
import xml.etree.ElementTree as ET
import polars as pl

INPUT_CSV = Path("processed_data", "011_legislation_find_ecli.csv")
OUTPUT_CSV = Path("processed_data", "012_legislation_wijzig.csv")
LEGISLATION_DIR = Path("raw_data", "01_legislation")

# step 1: helper function to check for wijzig-artikel

def check_wijzig_artikel(xml_path: Path) -> str:
    """Check if XML contains wijzig-artikel with status='goed'. Returns yes/no."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        
        # Search for wijzig-artikel elements with status attribute = 'goed'
        for elem in root.iter():
            if 'wijzig-artikel' in elem.tag:
                status = elem.get('status', '')
                if status == 'goed':
                    return "yes"
        
        return "no"
    except Exception as e:
        print(f"Error checking {xml_path}: {e}")
        return "no"


# step 2: read CSV and add wijzig

def main():
    print(f"Reading {INPUT_CSV}...")
    df = pl.read_csv(INPUT_CSV)
    
    print("Extracting metadata from XML files...")
    wijzig_list = []
    
    for pub_id in df["publication_id"]:
        xml_file = LEGISLATION_DIR / f"{pub_id}_enriched.xml"
        wijzig = check_wijzig_artikel(xml_file)
        wijzig_list.append(wijzig)
    
    # Add metadata column to dataframe
    df = df.with_columns(pl.Series("wijzig_artikel", wijzig_list))
    
    # Save
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(df)} rows with metadata to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

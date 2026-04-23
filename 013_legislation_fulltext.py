"""
Extract full text from legislation XML files.

Loads legislation metadata CSV, reads XML files,
extracts full text, and adds fulltext column.

Output:
    processed_data/013_legislation_fulltext.csv
"""

# step 0: set up libraries and directories

from pathlib import Path
import xml.etree.ElementTree as ET
import polars as pl

INPUT_CSV = Path("processed_data", "012_legislation_wijzig.csv")
OUTPUT_CSV = Path("processed_data", "013_legislation_fulltext.csv")
LEGISLATION_DIR = Path("raw_data", "01_legislation")

# step 1: helper function to extract text

def extract_text(element: ET.Element) -> str:
    """Extract all text from XML element."""
    return ''.join(element.itertext()).strip()


# step 2: read CSV and add fulltext

def main():
    print(f"Reading {INPUT_CSV}...")
    df = pl.read_csv(INPUT_CSV)
    
    print("Extracting full text from XML files...")
    fulltext_list = []
    
    for pub_id in df["publication_id"]:
        xml_file = LEGISLATION_DIR / f"{pub_id}_enriched.xml"
        
        try:
            tree = ET.parse(xml_file)
            root = tree.getroot()
            fulltext = extract_text(root)
            fulltext_list.append(fulltext)
        except Exception as e:
            print(f"Error reading {xml_file}: {e}")
            fulltext_list.append("")
    
    # Add fulltext column to dataframe
    df = df.with_columns(pl.Series("fulltext", fulltext_list))
    
    # Reorder columns: publication_id, ecli, wijzig_artikel, fulltext
    df = df.select(["publication_id", "ecli", "wijzig_artikel", "fulltext"])
    
    # Save
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(df)} rows with fulltext to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

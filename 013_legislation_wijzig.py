"""
Check for 'wijzig-artikel' with status='goed' in legislation.

Loads legislation CSV, checks each XML for wijzig-artikel elements
with status attribute = 'goed', adds yes/no column. Outputs updated CSV.
"""

# step 0: set up libraries and directories

from pathlib import Path
import xml.etree.ElementTree as ET
import polars as pl

INPUT_CSV = Path("processed_data", "012_legislation_fulltext.csv")
OUTPUT_CSV = Path("processed_data", "013_legislation_dataframe.csv")
LEGISLATION_DIR = Path("raw_data", "01_legislation")

# Namespaces used in Dutch legislation XML
NAMESPACES = {
    "dcterms": "http://purl.org/dc/terms/",
    "sru": "http://docs.oasis-open.org/ns/search-ws/sruResponse",
    "gzd": "http://standaarden.overheid.nl/sru",
    "c": "http://standaarden.overheid.nl/collectie/",
}

# step 1: function to check for wijzig-artikel

def check_wijzig_artikel(xml_path: Path) -> bool:
    """Check if XML contains wijzig-artikel with status='goed'."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        
        # Search for wijzig-artikel elements with status attribute = 'goed'
        # Try with namespace and without
        for elem in root.iter():
            if 'wijzig-artikel' in elem.tag:
                status = elem.get('status', '')
                if status == 'goed':
                    return True
        
        return False
    except Exception as e:
        print(f"Error checking {xml_path}: {e}")
        return False


# step 2: read CSV and add wijzig-artikel check

def main():
    print(f"Reading {INPUT_CSV}...")
    df = pl.read_csv(INPUT_CSV)
    
    print("Checking for wijzig-artikel with status='goed'...")
    wijzig_list = []
    
    for pub_id in df["publication_id"]:
        xml_file = LEGISLATION_DIR / f"{pub_id}_enriched.xml"
        
        has_wijzig = check_wijzig_artikel(xml_file)
        wijzig_list.append("yes" if has_wijzig else "no")
    
    # Add wijzig_artikel column to dataframe
    df = df.with_columns(pl.Series("wijzig_artikel", wijzig_list))
    
    # Save
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(df)} rows with wijzig-artikel check to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

"""
Finds and saves ECLI and LJN court case reference numbers from legislation XMLs.

Loads legislation XMLs from raw_data/01_legislation/, extracts publication ID
and ECLI/LJN references.

Output:
    processed_data/011_legislation_find_ecli.csv  (columns: publication_id, ecli)
"""

# step 0: set up libraries and directories 

import re
from pathlib import Path
import xml.etree.ElementTree as ET
import polars as pl

OUTPUT_DIR = Path("processed_data")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
LEGISLATION_DIR = Path("raw_data", "01_legislation")
OUTPUT_CSV = OUTPUT_DIR / "011_legislation_find_ecli.csv"

# step 1: text extraction and ECLI finding

def extract_text(element: ET.Element) -> str:
    return ''.join(element.itertext()).strip()


def find_ecli(root: ET.Element) -> str:
    text = extract_text(root)
    
    # ECLI specification: ECLI:[CC:][COURT:][YEAR[:NUMBER]]
    # CC = 2-char country code (can be colon or semicolon separated)
    # COURT = 1+ char court code (colon or semicolon separated)
    # YEAR = 4 digits (optional space before year)
    # NUMBER = optional case number (can start with letters or digits)
    # Separators within ECLI should be consistent (: or ;), not mixed with spaces
    # Some use hyphens in year position (e.g., ECLI:NL:RVS:2018-784)
    # Some have space before year but proper colons (e.g., ECLI:NL:GHARL: 2014:2564)
    # Also capture spaces in separator positions for normalization
    # Pattern: ECLI: + CC + SEP + COURT + SEP + OPT_SPACE + YEAR + OPT_NUMBER
    ecli_pattern = r"ECLI:(?:[A-Z]{2}[:;\s])?[A-Z]+[:;\s]\s*\d{4}(?:[-:][A-Z0-9]+(?:[.\-][A-Z0-9]+)*)?(?!\w)"
    ecli_matches = re.findall(ecli_pattern, text)
    # Normalize by replacing spaces with colons in ECLI codes
    ecli_matches = [ecli.replace(" ", ":") for ecli in ecli_matches]
    # Remove duplicate colons (e.g., "ECLI:HR::2016:2888" -> "ECLI:HR:2016:2888")
    ecli_matches = [re.sub(r':+', ':', ecli) for ecli in ecli_matches]
    
    # LJN pattern: LJN with optional "-nummer" text, optional separators, followed by 2 letters and 4 digits
    # Can have space between letters and digits (e.g., "AE 4342" or "AE4342")
    # Handles "nr:" with optional space before colon (e.g., "LJN nr: AN9779")
    # Commented out - keeping ECLI only
    #ljn_pattern = r"LJN(?:-nummer)?\s*(?:nr\s*[:.]?|[:;]?)?\s*([A-Z]{2}\s?\d{4})"
    #ljn_matches = re.findall(ljn_pattern, text)
    # Remove spaces from LJN codes (e.g., "AE 4342" -> "AE4342")
    #ljn_matches = [ljn.replace(" ", "") for ljn in ljn_matches]
    #ljn_with_prefix = [f"LJN:{ljn}" for ljn in ljn_matches]
    
    #all_matches = ecli_matches + ljn_with_prefix
    #return ";".join(sorted(set(all_matches))) 
    return ";".join(sorted(set(ecli_matches))) 

# step 2: parse XML files and extract ECLI

def parse_xml(xml_path: Path) -> dict:
    """Parse ECLI from legislation XML."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        
        publication_id = xml_path.stem.replace("_enriched", "")
        ecli = find_ecli(root)
        
        return {
            "publication_id": publication_id,
            "ecli": ecli,
        }
    except Exception as e:
        print(f"Error: {xml_path}: {e}")
        return None


# step 3: process all files and save to CSV

def main():
    print(f"Finding ECLI numbers from {LEGISLATION_DIR}...")
    rows = []

    for xml_file in LEGISLATION_DIR.glob("*.xml"):
        if xml_file.name.startswith("stb"):
            result = parse_xml(xml_file)
            if result:
                rows.append(result)

    df = pl.DataFrame(rows)
    # Sort alphabetically by publication_id
    df = df.sort("publication_id")
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(rows)} legislation items with ECLI numbers to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

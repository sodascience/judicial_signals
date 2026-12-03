"""
Finds and saves references to ECLI from legislation XMLs. 

Pipeline:
1) get legislation XML's from raw_data/01_legislation/
2) finds all raw ECLI references
3) clean matches
4) parse XML files and extract ECLI
5) return results and save to CSV

Output:
- processed_data/011_legislation_find_ecli.csv  (columns: publication_id, type, ecli)

"""

# step 0: set up libraries, directories and

import re
from pathlib import Path
import xml.etree.ElementTree as ET
import polars as pl

OUTPUT_DIR = Path("processed_data")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
LEGISLATION_DIR = Path("raw_data", "01_legislation")
METADATA_CSV = OUTPUT_DIR / "010_legislation_download.csv"
OUTPUT_CSV = OUTPUT_DIR / "011_legislation_find_ecli.csv"

# step 1: text extraction

def extract_text(element: ET.Element) -> str:
    return ''.join(element.itertext()).strip()

# step 2: find all raw ECLI references

def find_ecli(root: ET.Element) -> str:
    text = extract_text(root)

    ecli_pattern = ( # ECLI specification: ECLI:[CC:][COURT:][YEAR[:LETTER/NUMBER]]
        r"ECLI:" # prefix
        r"(?:[A-Z]{2}[:;\s])?" # optional 2-char country code
        r"[A-Z]+[:;\s]\s*" # court code
        r"(?:\d{4}|[A-Z]{2}\d{4})" # year
         r"(?:[-:][A-Z0-9]+(?:[.\-][A-Z0-9]+)*)?" # case number
        r"(?!\w)" #stop at word boundary
    )

    ecli_matches = re.findall(ecli_pattern, text, flags=re.IGNORECASE | re.DOTALL)

# step 3: Normalize ECLI references 

    normalized = set()

    for ecli in ecli_matches:
        ecli = ecli.upper() #uppercase
        ecli = re.sub(r"\s+", ":", ecli) #remove whitespace with column
        ecli = ecli.replace(";", ":") #repair malformed separators
        ecli = re.sub(r"(\d{4})-([A-Z0-9])", r"\1:\2", ecli) #replace hyphen 
        ecli = re.sub(r":+", ":", ecli) #remove duplicate
        normalized.add(ecli)

    return ";".join(sorted(normalized))

# step 4: parse XML files and extract ECLI
def parse_xml(xml_path: Path) -> dict:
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


# step 5: process all files and save to CSV

def main():
    print(f"Finding ECLI numbers from {LEGISLATION_DIR}...")
    rows = []

    for xml_file in LEGISLATION_DIR.glob("*.xml"):
        if xml_file.name.startswith("stb"):
            result = parse_xml(xml_file)
            if result:
                rows.append(result)

    df = pl.DataFrame(rows).join(pl.read_csv(METADATA_CSV).select("publication_id", "type"), on="publication_id", how="left").select("publication_id", "type", "ecli")
    all_eclis = df["ecli"].to_list()

    unique_eclis = set()
    for ecli_list in all_eclis:
        if ecli_list:
            unique_eclis.update(ecli_list.split(";"))

    # Sort alphabetically by publication_id
    df = df.sort("publication_id")
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(rows)} legislation items with {len(unique_eclis)} unique ECLI cases to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

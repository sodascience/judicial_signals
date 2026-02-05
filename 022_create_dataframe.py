"""
Extract data from legislation XML files and create a CSV dataframe.

Loads XML files from legislation/processed_data/, extracts publication ID,
title, court case codes (ECLI/LJN), and full text, then exports to CSV.

Output: main_legislation_dataframe.csv with columns: publication_id, ecli, title, fulltext
"""

# Step 0: Import packages

import re
from pathlib import Path
import xml.etree.ElementTree as ET
import polars as pl
from src.xml_helpers import extract_namespace, extract_all_text

PROCESSED_DATA_DIR = Path(__file__).parent / "processed_data" / "legislation"
OUTPUT_CSV = Path(__file__).parent / "processed_data" / "legislation" / "main_legislation_dataframe.csv"


# Step 1: Extract court case references (ECLI and LJN codes)

def extract_ecli_numbers(root):
    """
    Extract ECLI and LJN court case codes from XML document.
    Handles various formats: ECLI:NL:HR:2015:3031, LJN:BP0427, LJN nr. BP0427, LJN;BP0427, LJN: BK 4423
    Returns codes as semicolon-separated string with proper prefixes.
    """
    text = extract_all_text(root)
    # Match ECLI codes: ECLI:NL:HR:2015:3031 
    ecli_matches = re.findall(r"ECLI:[A-Z0-9:.]+", text)
    ecli_matches = [ecli.rstrip('.') for ecli in ecli_matches]  # Remove trailing dots
    
    # Match LJN codes in various formats, keeping the LJN prefix
    ljn_matches = re.findall(r"LJN\s*(?:nr\.|[:;])?\s*([A-Z]{2}\s*\d{4,6})", text)
    ljn_with_prefix = [f"LJN:{ljn.replace(' ', '')}" for ljn in ljn_matches]
    
    all_matches = ecli_matches + ljn_with_prefix
    return ";".join(sorted(set(all_matches)))


# Step 2: Extract metadata from XML files

def extract_info_from_xml(xml_path: Path) -> dict:
    """
    Extract all relevant information from a legislation XML file.
    
    Returns a dictionary with:
    - publication_id: from metadata or filename
    - ecli: court case references (ECLI and LJN codes)
    - title: legislation title/intitule
    - fulltext: complete text content
    """
    tree = ET.parse(xml_path)
    root = tree.getroot()
    ns = extract_namespace(root)
    nsm = {"ns": ns} if ns else {}

    # Extract publication ID (try meta tag first, then filename)
    publication_id = ""
    for elem in root.iter():
        if elem.tag.endswith("identifier") and "StbID" in str(elem.attrib):
            publication_id = elem.text or ""
            break
    # Fallback to filename if not found in metadata
    if not publication_id:
        publication_id = xml_path.stem.replace("_enriched", "")

    # Extract title/intitule
    title = ""
    if ns:
        intitule = root.find(".//ns:intitule", nsm)
    else:
        intitule = root.find(".//intitule")
    if intitule is not None:
        title = extract_all_text(intitule)

    # Extract court case references
    ecli = extract_ecli_numbers(root)
    
    # Extract full text
    fulltext = extract_all_text(root)

    return {
        "publication_id": publication_id,
        "ecli": ecli,
        "title": title,
        "fulltext": fulltext,
    }


# Step 3: Process all legislation files and create dataframe

def main():
    rows = []

    for xml_file in PROCESSED_DATA_DIR.glob("*.xml"):
        if xml_file.name.startswith("stb"):
            rows.append(extract_info_from_xml(xml_file))

    # Create Polars DataFrame and export to CSV
    df = pl.DataFrame(rows)
    df.write_csv(OUTPUT_CSV)
    print(f"\n✓ Dataframe created with {len(rows)} records")
    print(f"✓ Saved to: {OUTPUT_CSV.resolve()}\n")


if __name__ == "__main__":
    main()
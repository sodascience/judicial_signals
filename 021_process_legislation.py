"""
Process legislation XML files and filter for those containing wijzig-artikel with status='goed'.
Copies matching files to a processed directory for use by subsequent scripts.
"""

import shutil
from pathlib import Path
import xml.etree.ElementTree as ET
from src.xml_helpers import extract_namespace

RAW_DATA_DIR = Path(__file__).parent / "data" / "legislation" / "raw"
PROCESSED_DATA_DIR = Path(__file__).parent / "data" / "legislation" / "processed"


def has_wettekst_wijziging(root, ns):
    """Check if XML contains wijzig-artikel with status='goed'."""
    if ns:
        xpath = ".//ns:wettekst/ns:wijzig-artikel[@status='goed']"
        return bool(root.findall(xpath, {"ns": ns}))
    return bool(root.findall(".//wettekst/wijzig-artikel[@status='goed']"))


def process_legislation_file(xml_path: Path) -> bool:
    """
    Check if a legislation file contains wijzig-artikel with status='goed'.
    If it does, copy it to the processed directory.
    Returns True if file was copied, False otherwise.
    """
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        ns = extract_namespace(root)
        
        if has_wettekst_wijziging(root, ns):
            destination = PROCESSED_DATA_DIR / xml_path.name
            shutil.copy2(xml_path, destination)
            print(f"✓ Processed: {xml_path.name}")
            return True
        else:
            print(f"✗ Skipped (no wijziging): {xml_path.name}")
            return False
    except Exception as e:
        print(f"✗ Error processing {xml_path.name}: {e}")
        return False


def main():
    """Filter legislation files and copy those meeting criteria to processed directory."""
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    print(f"\nProcessing legislation files from: {RAW_DATA_DIR}\n")
    
    processed_count = 0
    skipped_count = 0
    
    for xml_file in sorted(RAW_DATA_DIR.glob("*.xml")):
        if xml_file.name.startswith("stb"):
            if process_legislation_file(xml_file):
                processed_count += 1
            else:
                skipped_count += 1
    
    print(f"\n--- Summary ---")
    print(f"Processed: {processed_count}")
    print(f"Skipped: {skipped_count}")
    print(f"Output directory: {PROCESSED_DATA_DIR.resolve()}\n")


if __name__ == "__main__":
    main()

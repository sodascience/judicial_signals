"""
Download court judgement XML files using ECLI references from legislation.

Reads legislation CSV, extracts ECLI references, queries rechtspraak.nl API
to download full judgement texts. Saves as XML files to raw_data/02_judgements/.
"""

# step 0: set up libraries and directories and configure API

import time, random, re
from pathlib import Path
import requests, xml.etree.ElementTree as ET
import polars as pl
from src.courts import COURTS

OUTPUT_DIR = Path("raw_data", "02_judgement")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FAILED_LOG = Path("logs", "020_failed_downloads.log")

SESSION = requests.Session()
SESSION.headers["User-Agent"] = "signal_wendy/1.0"

LEGISLATION_CSV = Path("processed_data", "012_legislation_wijzig.csv") # not full text
API_BASE = "https://data.rechtspraak.nl/uitspraken"
MAX_DOWNLOADS = 1000

# how to find the ecli's for previously LJN numbers; and should this also be in 030? 

# step 1: download function

def download_ecli(ecli: str, output_folder: Path):
    """Download full XML for a single ECLI."""
    ecli_normalized = ecli.replace(" ", "") # remove extra spaces
    
    safe_filename = ecli_normalized.replace(':', '_') + '.xml'
    file_path = output_folder / safe_filename
    if file_path.exists():
        return file_path
    try:
        resp = SESSION.get(f"{API_BASE}/content", params={"id": ecli_normalized}, timeout=30.0)
        resp.raise_for_status()
        file_path.write_bytes(resp.content)
        return file_path
    except Exception as e:
        with open(FAILED_LOG, 'a') as f:
            f.write(f"{ecli}: {str(e)}\n")
        raise  # Don't create a file for failed downloads
    

# step 2: main download process 

def main():
    """Extract ECLI references from CSV and download judgements."""
    print("Reading legislation CSV...")
    df = pl.read_csv(LEGISLATION_CSV)
    
    eclis = set()
    for ecli_str in df['ecli'].to_list():
        if isinstance(ecli_str, str):
            for ref in ecli_str.split(';'):
                ref = ref.strip().rstrip('.,;:)')  # Remove trailing punctuation and colons
                # Skip LJN references for now
                if ref.startswith('LJN:'):
                    continue
                # Skip non-Dutch courts (CE, EU)
                if ref.startswith(('ECLI:CE:', 'ECLI:EU:')):
                    continue
                if ref.startswith('ECLI:'):
                    eclis.add(ref)
    
    eclis = sorted(list(eclis)) # Remove duplicates and sort
    
    print(f"Total {len(eclis)} unique ECLI\n")
    
    if not eclis:
        print("No references found.")
        return
    
    print("Downloading...\n")
    
    successful = 0
    failed = 0
    
    for i, ecli in enumerate(eclis, 1):
        # Normalize ECLI by removing spaces
        ecli_normalized = ecli.replace(" ", "")
        file_path = OUTPUT_DIR / (ecli_normalized.replace(':', '_') + '.xml')
        
        try:
            if file_path.exists():
                print(f"[{i}/{len(eclis)}] already exists: {ecli}")
                time.sleep(random.uniform(0.08, 0.12))
            else:
                download_ecli(ecli, OUTPUT_DIR)
                print(f"[{i}/{len(eclis)}] saved: {ecli}")
                successful += 1
                time.sleep(random.uniform(0.08, 0.12))
        except Exception as e:
            print(f"[{i}/{len(eclis)}] failed: {ecli} - {e}")
            failed += 1
            time.sleep(random.uniform(0.1, 0.2))
    
    print("\nDone.")
    print(f"Successful: {successful}, Failed: {failed}")
    print(f"Output: {OUTPUT_DIR}")
    if failed:
        print(f"Failed log: {FAILED_LOG}")


if __name__ == "__main__":
    main()

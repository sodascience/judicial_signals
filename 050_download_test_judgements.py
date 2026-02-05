"""
Download court judgements for ECLI references in legislation CSV.

Reads ECLI/LJN references from main_legislation_dataframe.csv and downloads
the corresponding judgements from rechtspraak.nl.
"""

import time
import random
from pathlib import Path
import polars as pl
import requests

# Configuration
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "signal_wendy/1.0"
OUTPUT_DIR = Path("raw_data", "court_judgements", "050_test")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FAILED_LOG = Path("logs", "050_failed_downloads.log")
CSV_PATH = Path("processed_data", "legislation", "main_legislation_dataframe.csv")
API_BASE = "https://data.rechtspraak.nl/uitspraken"
MAX_DOWNLOADS = 400

def main():
    """Extract ECLI references from CSV and download judgements."""
    # Read CSV and extract unique ECLI/LJN references
    print("Reading CSV file...")
    df = pl.read_csv(CSV_PATH)
    
    eclis = set()
    for ecli_str in df['ecli'].to_list():
        if isinstance(ecli_str, str):
            for ref in ecli_str.split(';'):
                ref = ref.strip()
                if ref.startswith(('ECLI:', 'LJN:')):
                    eclis.add(ref)
    
    eclis = sorted(list(eclis))
    
    # Apply max downloads limit if set
    if MAX_DOWNLOADS and len(eclis) > MAX_DOWNLOADS:
        eclis = eclis[:MAX_DOWNLOADS]
        print(f"Found {len(eclis)} references (limited to MAX_DOWNLOADS={MAX_DOWNLOADS})\n")
    else:
        print(f"Found {len(eclis)} unique ECLI/LJN references\n")
    
    if not eclis:
        print("No references found.")
        return
    
    # Download each judgement
    successful = failed = 0
    
    for i, ecli in enumerate(eclis, 1):
        filename = OUTPUT_DIR / (ecli.replace(':', '_') + '.xml')
        
        # Skip if already exists
        if filename.exists():
            print(f"[{i}/{len(eclis)}] already exists: {ecli}")
            continue
        
        # Download
        try:
            resp = SESSION.get(f"{API_BASE}/content", params={"id": ecli}, timeout=30.0)
            resp.raise_for_status()
            filename.write_bytes(resp.content)
            print(f"[{i}/{len(eclis)}] saved: {ecli}")
            successful += 1
        except Exception as e:
            print(f"[{i}/{len(eclis)}] failed: {ecli} - {e}")
            failed += 1
            # Log error to file
            with open(FAILED_LOG, 'a') as f:
                f.write(f"{ecli}: {str(e)}\n")
        
        time.sleep(random.uniform(0.05, 0.1))
    
    print(f"\nDone. Successful: {successful}, Failed: {failed}")
    print(f"Output: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()

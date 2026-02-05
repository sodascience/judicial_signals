"""  
DOWNLOADING COURT JUDGEMENTS FROM THE DUTCH COURT DATABASE

WHAT THIS SCRIPT DOES:
Downloads Dutch court judgements (Rechtspraak.nl) as XML files for a set of courts and a given date range. Searches for ECLIs, lists them, and optionally downloads their full texts.

Features:
- Skips already downloaded files
- Logs failed downloads to failed_downloads.txt
"""

# Step 1: import libaries and set-up

import time, random
from pathlib import Path
import requests, xml.etree.ElementTree as ET
from src.courts import COURTS

SESSION = requests.Session()
SESSION.headers["User-Agent"] = "signal_wendy/1.0"
OUTPUT_DIR = Path("raw_data", "court_judgements")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FAILED_LOG = Path("logs", "010_failed_downloads.log")

# Step 2: Configure case-law search parameters

API_BASE = "https://data.rechtspraak.nl/uitspraken"
DATE_FROM, DATE_TO = "2025-03-11", "2025-03-11"
RESULTS_PER_PAGE = 100

# Step 3: Fetching all matching ECLI's

def fetch_eclis(court: str, date_from: str, date_to: str):
    eclis = []
    search_url = f"{API_BASE}/zoeken"
    namespace = {"atom": "http://www.w3.org/2005/Atom"}
    target_code = COURTS[court]["code"]

    start = 0
    time.sleep(random.uniform(0.05, 0.1))

    while True:
        params = [
            ("instantie", court),
            ("date", date_from),
            ("date", date_to),
            ("return", "DOC"),
            ("type", "Uitspraak"),
            ("max", str(RESULTS_PER_PAGE)),
            ("from", str(start)),
        ]

        print(f"Requesting entries from {start}...", flush=True)
        r = SESSION.get(search_url, params=params, timeout=30.0)
        
        if r.status_code == 403:
            print("  Code 403 error.")
            break
        
        r.raise_for_status()
        xml = r.text

        root = ET.fromstring(xml)

        # find entries
        entries = root.findall("atom:entry", namespace)
        if not entries:
            entries = root.findall('.//entry')

        if not entries:
            # no more entries
            break

        for entry in entries:
            id_elem = entry.find('atom:id', namespace)
            if id_elem is None:
                id_elem = entry.find('id')
            if id_elem is not None and id_elem.text:
                ecli_text = id_elem.text.strip()
                if f":NL:{target_code}:" in ecli_text:
                    eclis.append(ecli_text)

        if len(entries) < RESULTS_PER_PAGE:
            break

        start += len(entries)
        time.sleep(random.uniform(0.05, 0.1))

    return eclis

# Step 4: download full xml 

def download_ecli(ecli: str, output_folder: Path):
    safe_filename = ecli.replace(':', '_') + '.xml'
    file_path = output_folder / safe_filename
    if file_path.exists():
        return file_path
    try: ## if there is an unexpected error during execution, it jumps to except 
        resp = SESSION.get(f"{API_BASE}/content", params={"id": ecli}, timeout=30.0)
        resp.raise_for_status()
        file_path.write_bytes(resp.content)
        return file_path
    except Exception as e:
        with open(FAILED_LOG, 'a') as f:
            f.write(f"{ecli}: {str(e)}\n")
        raise

# Step 5: run the main program

def main(list_only=False):
    # Only download from 4 highest courts
    target_courts = {
        uri: info for uri, info in COURTS.items()
        if info['code'] in ['HR', 'RVS', 'CRVB', 'CBB']
    }
    
    all_eclis = []
    for court, info in target_courts.items():
        print(f"Fetching ECLIs for {info['name']}...")
        eclis = fetch_eclis(court, DATE_FROM, DATE_TO)
        all_eclis.extend(eclis)
        print(f"  Found {len(eclis)} ECLIs")
    
    print(f"\nTotal: {len(all_eclis)} ECLI(s)")
    
    if len(all_eclis) == 0:
        print("No cases found.")
        return
    
    if list_only:
        print("\nECLIs:")
        for i, ecli in enumerate(all_eclis, 1):
            print(f"{i:3d}. {ecli}")
        return
    
    print("\nDownloading...")
    
    successful = 0
    failed = 0
    failed_eclis = []
    
    for i, ecli in enumerate(all_eclis, 1):
        file_path = OUTPUT_DIR / (ecli.replace(':', '_') + '.xml')
        
        try:
            if file_path.exists():
                print(f"[{i}/{len(all_eclis)}] already exists: {ecli}")
            else:
                download_ecli(ecli, OUTPUT_DIR)
                print(f"[{i}/{len(all_eclis)}] saved: {ecli}")
                successful += 1
                time.sleep(random.uniform(0.05, 0.1))
        except Exception as e:
            print(f"[{i}/{len(all_eclis)}] failed: {ecli} - {e}")
            failed += 1
            # Create .failed marker file
            failed_marker = OUTPUT_DIR / (ecli.replace(':', '_') + '.failed')
            failed_marker.write_text(str(e))
    
    print("\nDone.")
    print(f"Successful: {successful}, Failed: {failed}")
    print(f"Output: {OUTPUT_DIR}")
    if failed:
        print(f"Failed log: {FAILED_LOG}")

# Step 6: run the program 

if __name__ == "__main__":
    main(list_only=False)

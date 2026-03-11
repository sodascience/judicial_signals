"""
Download court judgement XML files using general court search by date range.

Searches rechtspraak.nl API for judgements from specified courts and dates,
downloads full judgement texts as XML. Saves as XML files to raw_data/03_judgements/.
"""

# step 0: set up libraries and directories

import time, random
from pathlib import Path
import requests, xml.etree.ElementTree as ET
from src.courts import COURTS

OUTPUT_DIR = Path("raw_data", "03_judgement")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FAILED_LOG = Path("logs", "030_failed_downloads.log")

SESSION = requests.Session()
SESSION.headers["User-Agent"] = "signal_wendy/1.0"

API_BASE = "https://data.rechtspraak.nl/uitspraken"
RESULTS_PER_PAGE = 100
DATE_FROM, DATE_TO = "2013-01-01", "2025-12-31"  
# case control study # case type # random sampling # subfield of law ; 1. sampling from same data generating process 2 case control study 2. 
# Now: "2015-01-01", "2015-04-30"  
# Before: "2018-06-01", "2018-6-30"  & # "2025-09-01", "2025-12-31" #94 and 94.98% 

# step 1: ECLIs first needs to be found

def search_eclis(court: str, date_from: str, date_to: str):
    """Search for ECLIs from a court within date range."""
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

# step 2: download function

def download_ecli(ecli: str, output_folder: Path):
    """Download full XML for a single ECLI."""
    safe_filename = ecli.replace(':', '_') + '.xml'
    file_path = output_folder / safe_filename
    if file_path.exists():
        return file_path
    try:
        resp = SESSION.get(f"{API_BASE}/content", params={"id": ecli}, timeout=30.0)
        resp.raise_for_status()
        file_path.write_bytes(resp.content)
        return file_path
    except Exception as e:
        with open(FAILED_LOG, 'a') as f:
            f.write(f"{ecli}: {str(e)}\n")
        raise # Don't create a file for failed downloads

# step 3: main download process

def main():
    """Search for judgements by court and date range, then download them."""
    # Only download from 4 highest courts
    target_courts = {
        uri: info for uri, info in COURTS.items()
        if info['code'] in ['HR', 'RVS', 'CRVB', 'CBB']
    }
    
    eclis = []
    for court, info in target_courts.items():
        print(f"Searching for cases in {info['name']}...")
        court_eclis = search_eclis(court, DATE_FROM, DATE_TO)
        eclis.extend(court_eclis)
        print(f"  Found {len(court_eclis)} ECLIs")
    
    eclis = sorted(list(set(eclis)))  # Remove duplicates and sort
    
    print(f"\nTotal: {len(eclis)} unique ECLI\n")
    
    if not eclis:
        print("No cases found.")
        return
    
    print("Downloading...\n")
    
    successful = 0
    failed = 0
    
    for i, ecli in enumerate(eclis, 1):
        file_path = OUTPUT_DIR / (ecli.replace(':', '_') + '.xml')
        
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
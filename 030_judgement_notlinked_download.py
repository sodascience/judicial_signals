"""
Download court judgement XML files using general court search by date range.

Step 1: Search rechtspraak.nl API for ECLIs, save to a text first: 030_judgement_eclis.txt
Step 2: Download full judgement XML files raw_data/03_judgement

THIS MIGHT TAKE A WHILE DOWNLOADING!
"""

# step 0: set up libraries and directories

import sys, time
from pathlib import Path
import requests, xml.etree.ElementTree as ET
from src.courts import COURTS

OUTPUT_DIR = Path("raw_data/03_judgement")
ECLI_LIST = Path("processed_data/030_judgement_eclis.txt")
FAILED_LOG = Path("logs/030_failed_downloads.log")
API_BASE = "https://data.rechtspraak.nl/uitspraken"
DATE_FROM, DATE_TO = "2013-01-01", "2025-12-31" 

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "signal_wendy/1.0"
NS = {"atom": "http://www.w3.org/2005/Atom"}

def search_params(court_uri, start=0):
    return [
        ("instantie", court_uri),  # court identifier (e.g., Hoge Raad URI)
        ("date", DATE_FROM), ("date", DATE_TO),  # date range (from and to)
        ("return", "DOC"),  # return document references
        ("type", "Uitspraak"),  # judgements only (not Conclusie/AG opinions)
        ("max", "100"),  # results per page (100 is max)
        ("from", str(start))  # pagination offset (0, 100, 200, ...)
    ]

# step 1: Search and save ECLIs to txt file

def search_and_save_eclis():
    """Search target courts's judgement and save ECLIs to TXT file."""
    target_courts = {
        uri: info for uri, info in COURTS.items()
        if info['code'] in ['HR', 'RVS', 'CRVB', 'CBB']
    }
    
    # Load existing ECLIs to avoid duplicates
    existing = set()
    if ECLI_LIST.exists():
        existing = set(ECLI_LIST.read_text().strip().split('\n'))
        existing.discard('')  # Remove empty strings
    
    total_new = 0
    
    for uri, info in target_courts.items():
        print(f"\nSearching {info['name']}...")
        start, court_new = 0, 0
        
        while True:
            print(f"  Fetching entries {start}...", flush=True)
            r = SESSION.get(f"{API_BASE}/zoeken", timeout=30, params=search_params(uri, start))
            if r.status_code == 403:
                print("  403 error"); break
            r.raise_for_status()
            
            entries = ET.fromstring(r.text).findall("atom:entry", NS) or ET.fromstring(r.text).findall('.//entry')
            if not entries:
                break
            
            # Extract and save new ECLIs
            new = [e.findtext('atom:id', namespaces=NS) or e.findtext('id') for e in entries]
            new = [e.strip() for e in new if e and f":NL:{info['code']}:" in e and e.strip() not in existing]
            if new:
                with open(ECLI_LIST, 'a') as f:
                    f.write('\n'.join(new) + '\n')
                existing.update(new)
                court_new += len(new)
                total_new += len(new)
                if total_new % 1000 < len(new):
                    print(f"  → {total_new:,} ECLIs collected...")
            
            if len(entries) < 100:
                break
            start += len(entries)
            time.sleep(0.1)
        
        print(f"  {info['name']}: {court_new:,} new ECLIs")
    
    print(f"\n✓ Added {total_new:,} ECLIs. Total: {len(existing):,}")


# step 2: Download XMLs from txt file

def download():
    """Download XMLs from ECLI list, skip already downloaded."""
    
    # Check if txt file exists
    if not ECLI_LIST.exists():
        return print(f"Error: {ECLI_LIST} not found. Run search first.")
    
    # Read all ECLIs from txt file
    all_eclis = ECLI_LIST.read_text().split('\n')
    all_eclis = [e for e in all_eclis if e]  # remove empty lines
    
    # Find which XMLs are already downloaded
    already_downloaded = {f.stem for f in OUTPUT_DIR.glob('*.xml')}
    
    # Filter to only ECLIs not yet downloaded
    to_download = [e for e in all_eclis if e.replace(':', '_') not in already_downloaded]
    
    # Show progress summary
    print(f"Total in txt: {len(all_eclis)}")
    print(f"Already downloaded: {len(already_downloaded)}")
    print(f"Remaining to download: {len(to_download)}\n")
    
    if not to_download:
        return print("All files already downloaded.")
    
    # Download each ECLI
    ok, fail = 0, 0
    for i, ecli in enumerate(to_download, 1):
        try:
            r = SESSION.get(f"{API_BASE}/content", params={"id": ecli}, timeout=30)
            r.raise_for_status()
            
            filename = ecli.replace(':', '_') + '.xml'
            (OUTPUT_DIR / filename).write_bytes(r.content)
            
            print(f"[{i}/{len(to_download)}] {ecli}")
            ok += 1
        except Exception as e:
            print(f"[{i}/{len(to_download)}] FAILED: {ecli} - {e}")
            with open(FAILED_LOG, 'a') as f:
                f.write(f"{ecli}: {e}\n")
            fail += 1
        
        time.sleep(0.1)
    
    print(f"\nDone. OK: {ok}, Failed: {fail}")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ('search', 'download'):
        print("Usage: python 030_judgement_notlinked_download.py [search|download]")
    elif sys.argv[1] == 'search':
        search_and_save_eclis()
    else:
        download()
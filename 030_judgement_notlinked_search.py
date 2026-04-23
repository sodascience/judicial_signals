"""
Search rechtspraak.nl API for court judgement ECLIs.

Searches selected courts over a set date range and saves
all found ECLIs to a text file (one per line), skipping duplicates.

Output:
    processed_data/030_judgement_eclis.txt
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
    return {
        "creator": court_uri,  # court identifier (e.g., Hoge Raad URI)
        "date": [DATE_FROM, DATE_TO],  # date range (from and to)
        "return": "DOC",  # return document references
        "type": "Uitspraak",  # judgements only (not Conclusie/AG opinions)
        "max": "100",  # results per page (100 is max)
        "from": str(start)  # pagination offset (0, 100, 200, ...)
    }

# step 1: Search and save ECLIs to txt file

def search_and_save_eclis():
    """Search target courts's judgement and save ECLIs to TXT file."""
    target_courts = {
        uri: info for uri, info in COURTS.items()
        if info['code'] in ['HR', 'RVS', 'CRVB', 'CBB']
    }
    
    # Load existing ECLIs to avoid duplicates # check for duplicates ! 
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


if __name__ == "__main__":
    search_and_save_eclis()
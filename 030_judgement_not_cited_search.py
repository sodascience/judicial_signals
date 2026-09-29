"""
Search rechtspraak.nl API for court judgement ECLIs.

Searches mapped Dutch courts over a set date range and saves
all found ECLIs to a text file (one per line), skipping duplicates.

A 403 on any page is retried up to MAX_RETRIES times (likely a transient
rate-limit); if still failing, that court's fetch stops at the current
offset and is logged to FAILED_LOG rather than silently moving on to the
next court with an incomplete list - this output is the sampling frame
for the case-cohort subcohort (see 031/032), so a silently-incomplete
court would bias who's eligible to be sampled without anyone noticing.

Output:
    processed_data/030_judgement_not_cited_all_eclis.txt
    logs/030_failed_downloads.log  (court, court_uri, offset, error - only written on a 403 that survives retries)
"""

# step 0: set up libraries and directories

import time
from pathlib import Path
import requests, xml.etree.ElementTree as ET
from src.courts import COURTS

ECLI_LIST  = Path("processed_data/030_judgement_not_cited_all_eclis.txt")
FAILED_LOG = Path("logs/030_failed_downloads.log")
API_BASE = "https://data.rechtspraak.nl/uitspraken"
DATE_FROM, DATE_TO = "2013-01-01", "2025-12-31"
MAX_RETRIES = 3          # attempts per page on a 403 before giving up on this court
RETRY_DELAY_SECONDS = 5.0

ECLI_LIST.parent.mkdir(parents=True, exist_ok=True)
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


def fetch_page(uri, start, session=None, max_retries=MAX_RETRIES, retry_delay=RETRY_DELAY_SECONDS):
    """GET one page of search results, retrying on 403 (likely a transient rate-limit).

    Returns the Response on success (status != 403). Returns None once
    max_retries is exhausted - the caller must treat that as a failure for
    this court, not silently move on.
    """
    session = session or SESSION
    for attempt in range(1, max_retries + 1):
        r = session.get(f"{API_BASE}/zoeken", timeout=30, params=search_params(uri, start))
        if r.status_code != 403:
            return r
        if attempt < max_retries:
            print(f"  403 error (attempt {attempt}/{max_retries}), retrying in {retry_delay:.0f}s...")
            time.sleep(retry_delay)
    return None


def log_failure(court_name, court_uri, start, reason):
    FAILED_LOG.parent.mkdir(parents=True, exist_ok=True)
    is_new_file = (not FAILED_LOG.exists()) or FAILED_LOG.stat().st_size == 0
    with open(FAILED_LOG, 'a') as f:
        if is_new_file:
            f.write("court\tcourt_uri\toffset\terror\n")
        f.write(f"{court_name}\t{court_uri}\t{start}\t{reason}\n")

# step 1: Search and save ECLIs to txt file

def search_and_save_eclis():
    """Search target courts's judgement and save ECLIs to TXT file."""
    target_courts = COURTS
    
    # Load existing ECLIs to avoid duplicates # check for duplicates ! 
    existing = set()
    if ECLI_LIST.exists():
        existing = set(ECLI_LIST.read_text().strip().split('\n'))
        existing.discard('')  # Remove empty strings
    
    total_new = 0
    failed_courts = []

    for uri, info in target_courts.items():
        print(f"\nSearching {info['name']}...")
        start, court_new = 0, 0

        while True:
            print(f"  Fetching entries {start}...", flush=True)
            r = fetch_page(uri, start)
            if r is None:
                reason = f"403 after {MAX_RETRIES} attempts"
                print(f"  WARNING: {reason} - {info['name']}'s ECLI list is INCOMPLETE from offset {start} onward")
                log_failure(info['name'], uri, start, reason)
                failed_courts.append(info['name'])
                break
            r.raise_for_status()
            
            entries = ET.fromstring(r.text).findall("atom:entry", NS) or ET.fromstring(r.text).findall('.//entry')
            if not entries:
                break
            
            # Extract and save new ECLIs
            new = [e.findtext('atom:id', namespaces=NS) or e.findtext('id') for e in entries]
            new = [e.strip() for e in new if e and e.strip().startswith("ECLI:NL:") and e.strip() not in existing]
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
    if failed_courts:
        print(f"⚠ {len(failed_courts)} court(s) incompletely fetched (see {FAILED_LOG}): {', '.join(failed_courts)}")


if __name__ == "__main__":
    search_and_save_eclis()
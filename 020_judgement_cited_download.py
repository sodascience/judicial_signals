"""
Download court judgement XML files using ECLI references from legislation.

Reads legislation CSV, extracts ECLI references, queries rechtspraak.nl API
to download full judgement texts.

Output:
    raw_data/02_judgement/*.xml
    processed_data/020_judgement_cited_eclis.csv  (columns: ecli, sources)
        sources = semicolon-separated publication_id(s) that cite this ECLI
        needed downstream to look up citation dates from
        010_legislation_dates.csv. Entries from the curated list
        manual_data/020_judgement_manual_eclis.txt carry the publication id(s)
        given there; a bare ECLI in that list gets 'manual' (undated).
"""

# step 0: set up libraries and directories and configure API

import time, random, re, unicodedata
from pathlib import Path
import requests, xml.etree.ElementTree as ET
import polars as pl
from src.courts import COURTS

OUTPUT_DIR = Path("raw_data", "02_judgement")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FAILED_LOG = Path("logs", "020_failed_downloads.log")

SESSION = requests.Session()
SESSION.headers["User-Agent"] = "signal_wendy/1.0"

LEGISLATION_CSV = Path("processed_data", "011_legislation_find_ecli.csv")
MANUAL_ECLI_LIST = Path("manual_data", "020_judgement_manual_eclis.txt")
CITED_ECLI_CSV = Path("processed_data", "020_judgement_cited_eclis.csv")
API_BASE = "https://data.rechtspraak.nl/uitspraken"
MAX_DOWNLOADS = 1000

# Parse the manually curated ECLI-to-publication list.
PUBLICATION_ID = re.compile(r"^stb-\d{4}-\d+$")
SEPARATOR = re.compile(r"\s+:\s+")


def parse_manual_ecli_list(text: str) -> dict[str, set[str]]:
    """Parse `<ECLI> : <pub id> [& <pub id> ...]` into {ecli: {source, ...}}.

    Bare ECLIs get the undated source 'manual'. Blank lines and comments are
    skipped; malformed lines raise ValueError instead of losing citations.
    """
    result: dict[str, set[str]] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = SEPARATOR.split(line)
        ecli = parts[0].strip()
        if not ecli.startswith("ECLI:") or len(parts) > 2:
            raise ValueError(f"manual ECLI list line {number}: cannot parse {raw!r}")
        if len(parts) == 1:
            sources = {"manual"}
        else:
            sources = {p.strip() for p in parts[1].split("&")}
            bad = [p for p in sources if not PUBLICATION_ID.match(p)]
            if bad:
                raise ValueError(f"manual ECLI list line {number}: bad publication id {bad} in {raw!r}")
        result.setdefault(ecli, set()).update(sources)
    return result

# Step 1: define downloading ecli function 

def download_ecli(ecli: str, output_folder: Path) -> tuple[Path, bool]:
    """Download full XML for a single ECLI.

    Returns:
        (file_path, downloaded_now)
    """
    ecli_normalized = ''.join(ch for ch in ecli if unicodedata.category(ch)[0] != 'C').replace(" ", "")
    safe_filename = ecli_normalized.replace(':', '_') + '.xml'
    file_path = output_folder / safe_filename
    if file_path.exists():
        return file_path, False
    resp = SESSION.get(f"{API_BASE}/content", params={"id": ecli_normalized}, timeout=30.0)
    resp.raise_for_status()
    file_path.write_bytes(resp.content)
    return file_path, True
    

# step 2: main download process 

def main():
    """Extract ECLI references from CSV and download judgements."""
    print("Reading legislation CSV...")
    df = pl.read_csv(LEGISLATION_CSV)
    
    eclis = set()
    ecli_sources = {}
    for publication_id, ecli_str in zip(df['publication_id'].to_list(), df['ecli'].to_list()):
        if isinstance(ecli_str, str):
            for ref in re.findall(r"ECLI:.*?(?=;ECLI:|$)", ecli_str):
                ref = ref.strip().rstrip('.,;:)').replace(';', ':')  # Repair malformed separators
                # Skip non-Dutch courts (CE, EU)
                if ref.startswith(('ECLI:CE:', 'ECLI:EU:')):
                    continue
                if ref.startswith('ECLI:'):
                    eclis.add(ref)
                    ecli_sources.setdefault(ref, set()).add(str(publication_id))

    if MANUAL_ECLI_LIST.exists():
        for ecli, sources in parse_manual_ecli_list(MANUAL_ECLI_LIST.read_text()).items():
            eclis.add(ecli)
            ecli_sources.setdefault(ecli, set()).update(sources)

    eclis = sorted(list(eclis)) # Remove duplicates and sort
    
    print(f"Total {len(eclis)} unique ECLI\n")
    
    if not eclis:
        print("No references found.")
        return
    
    print("Downloading...\n")
    
    successful = 0
    failed = 0
    available_eclis = set()
    
    for i, ecli in enumerate(eclis, 1):
        try:
            _, downloaded_now = download_ecli(ecli, OUTPUT_DIR)
            if not downloaded_now:
                print(f"[{i}/{len(eclis)}] already exists: {ecli}")
                available_eclis.add(ecli)
                time.sleep(random.uniform(0.08, 0.12))
            else:
                print(f"[{i}/{len(eclis)}] saved: {ecli}")
                successful += 1
                available_eclis.add(ecli)
                time.sleep(random.uniform(0.08, 0.12))
        except Exception as e:
            stb_source = ';'.join(sorted(ecli_sources.get(ecli, {'unknown'})))
            is_new_file = (not FAILED_LOG.exists()) or FAILED_LOG.stat().st_size == 0
            with open(FAILED_LOG, 'a') as f:
                if is_new_file:
                    f.write("ecli\tstb_source\terror\n")
                f.write(f"{ecli}\t{stb_source}\t{str(e)}\n")
            print(f"[{i}/{len(eclis)}] failed: {ecli} - {e}")
            failed += 1
            time.sleep(random.uniform(0.1, 0.2))

    CITED_ECLI_CSV.parent.mkdir(parents=True, exist_ok=True)
    sorted_eclis = sorted(available_eclis)
    sources = [';'.join(sorted(ecli_sources.get(e, set()))) for e in sorted_eclis]
    pl.DataFrame({"ecli": sorted_eclis, "sources": sources}).write_csv(CITED_ECLI_CSV)
    
    print("\nDone.")
    print(f"Successful: {successful}, Failed: {failed}")
    print(f"Saved {len(available_eclis)} ECLI with available XML to {CITED_ECLI_CSV}")
    print(f"Output: {OUTPUT_DIR}")
    if failed:
        print(f"Failed log: {FAILED_LOG}")


if __name__ == "__main__":
    main()

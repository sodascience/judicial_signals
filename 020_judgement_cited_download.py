"""
Download court judgement XML files using ECLI references from legislation.

Reads legislation CSV, extracts ECLI references, queries rechtspraak.nl API
to download full judgement texts.

Output:
- raw_data/02_judgement/*.xml
- processed_data/020_judgement_cited_download.csv  (columns: ecli, sources)
        sources = semicolon-separated citing document IDs; a bare manual ECLI
        gets 'manual' (undated).
- processed_data/020_judgement_citations.csv (citation links with manual flag)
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

INPUT_CSV = Path("processed_data", "002_legislation_citations.csv")
PUBLICATION_CSV = Path("processed_data", "001_legislation_download.csv")
MANUAL_ECLI_LIST = Path("manual_data", "020_judgement_manual_eclis.txt")
OUTPUT_CSV = Path("processed_data", "020_judgement_cited_download.csv")
CITATIONS_CSV = Path("processed_data", "020_judgement_citations.csv")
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
    df = pl.read_csv(INPUT_CSV)
    dates_df = pl.read_csv(PUBLICATION_CSV, schema_overrides={"publication_id": pl.String, "issued_date": pl.String})
    dates = dict(zip(dates_df["publication_id"].to_list(), dates_df["issued_date"].to_list()))
    eclis = set()
    ecli_sources = {}
    citations = {}
    skipped = {"CE": set(), "EU": set()}
    skipped_phr = set()
    manual_added = set()
    for row in df.iter_rows(named=True):
        ecli = row["ecli"]
        if not isinstance(ecli, str) or not ecli.startswith("ECLI:"):
            continue
        if ecli.startswith("ECLI:NL:PHR:"):
            skipped_phr.add(ecli)
            continue
        code = ecli.split(":")[1]
        if code in skipped:
            skipped[code].add(ecli)
            continue
        key = (ecli, row["publication_id"], row["source"], row["document_id"])
        citations[key] = {**row, "manual": False}
        eclis.add(ecli)
        ecli_sources.setdefault(ecli, set()).add(row["document_id"])

    if MANUAL_ECLI_LIST.exists():
        for ecli, sources in parse_manual_ecli_list(MANUAL_ECLI_LIST.read_text()).items():
            if ecli.startswith("ECLI:NL:PHR:"):
                skipped_phr.add(ecli)
                continue
            if ecli not in eclis:
                manual_added.add(ecli)
            eclis.add(ecli)
            ecli_sources.setdefault(ecli, set()).update(sources)
            for source in sources:
                publication_id = None if source == "manual" else source
                date = dates.get(publication_id)
                if not date:
                    print(f"Manual citation without publication date: {ecli} - {source}")
                key = (ecli, publication_id, "staatsblad", publication_id)
                citations[key] = {"ecli": ecli, "publication_id": publication_id, "source": "staatsblad",
                                  "document_id": publication_id, "document_date": date, "manual": True}

    eclis = sorted(list(eclis)) # Remove duplicates and sort
    
    if not eclis:
        print("No references found.")
        for code, references in skipped.items():
            print(f"Skipped {code}: {len(references)} unique ECLIs")
        print(f"Skipped PHR: {len(skipped_phr)} unique ECLIs")
        print(f"Added from manual list: {len(manual_added)} unique ECLIs")
        print(f"Total {len(eclis)} unique ECLI\n")
        print(f"Unique ECLIs read from 002: {df['ecli'].drop_nulls().n_unique()}")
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

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    sorted_eclis = sorted(available_eclis)
    sources = [';'.join(sorted(ecli_sources.get(e, set()))) for e in sorted_eclis]
    pl.DataFrame({"ecli": sorted_eclis, "sources": sources}).write_csv(OUTPUT_CSV)
    citation_rows = [row for row in citations.values() if row["ecli"] in available_eclis]
    pl.DataFrame(citation_rows, schema={"ecli": pl.String, "publication_id": pl.String,
        "source": pl.String, "document_id": pl.String, "document_date": pl.String,
        "manual": pl.Boolean}).sort(["ecli", "publication_id", "source", "document_id"]).write_csv(CITATIONS_CSV)
    
    print("\nDone.")
    print(f"Successful: {successful}, Failed: {failed}")
    print(f"Saved {len(available_eclis)} ECLI with available XML to {OUTPUT_CSV}")
    print(f"Output: {OUTPUT_DIR}")
    if failed:
        print(f"Failed log: {FAILED_LOG}")
    for code, references in skipped.items():
        print(f"Skipped {code}: {len(references - set(eclis))} unique ECLIs")
    print(f"Skipped PHR: {len(skipped_phr)} unique ECLIs")
    print(f"Added from manual list: {len(manual_added)} unique ECLIs")
    print(f"Total {len(eclis)} unique ECLI\n")
    print(f"Unique ECLIs read from 002: {df['ecli'].drop_nulls().n_unique()}")


if __name__ == "__main__":
    main()

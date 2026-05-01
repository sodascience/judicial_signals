"""
Draw a stratified sample of court cases and download their XML files.

This script does two things (run them in order):

    uv run 032_judgement_notlinked_sample_download.py sample
        → Reads the full list of case IDs (ECLIs), draws a random sample
          that is proportional to each court's share, and saves the result.
          Warning: re-running this overwrites the existing sample.

    uv run 032_judgement_notlinked_sample_download.py download
        → Downloads the XML files for the sample.
          Files that were already downloaded are skipped.

Input:
    raw_data/03_judgement/030_judgement_eclis.txt

Output:
    processed_data/032_judgement_notlinked_sample.txt  → sampled ECLIs
    raw_data/03_judgement/sample_1/*.xml               → downloaded XMLs
    logs/032_failed_downloads.log                      → cases that failed to download
"""

# step 0: set up libraries and directories

import random
import sys
import time
from collections import defaultdict
from pathlib import Path

import requests

ECLI_LIST    = Path("raw_data/03_judgement/030_judgement_eclis.txt")
SAMPLE_LIST  = Path("processed_data/032_judgement_notlinked_sample.txt")
DOWNLOAD_DIR = Path("raw_data/03_judgement/sample_1")
FAILED_LOG   = Path("logs/032_failed_downloads.log")
SAMPLE_SIZE  = 500

API_BASE = "https://data.rechtspraak.nl/uitspraken"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "signal_wendy/1.0"


# step 1: sampling

def stratified_sample(all_eclis, n):
    """
    Pick n cases from the full list, keeping the same court proportions
    as in the original list.
    """
    # Group cases by court (the 3rd part of an ECLI)
    by_court = defaultdict(list)
    for ecli in all_eclis:
        parts = ecli.split(":")
        court = parts[2] if len(parts) == 5 else "UNKNOWN"
        by_court[court].append(ecli)

    sample = []

    # Draw from each court proportionally
    for court, court_eclis in by_court.items():
        court_quota = round(n * len(court_eclis) / len(all_eclis))
        court_quota = min(court_quota, len(court_eclis))
        sample.extend(random.sample(court_eclis, court_quota))

    # Top up or trim to reach exactly n
    if len(sample) < n:
        leftover = [e for e in all_eclis if e not in set(sample)]
        sample.extend(random.sample(leftover, min(n - len(sample), len(leftover))))
    elif len(sample) > n:
        sample = random.sample(sample, n)

    return sample


def sample_and_save():
    """Draw a stratified sample and save it. Warns if a sample already exists."""

    if not ECLI_LIST.exists():
        print(f"Error: {ECLI_LIST} not found. Run 030_judgement_notlinked_search.py first.")
        return

    if SAMPLE_LIST.exists():
        print(f"Warning: {SAMPLE_LIST} already exists and will be overwritten.")
        print(f"Warning: previously downloaded XMLs in {DOWNLOAD_DIR} will not be re-downloaded.")
        print()

    # Load all ECLIs and draw the sample
    all_eclis = [line for line in ECLI_LIST.read_text().splitlines() if line]
    print(f"Full list: {len(all_eclis)} cases")

    sample = stratified_sample(all_eclis, SAMPLE_SIZE)
    print(f"Sample:    {len(sample)} cases (proportional to court distribution)")

    # Show how many cases per court ended up in the sample
    by_court = defaultdict(int)
    for ecli in sample:
        parts = ecli.split(":")
        by_court[parts[2] if len(parts) == 5 else "UNKNOWN"] += 1
    for court, count in sorted(by_court.items()):
        print(f"  {court}: {count}")

    # Save to file
    SAMPLE_LIST.parent.mkdir(parents=True, exist_ok=True)
    SAMPLE_LIST.write_text("\n".join(sample) + "\n")
    print(f"\nSaved sample to {SAMPLE_LIST}")
    print(f"XMLs will be downloaded to {DOWNLOAD_DIR}")


# step 2: downloading ECLIs

def download():
    """Download XMLs for the sample, skipping already downloaded files."""

    if not SAMPLE_LIST.exists():
        print(f"Error: {SAMPLE_LIST} not found. Run the 'sample' step first.")
        return

    eclis = [line for line in SAMPLE_LIST.read_text().splitlines() if line]

    print(f"Downloading to {DOWNLOAD_DIR}")

    # Create folders if they don't exist yet
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    FAILED_LOG.parent.mkdir(parents=True, exist_ok=True)

    # Check what is already on disk
    already_done = {f.stem for f in DOWNLOAD_DIR.glob("*.xml")}
    to_download = [e for e in eclis if e.replace(":", "_") not in already_done]

    print(f"Total in sample:    {len(eclis)}")
    print(f"Already downloaded: {len(already_done)}")
    print(f"Remaining to fetch: {len(to_download)}\n")

    if not to_download:
        print("All files already downloaded.")
        return

    ok, failed = 0, 0

    for i, ecli in enumerate(to_download, 1):
        filename = ecli.replace(":", "_") + ".xml"
        try:
            response = SESSION.get(f"{API_BASE}/content", params={"id": ecli}, timeout=30)
            response.raise_for_status()
            (DOWNLOAD_DIR / filename).write_bytes(response.content)
            print(f"[{i}/{len(to_download)}] {ecli}")
            ok += 1
        except Exception as e:
            print(f"[{i}/{len(to_download)}] FAILED: {ecli} — {e}")
            with open(FAILED_LOG, "a") as log:
                log.write(f"{ecli}: {e}\n")
            failed += 1
        time.sleep(0.1)

    print(f"\nDone.  Downloaded: {ok}  |  Failed: {failed}")


# step 3: main function

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("sample", "download"):
        print("Usage: uv run 032_judgement_notlinked_sample_download.py [sample|download]")
    elif sys.argv[1] == "sample":
        sample_and_save()
    else:
        download()


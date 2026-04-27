"""
Draw a stratified sample of court cases and download their XML files.

This script does two things (run them in order):

    uv run 032_judgement_notlinked_sample_download.py sample
        → Reads the full list of case IDs (ECLIs), draws a random sample
          that is proportional to each court's share, and saves the result
          to a new text file. Each run creates a new file (sample_1, sample_2, …).

    uv run 032_judgement_notlinked_sample_download.py download
        → Downloads the XML files for the most recent sample.
          Files that were already downloaded are skipped.

Input:
    raw_data/03_judgement/030_judgement_eclis.txt

Output:
    processed_data/032_judgement_notlinked_sample.txt    → first sample
    processed_data/032_judgement_notlinked_sample_2.txt  → second sample, etc.
    raw_data/03_judgement/sample_1/*.xml                 → XMLs for first sample
    raw_data/03_judgement/sample_2/*.xml                 → XMLs for second sample, etc.
    logs/032_failed_downloads.log                        → cases that failed to download
"""

# step 0: set up libraries and directories

import random
import sys
import time
from collections import defaultdict
from pathlib import Path

import requests

ECLI_LIST = Path("raw_data/03_judgement/030_judgement_eclis.txt")
SAMPLE_LIST = Path("processed_data/032_judgement_notlinked_sample.txt")
JUDGEMENT_DIR = Path("raw_data/03_judgement")
FAILED_LOG = Path("logs/032_failed_downloads.log")
SAMPLE_SIZE = 1000

API_BASE = "https://data.rechtspraak.nl/uitspraken"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "signal_wendy/1.0"


# step 1: sampling

def stratified_sample(all_eclis, n):
    """
    Pick n cases from the full list, keeping the same court proportions
    as in the original list.
    """
    # Group cases by court (the 3rd part of an ECLI like NL:HR:2020:123)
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
    """Draw a new stratified sample and save it to a numbered txt file."""

    if not ECLI_LIST.exists():
        print(f"Error: {ECLI_LIST} not found. Run 030_judgement_notlinked_search.py first.")
        return

    # Find the next available filename (never overwrite an existing sample)
    out_path = SAMPLE_LIST
    counter = 2
    while out_path.exists():
        out_path = SAMPLE_LIST.with_stem(SAMPLE_LIST.stem + f"_{counter}")
        counter += 1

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
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(sample) + "\n")
    print(f"\nSaved sample to {out_path}")
    print(f"XMLs will be downloaded to {_xml_folder_for(out_path)}")


# step 2: downloading ECLI's

def _sample_number(path):
    """
    Return the run number for a sample file.
    032_..._sample.txt → 1,  032_..._sample_2.txt → 2, etc.
    """
    stem = path.stem
    base = SAMPLE_LIST.stem
    if stem == base:
        return 1
    suffix = stem[len(base):].lstrip("_")
    return int(suffix) if suffix.isdigit() else 1


def _xml_folder_for(sample_path):
    """Return the download subfolder that belongs to a given sample file."""
    return JUDGEMENT_DIR / f"sample_{_sample_number(sample_path)}"


def download():
    """Download XMLs for the most recent sample, skipping already downloaded files."""

    if not SAMPLE_LIST.exists():
        print(f"Error: {SAMPLE_LIST} not found. Run the 'sample' step first.")
        return

    eclis = [line for line in SAMPLE_LIST.read_text().splitlines() if line]
    output_dir = _xml_folder_for(SAMPLE_LIST)

    print(f"Downloading to {output_dir}")

    # Create folders if they don't exist yet
    output_dir.mkdir(parents=True, exist_ok=True)
    FAILED_LOG.parent.mkdir(parents=True, exist_ok=True)

    # Check what is already on disk
    already_done = {f.stem for f in output_dir.glob("*.xml")}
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
            (output_dir / filename).write_bytes(response.content)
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


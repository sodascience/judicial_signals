"""
Stratified sample of ECLIs from the full not-linked list and download XMLs.

Reads the full ECLI list (030_judgement_eclis.txt), draws a stratified sample
of SAMPLE_SIZE cases that mirrors the court distribution in the full list,
writes the sampled ECLIs to a txt file, then downloads the corresponding XMLs.
Every run creates a fresh sample.

Input:
    processed_data/030_judgement_eclis.txt

Output:
    processed_data/032_judgement_notlinked_sample.txt  → sampled ECLIs
    raw_data/03_judgement/*.xml                        → downloaded XMLs
    logs/032_failed_downloads.log                      → failed downloads
"""

# step 0: set up libraries and directories

import random
import sys
import time
from collections import defaultdict
from pathlib import Path

import requests

ECLI_LIST   = Path("processed_data/030_judgement_eclis.txt")
SAMPLE_LIST = Path("processed_data/032_judgement_notlinked_sample.txt")
OUTPUT_DIR  = Path("raw_data/03_judgement")
FAILED_LOG  = Path("logs/032_failed_downloads.log")
API_BASE    = "https://data.rechtspraak.nl/uitspraken"
SAMPLE_SIZE = 500

SESSION = requests.Session()
SESSION.headers["User-Agent"] = "signal_wendy/1.0"


def stratified_sample(eclis: list[str], n: int) -> list[str]:
    """Sample n ECLIs proportional to court distribution in the full list."""
    by_court: dict[str, list[str]] = defaultdict(list)
    for ecli in eclis:
        parts = ecli.split(":")
        court = parts[2] if len(parts) == 5 else "UNKNOWN"
        by_court[court].append(ecli)

    total = len(eclis)
    sample: list[str] = []

    for court, court_eclis in by_court.items():
        court_n = round(n * len(court_eclis) / total)
        court_n = min(court_n, len(court_eclis))
        sample.extend(random.sample(court_eclis, court_n))

    # top up or trim to exactly n
    if len(sample) < n:
        remaining = [e for e in eclis if e not in set(sample)]
        sample.extend(random.sample(remaining, min(n - len(sample), len(remaining))))
    elif len(sample) > n:
        sample = random.sample(sample, n)

    return sample


def download_xmls(eclis: list[str]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    FAILED_LOG.parent.mkdir(parents=True, exist_ok=True)

    already_downloaded = {f.stem for f in OUTPUT_DIR.glob("*.xml")}
    to_download = [e for e in eclis if e.replace(":", "_") not in already_downloaded]

    print(f"Total in sample: {len(eclis)}")
    print(f"Already downloaded: {len(already_downloaded)}")
    print(f"Remaining to download: {len(to_download)}\n")

    if not to_download:
        return print("All files already downloaded.")

    ok, fail = 0, 0

    for i, ecli in enumerate(to_download, 1):
        try:
            r = SESSION.get(f"{API_BASE}/content", params={"id": ecli}, timeout=30)
            r.raise_for_status()
            (OUTPUT_DIR / (ecli.replace(":", "_") + ".xml")).write_bytes(r.content)
            print(f"[{i}/{len(to_download)}] {ecli}")
            ok += 1
        except Exception as e:
            print(f"[{i}/{len(to_download)}] FAILED: {ecli} - {e}")
            with open(FAILED_LOG, "a") as f:
                f.write(f"{ecli}: {e}\n")
            fail += 1
        time.sleep(0.1)

    print(f"\nDone. OK: {ok}, Failed: {fail}")


def sample_and_save():
    """Draw a fresh stratified sample and save to txt file (never overwrites)."""
    if not ECLI_LIST.exists():
        return print(f"Error: {ECLI_LIST} not found. Run 030_judgement_notlinked_search.py first.")

    # Find a filename that doesn't exist yet: 032_..._sample.txt, 032_..._sample_2.txt, etc.
    out_path = SAMPLE_LIST
    counter = 2
    while out_path.exists():
        out_path = SAMPLE_LIST.with_stem(SAMPLE_LIST.stem + f"_{counter}")
        counter += 1

    all_eclis = [e for e in ECLI_LIST.read_text().splitlines() if e]
    print(f"Full list: {len(all_eclis)} ECLIs")

    sample = stratified_sample(all_eclis, SAMPLE_SIZE)
    print(f"Sample:    {len(sample)} ECLIs (stratified by court)")

    by_court: dict[str, int] = defaultdict(int)
    for ecli in sample:
        parts = ecli.split(":")
        by_court[parts[2] if len(parts) == 5 else "UNKNOWN"] += 1
    for court, n in sorted(by_court.items()):
        print(f"  {court}: {n}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(sample) + "\n")
    print(f"Saved sample to {out_path}")


def download():
    """Download XMLs for the sampled ECLIs, skip already downloaded."""
    if not SAMPLE_LIST.exists():
        return print(f"Error: {SAMPLE_LIST} not found. Run sample first.")

    eclis = [e for e in SAMPLE_LIST.read_text().splitlines() if e]
    download_xmls(eclis)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("sample", "download"):
        print("Usage: python 032_judgement_notlinked_sample_download.py [sample|download]")
    elif sys.argv[1] == "sample":
        sample_and_save()
    else:
        download()


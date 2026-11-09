"""
Draw the case-cohort subcohort (a random sample from the full eligible
population) and download their XML files.

Draws a reproducible random subcohort using a fixed seed and sample size.

This script does two things (run them in order):
1. uv run 032_judgement_not_cited_sample_random.py sample
Reads the full list of case IDs (ECLIs), draws a random sample, saves the result.
2. uv run 032_judgement_not_cited_sample_random.py download
Downloads the XML files for the sample. Skips those already downloaded;
failed downloads are retried when the download step is run again.

Input:
- processed_data/030_judgement_not_cited_all_eclis.txt (citation events already excluded by 031)

Output:
- processed_data/032_judgement_not_cited_sample_random_<seed>.txt  → sampled ECLIs
- raw_data/03_judgement/032_sample_random_<seed>/*.xml             → downloaded XMLs
- logs/032_failed_downloads_random_<seed>.log                      → log of fail downloads
"""

# step 0: set up libraries and directories and configure API

import random
import sys
import time
import unicodedata
from pathlib import Path

import requests

from src.pipeline_config import DEFAULT_SEED, SUBCOHORT_SIZE

ECLI_LIST = Path("processed_data/030_judgement_not_cited_all_eclis.txt")
SAMPLE_FILE = Path("processed_data", f"032_judgement_not_cited_sample_random_{DEFAULT_SEED}.txt")
OUTPUT_DIR = Path("raw_data", "03_judgement", f"032_sample_random_{DEFAULT_SEED}")
FAILED_LOG = Path("logs", f"032_failed_downloads_random_{DEFAULT_SEED}.log")

API_BASE = "https://data.rechtspraak.nl/uitspraken"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "signal_wendy/1.0"


# step 1: define downloading ecli function

def normalize_ecli(ecli: str) -> str:
    return ''.join(ch for ch in ecli if unicodedata.category(ch)[0] != 'C').replace(" ", "")


def download_ecli(ecli: str, output_folder: Path) -> tuple[Path, bool]:
    """Download full XML for a single ECLI.

    Returns:
        (file_path, downloaded_now)
    """
    ecli_normalized = normalize_ecli(ecli)
    safe_filename = ecli_normalized.replace(':', '_') + '.xml'
    file_path = output_folder / safe_filename
    if file_path.exists():
        return file_path, False
    resp = SESSION.get(f"{API_BASE}/content", params={"id": ecli_normalized}, timeout=30.0)
    resp.raise_for_status()
    file_path.write_bytes(resp.content)
    return file_path, True


# step 2: draw and save the random sample

def sample():
    """Draw random subcohort of size SUBCOHORT_SIZE from the full population."""
    all_eclis = [e for e in ECLI_LIST.read_text().splitlines() if e]

    random.seed(DEFAULT_SEED)
    sample_eclis = random.sample(all_eclis, min(SUBCOHORT_SIZE, len(all_eclis)))

    SAMPLE_FILE.parent.mkdir(parents=True, exist_ok=True)
    SAMPLE_FILE.write_text("\n".join(sample_eclis) + "\n")

    print(f"Sample: {len(sample_eclis)} cases")


# step 3: main download process

def download():
    """Download XMLs for sample, skip if already exist."""
    if not SAMPLE_FILE.exists():
        print(f"Error: {SAMPLE_FILE} not found. Run 'sample' first.")
        return

    eclis = SAMPLE_FILE.read_text().splitlines()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    FAILED_LOG.parent.mkdir(parents=True, exist_ok=True)

    already_done = {f.stem for f in OUTPUT_DIR.glob("*.xml")}
    to_download = [e for e in eclis if normalize_ecli(e).replace(":", "_") not in already_done]

    print(f"Total {len(eclis)} sampled ECLIs")
    print(f"Already downloaded: {len(eclis) - len(to_download)}")
    print(f"Downloading: {len(to_download)}\n")

    successful = 0
    failed = 0
    for i, ecli in enumerate(to_download, 1):
        try:
            _, downloaded_now = download_ecli(ecli, OUTPUT_DIR)
            if downloaded_now:
                successful += 1
                print(f"[{i}/{len(to_download)}] saved: {ecli}")
            else:
                print(f"[{i}/{len(to_download)}] already exists: {ecli}")
        except Exception as e:
            with open(FAILED_LOG, "a") as log:
                log.write(f"{ecli}: {e}\n")
            print(f"[{i}/{len(to_download)}] failed: {ecli} - {e}")
            failed += 1
        time.sleep(0.1)

    print("\nDone.")
    print(f"Successful: {successful}, Failed: {failed}")
    print(f"Output: {OUTPUT_DIR}")
    if failed:
        print(f"Failed log: {FAILED_LOG}")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("sample", "download"):
        print("Usage: uv run 032_judgement_not_cited_sample_random.py [sample|download]")
    elif sys.argv[1] == "sample":
        sample()
    else:
        download()

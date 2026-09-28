"""
Draw the case-cohort subcohort (a random sample from the full eligible
population) and download their XML files.

The sample is deterministic: `random.seed(42)` is used before sampling.
Subcohort size is fixed (src.cohort_config.SUBCOHORT_SIZE), not matched 1:1
to the cited-judgement count - the full population (~596,000, see
docs/survival_migration.md) makes full-cohort processing infeasible, and a
case-cohort design adds all citation events back in separately at the
cohort-table-build stage rather than via this sample.

This script does two things (run them in order):
1. uv run 032_judgement_not_cited_sample_random.py sample
Reads the full list of case IDs (ECLIs), draws a random sample, saves the result.
2. uv run 032_judgement_not_cited_sample_random.py download
Downloads the XML files for the sample. Skips those already downloaded.

Input:
- processed_data/030_judgement_not_cited_all_eclis.txt (citation events already excluded by 031)

Output:
- processed_data/032_judgement_not_cited_sample_random_<seed>.txt  → sampled ECLIs
- raw_data/03_judgement/sample_random_<seed>/*.xml                 → downloaded XMLs
- logs/032_failed_downloads_random_<seed>.log                      → log of fail downloads
"""

# step 0: set up libraries and directories

import random
import sys
import time
from pathlib import Path

import requests

from src.cohort_config import SUBCOHORT_SIZE

ECLI_LIST = Path("processed_data/030_judgement_not_cited_all_eclis.txt")
DEFAULT_SEED = 42
SAMPLE_FILE = Path("processed_data", f"032_judgement_not_cited_sample_random_{DEFAULT_SEED}.txt")
DOWNLOAD_DIR = Path("raw_data", "03_judgement", f"sample_random_{DEFAULT_SEED}")
FAILED_LOG = Path("logs", f"032_failed_downloads_random_{DEFAULT_SEED}.log")

API_BASE = "https://data.rechtspraak.nl/uitspraken"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "signal_wendy/1.0"


def sample():
    """Draw random subcohort of size SUBCOHORT_SIZE from the full population."""
    all_eclis = [e for e in ECLI_LIST.read_text().splitlines() if e]

    random.seed(42)
    sample_eclis = random.sample(all_eclis, min(SUBCOHORT_SIZE, len(all_eclis)))

    SAMPLE_FILE.parent.mkdir(parents=True, exist_ok=True)
    SAMPLE_FILE.write_text("\n".join(sample_eclis) + "\n")

    print(f"Sample: {len(sample_eclis)} cases")


def download():
    """Download XMLs for sample, skip if already exist."""
    if not SAMPLE_FILE.exists():
        print(f"Error: {SAMPLE_FILE} not found. Run 'sample' first.")
        return

    eclis = SAMPLE_FILE.read_text().splitlines()
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    FAILED_LOG.parent.mkdir(parents=True, exist_ok=True)

    already_done = {f.stem for f in DOWNLOAD_DIR.glob("*.xml")}
    to_download = [e for e in eclis if e.replace(":", "_") not in already_done]

    print(f"Downloading: {len(to_download)} of {len(eclis)}")

    ok, failed = 0, 0
    for i, ecli in enumerate(to_download, 1):
        try:
            response = SESSION.get(f"{API_BASE}/content", params={"id": ecli}, timeout=30)
            response.raise_for_status()
            (DOWNLOAD_DIR / (ecli.replace(":", "_") + ".xml")).write_bytes(response.content)
            ok += 1
            if i % 50 == 0:
                print(f"  [{i}/{len(to_download)}]")
        except Exception as e:
            with open(FAILED_LOG, "a") as log:
                log.write(f"{ecli}: {e}\n")
            failed += 1
        time.sleep(0.1)

    print(f"Done: {ok} downloaded, {failed} failed")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("sample", "download"):
        print("Usage: uv run 032_judgement_not_cited_sample_random.py [sample|download]")
    elif sys.argv[1] == "sample":
        sample()
    else:
        download()

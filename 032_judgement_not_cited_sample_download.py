"""
Draw a stratified sample of court cases and download their XML files.

The sample is deterministic: `random.seed(42)` is used before sampling.

This script does two things (run them in order):
1. uv run 032_judgement_not_cited_sample_download.py sample
Reads the full list of case IDs (ECLIs), draws a stratified random sample, saves the result.
2. uv run 032_judgement_not_cited_sample_download.py download
Downloads the XML files for the sample. Skips those already downloaded.

Input:
- processed_data/030_judgement_not_cited_all_eclis.txt

Output:
- processed_data/032_judgement_not_cited_sample_<seed>.txt  → sampled ECLIs
- raw_data/03_judgement/sample_<seed>/*.xml                 → downloaded XMLs
- logs/032_failed_downloads_<seed>.log                      → log of fail downloads
"""

# step 0: set up libraries and directories

import random
import sys
import time
from collections import defaultdict
from pathlib import Path

import polars as pl
import requests
from src.courts import COURTS

ECLI_LIST    = Path("processed_data/030_judgement_not_cited_all_eclis.txt")
CITED_META   = Path("processed_data/021_judgement_cited_meta.csv")
DEFAULT_SEED = 42

API_BASE = "https://data.rechtspraak.nl/uitspraken"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "signal_wendy/1.0"

CODE_TO_TYPE = {info["code"]: info.get("type", "UNKNOWN") for info in COURTS.values()}

# sampling

def court_type(ecli):
    """Get court type from ECLI."""
    parts = ecli.split(":")
    if len(parts) != 5:
        return "UNKNOWN"
    return CODE_TO_TYPE.get(parts[2], "UNKNOWN")

def stratified_sample(all_eclis, target_quotas):
    """Draw stratified sample by court type."""
    by_type = defaultdict(list)
    for ecli in all_eclis:
        by_type[court_type(ecli)].append(ecli)

    sample = []
    for type_name, quota in target_quotas.items():
        available = by_type.get(type_name, [])
        sample.extend(random.sample(available, min(quota, len(available))))
    return sample


def sample_and_save(seed=DEFAULT_SEED):
    """Draw a stratified sample and save it."""
    sample_file = Path("processed_data", f"032_judgement_not_cited_sample_{seed}.txt")
    download_dir = Path("raw_data", "03_judgement", f"sample_{seed}")

    if not ECLI_LIST.exists():
        print(f"Error: {ECLI_LIST} not found. Run 030_judgement_not_cited_search.py first.")
        return

    if not CITED_META.exists():
        print(f"Error: {CITED_META} not found. Run 021_judgement_cited_meta.py first.")
        return

    if sample_file.exists():
        print(f"Warning: {sample_file} already exists and will be overwritten.")
        print(f"Warning: previously downloaded XMLs in {download_dir} will not be re-downloaded.")
        print()

    # Load all ECLIs
    all_eclis = [line for line in ECLI_LIST.read_text().splitlines() if line]
    print(f"Full population: {len(all_eclis)} cases")

    # Get cited court type distribution to use as target proportions
    cited_df = pl.read_csv(CITED_META)
    name_to_type = {info["name"]: info.get("type", "UNKNOWN") for info in COURTS.values()}
    cited_df = cited_df.with_columns(
        pl.col("creator").replace(name_to_type).fill_null("UNKNOWN").alias("court_type")
    )
    cited_dist = cited_df.group_by("court_type").agg(pl.len().alias("count"))
    
    # Build target quotas: sample exactly the same count per court type as in cited
    # Exclude UNKNOWN courts
    target_quotas = {}
    for row in cited_dist.iter_rows(named=True):
        ct = row["court_type"]
        count = row["count"]
        if ct != "UNKNOWN":
            target_quotas[ct] = count

    random.seed(seed)

    sample = stratified_sample(all_eclis, target_quotas)
    print(f"Sample:    {len(sample)} cases (exact court type distribution from cited)")
    print(f"Seed:      {seed}")

    # Show how many cases per court type ended up in the sample
    by_type = defaultdict(int)
    for ecli in sample:
        by_type[court_type(ecli)] += 1
    for type_name, count in sorted(by_type.items()):
        print(f"  {type_name}: {count}")

    # Save to file
    sample_file.parent.mkdir(parents=True, exist_ok=True)
    sample_file.write_text("\n".join(sample) + "\n")
    print(f"\nSaved sample to {sample_file}")
    print(f"XMLs will be downloaded to {download_dir}")


# step 2: downloading ECLIs

def download(seed=DEFAULT_SEED):
    """Download XMLs for the sample, skipping already downloaded files."""
    sample_file = Path("processed_data", f"032_judgement_not_cited_sample_{seed}.txt")
    download_dir = Path("raw_data", "03_judgement", f"sample_{seed}")
    failed_log = Path("logs", f"032_failed_downloads_{seed}.log")

    if not sample_file.exists():
        print(f"Error: {sample_file} not found. Run the 'sample' step first.")
        return

    eclis = [line for line in sample_file.read_text().splitlines() if line]

    print(f"Downloading to {download_dir}")
    print(f"Seed: {seed}")

    # Create folders if they don't exist yet
    download_dir.mkdir(parents=True, exist_ok=True)
    failed_log.parent.mkdir(parents=True, exist_ok=True)

    # Check what is already on disk
    already_done = {f.stem for f in download_dir.glob("*.xml")}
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
            (download_dir / filename).write_bytes(response.content)
            print(f"[{i}/{len(to_download)}] {ecli}")
            ok += 1
        except Exception as e:
            print(f"[{i}/{len(to_download)}] FAILED: {ecli} — {e}")
            with open(failed_log, "a") as log:
                log.write(f"{ecli}: {e}\n")
            failed += 1
        time.sleep(0.1)

    print(f"\nDone.  Downloaded: {ok}  |  Failed: {failed}")


# step 3: main function

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("sample", "download"):
        print("Usage: uv run 032_judgement_not_cited_sample_download.py [sample|download]")
        print(f"Default seed: {DEFAULT_SEED}")
    elif sys.argv[1] == "sample":
        sample_and_save()
    else:
        download()


"""
Draw a stratified sample of court cases and download their XML files.

The sample is deterministic: `random.seed(42)` is used before sampling.

This script does two things (run them in order):
1. uv run 032_judgement_not_cited_sample_strat.py sample
Reads the full list of case IDs (ECLIs), draws a stratified random sample, saves the result.
2. uv run 032_judgement_not_cited_sample_strat.py download
Downloads the XML files for the sample. Skips those already downloaded.

Input:
- processed_data/030_judgement_not_cited_all_eclis.txt

Output:
- processed_data/032_judgement_not_cited_sample_strat_<seed>.txt  → sampled ECLIs
- raw_data/03_judgement/sample_strat_<seed>/*.xml                 → downloaded XMLs
- logs/032_failed_downloads_strat_<seed>.log                      → log of fail downloads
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

ECLI_LIST = Path("processed_data/030_judgement_not_cited_all_eclis.txt")
CITED_META = Path("processed_data/021_judgement_cited_meta.csv")
DEFAULT_SEED = 42
SAMPLE_FILE = Path("processed_data", f"032_judgement_not_cited_sample_strat_{DEFAULT_SEED}.txt")
DOWNLOAD_DIR = Path("raw_data", "03_judgement", f"sample_strat_{DEFAULT_SEED}")
FAILED_LOG = Path("logs", f"032_failed_downloads_strat_{DEFAULT_SEED}.log")

CODE_TO_TYPE = {}
NAME_TO_TYPE = {}
for info in COURTS.values():
    t = info.get("type", "UNKNOWN")
    CODE_TO_TYPE[info["code"]] = t
    NAME_TO_TYPE[info["name"]] = t

API_BASE = "https://data.rechtspraak.nl/uitspraken"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "signal_wendy/1.0"


def court_type(ecli):
    """Get court type from ECLI."""
    parts = ecli.split(":")
    return CODE_TO_TYPE.get(parts[2], "UNKNOWN") if len(parts) == 5 else "UNKNOWN"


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


def sample():
    """Draw stratified sample matching cited court type distribution."""
    all_eclis = ECLI_LIST.read_text().splitlines()
    
    cited_df = pl.read_csv(CITED_META)
    cited_df = cited_df.with_columns(
        pl.col("creator").replace(NAME_TO_TYPE).fill_null("UNKNOWN").alias("court_type")
    )
    
    # Build target quotas from cited distribution (exclude UNKNOWN)
    target_quotas = {}
    for row in cited_df.group_by("court_type").agg(pl.len().alias("count")).iter_rows(named=True):
        if row["court_type"] != "UNKNOWN":
            target_quotas[row["court_type"]] = row["count"]
    
    random.seed(42)
    sample_eclis = stratified_sample(all_eclis, target_quotas)
    
    SAMPLE_FILE.parent.mkdir(parents=True, exist_ok=True)
    SAMPLE_FILE.write_text("\n".join(sample_eclis) + "\n")
    
    print(f"Sample: {len(sample_eclis)} cases")
    by_type = defaultdict(int)
    for e in sample_eclis:
        by_type[court_type(e)] += 1
    for type_name in sorted(by_type.keys()):
        print(f"  {type_name}: {by_type[type_name]}")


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
        print("Usage: uv run 032_judgement_not_cited_sample_strat.py [sample|download]")
    elif sys.argv[1] == "sample":
        sample()
    else:
        download()


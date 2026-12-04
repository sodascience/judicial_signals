"""
Remove citation events from the 030 ECLI list, producing the case-cohort
subcohort sampling frame.

032 draws its random subcohort from this cleaned list. Citation events
(cited ECLIs) are excluded from the sampling frame - rather than possibly
being drawn into the subcohort by chance - because full text for all of
them is already available via 020/022, and 041 (cohort table build) adds
them back in separately with their own case-cohort weight (see
docs/survival_migration.md, Phase 2). This is the same computation this
script always did; only the rationale changed with the move from a 1:1
matched classification sample to a case-cohort survival design.

Input:
    processed_data/021_judgement_cited_meta.csv → source of cited ECLIs
    processed_data/030_judgement_not_cited_all_eclis.txt  → ECLI list to clean

Output:
    processed_data/030_judgement_not_cited_all_eclis.txt (citation events removed)
"""

# step 0: set up libraries and directories

from pathlib import Path
import polars as pl

INPUT_CSV = Path("processed_data/021_judgement_cited_meta.csv")
ECLI_LIST = Path("processed_data/030_judgement_not_cited_all_eclis.txt")
OUTPUT_CSV = ECLI_LIST

# Step 1: Load cited ECLIs
cited_eclis = set(pl.read_csv(INPUT_CSV)["ecli"].to_list())
print(f"Cited ECLIs (020): {len(cited_eclis)}")

# Step 2: Clean 030 ECLI list
if not ECLI_LIST.exists():
    print(f"Error: {ECLI_LIST} not found. Run 030_judgement_not_cited_search.py first.")
else:
    all_eclis = [e for e in ECLI_LIST.read_text().splitlines() if e]
    before = len(all_eclis)
    cleaned = [e for e in all_eclis if e not in cited_eclis]
    after = len(cleaned)
    OUTPUT_CSV.write_text("\n".join(cleaned) + "\n")
    print(f"030 ECLI list: {before} → {after} (removed {before - after} overlapping ECLIs)")

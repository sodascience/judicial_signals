"""
Remove overlapping ECLIs from the 030 ECLI list.

Some judgements appear in both the linked (020) and not-linked (030) datasets.
These cannot be used as not-linked examples since they are in fact linked.
This script removes them from the 030 ECLI list before any XMLs are downloaded,
so they will not appear in 033 or 034 at all.

Input:
    processed_data/021_judgement_linked_meta.csv → source of linked ECLIs
    processed_data/030_judgement_eclis.txt        → ECLI list to clean

Output:
    processed_data/030_judgement_eclis.txt (overlapping ECLIs removed)

    Overlapping judgements are kept in 021/022 (linked, label=1).
    They are only removed from the 030 list (not-linked, label=0) to avoid
    the same judgement appearing with two conflicting labels.
"""

# step 0: set up libraries and directories

from pathlib import Path
import polars as pl

LINKED_META  = Path("processed_data/021_judgement_linked_meta.csv")
ECLI_LIST    = Path("processed_data/030_judgement_eclis.txt")

# Step 1: Load linked ECLIs
linked_eclis = set(pl.read_csv(LINKED_META)["ecli"].to_list())
print(f"Linked ECLIs (020): {len(linked_eclis)}")

# Step 2: Clean 030 ECLI list
if not ECLI_LIST.exists():
    print(f"Error: {ECLI_LIST} not found. Run 030_judgement_notlinked_search.py first.")
else:
    all_eclis = [e for e in ECLI_LIST.read_text().splitlines() if e]
    before = len(all_eclis)
    cleaned = [e for e in all_eclis if e not in linked_eclis]
    after = len(cleaned)
    ECLI_LIST.write_text("\n".join(cleaned) + "\n")
    print(f"030 ECLI list: {before} → {after} (removed {before - after} overlapping ECLIs)")

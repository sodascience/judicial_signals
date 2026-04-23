"""
Compare the full ECLI database (030_judgement_eclis.txt) with the downloaded
sample (033_judgement_notlinked_meta.csv) by court and year.

Input:
    processed_data/030_judgement_eclis.txt           → full ECLI list (~136K)
    processed_data/033_judgement_notlinked_meta.csv  → downloaded sample (~500)

Output:
    processed_data/035_judgement_notlinked_statistics.csv
    Columns: court, year, n_full, n_sample
"""

from pathlib import Path
from collections import defaultdict
import polars as pl

ECLI_TXT   = Path("processed_data/030_judgement_eclis.txt")
SAMPLE_CSV = Path("processed_data/033_judgement_notlinked_meta.csv")
OUTPUT_CSV = Path("processed_data/035_judgement_notlinked_statistics.csv")

# --- full database: parse court + year from ECLI string ---
full_counts: dict[tuple[str, str], int] = defaultdict(int)
for ecli in ECLI_TXT.read_text().splitlines():
    parts = ecli.strip().split(":")
    if len(parts) == 5:
        full_counts[(parts[2], parts[3])] += 1

df_full = pl.DataFrame([
    {"court": court, "year": int(year), "n_full": n}
    for (court, year), n in full_counts.items()
])

# --- sample: court + year columns already in meta CSV ---
if not SAMPLE_CSV.exists():
    print(f"Error: {SAMPLE_CSV} not found. Run 033_judgement_notlinked_meta.py first.")
else:
    df_sample = (
        pl.read_csv(SAMPLE_CSV)
        .select(["court", "year"])
        .group_by(["court", "year"])
        .agg(pl.len().alias("n_sample"))
    )

    df = (
        df_full
        .join(df_sample, on=["court", "year"], how="full", coalesce=True)
        .with_columns([
            pl.col("n_full").fill_null(0),
            pl.col("n_sample").fill_null(0),
        ])
        .sort(["court", "year"])
    )

    df.write_csv(OUTPUT_CSV)
    print(df)
    print(f"\nSaved to {OUTPUT_CSV}")
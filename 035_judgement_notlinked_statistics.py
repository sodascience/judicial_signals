"""
Compare the full case database with the downloaded sample, by court.

Shows how many cases each court contributed to the full population (from 030)
and to the sample (from 033), as counts and percentages by court type.

Input:
- processed_data/030_judgement_notlinked_all_eclis.txt    → full list of ~136K case IDs
- processed_data/033_judgement_notlinked_meta_<seed>.csv  → metadata for the sampled cases

Output:
- processed_data/035_judgement_notlinked_statistics_<seed>.csv
- Columns: court_type, n_full, n_sample, pct_full, pct_sample
"""

# step 0: import libraries and set up directories

from pathlib import Path
from collections import defaultdict
import polars as pl
from src.courts import COURTS

CODE_TO_TYPE = {info["code"]: info.get("type", "UNKNOWN") for info in COURTS.values()}
NAME_TO_TYPE = {info["name"]: info.get("type", "UNKNOWN") for info in COURTS.values()}
ECLI_TXT     = Path("processed_data/030_judgement_notlinked_all_eclis.txt")
DEFAULT_SEED = 42


def sample_csv_path(seed: int) -> Path:
    return Path("processed_data", f"033_judgement_notlinked_meta_{seed}.csv")


def output_csv_path(seed: int) -> Path:
    return Path("processed_data", f"035_judgement_notlinked_statistics_{seed}.csv")


def main():
    seed = DEFAULT_SEED
    SAMPLE_CSV = sample_csv_path(seed)
    OUTPUT_CSV = output_csv_path(seed)

    # Step 1: Count full population by court

    full_counts = defaultdict(int)
    for ecli in ECLI_TXT.read_text().splitlines():
        parts = ecli.strip().split(":")
        if len(parts) == 5:
            court_code = parts[2]
            full_counts[CODE_TO_TYPE.get(court_code, "UNKNOWN")] += 1

    df_full = pl.DataFrame([
        {"court_type": court_type, "n_full": n}
        for court_type, n in full_counts.items()
    ])

    # Step 2: Count sample by court

    if not SAMPLE_CSV.exists():
        print(f"Error: {SAMPLE_CSV} not found. Run 033_judgement_notlinked_meta.py first.")
        return

    df_sample = (
        pl.read_csv(SAMPLE_CSV)
        .with_columns(
            pl.col("creator").replace(NAME_TO_TYPE).fill_null("UNKNOWN").alias("court_type")
        )
        .group_by("court_type")
        .agg(pl.len().alias("n_sample"))
    )

    # Step 3: Join, add percentages, save

    df = (
        df_full
        .join(df_sample, on="court_type", how="full", coalesce=True)
        .with_columns([
            pl.col("n_full").fill_null(0),
            pl.col("n_sample").fill_null(0),
        ])
        .with_columns([
            (pl.col("n_full")   / pl.col("n_full").sum()   * 100).round(1).alias("pct_full"),
            (pl.col("n_sample") / pl.col("n_sample").sum() * 100).round(1).alias("pct_sample"),
        ])
        .sort("court_type")
    )

    df.write_csv(OUTPUT_CSV)

    # Step 4: print summary

    print("\n── Court type distribution: full population vs sample ─────────────")
    print(f"{'Court type':<16}  {'Full N':>8}  {'Full %':>7}  {'Sample N':>9}  {'Sample %':>9}")
    print("─" * 55)
    for row in df.iter_rows(named=True):
        print(f"{row['court_type']:<16}  {row['n_full']:>8,}  {row['pct_full']:>6.1f}%  "
              f"{row['n_sample']:>8,}  {row['pct_sample']:>8.1f}%")
    print("─" * 55)
    print(f"{'TOTAL':<8}  {df['n_full'].sum():>8,}  {'100.0':>6}%  "
          f"{df['n_sample'].sum():>8,}  {'100.0':>8}%")
    print(f"\nSaved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

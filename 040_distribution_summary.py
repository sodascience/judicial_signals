"""
Compare cited, sampled not-cited, and full not-cited populations.

Builds three separate distribution tables:
- court_type: cited vs sample vs full not-cited population
- year: cited vs sample vs full not-cited population
- subject: cited vs sample (full not-cited population unavailable)

Input:
- processed_data/021_judgement_cited_meta.csv                  → cited metadata
- processed_data/030_judgement_not_cited_all_eclis.txt         → full list of not-cited ECLIs
- processed_data/033_judgement_not_cited_meta_<seed>.csv → sampled not-cited metadata

Output:
- processed_data/040_distribution_court_type_<seed>.csv
- processed_data/040_distribution_year_<seed>.csv
- processed_data/040_distribution_subject_<seed>.csv
"""

from pathlib import Path
from collections import defaultdict
import polars as pl
from src.courts import court_type
from src.pipeline_config import DEFAULT_SEED

INPUT_CSV = Path("processed_data/021_judgement_cited_meta.csv")
ECLI_LIST = Path("processed_data/030_judgement_not_cited_all_eclis.txt")


def sample_csv_path(seed: int) -> Path:
    return Path("processed_data", f"033_judgement_not_cited_meta_{seed}.csv")


def output_csv_path(variable: str, seed: int) -> Path:
    return Path("processed_data", f"040_distribution_{variable}_{seed}.csv")


def add_distribution_columns(df: pl.DataFrame) -> pl.DataFrame:
    return df.with_columns([
        pl.col("creator").replace(court_type("name")).fill_null("UNKNOWN").alias("court_type"),
        pl.col("decision_date").cast(pl.Utf8).str.slice(0, 4).fill_null("UNKNOWN").alias("year"),
        pl.col("subject").cast(pl.Utf8).fill_null("UNKNOWN").alias("subject"),
    ])


def counts_from_metadata(df: pl.DataFrame, variable: str, count_name: str) -> pl.DataFrame:
    return df.group_by(variable).agg(pl.len().alias(count_name))


def counts_from_full_population(ecli_txt: Path, variable: str) -> pl.DataFrame:
    full_counts = defaultdict(int)

    for ecli in ecli_txt.read_text().splitlines():
        parts = ecli.strip().split(":")
        if len(parts) != 5:
            continue

        if variable == "court_type":
            value = court_type("code").get(parts[2], "UNKNOWN")
        elif variable == "year":
            value = parts[3] if parts[3] else "UNKNOWN"
        else:
            raise ValueError(f"Unsupported variable for full population: {variable}")

        full_counts[value] += 1

    return pl.DataFrame([
        {variable: value, "n_full": n}
        for value, n in full_counts.items()
    ])


def add_percentage_column(df: pl.DataFrame, count_col: str, pct_col: str) -> pl.DataFrame:
    total = df[count_col].sum()
    if total == 0:
        return df.with_columns(pl.lit(0.0).alias(pct_col))
    return df.with_columns((pl.col(count_col) / total * 100).round(1).alias(pct_col))


def build_two_group_table(variable: str, cited_df: pl.DataFrame, sample_df: pl.DataFrame) -> pl.DataFrame:
    cited_counts = counts_from_metadata(cited_df, variable, "n_cited")
    sample_counts = counts_from_metadata(sample_df, variable, "n_sample")

    df = cited_counts.join(sample_counts, on=variable, how="full", coalesce=True).with_columns([
        pl.col("n_cited").fill_null(0),
        pl.col("n_sample").fill_null(0),
    ])
    df = add_percentage_column(df, "n_cited", "pct_cited")
    df = add_percentage_column(df, "n_sample", "pct_sample")
    return df.sort(variable)


def build_three_group_table(
    variable: str,
    cited_df: pl.DataFrame,
    sample_df: pl.DataFrame,
    full_df: pl.DataFrame,
) -> pl.DataFrame:
    # Does its own 3-way join rather than building on build_two_group_table():
    # that function fills n_cited/n_sample nulls and computes their
    # percentages BEFORE this function's join against full_df - any
    # category present only in full_df (e.g. a court_type/year value with
    # no cited or sampled judgements at all) would get introduced as a new
    # row by that join, with n_cited/n_sample/pct_cited/pct_sample all
    # null, since the earlier fill_null/percentage steps already ran and
    # don't see this row. Doing all three joins first, then filling nulls,
    # then computing every percentage, avoids that - caught by actually
    # running this against a population containing a category (synthetic
    # sample data's "UNKNOWN" court_type) absent from both the cited and
    # sample sets, not by inspection.
    cited_counts = counts_from_metadata(cited_df, variable, "n_cited")
    sample_counts = counts_from_metadata(sample_df, variable, "n_sample")

    df = (
        cited_counts
        .join(sample_counts, on=variable, how="full", coalesce=True)
        .join(full_df, on=variable, how="full", coalesce=True)
        .with_columns([
            pl.col("n_cited").fill_null(0),
            pl.col("n_sample").fill_null(0),
            pl.col("n_full").fill_null(0),
        ])
    )
    df = add_percentage_column(df, "n_cited", "pct_cited")
    df = add_percentage_column(df, "n_sample", "pct_sample")
    df = add_percentage_column(df, "n_full", "pct_full")
    return df.sort(variable)


def print_three_group(variable: str, df: pl.DataFrame):
    print(f"\n── Distribution: {variable} (cited vs sample vs full) ─────────────")
    print(f"{variable:<22} {'Cited N':>8}  {'Cited %':>7}  {'Sample N':>9}  {'Sample %':>9}  {'Full N':>8}  {'Full %':>7}")
    print("─" * 90)
    for row in df.iter_rows(named=True):
        print(
            f"{str(row[variable]):<22} {int(row['n_cited']):>8,}  {row['pct_cited']:>6.1f}%  "
            f"{int(row['n_sample']):>8,}  {row['pct_sample']:>8.1f}%  "
            f"{int(row['n_full']):>8,}  {row['pct_full']:>6.1f}%"
        )
    print("─" * 90)
    print(
        f"{'TOTAL':<22} {df['n_cited'].sum():>8,}  {'100.0':>6}%  "
        f"{df['n_sample'].sum():>8,}  {'100.0':>8}%  "
        f"{df['n_full'].sum():>8,}  {'100.0':>6}%"
    )


def print_two_group(variable: str, df: pl.DataFrame):
    print(f"\n── Distribution: {variable} (cited vs sample) ─────────────")
    print(f"{variable:<22} {'Cited N':>8}  {'Cited %':>7}  {'Sample N':>9}  {'Sample %':>9}")
    print("─" * 70)
    for row in df.iter_rows(named=True):
        print(
            f"{str(row[variable]):<22} {int(row['n_cited']):>8,}  {row['pct_cited']:>6.1f}%  "
            f"{int(row['n_sample']):>8,}  {row['pct_sample']:>8.1f}%"
        )
    print("─" * 70)
    print(
        f"{'TOTAL':<22} {df['n_cited'].sum():>8,}  {'100.0':>6}%  "
        f"{df['n_sample'].sum():>8,}  {'100.0':>8}%"
    )


def main():
    sample_csv = sample_csv_path(DEFAULT_SEED)
    output_court = output_csv_path("court_type", DEFAULT_SEED)
    output_year = output_csv_path("year", DEFAULT_SEED)
    output_subject = output_csv_path("subject", DEFAULT_SEED)

    if not INPUT_CSV.exists():
        print(f"Error: {INPUT_CSV} not found. Run 021_judgement_cited_meta.py first.")
        return

    if not ECLI_LIST.exists():
        print(f"Error: {ECLI_LIST} not found. Run 030_judgement_not_cited_search.py first.")
        return

    if not sample_csv.exists():
        print(f"Error: {sample_csv} not found. Run 033_judgement_not_cited_meta.py first.")
        return

    cited = add_distribution_columns(pl.read_csv(INPUT_CSV))
    sample = add_distribution_columns(pl.read_csv(sample_csv))

    full_court = counts_from_full_population(ECLI_LIST, "court_type")
    full_year = counts_from_full_population(ECLI_LIST, "year")

    court_df = build_three_group_table("court_type", cited, sample, full_court)
    year_df = build_three_group_table("year", cited, sample, full_year)
    subject_df = build_two_group_table("subject", cited, sample)

    output_court.parent.mkdir(parents=True, exist_ok=True)
    court_df.write_csv(output_court)
    year_df.write_csv(output_year)
    subject_df.write_csv(output_subject)

    print_three_group("court_type", court_df)
    print(f"Saved to {output_court}")

    print_three_group("year", year_df)
    print(f"Saved to {output_year}")

    print_two_group("subject", subject_df)
    print(f"Saved to {output_subject}")


if __name__ == "__main__":
    main()

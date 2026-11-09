"""
Compute each cited judgement's first citation date.

For every ECLI in 020's output, looks up the issued_date of each citing
publication (010_legislation_download.csv) via the semicolon-separated
`sources` column, and takes the earliest as first_citation_date.

ECLIs sourced only from the manual list (020_judgement_manual_eclis.txt,
sources == 'manual') have no publication_id to look up a date for and are
left with first_citation_date = null. This is a known, deliberately
unresolved gap - see "Open items" in docs/survival_migration.md. Rows
affected by it are exactly those with n_dated_sources == 0.

Input:
    processed_data/020_judgement_cited_download.csv  (ecli, sources)
    processed_data/010_legislation_download.csv      (publication_id, issued_date)

Output:
    processed_data/023_judgement_citation_dates.csv
        (ecli, first_citation_date, n_dated_sources, n_total_sources)
"""

from pathlib import Path
import polars as pl

ECLI_SOURCES_CSV = Path("processed_data", "020_judgement_cited_download.csv")
PUBLICATION_DATES_CSV = Path("processed_data", "010_legislation_download.csv")
OUTPUT_CSV = Path("processed_data", "023_judgement_citation_dates.csv")


def compute_first_citation_dates(ecli_df: pl.DataFrame, dates_df: pl.DataFrame) -> pl.DataFrame:
    """For each ECLI, find the earliest issued_date among its citing publications."""
    date_by_publication = dict(
        zip(dates_df["publication_id"].to_list(), dates_df["issued_date"].to_list())
    )

    rows = []
    for ecli, sources in zip(ecli_df["ecli"].to_list(), ecli_df["sources"].to_list()):
        publication_ids = [s for s in (sources or "").split(";") if s and s != "manual"]

        dated = []
        for publication_id in publication_ids:
            issued_date = date_by_publication.get(publication_id)
            if issued_date:
                dated.append(issued_date)

        rows.append({
            "ecli": ecli,
            "first_citation_date": min(dated) if dated else None,
            "n_dated_sources": len(dated),
            "n_total_sources": len(publication_ids),
        })

    return pl.DataFrame(
        rows,
        schema={
            "ecli": pl.String,
            "first_citation_date": pl.String,
            "n_dated_sources": pl.Int64,
            "n_total_sources": pl.Int64,
        },
    )


def main():
    if not ECLI_SOURCES_CSV.exists():
        print(f"ERROR: {ECLI_SOURCES_CSV} not found. Run 020_judgement_cited_download.py first.")
        return
    if not PUBLICATION_DATES_CSV.exists():
        print(f"ERROR: {PUBLICATION_DATES_CSV} not found. Run 010_legislation_download.py first.")
        return

    ecli_df = pl.read_csv(ECLI_SOURCES_CSV)
    dates_df = pl.read_csv(PUBLICATION_DATES_CSV)

    result = compute_first_citation_dates(ecli_df, dates_df)

    n_total = len(result)
    n_undated = result.filter(pl.col("first_citation_date").is_null()).height

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    result.write_csv(OUTPUT_CSV)

    print(f"✓ Computed citation dates for {n_total} ECLIs")
    print(f"  - Dated: {n_total - n_undated}")
    print(f"  - Undated (manual-only source, or missing publication date): {n_undated}")
    print(f"✓ Saved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

"""
Compute each cited judgement's first citation date.

For each ECLI in 020, find the earliest date of a linked Staatsblad
publication, including the Act linked to a memorandum citation.
Count distinct citing documents, including undated documents.

Input:
    processed_data/020_judgement_cited_download.csv  (ecli, sources)
    processed_data/020_judgement_citations.csv
    processed_data/001_legislation_download.csv      (publication_id, issued_date)

Output:
    processed_data/023_judgement_citation_dates.csv
        (ecli, first_citation_date, first_memorandum_date, n_staatsblad,
         n_memorandum, n_dated_sources, n_total_sources)
"""

from pathlib import Path
import polars as pl

ECLI_SOURCES_CSV = Path("processed_data", "020_judgement_cited_download.csv")
CITATIONS_CSV = Path("processed_data", "020_judgement_citations.csv")
PUBLICATION_DATES_CSV = Path("processed_data", "001_legislation_download.csv")
OUTPUT_CSV = Path("processed_data", "023_judgement_citation_dates.csv")


def compute_first_citation_dates(ecli_df: pl.DataFrame, dates_df: pl.DataFrame, citations_df: pl.DataFrame) -> pl.DataFrame:
    """Compute earliest linked publication dates and distinct document counts."""
    date_by_publication = dict(
        zip(dates_df["publication_id"].to_list(), dates_df["issued_date"].to_list())
    )

    citations_by_ecli = {}
    for citation in citations_df.iter_rows(named=True):
        citations_by_ecli.setdefault(citation["ecli"], []).append(citation)

    rows = []
    for ecli in ecli_df["ecli"].to_list():
        citations = citations_by_ecli.get(ecli, [])
        dated = [date_by_publication.get(c["publication_id"]) for c in citations]
        dated = [date for date in dated if date]
        memorandum_dates = [c["document_date"] for c in citations if c["source"] == "memorandum" and c["document_date"]]
        documents = {(c["source"], c["document_id"]) for c in citations if c["document_id"]}
        dated_documents = {(c["source"], c["document_id"]) for c in citations
                           if c["document_id"] and date_by_publication.get(c["publication_id"])}
        rows.append({
            "ecli": ecli,
            "first_citation_date": min(dated) if dated else None,
            "first_memorandum_date": min(memorandum_dates) if memorandum_dates else None,
            "n_staatsblad": sum(source == "staatsblad" for source, _ in documents),
            "n_memorandum": sum(source == "memorandum" for source, _ in documents),
            "n_dated_sources": len(dated_documents),
            "n_total_sources": len(documents),
        })

    return pl.DataFrame(
        rows,
        schema={
            "ecli": pl.String,
            "first_citation_date": pl.String,
            "first_memorandum_date": pl.String,
            "n_staatsblad": pl.Int64,
            "n_memorandum": pl.Int64,
            "n_dated_sources": pl.Int64,
            "n_total_sources": pl.Int64,
        },
    )


def main():
    if not ECLI_SOURCES_CSV.exists():
        print(f"ERROR: {ECLI_SOURCES_CSV} not found. Run 020_judgement_cited_download.py first.")
        return
    if not PUBLICATION_DATES_CSV.exists():
        print(f"ERROR: {PUBLICATION_DATES_CSV} not found. Run 001_legislation_download.py first.")
        return
    if not CITATIONS_CSV.exists():
        print(f"ERROR: {CITATIONS_CSV} not found. Run 020_judgement_cited_download.py first.")
        return

    ecli_df = pl.read_csv(ECLI_SOURCES_CSV)
    dates_df = pl.read_csv(PUBLICATION_DATES_CSV, schema_overrides={"publication_id": pl.String, "issued_date": pl.String})
    citations_df = pl.read_csv(CITATIONS_CSV, schema_overrides={"ecli": pl.String, "publication_id": pl.String,
        "source": pl.String, "document_id": pl.String, "document_date": pl.String})

    result = compute_first_citation_dates(ecli_df, dates_df, citations_df)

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

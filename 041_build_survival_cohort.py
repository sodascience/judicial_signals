"""
Build the case-cohort survival analysis table.

Unions the cited judgements (022 + 023) and the random subcohort (034) into
one table, tagged `is_case`, and computes:
    - event:     1 if cited with a known citation date, 0 if not cited,
                 null if cited but the date is unknown (see note below)
    - time_days: entry (decision_date, the judgement's actual decision
                 date - not its open-data publication date, which can lag
                 the decision by months to years, see
                 src/xml_helpers.py::extract_decision_date and
                 docs/survival_migration.md) to event date, or to
                 STUDY_END_DATE if not cited
    - weight:    Barlow case-cohort weight - 1 for all citation events
                 (whether or not they'd have landed in the subcohort by
                 chance is moot here: 031 excludes them from the sampling
                 frame entirely), 1 / sampling_fraction for subcohort rows
    - has_usable_text: whether `uitspraak` has extractable text. This is a
                 COLUMN, not a filter -
                 unlike the old classification pipeline's 040, this table
                 keeps every cohort member. The context-only model doesn't
                 need text at all; only the style/lexical models
                 (added on top in later phases) should filter on this flag
                 when they run, not lose those rows from the whole cohort.
    - court_type: coarse court tier (e.g. "Rechtbank", "Gerechtshof",
                 "TypeHR") via src/courts.py's court_type("name") lookup,
                 same mapping 040_distribution_summary.py already applies
                 to `creator`. Computed once here rather than duplicated
                 per model script (Python and R both consume this table).
                 `creator` (the specific court) is kept alongside it, not
                 replaced - a model script can use either. Note: a
                 `creator` value not present in src/courts.py's COURTS
                 dict passes through unchanged, not "UNKNOWN" - only a
                 genuinely null `creator` becomes "UNKNOWN" (same
                 known behavior as 040's identical mapping).

Known gap (see docs/survival_migration.md - not resolved here): manual-
sourced cited ECLIs have no citation date (023's first_citation_date is
null for them even though is_case is True). Their event/time_days are left
null rather than guessed - they're excluded from any model until someone
resolves that gap, but they stay in this table so they're not silently
lost. Filter on `event.is_not_null()` before fitting anything.

Also flags (does not drop) any row with a negative time_days, which would
mean a citation date recorded before the judgement's own decision_date - a
sign of a data problem (e.g. a mismatched ECLI), not a modeling choice.

Input:
    processed_data/022_judgement_cited_fulltext.csv
    processed_data/023_judgement_citation_dates.csv
    processed_data/034_judgement_not_cited_fulltext_<seed>.csv
    processed_data/030_judgement_not_cited_all_eclis.txt   (post-031 cleaning; sampling frame size)

Output:
    processed_data/041_survival_cohort_<seed>.csv
"""

import re
from pathlib import Path
from typing import Optional
import polars as pl

from src.cohort_config import STUDY_END_DATE
from src.courts import court_type

DEFAULT_SEED = 42

CITED_FULLTEXT_CSV = Path("processed_data", "022_judgement_cited_fulltext.csv")
CITATION_DATES_CSV = Path("processed_data", "023_judgement_citation_dates.csv")
SUBCOHORT_FULLTEXT_CSV = Path("processed_data", f"034_judgement_not_cited_fulltext_{DEFAULT_SEED}.csv")
POPULATION_ECLI_TXT = Path("processed_data", "030_judgement_not_cited_all_eclis.txt")
OUTPUT_CSV = Path("processed_data", f"041_survival_cohort_{DEFAULT_SEED}.csv")

WORD_PATTERN = re.compile(r"[^\W_]+(?:[-'][^\W_]+)*", flags=re.UNICODE)


def has_usable_text(text: Optional[str]) -> bool:
    """True if `text` contains at least one extractable word."""
    if not text:
        return False
    return bool(WORD_PATTERN.search(text))


def build_survival_cohort(
    cited_df: pl.DataFrame,
    citation_dates_df: pl.DataFrame,
    subcohort_df: pl.DataFrame,
    population_size: int,
    study_end_date: str,
) -> pl.DataFrame:
    """Combine cited + subcohort judgements into one weighted survival table."""
    cited_eclis = set(cited_df["ecli"].to_list())
    subcohort_eclis = set(subcohort_df["ecli"].to_list())
    overlap = cited_eclis & subcohort_eclis
    if overlap:
        sample = sorted(overlap)[:10]
        raise ValueError(
            f"{len(overlap)} ECLI(s) appear in both the cited set and the subcohort - "
            f"should be impossible, since 031 excludes cited ECLIs from the sampling "
            f"frame. Sample: {sample}"
        )

    cited = cited_df.join(citation_dates_df, on="ecli", how="left").with_columns(
        pl.lit(True).alias("is_case")
    )
    subcohort = subcohort_df.with_columns([
        pl.lit(False).alias("is_case"),
        pl.lit(None, dtype=pl.String).alias("first_citation_date"),
        pl.lit(None, dtype=pl.Int64).alias("n_dated_sources"),
        pl.lit(None, dtype=pl.Int64).alias("n_total_sources"),
    ])

    cohort = pl.concat([cited.select(subcohort.columns), subcohort], how="vertical")

    cohort = cohort.with_columns([
        pl.col("uitspraak")
        .map_elements(has_usable_text, return_dtype=pl.Boolean)
        .alias("has_usable_text"),
        pl.col("creator").replace(court_type("name")).fill_null("UNKNOWN").alias("court_type"),
    ])

    is_case = pl.col("is_case")
    citation_known = pl.col("first_citation_date").is_not_null()
    entry = pl.col("decision_date").str.strptime(pl.Date, "%Y-%m-%d", strict=False)
    event_end = pl.col("first_citation_date").str.strptime(pl.Date, "%Y-%m-%d", strict=False)
    censor_end = pl.lit(study_end_date).str.strptime(pl.Date, "%Y-%m-%d")

    event_expr = (
        pl.when(is_case & citation_known).then(1)
        .when(is_case & ~citation_known).then(None)
        .otherwise(0)
    ).alias("event")

    end_date_expr = (
        pl.when(is_case & citation_known).then(event_end)
        .when(~is_case).then(censor_end)
        .otherwise(None)
    )
    time_days_expr = (end_date_expr - entry).dt.total_days().alias("time_days")

    n_subcohort = subcohort.height
    sampling_fraction = n_subcohort / population_size
    weight_expr = (
        pl.when(is_case).then(1.0).otherwise(1.0 / sampling_fraction)
    ).alias("weight")

    cohort = cohort.with_columns([event_expr, time_days_expr, weight_expr])

    column_order = [
        "ecli", "is_case", "event", "time_days", "weight",
        "decision_date", "first_citation_date", "n_dated_sources", "n_total_sources",
        "has_usable_text", "creator", "court_type", "subject", "procedure", "spatial", "references",
        "rdf_metadata", "inhoudsindicatie", "uitspraak",
    ]
    return cohort.select(column_order)


def main():
    for path in (CITED_FULLTEXT_CSV, CITATION_DATES_CSV, SUBCOHORT_FULLTEXT_CSV, POPULATION_ECLI_TXT):
        if not path.exists():
            print(f"ERROR: {path} not found.")
            return

    cited_df = pl.read_csv(CITED_FULLTEXT_CSV)
    citation_dates_df = pl.read_csv(CITATION_DATES_CSV)
    subcohort_df = pl.read_csv(SUBCOHORT_FULLTEXT_CSV)
    population_size = sum(1 for line in POPULATION_ECLI_TXT.read_text().splitlines() if line.strip())

    cohort = build_survival_cohort(
        cited_df, citation_dates_df, subcohort_df, population_size, STUDY_END_DATE
    )

    n_cases = cohort.filter(pl.col("is_case")).height
    n_subcohort = cohort.filter(~pl.col("is_case")).height
    n_unresolved = cohort.filter(pl.col("event").is_null()).height
    n_negative = cohort.filter(pl.col("time_days") < 0).height
    n_no_text = cohort.filter(~pl.col("has_usable_text")).height

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    cohort.write_csv(OUTPUT_CSV)

    print(f"✓ Built survival cohort: {cohort.height} rows ({n_cases} cases, {n_subcohort} subcohort)")
    print(f"  Sampling frame (post-031 population): {population_size}")
    print(f"  Unresolved event/time (manual-sourced, undated cases - excluded until resolved): {n_unresolved}")
    print(f"  No extractable text (context model only, not style/lexical): {n_no_text}")
    if n_negative:
        bad = cohort.filter(pl.col("time_days") < 0).select(["ecli", "decision_date", "first_citation_date"])
        print(f"  WARNING: {n_negative} row(s) with negative time_days (citation predates issuance - data problem):")
        print(bad)
    print(f"✓ Saved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

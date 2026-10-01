"""
Generates the synthetic sample data committed in this directory.

Produces fixtures for the point in the pipeline where flat tabular CSVs
take over from live API scraping (010/011/020/030's download/search loops
need a real network connection and aren't practical to fake convincingly).
From these four files, the entire cohort-build-through-reporting half of
the pipeline (042 through 090) can be run and inspected without any real
data or network access - see "Testing with synthetic data" in the README.

ECLIs use an obviously-fake court code (ECLI:NL:SAMPLE:...) so they can
never be confused with a real case identifier. All dates are internally
consistent (every citation postdates its judgement) - this is a clean
golden-path fixture, not a stress test. The pipeline's own scripts already
have their edge-case handling (undated citations, no-text judgements,
corrupted-date warnings) exercised by their own inline tests during
development - see docs/survival_migration.md; this fixture demonstrates
the golden path working end to end, not those edge cases.

Re-run this script (uv run sample_data/generate_sample_data.py) to
regenerate the committed files after changing anything below - they are
not auto-regenerated.

Output (committed to this directory, NOT gitignored - see .gitignore):
    022_judgement_cited_fulltext_sample.csv
    025_judgement_citation_dates_sample.csv
    030_judgement_not_cited_all_eclis_sample.txt
    034_judgement_not_cited_fulltext_sample.csv
"""

import random
from pathlib import Path

import polars as pl

SEED = 42
OUTPUT_DIR = Path(__file__).parent

N_CITED = 40
N_MANUAL_UNDATED = 3  # of N_CITED, how many have no resolvable citation date
N_SUBCOHORT = 260
N_POPULATION = 5000  # subcohort is drawn from this; cited ECLIs are never part of it

COURTS = ["Hoge Raad", "Rechtbank Amsterdam", "Rechtbank Rotterdam", "Gerechtshof Amsterdam", "Raad van State"]
SUBJECTS = ["Civiel recht", "Bestuursrecht", "Strafrecht", "Belastingrecht"]

COMMON_WORDS = ["oordeelt", "wetgeving", "schending", "bewijs", "gegrond", "ongegrond", "beroep", "vordering"]
TOPIC_WORDS = [
    "omgevingsvergunning", "belastingaanslag", "arbeidsovereenkomst", "huurbescherming", "faillissement",
    "echtscheiding", "gezagsverhouding", "onteigening", "aansprakelijkheid", "schadevergoeding",
    "bestuursdwang", "vergunningverlening", "natuurbescherming", "consumentenrecht", "erfrecht",
    "strafmaat", "hechtenis", "getuigenverklaring", "uitzetting", "verblijfsvergunning",
    "pensioenregeling", "ontslagvergoeding", "concurrentiebeding", "auteursrecht", "merkinbreuk",
    "bouwvergunning", "milieuvergunning", "gemeentebelasting", "socialezekerheid", "kinderbijslag",
]


def random_date(rng: random.Random, year_from: int, year_to: int) -> str:
    year = rng.randint(year_from, year_to)
    month = rng.randint(1, 12)
    day = rng.randint(1, 28)
    return f"{year:04d}-{month:02d}-{day:02d}"


def add_days(date_str: str, days: int) -> str:
    from datetime import date, timedelta
    y, m, d = (int(x) for x in date_str.split("-"))
    return (date(y, m, d) + timedelta(days=days)).isoformat()


def random_text(rng: random.Random, no_text_probability: float) -> str:
    if rng.random() < no_text_probability:
        return ""
    n_words = rng.randint(30, 300)
    doc_topics = rng.sample(TOPIC_WORDS, k=rng.randint(3, 6))
    words = rng.choices(COMMON_WORDS, k=n_words // 2) + rng.choices(doc_topics, k=n_words // 2)
    rng.shuffle(words)
    return " ".join(words)


def meta_row(ecli: str, creator: str, subject: str, decision_date: str, uitspraak: str) -> dict:
    return {
        "ecli": ecli,
        "creator": creator,
        "decision_date": decision_date,
        "procedure": "Eerste aanleg - meervoudig",
        "spatial": creator,
        "subject": subject,
        "references": "",
        "rdf_metadata": "",
        "inhoudsindicatie": uitspraak[:80],
        "uitspraak": uitspraak,
    }


def main():
    rng = random.Random(SEED)

    # --- Cited judgements (022) + their citation dates (025) ---
    cited_rows = []
    citation_date_rows = []
    for i in range(N_CITED):
        ecli = f"ECLI:NL:SAMPLE:{2013 + i % 10}:{1000 + i}"
        decision_date = random_date(rng, 2013, 2022)
        cited_rows.append(meta_row(
            ecli, rng.choice(COURTS), rng.choice(SUBJECTS), decision_date,
            random_text(rng, no_text_probability=0.15),
        ))
        if i < N_MANUAL_UNDATED:
            citation_date_rows.append({
                "ecli": ecli, "first_citation_date": None,
                "n_dated_sources": 0, "n_total_sources": 0,
            })
        else:
            first_citation_date = add_days(decision_date, rng.randint(100, 2500))
            citation_date_rows.append({
                "ecli": ecli, "first_citation_date": first_citation_date,
                "n_dated_sources": 1, "n_total_sources": 1,
            })

    pl.DataFrame(cited_rows).write_csv(OUTPUT_DIR / "022_judgement_cited_fulltext_sample.csv")
    pl.DataFrame(
        citation_date_rows,
        schema={"ecli": pl.String, "first_citation_date": pl.String, "n_dated_sources": pl.Int64, "n_total_sources": pl.Int64},
    ).write_csv(OUTPUT_DIR / "025_judgement_citation_dates_sample.csv")

    # --- Full population (030) - cited ECLIs are never part of it, matching 031's exclusion ---
    # Real ECLIs have exactly 5 colon-separated segments (ECLI:NL:<court
    # code>:<year>:<case number>) - 041_distribution_summary.py's population
    # parser depends on that and silently skips anything else. Offsetting
    # the case number by 100000 (rather than an extra ":POP:" segment, the
    # earlier approach) keeps these 5 segments while still guaranteeing no
    # collision with the cited set's case numbers (1000-1039 above). The
    # court-code segment stays "SAMPLE" (not a real code) for consistency
    # with the rest of this fixture - 041's court_type breakdown will show
    # the full population as 100% "UNKNOWN" as a result, which is fine:
    # the point is exercising the code path, not a realistic distribution.
    population_eclis = [f"ECLI:NL:SAMPLE:{2013 + i % 12}:{100000 + i}" for i in range(N_POPULATION)]
    (OUTPUT_DIR / "030_judgement_not_cited_all_eclis_sample.txt").write_text("\n".join(population_eclis) + "\n")

    # --- Subcohort (034) - drawn from the population, with full text ---
    subcohort_eclis = rng.sample(population_eclis, N_SUBCOHORT)
    subcohort_rows = [
        meta_row(
            ecli, rng.choice(COURTS), rng.choice(SUBJECTS), random_date(rng, 2013, 2024),
            random_text(rng, no_text_probability=0.35),
        )
        for ecli in subcohort_eclis
    ]
    pl.DataFrame(subcohort_rows).write_csv(OUTPUT_DIR / "034_judgement_not_cited_fulltext_sample.csv")

    print(f"Generated {N_CITED} cited judgements ({N_MANUAL_UNDATED} with an unresolved citation date)")
    print(f"Generated a population of {N_POPULATION} ECLIs, with a subcohort of {N_SUBCOHORT} drawn from it")
    print(f"Wrote 4 files to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()

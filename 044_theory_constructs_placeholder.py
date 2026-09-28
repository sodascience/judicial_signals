"""
PLACEHOLDER theory-driven textual construct "annotations".

Generates FAKE, randomly-assigned presence flags for the theory-driven
constructs named in the analysis plan - explicit calls for legislative
intervention, legislative gaps, ambiguity, inconsistency, unintended
consequences, signal strength, necessity language, systemic scope - for
every ECLI in the survival cohort.

This is NOT a real annotation pipeline and these values carry no
information about the actual judgement text. It exists only so the
downstream model (context + style + theory, model 3 of the cumulative
structure) can be built and tested against data of the right shape before
a validated annotation pipeline exists - see docs/survival_migration.md.
Every value from this script must be replaced before any real inference is
drawn from model 3. Re-running this script changes nothing about that; the
fixed seed only makes the placeholder values reproducible for testing, not
meaningful.

Input:
    processed_data/042_survival_cohort_<seed>.csv   (ECLI list only)

Output:
    processed_data/044_theory_constructs_placeholder_<seed>.csv
"""

import random
from pathlib import Path

import polars as pl

DEFAULT_SEED = 42
INPUT_CSV = Path("processed_data", f"042_survival_cohort_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"044_theory_constructs_placeholder_{DEFAULT_SEED}.csv")

# Named in the analysis plan (see module docstring); each becomes a
# `theory_<name>` column of independent random 0/1 presence flags.
CONSTRUCTS = [
    "calls_for_intervention",
    "legislative_gap",
    "ambiguity",
    "inconsistency",
    "unintended_consequences",
    "signal_strength",
    "necessity_language",
    "systemic_scope",
]

PRESENCE_PROBABILITY = 0.3  # arbitrary - this is placeholder data, not a modeling choice


def generate_placeholder_annotations(eclis: list[str], seed: int = DEFAULT_SEED) -> pl.DataFrame:
    """Independent random 0/1 presence flag per construct per ECLI. Not derived from text."""
    rng = random.Random(seed)
    rows = []
    for ecli in eclis:
        row = {"ecli": ecli}
        for construct in CONSTRUCTS:
            row[f"theory_{construct}"] = 1 if rng.random() < PRESENCE_PROBABILITY else 0
        rows.append(row)
    return pl.DataFrame(rows)


def main():
    if not INPUT_CSV.exists():
        print(f"ERROR: {INPUT_CSV} not found. Run 042_build_survival_cohort.py first.")
        return

    cohort = pl.read_csv(INPUT_CSV)
    eclis = cohort["ecli"].to_list()

    annotations = generate_placeholder_annotations(eclis)

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    annotations.write_csv(OUTPUT_CSV)

    print("WARNING: placeholder data - randomly generated, not derived from judgement text.")
    print("Do not use for real inference. See module docstring / docs/survival_migration.md.")
    print(f"Generated {len(annotations)} placeholder theory-construct annotation rows")
    print(f"Saved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

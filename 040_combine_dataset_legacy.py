"""
*** LEGACY SCRIPT - superseded by the survival/Cox pipeline (042 onward).
*** Part of the original balanced-classification design, kept for
*** reference/comparison only - not part of the active pipeline.
*** See docs/survival_migration.md for the full migration history.

Create one combined binary training dataset with metadata + full text.

Y = legislation downloaded by 010
x(=1) if court judgements are directly referenced by Y (cited)
X(=0) if court judgements are not directly referenced by Y (not_cited sample)

Judgements with no extractable `uitspraak` text are dropped here, before any
downstream script reads this file. This is the single point where that
eligibility rule is applied, so every downstream model in this legacy track
(060, 070-073, 080) works from the same row set instead of silently diverging
depending on whether it happens to join against text-derived features.

Output:
    processed_data/040_combine_dataset_<seed>.csv
"""

# step 0: set up libraries and directories

from pathlib import Path
import polars as pl
from src.text_eligibility import has_usable_text

DEFAULT_SEED = 42

JUDGEMENT_FULLTEXT_CSV = Path("processed_data", "022_judgement_cited_fulltext.csv")
JUDGEMENT_NOT_CITED_FULLTEXT_CSV = Path("processed_data", f"034_judgement_not_cited_fulltext_{DEFAULT_SEED}.csv")
OUTPUT_FULL_TRAINING_CSV = Path("processed_data", f"040_combine_dataset_{DEFAULT_SEED}.csv")


def create_binary_training_dataset(cited_df: pl.DataFrame, all_df: pl.DataFrame) -> pl.DataFrame:
    """Create binary classification dataset from cited and not-cited judgments."""
    cited_with_target = cited_df.with_columns(pl.lit(1).alias("legislative_citation"))

    eclis_cited = set(cited_df["ecli"].to_list())
    eclis_all = set(all_df["ecli"].to_list())

    not_cited_eclis = eclis_all - eclis_cited
    not_cited_df = all_df.filter(pl.col("ecli").is_in(list(not_cited_eclis)))
    not_cited_with_target = not_cited_df.with_columns(pl.lit(0).alias("legislative_citation"))

    return pl.concat([cited_with_target, not_cited_with_target])

# step 1: main function

def main():
    print("Creating binary training dataset (metadata + fulltext)...\n")
    
    # Read judgment data with full text columns
    judge_cited = pl.read_csv(JUDGEMENT_FULLTEXT_CSV)
    judge_not_cited = pl.read_csv(JUDGEMENT_NOT_CITED_FULLTEXT_CSV)

    # Create binary dataset
    full_dataset = create_binary_training_dataset(judge_cited, judge_not_cited)

    # Drop judgements with no extractable full text (see module docstring)
    n_before = len(full_dataset)
    eligible = [has_usable_text(text) for text in full_dataset["uitspraak"]]
    full_dataset = full_dataset.filter(pl.Series(eligible))
    n_excluded = n_before - len(full_dataset)

    full_dataset.write_csv(OUTPUT_FULL_TRAINING_CSV)

    print(f"✓ Created dataset: {len(full_dataset)} judgments"
          f" ({n_excluded} excluded: no extractable judgement text)")
    print(f"  - Cited (legislative citation): {(full_dataset['legislative_citation'] == 1).sum()}")
    print(f"  - Not cited: {(full_dataset['legislative_citation'] == 0).sum()}")
    print(f"✓ Saved to {OUTPUT_FULL_TRAINING_CSV}\n")


if __name__ == "__main__":
    main()

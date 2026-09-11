"""
Extract stylistic features from raw Dutch court judgement text.

Features are computed on the raw `uitspraak` text without lowercasing,
stopword removal, or other normalization that would destroy word boundaries.

Output:
    processed_data/060_stylistic_features_random_<seed>.csv
"""

from pathlib import Path
import re
import polars as pl

DEFAULT_SEED = 42

INPUT_CSV = Path("processed_data", f"040_combine_dataset_random_{DEFAULT_SEED}.csv")
OUTPUT_CSV = Path("processed_data", f"060_stylistic_features_random_{DEFAULT_SEED}.csv")

WORD_PATTERN = re.compile(r"[^\W_]+(?:[-'][^\W_]+)*", flags=re.UNICODE)

def extract_stylistic_features(text: str) -> tuple[int, float]:
    """Return length and average word length."""
    normalized_text = re.sub(r"\s+", " ", text).strip()
    if not normalized_text:
        return 0, 0.0

    words = WORD_PATTERN.findall(normalized_text)
    if not words:
        return 0, 0.0

    word_count = len(words)
    avg_word_length = sum(len(word) for word in words) / word_count

    return word_count, avg_word_length


def main() -> None:
    """Extract stylistic features for all judgments in the full-text dataset."""
    if not INPUT_CSV.exists():
        print(f"ERROR: {INPUT_CSV} not found. Run 040_combine_dataset.py first.")
        return

    df = pl.read_csv(INPUT_CSV)
    total_rows = len(df)

    records = []
    skipped = 0
    skipped_eclis = []

    for row in df.iter_rows(named=True):
        ecli = row.get("ecli")
        text = row.get("uitspraak") or ""

        if not ecli or not text.strip():
            skipped += 1
            skipped_eclis.append((ecli))
            continue

        length, avg_word_length = extract_stylistic_features(text)
        if length == 0:
            skipped += 1
            skipped_eclis.append((ecli, "no words extracted"))
            continue

        records.append({"ecli": ecli, "length": length, "avg_word_length": avg_word_length})

    output_df = pl.DataFrame(
        records,
        schema={
            "ecli": pl.String,
            "length": pl.Int64,
            "avg_word_length": pl.Float64,
        },
    )
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    output_df.write_csv(OUTPUT_CSV)

    processed = len(output_df)
    print(f"Total:      {total_rows}")
    print(f"Processed: {processed}")
    print(f"Skipped:    {skipped}")
    print(f"Saved to:   {OUTPUT_CSV}\n")

    if processed:
        stats = output_df.select(
            [
                pl.col("length").min().alias("length_min"),
                pl.col("length").max().alias("length_max"),
                pl.col("length").mean().alias("length_mean"),
                pl.col("avg_word_length").min().alias("avg_word_length_min"),
                pl.col("avg_word_length").max().alias("avg_word_length_max"),
                pl.col("avg_word_length").mean().alias("avg_word_length_mean"),
            ]
        ).to_dicts()[0]

        print("Feature summary:")
        print(
            f"  length: min={stats['length_min']:.0f}, max={stats['length_max']:.0f}, mean={stats['length_mean']:.2f}"
        )
        print(
            "  avg_word_length: "
            f"min={stats['avg_word_length_min']:.2f}, max={stats['avg_word_length_max']:.2f}, "
            f"mean={stats['avg_word_length_mean']:.2f}"
        )

    if skipped_eclis:
        print(f"\nSkipped ECLIs ({len(skipped_eclis)}):")
        for ecli in skipped_eclis:
            print(f"  {ecli}")


if __name__ == "__main__":
    main()
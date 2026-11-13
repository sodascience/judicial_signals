"""
Extract judgement metadata from downloaded XML files (from general court search).

Reads the ECLI sample list written by 032_judgement_not_cited_sample_random.py
and extracts metadata only for those XMLs.
Similar to 021_judgement_cited_meta.py but for judgements from 032_judgement_not_cited_sample_random.py.

Input:
    processed_data/032_judgement_not_cited_sample_random_<seed>.txt → sampled ECLIs from 032
    raw_data/03_judgement/032_sample_random_<seed>/*.xml            → downloaded XMLs

Output:
    processed_data/033_judgement_not_cited_meta_<seed>.csv
"""

# step 0: import libraries and set up directories

from pathlib import Path
import polars as pl
from src.pipeline_config import DEFAULT_SEED
from src.xml_helpers import extract_judgement_metadata

JUDGEMENTS_BASE = Path("raw_data", "03_judgement")
INPUT_TXT = Path("processed_data", f"032_judgement_not_cited_sample_random_{DEFAULT_SEED}.txt")
OUTPUT_CSV = Path("processed_data", f"033_judgement_not_cited_meta_{DEFAULT_SEED}.csv")


def build_judgement_dataframe(judgement_xml_dir: Path, eclis: list[str]) -> pl.DataFrame:
    """
    Extract metadata from XML files for the given ECLI list.
    Returns dataframe with columns: ecli, creator, decision_date, procedure, spatial, subject, references
    """
    rows = []

    for ecli in eclis:
        xml_path = judgement_xml_dir / (ecli.replace(':', '_') + '.xml')
        if not xml_path.exists():
            print(f"Warning: XML not found for {ecli}")
            continue
        metadata = extract_judgement_metadata(xml_path)
        if metadata['ecli']:
            rows.append(metadata)

    df = pl.DataFrame(rows)
    return df


# step 2: main function

def main():
    if not INPUT_TXT.exists():
        print(f"ERROR: {INPUT_TXT} not found. Run 032_judgement_not_cited_sample_random.py first.")
        return

    eclis = [e for e in INPUT_TXT.read_text().splitlines() if e]
    print(f"Sample: {len(eclis)} ECLIs from {INPUT_TXT}")

    judgements_dir = JUDGEMENTS_BASE / f"032_sample_random_{DEFAULT_SEED}"

    if not judgements_dir.exists():
        print(f"ERROR: {judgements_dir} not found.")
        return

    df = build_judgement_dataframe(judgements_dir, eclis)

    if df.is_empty():
        print("No metadata extracted from XML files.")
        return

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.write_csv(OUTPUT_CSV)
    print(f"✓ Saved {len(df)} judgements to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()

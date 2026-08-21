"""
Extract judgement metadata from downloaded XML files (from general court search).

Reads the ECLI sample list written by 032_judgement_not_cited_sample_random.py
and extracts metadata only for those XMLs.
Similar to 021_judgement_cited_meta.py but for judgements from 032_judgement_not_cited_sample_random.py.

Input:
    processed_data/032_judgement_not_cited_sample_random_<seed>.txt → sampled ECLIs from 032
    raw_data/03_judgement/sample_random_<seed>/*.xml                → downloaded XMLs

Output:
    processed_data/033_judgement_not_cited_meta_random_<seed>.csv
"""

# step 0: import libraries and set up directories

from pathlib import Path
import polars as pl
from src.xml_helpers import extract_judgement_metadata

DEFAULT_SEED    = 42
JUDGEMENTS_BASE = Path("raw_data", "03_judgement")


def sample_list_path(seed: int) -> Path:
    return Path("processed_data", f"032_judgement_not_cited_sample_random_{seed}.txt")


def output_csv_path(seed: int) -> Path:
    return Path("processed_data", f"033_judgement_not_cited_meta_random_{seed}.csv")


def build_judgement_dataframe(judgement_xml_dir: Path, eclis: list[str]) -> pl.DataFrame:
    """
    Extract metadata from XML files for the given ECLI list.
    Returns dataframe with columns: ecli, creator, issued_date, procedure, spatial, subject, references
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
    seed = DEFAULT_SEED
    sample_list = sample_list_path(seed)
    output_csv  = output_csv_path(seed)

    if not sample_list.exists():
        print(f"ERROR: {sample_list} not found. Run 032_judgement_not_cited_sample_random.py first.")
        return

    eclis = [e for e in sample_list.read_text().splitlines() if e]
    print(f"Sample: {len(eclis)} ECLIs from {sample_list}")

    judgements_dir = JUDGEMENTS_BASE / f"sample_random_{seed}"

    if not judgements_dir.exists():
        print(f"ERROR: {judgements_dir} not found.")
        return

    df = build_judgement_dataframe(judgements_dir, eclis)

    if df.is_empty():
        print("No metadata extracted from XML files.")
        return

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    df.write_csv(output_csv)
    print(f"✓ Saved {len(df)} judgements to {output_csv}")


if __name__ == "__main__":
    main()

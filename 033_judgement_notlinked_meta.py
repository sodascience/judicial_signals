"""
Extract judgement metadata from downloaded XML files (from general court search).

Reads the ECLI sample list written by 032_judgement_notlinked_sample_download.py
and extracts metadata only for those XMLs.
Similar to 021_judgement_linked_meta.py but for judgements from 032_judgement_notlinked_sample_download.py.

Input:
    processed_data/032_judgement_notlinked_sample.txt → sampled ECLIs from 032
    raw_data/03_judgement/sample_1/*.xml              → downloaded XMLs (subfolder per sample)

Output:
    processed_data/033_judgement_notlinked_meta.csv
"""

# step 0: import libraries and set up directories

from pathlib import Path
import polars as pl
from src.xml_helpers import extract_judgement_metadata

JUDGEMENTS_BASE = Path("raw_data", "03_judgement")
SAMPLE_LIST     = Path("processed_data", "032_judgement_notlinked_sample.txt")
OUTPUT_CSV      = Path("processed_data", "033_judgement_notlinked_meta.csv")


def _sample_number(path: Path) -> int:
    """Return the run number from a sample filename (e.g. _sample.txt → 1, _sample_2.txt → 2)."""
    stem = path.stem
    base = SAMPLE_LIST.stem
    if stem == base:
        return 1
    suffix = stem[len(base):].lstrip("_")
    return int(suffix) if suffix.isdigit() else 1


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
    if not SAMPLE_LIST.exists():
        print(f"ERROR: {SAMPLE_LIST} not found. Run 032_judgement_notlinked_sample_download.py first.")
        return

    eclis = [e for e in SAMPLE_LIST.read_text().splitlines() if e]
    print(f"Sample: {len(eclis)} ECLIs from {SAMPLE_LIST}")

    judgements_dir = JUDGEMENTS_BASE / f"sample_{_sample_number(SAMPLE_LIST)}"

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

"""Find ECLI references in downloaded legislation and explanatory memoranda.

- Input: processed_data/001_legislation_download.csv and XML files in
raw_data/001_legislation_download/staatsblad/ and raw_data/001_legislation_download/memoranda/.
Output: 
- processed_data/002_legislation_extract_ecli.csv, one row per publication in 001.
- Also writes processed_data/002_legislation_citations.csv, one row per citation and linked publication.
Memorandum IDs come from 001; ECLI cells are empty when XML is unavailable.
"""

# step 0: set up libraries and directories

import re
from pathlib import Path
import xml.etree.ElementTree as ET
import polars as pl

INPUT_CSV = Path("processed_data", "001_legislation_download.csv")
LEGISLATION_DIR = Path("raw_data", "001_legislation_download", "staatsblad")
MEMORANDA_DIR = Path("raw_data", "001_legislation_download", "memoranda")
OUTPUT_CSV = Path("processed_data", "002_legislation_extract_ecli.csv")
CITATIONS_CSV = Path("processed_data", "002_legislation_citations.csv")

# step 1: text extraction

def extract_text(element: ET.Element) -> str:
    """Extract text from an XML element."""
    return ''.join(element.itertext()).strip()

# step 2: find all raw ECLI references

def find_ecli(text: str) -> str:
    """Find and normalize ECLI references in text."""
    ecli_pattern = (
        r"ECLI:"
        r"(?:[A-Z]{2}[:;\s])?"
        r"[A-Z]+[:;\s]\s*"
        r"(?:\d{4}|[A-Z]{2}\d{4})"
        r"(?:[-:][A-Z0-9]+(?:[.\-][A-Z0-9]+)*)?"
        r"(?!\w)"
    )
    ecli_matches = re.findall(ecli_pattern, text, flags=re.IGNORECASE | re.DOTALL)

    # step 3: normalize ECLI references
    normalized = set()
    for ecli in ecli_matches:
        ecli = ecli.upper()
        ecli = re.sub(r"\s+", ":", ecli)
        ecli = ecli.replace(";", ":")
        ecli = re.sub(r"(\d{4})-([A-Z0-9])", r"\1:\2", ecli)
        ecli = re.sub(r":+", ":", ecli)
        normalized.add(ecli)
    return ";".join(sorted(normalized))

# step 4: parse XML files and extract ECLI

def parse_xml(xml_path: Path) -> str:
    """Extract ECLIs from an XML file if it is available."""
    if not xml_path.exists():
        return ""
    try:
        return find_ecli(extract_text(ET.parse(xml_path).getroot()))
    except (ET.ParseError, OSError) as e:
        print(f"Error: {xml_path}: {e}")
        return ""

# step 5: process all publications and save to CSV

def read_list():
    """Read the publication and memorandum list."""
    print("Finding ECLI numbers in legislation and memoranda...")
    return pl.read_csv(INPUT_CSV, schema_overrides={"publication_id": pl.String,
        "type": pl.String, "issued_date": pl.String, "memorandum_id": pl.String,
        "memorandum_issued_date": pl.String})


def ecli_from_staatsblad(identifier):
    """Find ECLIs in one Staatsblad publication."""
    found = parse_xml(LEGISLATION_DIR / f"{identifier}_enriched.xml") if identifier else ""
    return set(found.split(";")) if found else set()


def ecli_from_memoranda(memorandum_ids):
    """Find ECLIs in the memoranda linked to one publication."""
    eclis = set()
    for memorandum_id in memorandum_ids:
        found = parse_xml(MEMORANDA_DIR / f"{memorandum_id}_enriched.xml")
        if found:
            eclis.update(found.split(";"))
    return eclis


def build_results(df):
    """Collect ECLIs and incomplete references for each publication."""
    rows = []
    for publication in df.iter_rows(named=True):
        identifier = publication["publication_id"]
        memorandum_ids = [value.strip() for value in (publication["memorandum_id"] or "").split(";") if value.strip()]
        incomplete = set()
        ecli_staatsblad = ecli_from_staatsblad(identifier)
        ecli_memoranda = ecli_from_memoranda(memorandum_ids)
        for matches in (ecli_staatsblad, ecli_memoranda):
            missing_case = {ecli for ecli in matches if re.fullmatch(
                r"ECLI:(?:[A-Z]{2}:)?[A-Z]+:(?:\d{4}|[A-Z]{2}\d{4})", ecli)}
            incomplete.update(missing_case)
            matches.difference_update(missing_case)
        rows.append({
            "publication_id": identifier, "type": publication["type"],
            "issued_date": publication["issued_date"],
            "ecli_staatsblad": ";".join(sorted(ecli_staatsblad)),
            "memorandum_id": ";".join(memorandum_ids),
            "memorandum_issued_date": publication["memorandum_issued_date"],
            "ecli_memorandum": ";".join(sorted(ecli_memoranda)),
            "incomplete_ecli": ";".join(sorted(incomplete)),
        })
    return rows


def write_results(rows):
    """Save the extracted ECLIs to CSV."""
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(rows, schema={"publication_id": pl.String, "type": pl.String,
        "issued_date": pl.String, "ecli_staatsblad": pl.String, "memorandum_id": pl.String,
        "memorandum_issued_date": pl.String, "ecli_memorandum": pl.String,
        "incomplete_ecli": pl.String}).sort("publication_id").write_csv(OUTPUT_CSV)
    print(f"Saved {len(rows)} publication rows to {OUTPUT_CSV}")


def write_citations(df):
    """Save complete ECLIs with their citing document and linked publication."""
    rows = []
    cache = {}
    for publication in df.iter_rows(named=True):
        publication_id = publication["publication_id"]
        ids = (publication["memorandum_id"] or "").split(";")
        dates = (publication["memorandum_issued_date"] or "").split(";")
        documents = [("staatsblad", publication_id, publication["issued_date"])]
        documents += [("memorandum", identifier.strip(), dates[i].strip() if i < len(dates) else None)
                      for i, identifier in enumerate(ids) if identifier.strip()]
        for source, document_id, document_date in documents:
            if not document_id:
                continue
            key = (source, document_id)
            if key not in cache:
                directory = LEGISLATION_DIR if source == "staatsblad" else MEMORANDA_DIR
                cache[key] = parse_xml(directory / f"{document_id}_enriched.xml").split(";")
            for ecli in cache[key]:
                if ecli and not re.fullmatch(r"ECLI:(?:[A-Z]{2}:)?[A-Z]+:(?:\d{4}|[A-Z]{2}\d{4})", ecli):
                    rows.append({"ecli": ecli, "publication_id": publication_id, "source": source,
                                 "document_id": document_id, "document_date": document_date or None})
    pl.DataFrame(rows, schema={"ecli": pl.String, "publication_id": pl.String, "source": pl.String,
        "document_id": pl.String, "document_date": pl.String}).unique().sort(
        ["ecli", "publication_id", "source", "document_id"]).write_csv(CITATIONS_CSV)
    print(f"Saved citation links to {CITATIONS_CSV}")


def main():
    """Run the ECLI extraction steps in order."""
    df = read_list()
    rows = build_results(df)
    write_results(rows)
    write_citations(df)


if __name__ == "__main__":
    main()